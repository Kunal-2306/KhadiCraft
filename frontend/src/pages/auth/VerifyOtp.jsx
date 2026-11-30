import { useState, useRef, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { authAPI } from '../../services/api';
import toast from 'react-hot-toast';

const RESEND_COOLDOWN = 60; // seconds

export default function VerifyOtp() {
  const location  = useLocation();
  const navigate  = useNavigate();
  const email     = location.state?.email || '';

  const [otp,       setOtp]       = useState(['', '', '', '', '', '']);
  const [loading,   setLoading]   = useState(false);
  const [cooldown,  setCooldown]  = useState(0);       // seconds until resend allowed
  const [status,    setStatus]    = useState(null);    // 'success' | 'error' | null
  const [statusMsg, setStatusMsg] = useState('');

  const refs = [useRef(), useRef(), useRef(), useRef(), useRef(), useRef()];
  const timerRef = useRef(null);

  // Start cooldown after mount (OTP was just sent on registration)
  useEffect(() => {
    startCooldown();
    return () => clearInterval(timerRef.current);
  }, []);

  function startCooldown() {
    setCooldown(RESEND_COOLDOWN);
    clearInterval(timerRef.current);
    timerRef.current = setInterval(() => {
      setCooldown(c => {
        if (c <= 1) { clearInterval(timerRef.current); return 0; }
        return c - 1;
      });
    }, 1000);
  }

  const handleChange = (idx, val) => {
    if (!/^\d?$/.test(val)) return;
    const next = [...otp];
    next[idx] = val;
    setOtp(next);
    setStatus(null);
    if (val && idx < 5) refs[idx + 1].current?.focus();
  };

  const handleKeyDown = (idx, e) => {
    if (e.key === 'Backspace') {
      if (!otp[idx] && idx > 0) refs[idx - 1].current?.focus();
    }
  };

  const handlePaste = (e) => {
    e.preventDefault();
    const digits = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, 6).split('');
    const next = [...otp];
    digits.forEach((d, i) => { if (i < 6) next[i] = d; });
    setOtp(next);
    refs[Math.min(digits.length, 5)].current?.focus();
  };

  const verify = async () => {
    const code = otp.join('');
    if (code.length < 6) {
      setStatus('error'); setStatusMsg('Please enter all 6 digits.');
      return;
    }
    setLoading(true);
    setStatus(null);
    try {
      await authAPI.verifyOtp({ email, otp: code });
      setStatus('success');
      setStatusMsg('Email verified successfully! Redirecting…');
      toast.success('Email verified!');
      setTimeout(() => navigate('/account'), 1200);
    } catch (err) {
      const msg = err.response?.data?.message || 'Invalid OTP. Please try again.';
      setStatus('error');
      setStatusMsg(msg);
      // Clear OTP digits on wrong code so user retypes
      if (msg.toLowerCase().includes('incorrect') || msg.toLowerCase().includes('invalid')) {
        setOtp(['', '', '', '', '', '']);
        refs[0].current?.focus();
      }
    } finally {
      setLoading(false);
    }
  };

  const resend = async () => {
    if (cooldown > 0) return;
    try {
      await authAPI.sendOtp({ email });
      startCooldown();
      setOtp(['', '', '', '', '', '']);
      setStatus(null);
      toast.success('New OTP sent to your email!');
      refs[0].current?.focus();
    } catch (err) {
      const msg = err.response?.data?.message || 'Failed to resend OTP.';
      toast.error(msg);
    }
  };

  const allFilled = otp.every(d => d !== '');

  return (
    <div style={S.page}>
      <div style={S.card}>
        {/* Logo */}
        <div style={S.logo}>
          <div style={S.logoMark}>K</div>
          <div>
            <div style={S.logoText}>KhadiCraft</div>
            <div style={S.logoSub}>by Goldy</div>
          </div>
        </div>

        <div style={{ fontSize: '2.4rem', textAlign: 'center', marginBottom: '12px' }}>📧</div>
        <h1 style={S.heading}>Verify Your Email</h1>
        <p style={S.sub}>We sent a 6-digit OTP to</p>
        <p style={{ textAlign: 'center', fontWeight: 600, color: '#1B4332', marginBottom: '28px', fontSize: '0.9rem' }}>
          {email}
        </p>

        {/* Status banner */}
        {status && (
          <div style={{
            padding: '10px 14px', borderRadius: '8px', marginBottom: '16px',
            fontSize: '0.83rem', fontWeight: 500, textAlign: 'center',
            background: status === 'success' ? '#f0fdf4' : '#fef2f2',
            color:      status === 'success' ? '#166534'  : '#dc2626',
            border: `1px solid ${status === 'success' ? '#bbf7d0' : '#fecaca'}`,
          }}>
            {status === 'success' ? '✓ ' : '✗ '}{statusMsg}
          </div>
        )}

        {/* 6-digit OTP input */}
        <div style={{ display: 'flex', justifyContent: 'center', gap: '8px', marginBottom: '24px' }}
          onPaste={handlePaste}>
          {otp.map((d, i) => (
            <input
              key={i}
              ref={refs[i]}
              maxLength={1}
              inputMode="numeric"
              value={d}
              onChange={e => handleChange(i, e.target.value)}
              onKeyDown={e => handleKeyDown(i, e)}
              style={{
                width: '46px', height: '54px',
                textAlign: 'center', fontSize: '1.4rem', fontWeight: 700,
                border: `2px solid ${
                  status === 'error'   ? '#fca5a5' :
                  status === 'success' ? '#86efac' :
                  d ? '#1B4332' : '#e5e7eb'
                }`,
                borderRadius: '10px', outline: 'none',
                background: d ? '#f0fdf4' : '#fff',
                transition: 'border-color .15s, background .15s',
              }}
            />
          ))}
        </div>

        {/* Verify button */}
        <button
          onClick={verify}
          disabled={loading || !allFilled}
          style={{
            ...S.btnPrimary,
            width: '100%',
            opacity: loading || !allFilled ? 0.65 : 1,
            cursor: loading || !allFilled ? 'not-allowed' : 'pointer',
          }}>
          {loading ? '⏳ Verifying…' : 'Verify OTP →'}
        </button>

        {/* Resend */}
        <div style={{ marginTop: '20px', textAlign: 'center', fontSize: '0.83rem', color: '#6b7280' }}>
          Didn't receive it?{' '}
          {cooldown > 0 ? (
            <span style={{ color: '#9ca3af' }}>Resend in {cooldown}s</span>
          ) : (
            <button
              onClick={resend}
              style={{ background: 'none', border: 'none', color: '#C5933A', cursor: 'pointer', fontWeight: 600, fontSize: '0.83rem', padding: 0 }}>
              Resend OTP
            </button>
          )}
        </div>

        <p style={{ textAlign: 'center', fontSize: '0.73rem', color: '#9ca3af', marginTop: '12px' }}>
          OTP expires in 5 minutes · Check spam folder if not received
        </p>

        <Link to="/login" style={{ display: 'block', marginTop: '16px', textAlign: 'center', color: '#6b7280', textDecoration: 'none', fontSize: '0.82rem' }}>
          ← Back to Login
        </Link>
      </div>
    </div>
  );
}

