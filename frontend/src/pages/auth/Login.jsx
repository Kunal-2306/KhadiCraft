// src/pages/auth/Login.jsx
import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '../../context/authStore';
import toast from 'react-hot-toast';

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';

function GoogleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 48 48" style={{ display: 'block' }}>
      <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>
      <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>
      <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>
      <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>
      <path fill="none" d="M0 0h48v48H0z"/>
    </svg>
  );
}

export default function Login() {
  const [form, setForm] = useState({ email: '', password: '' });
  const [show, setShow] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const { login, googleLogin, loading } = useAuthStore();
  const navigate  = useNavigate();
  const location  = useLocation();
  const from      = location.state?.from || '/account';

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const data = await login(form);
      toast.success(`Welcome back, ${data.user.name}!`);
      if (data.user.role === 'admin' || data.user.role === 'staff') navigate('/admin');
      else if (data.user.role === 'tailor') navigate('/tailor');
      else navigate(from);
    } catch (err) { toast.error(err.message); }
  };

  const handleGoogleLogin = () => {
    if (!GOOGLE_CLIENT_ID) {
      toast.error('Google login is not configured yet. Please set VITE_GOOGLE_CLIENT_ID in your .env file.');
      return;
    }

    setGoogleLoading(true);

    const params = new URLSearchParams({
      client_id:     GOOGLE_CLIENT_ID,
      redirect_uri:  window.location.origin + '/auth/google/callback',
      response_type: 'token',
      scope:         'openid email profile',
      prompt:        'select_account',
    });

    const popupWidth  = 500;
    const popupHeight = 600;
    const left = window.screenX + (window.outerWidth  - popupWidth)  / 2;
    const top  = window.screenY + (window.outerHeight - popupHeight) / 2;

    const popup = window.open(
      `https://accounts.google.com/o/oauth2/v2/auth?${params}`,
      'google-login',
      `width=${popupWidth},height=${popupHeight},left=${left},top=${top},scrollbars=yes`
    );

    if (!popup) {
      setGoogleLoading(false);
      toast.error('Popup blocked. Please allow popups for this site and try again.');
      return;
    }

    // The callback page posts the token back via postMessage — much more reliable
    // than polling popup.location.href which throws cross-origin errors.
    const handleMessage = async (event) => {
      if (event.origin !== window.location.origin) return;
      if (!event.data || event.data.type !== 'GOOGLE_OAUTH_TOKEN') return;

      window.removeEventListener('message', handleMessage);
      clearInterval(closedTimer);

      const access_token = event.data.access_token;
      if (!access_token) {
        setGoogleLoading(false);
        toast.error('Google sign-in failed. No token received.');
        return;
      }

      try {
        const data = await googleLogin(access_token);
        toast.success(`Welcome, ${data.user.name}!`);
        if (data.user.role === 'admin' || data.user.role === 'staff') navigate('/admin');
        else if (data.user.role === 'tailor') navigate('/tailor');
        else navigate(from);
      } catch (err) {
        toast.error(err.message || 'Google sign-in failed.');
      } finally {
        setGoogleLoading(false);
      }
    };

    window.addEventListener('message', handleMessage);

    // Fallback: if the user closes the popup without signing in, stop loading
    const closedTimer = setInterval(() => {
      if (popup.closed) {
        clearInterval(closedTimer);
        window.removeEventListener('message', handleMessage);
        setGoogleLoading(false);
      }
    }, 500);
  };

  return (
    <div style={styles.page}>
      <div style={styles.card}>
        <div style={styles.logo}>
          <div style={styles.logoMark}>K</div>
          <div>
            <div style={styles.logoText}>KhadiCraft</div>
            <div style={styles.logoSub}>by Goldy</div>
          </div>
        </div>
        <h1 style={styles.heading}>Welcome Back</h1>
        <p style={styles.sub}>Sign in to your account to continue</p>

        <form onSubmit={handleSubmit} style={{ display: 'grid', gap: '14px' }}>
          <div style={styles.formGroup}>
            <label style={styles.label}>Email Address</label>
            <input style={styles.input} type="email" placeholder="you@example.com" required value={form.email} onChange={e => setForm(f => ({ ...f, email: e.target.value }))} />
          </div>
          <div style={styles.formGroup}>
            <label style={{ ...styles.label, display: 'flex', justifyContent: 'space-between' }}>
              <span>Password</span>
              <Link to="/forgot-password" style={{ color: '#C5933A', textDecoration: 'none', fontSize: '0.78rem' }}>Forgot password?</Link>
            </label>
            <div style={{ position: 'relative' }}>
              <input style={styles.input} type={show ? 'text' : 'password'} placeholder="Your password" required value={form.password} onChange={e => setForm(f => ({ ...f, password: e.target.value }))} />
              <button type="button" style={styles.eyeBtn} onClick={() => setShow(s => !s)}>{show ? '🙈' : '👁️'}</button>
            </div>
          </div>
          <button type="submit" style={styles.btnPrimary} disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In →'}
          </button>
        </form>

        <div style={styles.divider}><span>or continue with</span></div>

        <button
          onClick={handleGoogleLogin}
          disabled={googleLoading}
          style={styles.btnGoogle}
          onMouseEnter={e => e.currentTarget.style.boxShadow = '0 1px 6px rgba(0,0,0,0.15)'}
          onMouseLeave={e => e.currentTarget.style.boxShadow = '0 1px 3px rgba(0,0,0,0.08)'}
        >
          <GoogleIcon />
          <span style={{ fontSize: '0.88rem', fontWeight: '500', color: '#3c4043' }}>
            {googleLoading ? 'Signing in...' : 'Continue with Google'}
          </span>
        </button>

        <p style={styles.footerText}>
          Don't have an account? <Link to="/register" style={styles.link}>Create one free →</Link>
        </p>
      </div>
    </div>
  );
}

