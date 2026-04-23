import React, { useState } from 'react';
import { uploadFiles } from '../api';
import { Upload, CheckCircle, AlertTriangle, FileText, Cpu, Crosshair, RefreshCw, Info, XCircle, Check } from 'lucide-react';

export default function Dashboard() {
    const [files, setFiles] = useState({ bank: null, ledger: null });
    const [isProcessing, setIsProcessing] = useState(false);
    const [results, setResults] = useState(null);
    const [error, setError] = useState('');
    const [confirmedMatches, setConfirmedMatches] = useState({});

    const handleFileUpload = async (e) => {
        if (e) e.preventDefault();
        if (!files.bank || !files.ledger) {
            setError('Please provide both Bank Statement and Internal Ledger CSV files.');
            return;
        }
        setIsProcessing(true);
        setError('');
        setResults(null);
        setConfirmedMatches({});

        try {
            const data = await uploadFiles(files.bank, files.ledger);
            setResults(data);
        } catch (err) {
            setError(err.response?.data?.detail || 'Error processing files. Please ensure they are valid CSVs.');
        } finally {
            setIsProcessing(false);
        }
    };

    const handleConfirmMatch = (bankRef) => {
        setConfirmedMatches(prev => ({ ...prev, [bankRef]: true }));
    };

    return (
        <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
            {!results && (
                <>
                    <div className="hero-section">
                        <h1 className="hero-title">Intelligent Recon</h1>
                        <p className="hero-subtitle">
                            Automate your bank reconciliation with our advanced multi-pass matching engine, seamless cross-currency detection, and detailed explainability reasoning.
                        </p>
                    </div>

                    <div className="features-grid">
                        <div className="glass-card feature-card">
                            <div className="icon-wrapper"><Cpu size={26} /></div>
                            <h3 style={{ marginBottom: '0.75rem', fontWeight: 600 }}>Multi-Pass Logic</h3>
                            <p style={{ color: 'var(--text-muted)', fontSize: '0.95rem', lineHeight: 1.6 }}>Our AI-driven system uses a multi-tiered algorithm starting from exact matches to fuzzy and composite groupings.</p>
                        </div>
                        <div className="glass-card feature-card">
                            <div className="icon-wrapper"><RefreshCw size={26} /></div>
                            <h3 style={{ marginBottom: '0.75rem', fontWeight: 600 }}>FX & Corrections</h3>
                            <p style={{ color: 'var(--text-muted)', fontSize: '0.95rem', lineHeight: 1.6 }}>Seamlessly identifies foreign exchange variances and detects inverted amounts that signal refunds or manual corrections.</p>
                        </div>
                        <div className="glass-card feature-card">
                            <div className="icon-wrapper"><Crosshair size={26} /></div>
                            <h3 style={{ marginBottom: '0.75rem', fontWeight: 600 }}>Explainable AI</h3>
                            <p style={{ color: 'var(--text-muted)', fontSize: '0.95rem', lineHeight: 1.6 }}>Every matched transaction is accompanied by an explainability reason, ensuring full auditable transparency.</p>
                        </div>
                    </div>

                    <div className="glass-card" style={{ marginTop: '3rem' }}>
                        <h2 style={{ marginBottom: '2rem', textAlign: 'center' }}>Run Reconciliation</h2>

                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '2rem', marginBottom: '2rem' }}>
                            <div className="upload-zone" onClick={() => document.getElementById('bank-upload').click()}>
                                <FileText size={48} color="var(--primary)" style={{ marginBottom: '1.5rem', opacity: 0.8 }} />
                                <h3 style={{ marginBottom: '0.5rem' }}>Bank Statement</h3>
                                <p style={{ color: 'var(--text-muted)' }}>{files.bank ? files.bank.name : 'Click to upload CSV'}</p>
                                <input id="bank-upload" type="file" accept=".csv" style={{ display: 'none' }} onChange={e => setFiles({ ...files, bank: e.target.files[0] })} />
                            </div>
                            <div className="upload-zone" onClick={() => document.getElementById('ledger-upload').click()}>
                                <FileText size={48} color="var(--warning)" style={{ marginBottom: '1.5rem', opacity: 0.8 }} />
                                <h3 style={{ marginBottom: '0.5rem' }}>Internal Ledger</h3>
                                <p style={{ color: 'var(--text-muted)' }}>{files.ledger ? files.ledger.name : 'Click to upload CSV'}</p>
                                <input id="ledger-upload" type="file" accept=".csv" style={{ display: 'none' }} onChange={e => setFiles({ ...files, ledger: e.target.files[0] })} />
                            </div>
                        </div>

                        {error && <div style={{ color: 'var(--danger)', marginBottom: '1.5rem', fontWeight: 500, textAlign: 'center', backgroundColor: 'rgba(239, 68, 68, 0.1)', padding: '1rem', borderRadius: '8px' }}>{error}</div>}

                        <button className="btn" onClick={handleFileUpload} disabled={isProcessing} style={{ width: '100%', justifyContent: 'center', fontSize: '1.1rem', padding: '1.25rem' }}>
                            {isProcessing ? 'Analyzing Transactions...' : <><Upload size={22} /> Run AutoRecon</>}
                        </button>
                    </div>
                </>
            )}

            {results && (
                <div className="results-section fade-in">
                    <h2 style={{ marginBottom: '1.5rem', color: 'var(--text-main)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        Reconciliation Results
                        <button className="btn btn-secondary" onClick={() => setResults(null)}>Upload Another Batch</button>
                    </h2>

                    <div className="metrics-grid">
                        <div className="metric-card">
                            <div className="kpi-label">Total Bank Tx</div>
                            <div className="kpi-value">{results.metrics.total}</div>
                        </div>
                        <div className="metric-card" style={{ borderLeftColor: 'var(--success)' }}>
                            <div className="kpi-label">Auto-Matched</div>
                            <div className="kpi-value" style={{ color: 'var(--success)' }}>{results.metrics.matched + Object.keys(confirmedMatches).length}</div>
                        </div>
                        <div className="metric-card" style={{ borderLeftColor: 'var(--warning)' }}>
                            <div className="kpi-label">Requires Review</div>
                            <div className="kpi-value" style={{ color: 'var(--warning)' }}>{results.metrics.possible - Object.keys(confirmedMatches).length}</div>
                        </div>
                        <div className="metric-card" style={{ borderLeftColor: 'var(--danger)' }}>
                            <div className="kpi-label">Unmatched</div>
                            <div className="kpi-value" style={{ color: 'var(--danger)' }}>{results.metrics.unmatched}</div>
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
                                                <th style={{ width: '22%' }}>Ledger</th>
                                                <th style={{ width: '22%' }}>Bank</th>
                                                <th style={{ width: '12%' }}>Status</th>
                                                <th>Actions / Expected</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {group.map((r, i) => {
                                                const isReview = r.Notes && r.Notes.includes('(Needs Review)');
                                                const isConfirmed = confirmedMatches[r.BankRef];
                                                return (
                                                    <tr key={i} style={{ backgroundColor: isConfirmed ? 'rgba(16, 185, 129, 0.05)' : 'transparent' }}>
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
                                                            {isConfirmed ? (
                                                                <span className="badge badge-success">Confirmed</span>
                                                            ) : isReview ? (
                                                                <span className="badge badge-warning">Requires Review</span>
                                                            ) : r.IsDuplicate_Rule || r.MatchedStatus === 'Unmatched' ? (
                                                                <span className="badge badge-danger">Unmatched</span>
                                                            ) : (
                                                                <span className="badge badge-success">Matched</span>
                                                            )}
                                                        </td>
                                                        <td>
                                                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                                                <div style={{ color: 'var(--text-main)', fontWeight: 500 }}>{r.Notes || '-'}</div>
                                                                {isReview && !isConfirmed && (
                                                                    <button
                                                                        className="btn btn-primary"
                                                                        style={{ padding: '0.3rem 0.8rem', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '0.3rem' }}
                                                                        onClick={() => handleConfirmMatch(r.BankRef)}
                                                                    >
                                                                        <Check size={14} /> Accept Match
                                                                    </button>
                                                                )}
                                                            </div>
                                                            {r.Explainability && (
                                                                <div className="explainability-box" style={{ marginTop: '0.75rem', padding: '0.5rem 0.75rem', background: 'rgba(99, 102, 241, 0.05)', borderLeftColor: 'var(--primary)' }}>
                                                                    <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: '2px', color: 'var(--primary)' }} />
                                                                    <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{r.Explainability}</span>
                                                                </div>
                                                            )}
                                                        </td>
                                                    </tr>
                                                );
                                            })}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        );
                    })}
                </div>
            )}
        </div>
    );
}