const S = {
  page: { minHeight: '100vh', background: 'linear-gradient(135deg,#F7F2EA 0%,#EDE3D4 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '20px' },
  card: { background: '#fff', borderRadius: '16px', padding: '40px', width: '100%', maxWidth: '400px', boxShadow: '0 8px 40px rgba(27,67,50,0.1)' },
  logo: { display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '20px', justifyContent: 'center' },
  logoMark: { width: '38px', height: '38px', borderRadius: '50%', background: '#1B4332', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: 'serif', fontSize: '1.1rem', fontWeight: 600 },
  logoText: { fontFamily: 'serif', fontSize: '1.1rem', color: '#1B4332', fontWeight: 600 },
  logoSub: { fontSize: '0.6rem', color: '#C5933A', letterSpacing: '1.5px', textTransform: 'uppercase' },
  heading: { fontSize: '1.4rem', fontWeight: 700, color: '#111827', textAlign: 'center', marginBottom: '6px' },
  sub: { fontSize: '0.85rem', color: '#6b7280', textAlign: 'center', marginBottom: '4px' },
  btnPrimary: { padding: '12px', background: '#1B4332', color: '#fff', border: 'none', borderRadius: '8px', fontSize: '0.9rem', fontWeight: 600, letterSpacing: '0.3px', transition: 'opacity .15s' },
};
