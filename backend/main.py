import os
import sys
import math
import json

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend import models, database, auth
from src.data_import import load_and_validate_ledger, load_and_validate_bank
from src.matching import match_transactions
from src.rules import flag_duplicates

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="AutoRecon API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _parse_credentials(payload: dict):
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    if not username or not password:
        raise HTTPException(status_code=422, detail="Username and password are required")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters long")
    return username, password

@app.post("/register")
async def register(request: Request, db: Session = Depends(database.get_db)):
    content_type = request.headers.get("content-type", "").lower()
    if "application/json" in content_type:
        payload = await request.json()
    else:
        form_data = await request.form()
        payload = dict(form_data)

    username, password = _parse_credentials(payload)

    user = db.query(models.User).filter(models.User.username == username).first()
    if user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = auth.get_password_hash(password)
    new_user = models.User(username=username, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully"}

@app.post("/login")
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    username = form_data.username
    password = form_data.password

    content_type = request.headers.get("content-type", "").lower()
    if "application/json" in content_type:
        payload = await request.json()
        username, password = _parse_credentials(payload)

    user = auth.authenticate_user(db, username, password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

def sanitize_nans(data_list):
    """Replace NaN values with None for JSON serialization."""
    sanitized = []
    for row in data_list:
        clean_row = {}
        for k, v in row.items():
            if isinstance(v, float) and math.isnan(v):
                clean_row[k] = None
            else:
                clean_row[k] = v
        sanitized.append(clean_row)
    return sanitized

@app.post("/upload")
async def upload_files(
    bank_statement: UploadFile = File(...),
    internal_ledger: UploadFile = File(...),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(database.get_db)
):
    content_b = await bank_statement.read()
    content_l = await internal_ledger.read()
    
    # Save temp files for pandas
    with open("temp_bank.csv", "wb") as f: f.write(content_b)
    with open("temp_ledger.csv", "wb") as f: f.write(content_l)
    
    try:
        df_ledger = load_and_validate_ledger("temp_ledger.csv")
        df_bank = load_and_validate_bank("temp_bank.csv")
        df_bank = flag_duplicates(df_bank, ['PostingDate', 'BankAmount', 'Narrative'])
        
        matched, possible, unmatched_bank, unmatched_ledger = match_transactions(
            df_ledger, df_bank, amount_tolerance=0.5, date_window_days=7
        )
        
        unm_dicts = unmatched_bank.to_dict(orient="records")
        for u in unm_dicts:
            if u.get('IsDuplicate_Rule'):
                u['Category'] = 'E. DUPLICATE DETECTION'
                u['Notes'] = 'Duplicate flagged'
            else:
                u['Category'] = 'I. UNMATCHED'
                u['Notes'] = 'No matching candidate'

        history = models.ReconciliationHistory(
            filename_bank=bank_statement.filename,
            filename_ledger=internal_ledger.filename,
            total_bank_transactions=len(df_bank),
            auto_matched=len(matched),
            requires_review=len(possible),
            unmatched=len(unmatched_bank),
            details_json=json.dumps({
                "matched_data": sanitize_nans(matched.to_dict(orient="records")),
                "possible_data": sanitize_nans(possible.to_dict(orient="records")),
                "unmatched_data": sanitize_nans(unm_dicts)
            }, default=str),
            owner_id=current_user.id
        )
        db.add(history)
        db.commit()
        db.refresh(history)
        
        return {
            "history_id": history.id,
            "metrics": {
                "total": len(df_bank),
                "matched": len(matched),
                "possible": len(possible),
                "unmatched": len(unmatched_bank)
            },
            "matched_data": sanitize_nans(matched.to_dict(orient="records")),
            "possible_data": sanitize_nans(possible.to_dict(orient="records")),
            "unmatched_data": sanitize_nans(unm_dicts)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Processing error: {str(e)}")
    finally:
        if os.path.exists("temp_bank.csv"): os.remove("temp_bank.csv")
        if os.path.exists("temp_ledger.csv"): os.remove("temp_ledger.csv")

@app.get("/history")
def get_history(current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(database.get_db)):
    return db.query(models.ReconciliationHistory).filter(models.ReconciliationHistory.owner_id == current_user.id).order_by(models.ReconciliationHistory.date.desc()).all()
