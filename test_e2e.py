import sys
import os
import pandas as pd

from src.data_import import load_and_validate_ledger, load_and_validate_bank
from src.matching import match_transactions

def test_pipeline():
    ledger_path = os.path.join(os.path.dirname(__file__), 'data', 'internal_ledger.csv')
    bank_path = os.path.join(os.path.dirname(__file__), 'data', 'bank_statement.csv')
    
    df_ledger = load_and_validate_ledger(ledger_path)
    df_bank = load_and_validate_bank(bank_path)
    
    total_bank_transactions = len(df_bank)
    
    matched, possible, unmatched_bank, unmatched_ledger = match_transactions(
        df_ledger, df_bank, amount_tolerance=0.5, date_window_days=7
    )
    
    print(f"Total Bank Transactions: {total_bank_transactions}")
    print(f"Total Ledger Transactions: {len(df_ledger)}")
    print(f"--- Results ---")
    print(f"Matched: {len(matched)}")
    print(f"Possible: {len(possible)}")
    print(f"Unmatched Bank: {len(unmatched_bank)}")
    print(f"Unmatched Ledger: {len(unmatched_ledger)}")
    
    # Assert sanity checksum
    assert total_bank_transactions == len(matched) + len(possible) + len(unmatched_bank), "Data loss in pipeline!"
    print("✅ End-to-End Validation Passed! Metrics look solid.")
    
if __name__ == '__main__':
    test_pipeline()
