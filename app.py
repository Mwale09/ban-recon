import streamlit as st
import pandas as pd
import os
import io

from src.data_import import load_and_validate_ledger, load_and_validate_bank
from src.matching import match_transactions
from src.rules import flag_duplicates

st.set_page_config(page_title="AutoRecon: Bank Reconciliation", page_icon="🏦", layout="wide")

st.markdown("""
<style>
    .reportview-container { background-color: #f4f6f9; }
    h1, h2, h3 { color: #1a202c; font-family: 'Inter', sans-serif; }
    .stMetric { background-color: #ffffff; border-radius: 8px; padding: 15px; border: 1px solid #e2e8f0; }
    .dataframe { border-radius: 8px; overflow: hidden; }
</style>
""", unsafe_allow_html=True)

st.title("🏦 AutoRecon: Intelligent Bank Reconciliation")
st.markdown("Automated transaction matching with fuzzy logic and rule-based exception handling.")

@st.cache_data
def load_and_reconcile():
    ledger_path = os.path.join(os.path.dirname(__file__), 'data', 'internal_ledger.csv')
    bank_path = os.path.join(os.path.dirname(__file__), 'data', 'bank_statement.csv')
    
    df_ledger = load_and_validate_ledger(ledger_path)
    df_bank = load_and_validate_bank(bank_path)
    
    # Rules
    df_bank = flag_duplicates(df_bank, ['PostingDate', 'Credit', 'Debit'])
    
    # Matching
    matched, possible, unmatched_bank, unmatched_ledger = match_transactions(
        df_ledger, df_bank, amount_tolerance=0.5, date_window_days=7
    )
    return df_ledger, df_bank, matched, possible, unmatched_bank, unmatched_ledger

try:
    df_ledger, df_bank, matched, possible, un_bank, un_ledger = load_and_reconcile()
except Exception as e:
    st.error(f"Error loading data: {str(e)}")
    st.stop()

# KPIs
st.header("Dashboard Summary")
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Bank Transactions", len(df_bank))
with col2:
    pct = (len(matched)/len(df_bank)*100) if not df_bank.empty else 0
    st.metric("✅ Auto-Matched", len(matched), f"{pct:.1f}% Match Rate")
with col3:
    st.metric("⚠️ Requires Review", len(possible))
with col4:
    st.metric("❌ Unmatched Exceptions", len(un_bank))

st.markdown("---")

tab1, tab2, tab3 = st.tabs(["✅ Auto-Matched", "⚠️ Possible Matches", "❌ Unmatched"])

with tab1:
    st.subheader("Auto-Matched Transactions")
    if not matched.empty:
        display_cols = ['BankRef', 'PostingDate', 'Narrative', 'BankAmount', 'Ledger_TransID', 'Ledger_Description', 'MatchScore']
        st.dataframe(matched[display_cols], use_container_width=True)
        
        csv_data = matched.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Export Matched to CSV", data=csv_data, file_name="matched_transactions.csv", mime="text/csv")
    else:
        st.info("No auto-matched transactions.")

with tab2:
    st.subheader("Action Required: Review Possible Matches")
    if not possible.empty:
        for idx, row in possible.iterrows():
            with st.expander(f"Review: {row['BankRef']} | Bank Amount: {row['BankAmount']} | Confidence: {row['MatchScore']*100:.0f}%"):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**🏦 Bank Statement Entry**")
                    st.write(f"**Date:** {row['PostingDate']}")
                    st.write(f"**Narrative:** {row['Narrative']}")
                    st.write(f"**Amount:** {row['BankAmount']}")
                    st.write(f"**Duplicate Flag:** {row.get('IsDuplicate_Rule', False)}")
                    
                with c2:
                    st.markdown("**📓 Suggested Ledger Match**")
                    st.write(f"**TransID:** {row['Ledger_TransID']}")
                    st.write(f"**Description:** {row['Ledger_Description']}")
                    st.write(f"**Date:** {row['Ledger_Date']}")
                    st.write(f"**Amount:** {row['Ledger_Amount']}")
                
                # Mock Actions
                a1, a2 = st.columns([1,1])
                with a1:
                    st.button("✅ Confirm Match", key=f"conf_{row['BankRef']}", help="Confirm this fuzzy match.")
                with a2:
                    st.button("❌ Reject", key=f"rej_{row['BankRef']}", help="Push back to unmatched queue.")
    else:
        st.success("🎉 No pending possible matches to review!")

with tab3:
    st.subheader("Unmatched Exceptions")
    if not un_bank.empty:
        cols = ['BankRef', 'PostingDate', 'Narrative', 'BankAmount', 'IsDuplicate_Rule']
        st.dataframe(un_bank[cols], use_container_width=True)
    else:
        st.success("No unmatched transactions!")