const styles = {
  page: { minHeight: '100vh', background: 'linear-gradient(135deg,#F7F2EA 0%,#EDE3D4 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '20px' },
  card: { background: '#fff', borderRadius: '16px', padding: '40px', width: '100%', maxWidth: '420px', boxShadow: '0 8px 40px rgba(27,67,50,0.1)' },
  logo: { display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '28px', justifyContent: 'center' },
  logoMark: { width: '38px', height: '38px', borderRadius: '50%', background: '#1B4332', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: 'serif', fontSize: '1.1rem', fontWeight: '600' },
  logoText: { fontFamily: 'serif', fontSize: '1.1rem', color: '#1B4332', fontWeight: '600' },
  logoSub: { fontSize: '0.6rem', color: '#C5933A', letterSpacing: '1.5px', textTransform: 'uppercase' },
  heading: { fontSize: '1.4rem', fontWeight: '700', color: '#111827', textAlign: 'center', marginBottom: '6px' },
  sub: { fontSize: '0.85rem', color: '#6b7280', textAlign: 'center', marginBottom: '24px' },
  formGroup: { display: 'flex', flexDirection: 'column', gap: '6px' },
  label: { fontSize: '0.78rem', fontWeight: '500', color: '#374151' },
  input: { padding: '10px 14px', border: '1.5px solid #e5e7eb', borderRadius: '8px', fontSize: '0.88rem', outline: 'none', transition: 'border .2s', fontFamily: 'inherit', width: '100%', boxSizing: 'border-box' },
  btnPrimary: { padding: '12px', background: '#1B4332', color: '#fff', border: 'none', borderRadius: '8px', fontSize: '0.9rem', fontWeight: '600', cursor: 'pointer', transition: 'background .2s', letterSpacing: '0.3px' },
  btnGoogle: { width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '10px', padding: '10px 16px', background: '#fff', border: '1.5px solid #dadce0', borderRadius: '8px', cursor: 'pointer', boxShadow: '0 1px 3px rgba(0,0,0,0.08)', transition: 'box-shadow .2s', fontFamily: "'Roboto', 'Jost', sans-serif" },
  divider: { textAlign: 'center', position: 'relative', margin: '20px 0', color: '#9ca3af', fontSize: '0.78rem' },
  footerText: { textAlign: 'center', marginTop: '20px', fontSize: '0.83rem', color: '#6b7280' },
  link: { color: '#1B4332', textDecoration: 'none', fontWeight: '500' },
  eyeBtn: { position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', background: 'none', border: 'none', cursor: 'pointer', fontSize: '1rem' },
};
