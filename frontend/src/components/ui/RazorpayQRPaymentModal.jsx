import { useEffect, useRef, useState } from 'react';
import { paymentAPI } from '../../services/api';
import toast from 'react-hot-toast';

const POLL_INTERVAL_MS = 4000;

function formatCountdown(seconds) {
  if (seconds <= 0) return '00:00';
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

function StatusBadge({ status, checking }) {
  const map = {
    active:    { bg: '#fefce8', color: '#854d0e', border: '#fde68a', text: checking ? 'Checking payment…' : 'Awaiting Payment' },
    paid:      { bg: '#f0fdf4', color: '#166534', border: '#bbf7d0', text: 'Payment Confirmed ✓' },
    expired:   { bg: '#fef2f2', color: '#b91c1c', border: '#fecaca', text: 'QR Code Expired' },
    cancelled: { bg: '#f3f4f6', color: '#4b5563', border: '#d1d5db', text: 'Payment Cancelled' },
    failed:    { bg: '#fef2f2', color: '#b91c1c', border: '#fecaca', text: 'Payment Failed' },
    closed:    { bg: '#f3f4f6', color: '#4b5563', border: '#d1d5db', text: 'QR Closed' },
  };
  const cfg = map[status] || map.active;
  return (
    <span style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: '6px',
      padding: '5px 12px',
      borderRadius: '999px',
      fontSize: '0.78rem',
      fontWeight: 600,
      background: cfg.bg,
      color: cfg.color,
      border: `1px solid ${cfg.border}`,
    }}>
      {checking && status === 'active' && (
        <span style={{
          width: '10px', height: '10px', border: '2px solid #ca8a04',
          borderTopColor: 'transparent', borderRadius: '50%',
          display: 'inline-block', animation: 'kcSpin 0.8s linear infinite',
        }} />
      )}
      {cfg.text}
    </span>
  );
}

