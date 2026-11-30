// src/context/authStore.js
import { create } from 'zustand';
import { authAPI } from '../services/api';

export const useAuthStore = create((set, get) => ({
  user:    JSON.parse(localStorage.getItem('kc_user') || 'null'),
  token:   localStorage.getItem('kc_token') || null,
  loading: false,
  error:   null,

  setUser: (user) => {
    localStorage.setItem('kc_user', JSON.stringify(user));
    set({ user });
  },

  googleLogin: async (credential_payload) => {
    set({ loading: true, error: null });
    try {
      const { data } = await authAPI.googleLogin(credential_payload);
      // The api.js interceptor reshapes multi-key responses:
      // { tokens, user } → data.data.data = { tokens, user }
      const payload = data?.data?.data || data;
      const token = payload.tokens?.access || payload.token;
      const user  = payload.user;
      localStorage.setItem('kc_token', token);
      localStorage.setItem('kc_user', JSON.stringify(user));
      set({ token, user, loading: false });
      return { tokens: payload.tokens, user };
    } catch (err) {
      const msg = err.response?.data?.message || 'Google sign-in failed';
      set({ error: msg, loading: false });
      throw new Error(msg);
    }
  },

  login: async (credentials) => {
    set({ loading: true, error: null });
    try {
      const { data } = await authAPI.login(credentials);
      const payload = data?.data?.data || data;
      const token = payload.tokens?.access || payload.token;
      const user  = payload.user;
      localStorage.setItem('kc_token', token);
      localStorage.setItem('kc_user', JSON.stringify(user));
      set({ token, user, loading: false });
      return { tokens: payload.tokens, user };
    } catch (err) {
      const msg = err.response?.data?.message || 'Login failed';
      set({ error: msg, loading: false });
      throw new Error(msg);
    }
  },

  register: async (formData) => {
    set({ loading: true, error: null });
    try {
      const { data } = await authAPI.register(formData);
      const payload = data?.data?.data || data;
      const token = payload.tokens?.access || payload.token;
      const user  = payload.user;
      localStorage.setItem('kc_token', token);
      localStorage.setItem('kc_user', JSON.stringify(user));
      set({ token, user, loading: false });
      return { tokens: payload.tokens, user };
    } catch (err) {
      const errors = err.response?.data?.errors || {};
      const msg    = err.response?.data?.message || 'Registration failed';
      set({ error: msg, loading: false });
      throw { message: msg, errors };
    }
  },

  logout: async () => {
    try { await authAPI.logout(); } catch {}
    localStorage.removeItem('kc_token');
    localStorage.removeItem('kc_user');
    set({ user: null, token: null });
    window.location.href = '/login';
  },

  fetchMe: async () => {
    try {
      const { data } = await authAPI.me();
      get().setUser(data.user);
    } catch {}
  },

  isAdmin:    () => ['admin', 'staff'].includes(get().user?.role),
  isTailor:   () => get().user?.role === 'tailor',
  isLoggedIn: () => !!get().token,
}));
