import pandas as pd
import numpy as np
from rapidfuzz import fuzz
from datetime import timedelta
import itertools

def classify_text_difference(desc1, desc2):
    d1 = str(desc1).lower().strip()
    d2 = str(desc2).lower().strip()
    if d1 == d2:
        return "Exact"
    
    len_diff = abs(len(d1) - len(d2))
    if len_diff > 3 and (d1 in d2 or d2 in d1):
        if len(d1) < len(d2):
            return f"Abbreviation/Shortened ('{d1}')"
        else:
            return f"Abbreviation/Shortened ('{d2}')"
            
    if fuzz.token_sort_ratio(d1, d2) == 100:
        return "Word order variation"
        
    ratio = fuzz.ratio(d1, d2)
    if ratio >= 80:
        return f"'{desc1}' vs '{desc2}' (typo)"
        
    return "Fuzzy Match"

def match_transactions(df_ledger, df_bank, amount_tolerance=0.5, date_window_days=7):
    """
    Match bank transactions to internal ledger entries.
    Returns four dataframes:
    - matched (both ledger and bank info)
    - possible_matches (high confidence but needs review)
    - unmatched_bank (bank transactions with no clear match)
    - unmatched_ledger (ledger entries with no match)
    """
    ledger = df_ledger.copy()
    bank = df_bank.copy()
    
    ledger['MatchedStatus'] = 'Unmatched'
    bank['MatchedStatus'] = 'Unmatched'
    bank['MatchScore'] = 0.0
    bank['MatchedTransID'] = None
    
    matched_records = []
    possible_matches = []
    
    # Convert dates to datetime if not already (safeguard)
    ledger['Date'] = pd.to_datetime(ledger['Date'], errors='coerce')
    bank['PostingDate'] = pd.to_datetime(bank['PostingDate'], errors='coerce')
    
    # PASS 1: Exact / High Confidence 1-to-1
    for idx_b, bank_row in bank.iterrows():
        b_amount = bank_row['BankAmount']
        b_date = bank_row['PostingDate']
        b_desc = bank_row['Narrative']
        
        if bank_row.get('IsDuplicate_Rule', False):
            continue
        
        # Blocking: Filter unmet ledger entries
        unmatched_ledger = ledger[ledger['MatchedStatus'] == 'Unmatched']
        
        if pd.isna(b_amount) or pd.isna(b_date):
            continue
            
        amount_match = (unmatched_ledger['Amount'] >= b_amount - amount_tolerance) & \
                       (unmatched_ledger['Amount'] <= b_amount + amount_tolerance)
        
        date_lower = b_date - timedelta(days=date_window_days)
        date_upper = b_date + timedelta(days=date_window_days)
        date_match = (unmatched_ledger['Date'] >= date_lower) & (unmatched_ledger['Date'] <= date_upper)
        
        candidates = unmatched_ledger[amount_match & date_match]
        
        if len(candidates) == 0:
            continue
            
        best_candidate = None
        best_score = -1
        
        for idx_l, ledg_row in candidates.iterrows():
            l_amount = ledg_row['Amount']
            l_date = ledg_row['Date']
            l_desc = ledg_row['Description']
            
            amt_diff = abs(b_amount - l_amount)
            amt_score = 1.0 - (amt_diff / amount_tolerance) if amount_tolerance > 0 else (1.0 if amt_diff == 0 else 0.0)
            
            days_diff = abs((b_date - l_date).days)
            date_score = 1.0 - (days_diff / date_window_days) if date_window_days > 0 else (1.0 if days_diff == 0 else 0.0)
            
            desc_score = fuzz.token_sort_ratio(b_desc, l_desc) / 100.0
            
            composite_score = (0.6 * amt_score) + (0.2 * date_score) + (0.2 * desc_score)
            
            if composite_score > best_score:
                best_score = composite_score
                best_candidate = idx_l
                
        # Apply Thresholds
        if best_candidate is not None:
            c_count = len(candidates)
            c_label = "C. MULTIPLE CANDIDATES (BEST MATCH SELECTION)" if c_count > 1 else None
            
            l_amt_best = ledger.at[best_candidate, 'Amount']
            l_date_best = ledger.at[best_candidate, 'Date']
            days_diff_best = abs((b_date - l_date_best).days)
            amt_diff_best = abs(b_amount - l_amt_best)
            
            cat = "A. DIRECT / FUZZY MATCHES (AUTO)"
            if c_label:
                cat = c_label
            elif amt_diff_best > 0:
                cat = "B. FUZZY + ROUNDING (IMPORTANT EDGE CASE)"
            elif days_diff_best > 0:
                cat = "D. DATE DRIFT"
                
            l_desc_best = ledger.at[best_candidate, 'Description']
            notes = classify_text_difference(b_desc, l_desc_best)
            if c_count > 1:
                cand_refs = ", ".join(candidates['TransID'].astype(str).tolist())
                notes = f"Candidates: {cand_refs} | {notes}"

            if best_score >= 0.8: # Confident match
                bank.at[idx_b, 'MatchedStatus'] = 'Matched'
                bank.at[idx_b, 'MatchScore'] = best_score
                bank.at[idx_b, 'MatchedTransID'] = ledger.at[best_candidate, 'TransID']
                ledger.at[best_candidate, 'MatchedStatus'] = 'Matched'
                
                rec = bank.loc[idx_b].to_dict()
                rec.update({'Ledger_' + k: v for k, v in ledger.loc[best_candidate].to_dict().items()})
                rec['Category'] = cat
                rec['Notes'] = notes
                rec['Explainability'] = f'Score {best_score:.2f}.'
                matched_records.append(rec)
            elif best_score >= 0.5: # Possible match (requires review)
                bank.at[idx_b, 'MatchedStatus'] = 'Possible Match'
                bank.at[idx_b, 'MatchScore'] = best_score
                bank.at[idx_b, 'MatchedTransID'] = ledger.at[best_candidate, 'TransID']
                ledger.at[best_candidate, 'MatchedStatus'] = 'Possible Match'
                
                rec = bank.loc[idx_b].to_dict()
                rec.update({'Ledger_' + k: v for k, v in ledger.loc[best_candidate].to_dict().items()})
                rec['Category'] = cat
                rec['Notes'] = f"{notes} (Needs Review)"
                rec['Explainability'] = f'Score {best_score:.2f}.'
                possible_matches.append(rec)

    # PASS 2: Inverted Amount / Exception Detection (Refunds/Corrections)
    for idx_b, bank_row in bank[bank['MatchedStatus'] == 'Unmatched'].iterrows():
        b_amount = bank_row['BankAmount']
        b_date = bank_row['PostingDate']
        b_desc = bank_row['Narrative']
        
        if bank_row.get('IsDuplicate_Rule', False):
            continue
        
        unmatched_ledger = ledger[ledger['MatchedStatus'] == 'Unmatched']
        inv_amount_match = (unmatched_ledger['Amount'] >= -b_amount - amount_tolerance) & \
                           (unmatched_ledger['Amount'] <= -b_amount + amount_tolerance)
        
        date_lower = b_date - timedelta(days=date_window_days)
        date_upper = b_date + timedelta(days=date_window_days)
        date_match = (unmatched_ledger['Date'] >= date_lower) & (unmatched_ledger['Date'] <= date_upper)
        
        candidates = unmatched_ledger[inv_amount_match & date_match]
        
        for idx_l, ledg_row in candidates.iterrows():
            if fuzz.token_sort_ratio(b_desc, ledg_row['Description']) >= 60:
                bank.at[idx_b, 'MatchedStatus'] = 'Exception'
                bank.at[idx_b, 'MatchScore'] = 0.99
                bank.at[idx_b, 'MatchedTransID'] = ledger.at[idx_l, 'TransID']
                ledger.at[idx_l, 'MatchedStatus'] = 'Exception'
                
                rec = bank.loc[idx_b].to_dict()
                rec.update({'Ledger_' + k: v for k, v in ledger.loc[idx_l].to_dict().items()})
                rec['Category'] = 'H. REVERSAL / EXCEPTION (REQUIRES REVIEW)'
                rec['Notes'] = f"Inverted Amounts (Needs Review)"
                rec['Explainability'] = 'Exception Match: Amounts inverted.'
                possible_matches.append(rec)
                break

    # PASS 3: Cross-Currency FX Detection
    for idx_b, bank_row in bank[bank['MatchedStatus'] == 'Unmatched'].iterrows():
        b_date = bank_row['PostingDate']
        b_desc = bank_row['Narrative']
        
        if bank_row.get('IsDuplicate_Rule', False):
            continue
            
        if pd.isna(b_date):
            continue
            
        unmatched_ledger = ledger[ledger['MatchedStatus'] == 'Unmatched']
        
        # Strict date match for FX
        date_match = unmatched_ledger['Date'] == b_date
        candidates = unmatched_ledger[date_match]
        
        for idx_l, ledg_row in candidates.iterrows():
            if fuzz.token_sort_ratio(b_desc, ledg_row['Description']) >= 85: # Very tight description match needed since amounts diverge
                bank.at[idx_b, 'MatchedStatus'] = 'Possible Match (FX Applied)'
                bank.at[idx_b, 'MatchScore'] = 0.85
                bank.at[idx_b, 'MatchedTransID'] = ledger.at[idx_l, 'TransID']
                ledger.at[idx_l, 'MatchedStatus'] = 'Possible Match' 
                
                rec = bank.loc[idx_b].to_dict()
                rec.update({'Ledger_' + k: v for k, v in ledger.loc[idx_l].to_dict().items()})
                rec['Category'] = 'G. FX MATCH (REQUIRES REVIEW)'
                rec['Notes'] = f"Exchange Rate Variance (Needs Review)"
                rec['Explainability'] = 'FX Detection'
                possible_matches.append(rec)
                break
                
    # PASS 4: Composite Matching (1-Ledger to 2-Bank combos)
    for idx_l, ledg_row in ledger[ledger['MatchedStatus'] == 'Unmatched'].iterrows():
        l_amount = ledg_row['Amount']
        l_date = ledg_row['Date']
        
        if pd.isna(l_amount) or pd.isna(l_date):
            continue
            
        date_lower = l_date - timedelta(days=date_window_days)
        date_upper = l_date + timedelta(days=date_window_days)
        
        avail_bank = bank[(bank['MatchedStatus'] == 'Unmatched') & 
                          (bank['IsDuplicate_Rule'] != True) & 
                          (bank['PostingDate'] >= date_lower) & 
                          (bank['PostingDate'] <= date_upper)]
                          
        if len(avail_bank) < 2:
            continue
            
        found_composite = False
        # Limit to pairs to save compute time, usually composite is 2 or 3 records
        for pair_indices in itertools.combinations(avail_bank.index, 2):
            b_amt1 = avail_bank.loc[pair_indices[0], 'BankAmount']
            b_amt2 = avail_bank.loc[pair_indices[1], 'BankAmount']
            
            if abs((b_amt1 + b_amt2) - l_amount) <= amount_tolerance:
                ledger.at[idx_l, 'MatchedStatus'] = 'Possible Match'
                
                bank_refs = [bank.at[bi, 'BankRef'] for bi in pair_indices]
                for bi in pair_indices:
                    bank.at[bi, 'MatchedStatus'] = 'Possible Match'
                    bank.at[bi, 'MatchScore'] = 0.95
                    bank.at[bi, 'MatchedTransID'] = ledg_row['TransID']
                    
                    rec = bank.loc[bi].to_dict()
                    rec.update({'Ledger_' + k: v for k, v in ledg_row.to_dict().items()})
                    rec['Category'] = 'F. MANY-TO-ONE MATCH (REQUIRES REVIEW)'
                    rec['Notes'] = f"Suggested Composite Match (Needs Review)"
                    rec['Explainability'] = 'Composite Match'
                    possible_matches.append(rec)
                found_composite = True
                break
                
    unmatched_bank = bank[bank['MatchedStatus'] == 'Unmatched']
    unmatched_ledger = ledger[ledger['MatchedStatus'] == 'Unmatched']
    
    return pd.DataFrame(matched_records), pd.DataFrame(possible_matches), unmatched_bank, unmatched_ledger

if __name__ == '__main__':
    from src.data_import import load_and_validate_ledger, load_and_validate_bank
    import os
    
    ledger_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'internal_ledger.csv')
    bank_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'bank_statement.csv')
    
    df_l = load_and_validate_ledger(ledger_path)
    df_b = load_and_validate_bank(bank_path)
    
    matched, possible, un_bank, un_ledger = match_transactions(df_l, df_b)
    print(f"Matched: {len(matched)}")
    print(f"Possible: {len(possible)}")
    print(f"Unmatched Bank: {len(un_bank)}")
    print(f"Unmatched Ledger: {len(un_ledger)}")