export default function RazorpayQRPaymentModal({ session, onSuccess, onCancel, onRegenerate }) {
  const [qrData, setQrData] = useState(session);
  const [checking, setChecking] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(() => {
    if (!session?.close_by) return session?.expires_in_seconds || 0;
    return Math.max(0, Math.floor((new Date(session.close_by).getTime() - Date.now()) / 1000));
  });
  const handledPaidRef = useRef(false);

  useEffect(() => {
    setQrData(session);
    handledPaidRef.current = false;
    if (session?.close_by) {
      setSecondsLeft(Math.max(0, Math.floor((new Date(session.close_by).getTime() - Date.now()) / 1000)));
    } else {
      setSecondsLeft(session?.expires_in_seconds || 0);
    }
  }, [session]);

  // Countdown timer
  useEffect(() => {
    if (!qrData || qrData.status !== 'active') return;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [qrData?.qr_id, qrData?.status]);

  const checkStatus = async (silent = true) => {
    if (!qrData?.qr_id || handledPaidRef.current) return;
    setChecking(true);
    try {
      const res = await paymentAPI.checkQrStatus(qrData.qr_id);
      const data = res.data.data?.data ?? res.data.data ?? res.data;
      setQrData(data);

      if (data.status === 'paid' && data.payment_status === 'paid') {
        handledPaidRef.current = true;
        onSuccess(data);
        return;
      }
      if (!silent) {
        if (data.status === 'active') {
          toast('Payment not received yet. Please complete the UPI scan.', { icon: '⏳' });
        } else if (data.status === 'expired') {
          toast.error('QR code has expired. Please generate a new QR code.');
        } else if (data.status === 'failed') {
          toast.error(data.failure_reason || 'Payment failed. Please try again.');
        }
      }
    } catch (err) {
      if (!silent) {
        toast.error(err.response?.data?.message || 'Could not verify payment status. Retrying…');
      }
    } finally {
      setChecking(false);
    }
  };

  // Automatic periodic polling while active
  useEffect(() => {
    if (!qrData?.qr_id || qrData.status !== 'active') return;
    const poll = setInterval(() => {
      checkStatus(true);
    }, POLL_INTERVAL_MS);
    return () => clearInterval(poll);
  }, [qrData?.qr_id, qrData?.status]);

  const handleCancel = async () => {
    setCancelling(true);
    try {
      if (qrData?.qr_id && qrData.status === 'active') {
        await paymentAPI.cancelQr({ qr_id: qrData.qr_id });
      }
    } catch {
      // Even if close fails remotely, allow closing modal safely
    } finally {
      setCancelling(false);
      onCancel(qrData);
    }
  };

  const handleRegenerate = async () => {
    setRegenerating(true);
    try {
      await onRegenerate(qrData);
    } finally {
      setRegenerating(false);
    }
  };

  if (!qrData) return null;

  const isTerminalFail = ['expired', 'failed', 'cancelled', 'closed'].includes(qrData.status);

  return (
    <div style={{
      position: 'fixed', inset: 0, background: 'rgba(17, 24, 39, 0.65)',
      backdropFilter: 'blur(3px)', zIndex: 9999,
      display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '16px',
    }}>
      <style>{`@keyframes kcSpin { to { transform: rotate(360deg); } }`}</style>
      <div style={{
        background: '#FDFAF6',
        border: '1.5px solid #D4AF37',
        borderRadius: '16px',
        maxWidth: '460px',
        width: '100%',
        maxHeight: '94vh',
        overflowY: 'auto',
        boxShadow: '0 24px 60px rgba(0, 0, 0, 0.28)',
      }}>
        {/* Top banner */}
        <div style={{
          background: '#1B4332',
          color: '#fff',
          padding: '18px 24px',
          borderTopLeftRadius: '14px',
          borderTopRightRadius: '14px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}>
          <div>
            <div style={{ fontSize: '0.72rem', letterSpacing: '1.2px', textTransform: 'uppercase', color: '#E9C46A' }}>
              KhadiCraft Secure UPI
            </div>
            <h3 style={{ fontFamily: 'Georgia, serif', fontSize: '1.2rem', fontWeight: 500, margin: '2px 0 0' }}>
              Scan &amp; Pay Using UPI
            </h3>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '0.7rem', color: '#D1FAE5' }}>Order ID</div>
            <div style={{ fontSize: '0.82rem', fontWeight: 600 }}>{qrData.order_number}</div>
          </div>
        </div>

        <div style={{ padding: '22px 24px 24px' }}>
          {/* Amount & Status row */}
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: '#F7F2EA',
            border: '1px solid #E8DFCE',
            borderRadius: '10px',
            padding: '12px 16px',
            marginBottom: '18px',
            gap: '10px',
            flexWrap: 'wrap',
          }}>
            <div>
              <div style={{ fontSize: '0.72rem', color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                Total Payable
              </div>
              <div style={{ fontSize: '1.35rem', fontWeight: 700, color: '#1B4332' }}>
                ₹{Number(qrData.amount || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <StatusBadge status={qrData.status} checking={checking} />
              {qrData.status === 'active' && (
                <div style={{ fontSize: '0.74rem', color: secondsLeft <= 60 ? '#b91c1c' : '#6b7280', marginTop: '5px', fontWeight: 500 }}>
                  Expires in {formatCountdown(secondsLeft)}
                </div>
              )}
            </div>
          </div>

          {/* QR Code Frame */}
          <div style={{
            background: '#fff',
            border: '1.5px solid #E8DFCE',
            borderRadius: '12px',
            padding: '18px',
            textAlign: 'center',
            marginBottom: '16px',
          }}>
            {qrData.image_url && !isTerminalFail ? (
              <img
                src={qrData.image_url}
                alt={`Razorpay UPI QR Code for Order ${qrData.order_number}`}
                style={{ width: '220px', height: '220px', maxWidth: '100%', objectFit: 'contain', margin: '0 auto', display: 'block' }}
              />
            ) : (
              <div style={{ padding: '36px 16px', color: '#6b7280', fontSize: '0.88rem' }}>
                {qrData.status === 'expired' && 'This QR code has expired. Generate a fresh QR code to complete payment.'}
                {qrData.status === 'failed' && (qrData.failure_reason || 'Payment failed. You can generate a new QR code to retry.')}
                {(qrData.status === 'cancelled' || qrData.status === 'closed') && 'This QR code payment was cancelled.'}
              </div>
            )}

            <div style={{ marginTop: '12px', fontSize: '0.78rem', color: '#4b5563', lineHeight: 1.5 }}>
              Scan with <strong>Google Pay</strong>, <strong>PhonePe</strong>, <strong>Paytm</strong>, or any UPI app.
              <br />
              <span style={{ color: '#6b7280', fontSize: '0.73rem' }}>
                We automatically verify your payment every few seconds.
              </span>
            </div>
          </div>

          {/* Action buttons */}
          <div style={{ display: 'grid', gap: '10px' }}>
            {qrData.status === 'active' && (
              <button
                type="button"
                onClick={() => checkStatus(false)}
                disabled={checking}
                style={{
                  width: '100%',
                  padding: '12px',
                  background: checking ? '#4a7c63' : '#1B4332',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '8px',
                  fontSize: '0.88rem',
                  fontWeight: 600,
                  cursor: checking ? 'wait' : 'pointer',
                }}
              >
                {checking ? 'Checking Payment Status…' : 'Check Payment Status'}
              </button>
            )}

            {isTerminalFail && (
              <button
                type="button"
                onClick={handleRegenerate}
                disabled={regenerating}
                style={{
                  width: '100%',
                  padding: '12px',
                  background: '#1B4332',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '8px',
                  fontSize: '0.88rem',
                  fontWeight: 600,
                  cursor: regenerating ? 'wait' : 'pointer',
                }}
              >
                {regenerating ? 'Generating New QR Code…' : 'Generate New QR Code'}
              </button>
            )}

            <button
              type="button"
              onClick={handleCancel}
              disabled={cancelling || qrData.status === 'paid'}
              style={{
                width: '100%',
                padding: '10px',
                background: '#fff',
                color: '#4b5563',
                border: '1px solid #d1d5db',
                borderRadius: '8px',
                fontSize: '0.84rem',
                fontWeight: 500,
                cursor: cancelling ? 'wait' : 'pointer',
              }}
            >
              {cancelling ? 'Cancelling…' : 'Cancel Payment'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
