import React, { useState, useEffect } from 'react';
import { getHistory } from '../api';
import { Clock, Eye, ChevronLeft, CheckCircle, AlertTriangle, XCircle, Info } from 'lucide-react';

export default function History() {
    const [history, setHistory] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedRecord, setSelectedRecord] = useState(null);

    useEffect(() => {
        getHistory().then(data => {
            setHistory(data);
            setLoading(false);
        }).catch(err => {
            console.error(err);
            setLoading(false);
        });
    }, []);

    if (selectedRecord) {
        let results = { matched_data: [], possible_data: [], unmatched_data: [] };
        try {
            if (selectedRecord.details_json) {
                results = JSON.parse(selectedRecord.details_json);
            }
        } catch (e) {
            console.error("Error parsing details json", e);
        }

        return (
            <div className="fade-in">
                <button className="btn btn-secondary" onClick={() => setSelectedRecord(null)} style={{ marginBottom: '2rem' }}>
                    <ChevronLeft size={18} /> Back to History
                </button>

                <h1 style={{ marginBottom: '0.5rem' }}>Reconciliation Details</h1>
                <p style={{ color: 'var(--text-muted)', marginBottom: '2rem' }}>
                    Ran on {new Date(selectedRecord.date).toLocaleString()} • Bank: {selectedRecord.filename_bank} • Ledger: {selectedRecord.filename_ledger}
                </p>

                <div className="metrics-grid">
                    <div className="metric-card">
                        <div className="kpi-label">Total Bank Tx</div>
                        <div className="kpi-value">{selectedRecord.total_bank_transactions}</div>
                    </div>
                    <div className="metric-card" style={{ borderLeftColor: 'var(--success)' }}>
                        <div className="kpi-label">Auto-Matched</div>
                        <div className="kpi-value" style={{ color: 'var(--success)' }}>{selectedRecord.auto_matched}</div>
                    </div>
                    <div className="metric-card" style={{ borderLeftColor: 'var(--warning)' }}>
                        <div className="kpi-label">Requires Review</div>
                        <div className="kpi-value" style={{ color: 'var(--warning)' }}>{selectedRecord.requires_review}</div>
                    </div>
                    <div className="metric-card" style={{ borderLeftColor: 'var(--danger)' }}>
                        <div className="kpi-label">Unmatched</div>
                        <div className="kpi-value" style={{ color: 'var(--danger)' }}>{selectedRecord.unmatched}</div>
                    </div>
                </div>

                {Object.keys([
                    ...(results.matched_data || []),
                    ...(results.possible_data || []),
                    ...(results.unmatched_data || [])
                ].reduce((acc, curr) => {
                    const cat = curr.Category || 'Unknown';
                    if (!acc[cat]) acc[cat] = [];
                    acc[cat].push(curr);
                    return acc;
                }, {})).sort().map(cat => {
                    const allRecs = [
                        ...(results.matched_data || []),
                        ...(results.possible_data || []),
                        ...(results.unmatched_data || [])
                    ];
                    const group = allRecs.filter(r => (r.Category || 'Unknown') === cat);

                    return (
                        <div className="glass-card" key={cat} style={{ marginBottom: '2rem' }}>
                            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.5rem', color: 'var(--primary)', letterSpacing: '0.02em' }}>
                                {cat} <span className="badge badge-info" style={{ marginLeft: '1rem' }}>{group.length} Items</span>
                            </h3>
                            <div style={{ overflowX: 'auto' }}>
                                <table>
                                    <thead>
                                        <tr>
                                            <th style={{ width: '25%' }}>Ledger</th>
                                            <th style={{ width: '25%' }}>Bank</th>
                                            <th>Notes / Expected</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {group.map((r, i) => (
                                            <tr key={i}>
                                                <td>
                                                    {r.Ledger_TransID ? (
                                                        <div>
                                                            <div style={{ fontWeight: 600, color: 'var(--text-main)', fontSize: '1.05rem' }}>{r.Ledger_TransID}</div>
                                                            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '4px' }}>Amnt: {r.Ledger_Amount}</div>
                                                            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>{r.Ledger_Description}</div>
                                                        </div>
                                                    ) : <span style={{ color: 'var(--text-muted)' }}>-</span>}
                                                </td>
                                                <td>
                                                    <div style={{ fontWeight: 600, color: 'var(--text-main)', fontSize: '1.05rem' }}>{r.BankRef}</div>
                                                    <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '4px' }}>Amnt: {r.BankAmount}</div>
                                                    <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>{r.Narrative}</div>
                                                </td>
                                                <td>
                                                    <div style={{ color: 'var(--text-main)', fontWeight: 500 }}>{r.Notes || '-'}</div>
                                                    {r.Explainability && (
                                                        <div className="explainability-box" style={{ marginTop: '0.75rem', padding: '0.5rem 0.75rem', background: 'rgba(99, 102, 241, 0.05)', borderLeftColor: 'var(--primary)' }}>
                                                            <Info size={14} style={{ flexShrink: 0, marginTop: '2px', color: 'var(--primary)' }} />
                                                            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{r.Explainability}</span>
                                                        </div>
                                                    )}
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    );
                })}

            </div>
        );
    }

    return (
        <div className="fade-in">
            <h1 style={{ marginBottom: '2rem' }}>Reconciliation History</h1>
            <div className="glass-card">
                {loading ? (
                    <p>Loading history...</p>
                ) : history.length > 0 ? (
                    <div style={{ overflowX: 'auto' }}>
                        <table>
                            <thead>
                                <tr>
                                    <th>Date</th>
                                    <th>Files Processed</th>
                                    <th>Total Tx</th>
                                    <th>Matched</th>
                                    <th>Review</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {history.map(record => (
                                    <tr key={record.id}>
                                        <td>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 500 }}>
                                                <Clock size={16} color="var(--text-muted)" />
                                                {new Date(record.date).toLocaleDateString()}
                                            </div>
                                        </td>
                                        <td>
                                            <div style={{ fontSize: '0.85rem' }}><b>Bank:</b> {record.filename_bank}</div>
                                            <div style={{ fontSize: '0.85rem' }}><b>Ledger:</b> {record.filename_ledger}</div>
                                        </td>
                                        <td><b>{record.total_bank_transactions}</b></td>
                                        <td><span className="badge badge-success">{record.auto_matched}</span></td>
                                        <td><span className="badge badge-warning">{record.requires_review}</span></td>
                                        <td>
                                            <button className="btn btn-secondary" style={{ padding: '0.5rem 1rem', fontSize: '0.85rem' }} onClick={() => setSelectedRecord(record)}>
                                                <Eye size={16} /> View Details
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                ) : (
                    <p style={{ color: 'var(--text-muted)', textAlign: 'center' }}>No history records found. Run a reconciliation to see your history logged here.</p>
                )}
            </div>
        </div>
    );
}
