import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

np.random.seed(42)

def generate_sample_data():
    base_date = datetime(2024, 1, 1)
    
    # Internal Ledger
    ledger_data = []
    for i in range(1, 101):
        amount = round(np.random.uniform(50, 5000), 2)
        ledger_data.append({
            'TransID': f'L{i:04d}',
            'Date': (base_date + timedelta(days=i%30)).strftime('%Y-%m-%d'),
            'Description': f'Payment for Inv-{1000+i}',
            'Amount': amount,
            'Currency': 'USD'
        })
    df_ledger = pd.DataFrame(ledger_data)
    
    # Ensure data directory exists
    os.makedirs('data', exist_ok=True)
    df_ledger.to_csv('data/internal_ledger.csv', index=False)
    
    # Bank Statement
    bank_data = []
    # 80 perfect matches
    for i in range(80):
        row = df_ledger.iloc[i]
        bank_data.append({
            'BankRef': f'B{i:04d}',
            'PostingDate': row['Date'],
            'Narrative': f'PAYMENT {row["Description"].upper()} REF{np.random.randint(100, 999)}',
            'Credit': row['Amount'],
            'Debit': 0.0,
        })
        
    # 10 fuzzy amount matches or date differences
    for i in range(80, 90):
        row = df_ledger.iloc[i]
        date_offset = np.random.randint(-3, 4)
        bank_date = (datetime.strptime(row['Date'], '%Y-%m-%d') + timedelta(days=date_offset)).strftime('%Y-%m-%d')
        bank_data.append({
            'BankRef': f'B{i:04d}',
            'PostingDate': bank_date,
            'Narrative': f'INVOICE {1000+i}', # Fuzzy description
            'Credit': round(row['Amount'] + np.random.uniform(-0.5, 0.5), 2), # Slight fuzz on amount (e.g. fees)
            'Debit': 0.0,
        })
        
    # 10 completely unmatched (missing in ledger)
    for i in range(90, 100):
        bank_data.append({
            'BankRef': f'B{i:04d}',
            'PostingDate': (base_date + timedelta(days=np.random.randint(1, 30))).strftime('%Y-%m-%d'),
            'Narrative': f'UNKNOWN TRANSFER {i}',
            'Credit': round(np.random.uniform(50, 5000), 2),
            'Debit': 0.0,
        })
        
    # Add a duplicate for rule testing
    bank_data.append(bank_data[0].copy())
    bank_data[-1]['BankRef'] = 'B_DUP01'

    df_bank = pd.DataFrame(bank_data)
    # Shuffle for realism
    df_bank = df_bank.sample(frac=1).reset_index(drop=True)
    df_bank.to_csv('data/bank_statement.csv', index=False)

if __name__ == '__main__':
    generate_sample_data()
    print("Generated data/internal_ledger.csv and data/bank_statement.csv successfully.")
