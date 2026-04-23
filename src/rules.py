import pandas as pd

def flag_duplicates(df, subset_cols):
    """
    Flag duplicate entries in a dataframe based on a subset of columns.
    Adds a 'IsDuplicate_Rule' boolean column.
    """
    df_out = df.copy()
    if not all(col in df.columns for col in subset_cols):
        df_out['IsDuplicate_Rule'] = False
        return df_out
        
    df_out['IsDuplicate_Rule'] = df_out.duplicated(subset=subset_cols, keep='first')
    return df_out

def apply_currency_conversion(df, amount_col, currency_col, target_currency='USD', exchange_rates=None):
    """
    Applies currency conversion if needed.
    """
    df_out = df.copy()
    if exchange_rates is None:
        exchange_rates = {'EUR': 1.08, 'GBP': 1.25, 'CAD': 0.74} # Sample static rates
    
    def convert(row):
        amt = row[amount_col]
        curr = row.get(currency_col, target_currency)
        if curr == target_currency or pd.isna(curr):
            return amt
        rate = exchange_rates.get(curr, 1.0)
        return amt * rate
        
    if amount_col in df_out.columns:
        df_out[amount_col + '_Converted'] = df_out.apply(convert, axis=1)
    return df_out

def find_compound_matches(unmatched_ledger, unmatched_bank, tolerance=0.1):
    """
    Basic attempt at N-to-1 matching: 
    Find if any bank transaction amount matches the sum of multiple ledger entries on the exact same date.
    """
    compound_matches = []
    
    bank = unmatched_bank.copy()
    ledger = unmatched_ledger.copy()
    
    # We'll group ledger items by Date and sum Amount
    ledger['DateStr'] = pd.to_datetime(ledger['Date']).dt.date
    bank['DateStr'] = pd.to_datetime(bank['PostingDate']).dt.date
    
    daily_ledger_sums = ledger.groupby('DateStr')['Amount'].sum().reset_index()
    
    for _, bank_row in bank.iterrows():
        b_amt = bank_row['BankAmount']
        b_date = bank_row['DateStr']
        
        # Check if the sum of all ledger transactions on that specific day matches the bank amount
        day_ledger = daily_ledger_sums[daily_ledger_sums['DateStr'] == b_date]
        if not day_ledger.empty:
            l_sum = day_ledger.iloc[0]['Amount']
            if abs(l_sum - b_amt) <= tolerance:
                # We found a compound match!
                # get all the ledger transactions for this day
                matched_ledger_ids = ledger[ledger['DateStr'] == b_date]['TransID'].tolist()
                compound_matches.append({
                    'BankRef': bank_row['BankRef'],
                    'BankAmount': b_amt,
                    'Date': b_date,
                    'Ledger_TransIDs': matched_ledger_ids,
                    'Ledger_SumAmount': l_sum
                })
                
    return compound_matches

if __name__ == '__main__':
    # Simple test
    print("Rules module available.")
