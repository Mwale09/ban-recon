import React, { useState } from 'react';
import { loginUser, registerUser } from '../api';
import { LogIn, UserPlus } from 'lucide-react';

export default function Login({ setAuth }) {
    const [isLogin, setIsLogin] = useState(true);
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        try {
            if (isLogin) {
                await loginUser(username, password);
                setAuth(true);
            } else {
                await registerUser(username, password);
                await loginUser(username, password);
                setAuth(true);
            }
        } catch (err) {
            setError(err.response?.data?.detail || 'An error occurred');
        }
    };

    return (
        <div style={{ maxWidth: '400px', margin: '6rem auto' }} className="glass-card">
            <h2 style={{ textAlign: 'center', marginBottom: '2rem' }}>
                {isLogin ? 'Welcome Back' : 'Create Account'}
            </h2>
            {error && <div style={{ color: 'red', marginBottom: '1rem', textAlign: 'center' }}>{error}</div>}
            <form onSubmit={handleSubmit}>
                <div style={{ marginBottom: '1rem' }}>
                    <label style={{ fontWeight: 500 }}>Username</label>
                    <input className="input" type="text" value={username} onChange={e => setUsername(e.target.value)} required />
                </div>
                <div style={{ marginBottom: '2rem' }}>
                    <label style={{ fontWeight: 500 }}>Password</label>
                    <input className="input" type="password" value={password} onChange={e => setPassword(e.target.value)} required />
                </div>
                <button type="submit" className="btn" style={{ width: '100%', justifyContent: 'center' }}>
                    {isLogin ? <><LogIn size={20} /> Login</> : <><UserPlus size={20} /> Register</>}
                </button>
            </form>
            <div style={{ textAlign: 'center', marginTop: '1.5rem', color: '#64748b' }}>
                {isLogin ? "Don't have an account? " : "Already have an account? "}
                <span style={{ color: 'var(--primary)', cursor: 'pointer', fontWeight: 500 }} onClick={() => setIsLogin(!isLogin)}>
                    {isLogin ? 'Register' : 'Login'}
                </span>
            </div>
        </div>
    );
}
