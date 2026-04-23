import io
from fastapi.testclient import TestClient
from backend.main import app
from backend import models, database

# Drop tables to start fresh for test
models.Base.metadata.drop_all(bind=database.engine)
models.Base.metadata.create_all(bind=database.engine)

client = TestClient(app)

def run_tests():
    print("Testing Registration...")
    res_reg = client.post('/register', data={'username': 'testuser', 'password': 'password'})
    assert res_reg.status_code == 200, res_reg.text
    print("Registration OK")

    print("Testing Login...")
    res_log = client.post('/login', data={'username': 'testuser', 'password': 'password'})
    assert res_log.status_code == 200
    token = res_log.json()['access_token']
    print("Login OK")

    print("Testing Upload...")
    bank_csv = 'BankRef,PostingDate,Narrative,Credit,Debit\n1,2024-01-01,Test,100,0'
    ledger_csv = 'TransID,Date,Description,Amount,Currency\nL1,2024-01-01,Test,100,USD'

    files = {
        'bank_statement': ('bank.csv', io.BytesIO(bank_csv.encode()), 'text/csv'),
        'internal_ledger': ('ledger.csv', io.BytesIO(ledger_csv.encode()), 'text/csv')
    }
    headers = {'Authorization': f'Bearer {token}'}

    res_up = client.post('/upload', files=files, headers=headers)
    assert res_up.status_code == 200, res_up.text
    data = res_up.json()
    assert data['metrics']['total'] == 1
    assert data['metrics']['matched'] == 1
    print("Upload OK")

    print("Testing History...")
    res_hist = client.get('/history', headers=headers)
    assert res_hist.status_code == 200
    assert len(res_hist.json()) == 1
    print("History OK")

    print("All E2E API tests passed successfully!")

if __name__ == '__main__':
    run_tests()
