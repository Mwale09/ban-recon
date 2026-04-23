import pandas as pd
import numpy as np

def load_and_validate_ledger(filepath):
    """
    Load internal ledger and validate schema.
    Required columns: TransID, Date, Description, Amount, Currency
    """
    try:
        try:
            df = pd.read_csv(filepath, encoding='utf-8-sig')
        except UnicodeDecodeError:
            df = pd.read_csv(filepath, encoding='latin1')
        df.columns = df.columns.str.strip()
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {filepath}")
        
    ledger_aliases = {
        'txn_id': 'TransID', 'transid': 'TransID', 'id': 'TransID', 'transaction_id': 'TransID',
        'date': 'Date', 'posting_date': 'Date', 'transaction_date': 'Date',
        'description': 'Description', 'desc': 'Description', 'narrative': 'Description', 'details': 'Description',
        'amount': 'Amount', 'value': 'Amount',
        'currency': 'Currency', 'ccy': 'Currency'
    }
    col_mapping = {c: ledger_aliases.get(str(c).strip().lower(), c) for c in df.columns}
    df = df.rename(columns=col_mapping)
        
    required_cols = {'TransID', 'Date', 'Description', 'Amount', 'Currency'}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"Ledger missing required columns. Found: {list(df.columns)}. Expected: {required_cols}")
        
    # Validation & Normalization
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')
    
    # Drop rows where Date or Amount is NaN after conversion
    df = df.dropna(subset=['Date', 'Amount'])
    
    # Normalize strings
    df['Description'] = df['Description'].fillna('').astype(str).str.lower().str.strip()
    
    return df

def load_and_validate_bank(filepath):
    """
    Load bank statement and validate schema.
    Required columns: BankRef, PostingDate, Narrative, Credit, Debit
    """
    try:
        try:
            df = pd.read_csv(filepath, encoding='utf-8-sig')
        except UnicodeDecodeError:
            df = pd.read_csv(filepath, encoding='latin1')
        df.columns = df.columns.str.strip()
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {filepath}")
        
    bank_aliases = {
        'bankref': 'BankRef', 'bank_ref': 'BankRef', 'ref': 'BankRef', 'reference': 'BankRef', 'txn_id': 'BankRef',
        'postingdate': 'PostingDate', 'posting_date': 'PostingDate', 'date': 'PostingDate', 'transaction_date': 'PostingDate',
        'narrative': 'Narrative', 'description': 'Narrative', 'desc': 'Narrative', 'details': 'Narrative',
        'credit': 'Credit', 'cr': 'Credit', 'money_in': 'Credit', 'in': 'Credit',
        'debit': 'Debit', 'dr': 'Debit', 'money_out': 'Debit', 'out': 'Debit',
        'amount': 'Amount', 'value': 'Amount'
    }
    col_mapping = {c: bank_aliases.get(str(c).strip().lower(), c) for c in df.columns}
    df = df.rename(columns=col_mapping)
        
    has_amount = 'Amount' in df.columns
    has_credit_debit = {'Credit', 'Debit'}.issubset(df.columns)
    
    if not (has_amount or has_credit_debit):
        raise ValueError(f"Bank statement needs either 'Amount' or ('Credit' and 'Debit'). Found: {list(df.columns)}")
        
    required_base = {'BankRef', 'PostingDate', 'Narrative'}
    if not required_base.issubset(df.columns):
        raise ValueError(f"Bank statement missing base columns. Found: {list(df.columns)}. Expected check: {required_base}")
        
    df['PostingDate'] = pd.to_datetime(df['PostingDate'], errors='coerce')
    
    if has_amount:
        # User uploaded identical schema; derive BankAmount, Credit, and Debit from Amount
        df['BankAmount'] = pd.to_numeric(df['Amount'], errors='coerce').fillna(0.0)
        df['Credit'] = np.where(df['BankAmount'] > 0, df['BankAmount'], 0.0)
        df['Debit'] = np.where(df['BankAmount'] < 0, -df['BankAmount'], 0.0)
    else:
        df['Credit'] = pd.to_numeric(df['Credit'], errors='coerce').fillna(0.0)
        df['Debit'] = pd.to_numeric(df['Debit'], errors='coerce').fillna(0.0)
        df['BankAmount'] = df['Credit'] - df['Debit']
    
    df = df.dropna(subset=['PostingDate'])
    
    df['Narrative'] = df['Narrative'].fillna('').astype(str).str.lower().str.strip()
    
    return df

if __name__ == '__main__':
    # Test run
    import os
    ledger_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'internal_ledger.csv')
    bank_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'bank_statement.csv')
    
    df_ledger = load_and_validate_ledger(ledger_path)
    df_bank = load_and_validate_bank(bank_path)
    print("Ledger shape:", df_ledger.shape)
    print("Bank shape:", df_bank.shape)
