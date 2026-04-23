import pandas as pd
from src.matching import match_transactions

# Ledger
ledger = pd.DataFrame([
    {'TransID': 'L005', 'Date': '2024-01-05', 'Description': 'Client Payment XYZ Ltd', 'Amount': 300, 'Currency': 'USD'},
    {'TransID': 'L006', 'Date': '2024-01-06', 'Description': 'Bank Charges', 'Amount': 45, 'Currency': 'USD'},
    {'TransID': 'L012', 'Date': '2024-01-12', 'Description': 'Consulting Revenue', 'Amount': 600, 'Currency': 'USD'},
    {'TransID': 'L013', 'Date': '2024-01-13', 'Description': 'Unique Payment test dup', 'Amount': 100, 'Currency': 'USD'},
])
ledger['Date'] = pd.to_datetime(ledger['Date'])

# Bank
bank = pd.DataFrame([
    {'BankRef': 'B006', 'PostingDate': '2024-01-06', 'Narrative': 'Bank Fee', 'BankAmount': 45, 'Currency': 'USD'},
    # Exception/Refund for L005
    {'BankRef': 'B020', 'PostingDate': '2024-01-05', 'Narrative': 'Client Payment XYZ Ltd Refund', 'BankAmount': -300, 'Currency': 'USD'},
    # FX Match for L005 (different amount, same text and date)
    {'BankRef': 'B018', 'PostingDate': '2024-01-05', 'Narrative': 'Client Payment XYZ Ltd', 'BankAmount': 330, 'Currency': 'ZWL'},
    # Composite matching for L012 (600 = 300 + 300)
    {'BankRef': 'B015', 'PostingDate': '2024-01-12', 'Narrative': 'Consulting Revenue Part 1', 'BankAmount': 300, 'Currency': 'USD'},
    {'BankRef': 'B016', 'PostingDate': '2024-01-12', 'Narrative': 'Consulting Revenue Part 2', 'BankAmount': 300, 'Currency': 'USD'},
    # Unmatched Bank (B017)
    {'BankRef': 'B017', 'PostingDate': '2024-01-14', 'Narrative': 'Unexpected fee', 'BankAmount': 25, 'Currency': 'USD'},
    # Exact Match for L005 so L005 isn't unmatched? Wait! 
    # If I include exact match for L005, then Pass 1 matches it, and B020 & B018 will NOT match L005. Let's see what happens if I don't include an exact match.
    # Duplicates
    {'BankRef': 'B011', 'PostingDate': '2024-01-13', 'Narrative': 'Unique Payment DUP', 'BankAmount': 100, 'Currency': 'USD'},
    {'BankRef': 'B013', 'PostingDate': '2024-01-13', 'Narrative': 'Unique Payment DUP', 'BankAmount': 100, 'Currency': 'USD'}
])
bank['PostingDate'] = pd.to_datetime(bank['PostingDate'])

matched, possible, ub, ul = match_transactions(ledger, bank)
print("--- Auto Matched ---")
if not matched.empty:
    for _, r in matched.iterrows():
        print(f"Bank {r['BankRef']} ({r['MatchedStatus']}) matched to Ledger {r['MatchedTransID']} | b_amt: {r['BankAmount']}")
print("\n--- Possible Matches ---")
if not possible.empty:
    for _, r in possible.iterrows():
        print(f"Bank {r['BankRef']} ({r['MatchedStatus']}) matched to Ledger {r['MatchedTransID']} | b_amt: {r['BankAmount']}")
print("\n--- Unmatched Bank ---")
print(ub['BankRef'].values)
