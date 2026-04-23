
import pandas as pd

# Create dummy CSVs
bank_data = [
    {"BankRef": "B01", "PostingDate": "2024-01-01", "Narrative": "Payment", "Amount": 100},
    {"BankRef": "B02", "PostingDate": "2024-01-01", "Narrative": "Payment", "Amount": 100}, # Duplicate
    {"BankRef": "B03", "PostingDate": "2024-01-01", "Narrative": "Payment", "Amount": 100}, # Duplicate
]

ledger_data = [
    {"TransID": "L01", "Date": "2024-01-01", "Description": "Payment", "Amount": 100, "Currency": "USD"},
]

pd.DataFrame(bank_data).to_csv("test_b.csv", index=False)
pd.DataFrame(ledger_data).to_csv("test_l.csv", index=False)

from src.rules import flag_duplicates
from src.data_import import load_and_validate_bank, load_and_validate_ledger
from src.matching import match_transactions
import json
import math

df_b = load_and_validate_bank("test_b.csv")
df_l = load_and_validate_ledger("test_l.csv")

df_b = flag_duplicates(df_b, ['PostingDate', 'BankAmount', 'Narrative'])

matched, possible, unmatched_bank, unmatched_ledger = match_transactions(
    df_l, df_b, amount_tolerance=0.5, date_window_days=7
)

unm_dicts = unmatched_bank.to_dict(orient="records")
for u in unm_dicts:
    if u.get('IsDuplicate_Rule'):
        u['Category'] = 'E. DUPLICATE DETECTION'
        u['Notes'] = 'Duplicate flagged'
    else:
        u['Category'] = 'I. UNMATCHED'
        u['Notes'] = 'No matching candidate'

for u in unm_dicts:
    print(u)
    
print("Matched data IsDuplicate_Rule:", matched['IsDuplicate_Rule'].values if 'IsDuplicate_Rule' in matched.columns else 'N/A')

