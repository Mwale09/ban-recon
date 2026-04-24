import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const loginUser = async (username, password) => {
  const form = new URLSearchParams();
  form.append('username', username.trim());
  form.append('password', password);
  const response = await axios.post(`${API_URL}/login`, form, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
  });
  localStorage.setItem('token', response.data.access_token);
  return response.data;
};

export const registerUser = async (username, password) => {
  const form = new URLSearchParams();
  form.append('username', username.trim());
  form.append('password', password);
  return axios.post(`${API_URL}/register`, form, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
  });
};

export const logout = () => {
  localStorage.removeItem('token');
};

export const uploadFiles = async (bankFile, ledgerFile) => {
  const formData = new FormData();
  formData.append('bank_statement', bankFile);
  formData.append('internal_ledger', ledgerFile);
  const res = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return res.data;
};

export const getHistory = async () => {
  const res = await api.get('/history');
  return res.data;
};
