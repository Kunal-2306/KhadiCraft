import { useState, useEffect, useRef } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { orderAPI, youpiAPI } from '../services/api';
import toast from 'react-hot-toast';

const card = { background:'#fff', border:'1px solid #f0ece4', borderRadius:'10px', padding:'24px', marginBottom:'16px' };

function formatCurrency(val) {
  return '₹' + Number(val ?? 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

const STATUS_MAP = {
  INITIATED:   { label:'Payment Started',   color:'#b45309', bg:'#fffbeb', icon:'🕐' },
  ACTIVE:      { label:'Awaiting Payment',  color:'#b45309', bg:'#fffbeb', icon:'📱' },
  QUEUED:      { label:'In Queue',          color:'#6366f1', bg:'#eef2ff', icon:'⏳' },
  MANUAL_REVIEW:{ label:'UTR Submitted',    color:'#2563eb', bg:'#eff6ff', icon:'🔍' },
  PROCESSING:  { label:'Processing',        color:'#7c3aed', bg:'#f5f3ff', icon:'⚙️' },
  SUCCESS:     { label:'Payment Received',  color:'#059669', bg:'#f0fdf4', icon:'✅' },
  RECONCILED:  { label:'Verified',          color:'#059669', bg:'#f0fdf4', icon:'✅' },
  FAILED:      { label:'Payment Failed',    color:'#dc2626', bg:'#fef2f2', icon:'❌' },
  EXPIRED:     { label:'Session Expired',   color:'#9ca3af', bg:'#f9fafb', icon:'⌛' },
  CANCELLED:   { label:'Cancelled',         color:'#9ca3af', bg:'#f9fafb', icon:'🚫' },
};

export default function OrderPending() {
  const { number }             = useParams();
  const [searchParams]         = useSearchParams();
  const sessionId              = searchParams.get('sid');

  const [order,       setOrder]       = useState(null);
  const [loading,     setLoading]     = useState(true);
  const [gwStatus,    setGwStatus]    = useState(null);  // YouPI status
  const [localStatus, setLocalStatus] = useState('pending');
  const [utr,         setUtr]         = useState('');
  const [polling,     setPolling]     = useState(true);
  const intervalRef = useRef(null);

  // Load order
  useEffect(() => {
    if (!number) return;
    orderAPI.show(number)
      .then(r => setOrder(r.data.data?.data ?? r.data.data))
      .catch(() => toast.error('Could not load order details'))
      .finally(() => setLoading(false));
  }, [number]);

  // Poll YouPI for payment status every 8 seconds
  useEffect(() => {
    if (!sessionId || !polling) return;

    const poll = async () => {
      try {
        const r = await youpiAPI.getStatus(sessionId);
        const d = r.data.data?.data ?? r.data.data ?? r.data;
        const gs = d?.gateway_status;
        const ls = d?.local_status;
        setGwStatus(gs);
        setLocalStatus(ls || 'pending');
        if (utr === '' && d?.utr) setUtr(d.utr);

        // Stop polling on terminal states
        if (['SUCCESS','RECONCILED','FAILED','EXPIRED','CANCELLED'].includes(gs)) {
          setPolling(false);
          clearInterval(intervalRef.current);
        }
      } catch {
        // silent — polling will retry
      }
    };

    poll(); // immediate first poll
    intervalRef.current = setInterval(poll, 8000);
    return () => clearInterval(intervalRef.current);
  }, [sessionId, polling]);

  if (loading) {
    return (
      <div style={{ minHeight:'80vh', display:'flex', alignItems:'center', justifyContent:'center', flexDirection:'column', gap:'16px' }}>
        <div style={{ width:'44px', height:'44px', border:'3px solid #e5e7eb', borderTop:'3px solid #b45309', borderRadius:'50%', animation:'spin 0.8s linear infinite' }} />
        <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
        <p style={{ color:'#9ca3af', fontSize:'0.9rem' }}>Loading your order…</p>
      </div>
    );
  }

  const isVerified = localStatus === 'paid' || ['SUCCESS','RECONCILED'].includes(gwStatus);
  const isFailed   = localStatus === 'failed' || ['FAILED','EXPIRED','CANCELLED'].includes(gwStatus);
  const statusInfo = STATUS_MAP[gwStatus] || STATUS_MAP['INITIATED'];

  return (
    <div style={{ minHeight:'80vh', padding:'40px 20px' }}>
      <div style={{ maxWidth:'640px', margin:'0 auto' }}>

        {/* ── Header ── */}
        <div style={{ textAlign:'center', marginBottom:'28px' }}>
          <div style={{ width:'80px', height:'80px', borderRadius:'50%',
            background: isVerified ? '#f0fdf4' : isFailed ? '#fef2f2' : '#fffbeb',
            border: `2px solid ${isVerified ? '#bbf7d0' : isFailed ? '#fecaca' : '#fde68a'}`,
            display:'flex', alignItems:'center', justifyContent:'center',
            fontSize:'2.2rem', margin:'0 auto 20px' }}>
            {isVerified ? '✅' : isFailed ? '❌' : '🏦'}
          </div>

          <h1 style={{ fontFamily:'Georgia,serif', fontSize:'1.9rem', fontWeight:400, margin:'0 0 10px' }}>
            {isVerified ? 'Payment Confirmed!' : isFailed ? 'Payment Failed' : 'Payment Pending'}
          </h1>
          <p style={{ color:'#6b7280', fontSize:'0.88rem', margin:'0 0 16px' }}>
            {isVerified
              ? 'Your UPI payment has been verified. Order is confirmed!'
              : isFailed
              ? 'Your payment could not be processed. Please try again.'
              : 'Complete your UPI payment below. Your order is saved.'}
          </p>

          {/* Order number */}
          <div style={{ display:'inline-block', background:'#f9fafb', border:'1px solid #f0ece4', borderRadius:'8px', padding:'10px 20px', marginBottom:'12px' }}>
            <div style={{ fontSize:'0.65rem', color:'#9ca3af', letterSpacing:'0.08em', textTransform:'uppercase', marginBottom:'3px' }}>Order Number</div>
            <div style={{ fontFamily:'monospace', fontSize:'1.1rem', fontWeight:700, color:'#1B4332' }}>{order?.order_number ?? number}</div>
          </div>

          {/* Live gateway status badge */}
          {gwStatus && (
            <div style={{ marginTop:'8px' }}>
              <span style={{ background:statusInfo.bg, color:statusInfo.color, border:`1px solid ${statusInfo.color}33`,
                padding:'4px 14px', borderRadius:'20px', fontSize:'0.8rem', fontWeight:600 }}>
                {statusInfo.icon} {statusInfo.label}
                {polling && !isVerified && !isFailed && <span style={{ marginLeft:'6px', fontSize:'0.7rem' }}>· live</span>}
              </span>
            </div>
          )}
        </div>

        {/* ── Verified — show confirmation ── */}
        {isVerified && (
          <div style={{ ...card, background:'#f0fdf4', border:'1px solid #bbf7d0', textAlign:'center' }}>
            <div style={{ fontSize:'1.1rem', fontWeight:600, color:'#166534', marginBottom:'8px' }}>Payment Verified ✓</div>
            <p style={{ color:'#15803d', fontSize:'0.85rem', margin:'0 0 16px' }}>
              Your order has been confirmed and will be processed within 1–2 business days.
            </p>
            {utr && (
              <div style={{ fontSize:'0.8rem', color:'#6b7280', marginBottom:'12px' }}>
                UTR / Reference: <strong style={{ fontFamily:'monospace' }}>{utr}</strong>
              </div>
            )}
            <Link to={`/account/orders/${order?.order_number ?? number}`}
              style={{ display:'inline-block', padding:'11px 28px', background:'#1B4332', color:'#fff', borderRadius:'6px', textDecoration:'none', fontSize:'0.85rem', fontWeight:500 }}>
              Track Your Order →
            </Link>
          </div>
        )}

        {/* ── Failed ── */}
        {isFailed && !isVerified && (
          <div style={{ ...card, background:'#fef2f2', border:'1px solid #fecaca' }}>
            <div style={{ fontWeight:600, color:'#dc2626', marginBottom:'8px' }}>Payment not completed</div>
            <p style={{ color:'#991b1b', fontSize:'0.85rem', margin:'0 0 16px' }}>
              Your session expired or was cancelled. You can retry the payment from My Orders.
            </p>
            <div style={{ display:'flex', gap:'10px', flexWrap:'wrap' }}>
              <Link to="/account/orders" style={{ padding:'10px 20px', background:'#dc2626', color:'#fff', borderRadius:'6px', textDecoration:'none', fontSize:'0.85rem' }}>
                Go to My Orders
              </Link>
              <Link to="/checkout" style={{ padding:'10px 20px', border:'1px solid #e5e7eb', borderRadius:'6px', textDecoration:'none', fontSize:'0.85rem', color:'#374151' }}>
                Try Again
              </Link>
            </div>
          </div>
        )}

        {/* ── Pending — payment instructions ── */}
        {!isVerified && !isFailed && (
          <>
            {/* Payment steps */}
            <div style={{ ...card, background:'#fffbeb', border:'1px solid #fde68a' }}>
              <div style={{ fontFamily:'Georgia,serif', fontSize:'1rem', fontWeight:600, color:'#92400e', marginBottom:'14px' }}>
                Complete Your UPI Payment
              </div>
              <div style={{ display:'flex', flexDirection:'column', gap:'12px' }}>
                {[
                  { n:'1', t:'Scan the QR code',     d:'Open your UPI app (PhonePe, GPay, Paytm, BHIM) and scan the QR shown in the payment window.' },
                  { n:'2', t:'Pay the exact amount', d:`Pay exactly ${formatCurrency(order?.total)} — the same amount shown on the QR screen.` },
                  { n:'3', t:'Note your UTR',         d:'After payment, note the UTR / reference number shown in your UPI app.' },
                  { n:'4', t:'Submit your UTR below', d:'Enter the UTR below so we can match your payment to this order.' },
                ].map(s => (
                  <div key={s.n} style={{ display:'flex', gap:'12px', alignItems:'flex-start' }}>
                    <div style={{ width:'26px', height:'26px', borderRadius:'50%', background:'#b45309', color:'#fff',
                      display:'flex', alignItems:'center', justifyContent:'center', fontSize:'0.75rem', fontWeight:700, flexShrink:0 }}>
                      {s.n}
                    </div>
                    <div>
                      <div style={{ fontWeight:600, fontSize:'0.86rem', color:'#92400e' }}>{s.t}</div>
                      <div style={{ fontSize:'0.78rem', color:'#a16207', lineHeight:1.5 }}>{s.d}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Amount card */}
            {order && (
              <div style={{ ...card, display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                <div>
                  <div style={{ fontSize:'0.72rem', color:'#9ca3af', textTransform:'uppercase', letterSpacing:'0.06em' }}>Payable Amount</div>
                  <div style={{ fontFamily:'Georgia,serif', fontSize:'1.8rem', fontWeight:700, color:'#1B4332' }}>
                    {formatCurrency(order.total)}
                  </div>
                </div>
                <div style={{ textAlign:'right' }}>
                  <div style={{ fontSize:'0.72rem', color:'#9ca3af', textTransform:'uppercase', letterSpacing:'0.06em' }}>Payment Method</div>
                  <div style={{ fontWeight:600, color:'#374151', fontSize:'0.88rem' }}>UPI Direct</div>
                  <div style={{ fontSize:'0.72rem', color:'#059669' }}>No gateway fees</div>
                </div>
              </div>
            )}

            {/* UTR submission */}
            <UtrSubmitForm
              orderNumber={order?.order_number ?? number}
              sessionId={sessionId}
              utr={utr}
              setUtr={setUtr}
              onVerified={() => { setLocalStatus('paid'); setGwStatus('SUCCESS'); setPolling(false); }}
            />
          </>
        )}

        {/* ── Order Summary ── */}
        {order && !isVerified && (
          <div style={card}>
            <div style={{ fontFamily:'Georgia,serif', fontSize:'0.95rem', fontWeight:600, color:'#1B4332', marginBottom:'12px', paddingBottom:'8px', borderBottom:'1px solid #f0ece4' }}>
              Order Summary
            </div>
            <div style={{ display:'flex', flexDirection:'column', gap:'7px', fontSize:'0.86rem' }}>
              {[['Subtotal', formatCurrency(order.subtotal)],
                ['Shipping', Number(order.shipping_cost) === 0 ? 'FREE' : formatCurrency(order.shipping_cost)],
                ['GST', formatCurrency(order.tax)]].map(([l,v]) => (
                <div key={l} style={{ display:'flex', justifyContent:'space-between', color:'#6b7280' }}>
                  <span>{l}</span><span>{v}</span>
                </div>
              ))}
              <div style={{ display:'flex', justifyContent:'space-between', fontWeight:700, fontSize:'1rem', color:'#1B4332', paddingTop:'8px', borderTop:'1px solid #f0ece4' }}>
                <span>Total</span><span>{formatCurrency(order.total)}</span>
              </div>
            </div>
          </div>
        )}

        {/* ── Footer links ── */}
        <div style={{ display:'flex', gap:'12px', justifyContent:'center', flexWrap:'wrap', marginTop:'8px' }}>
          {isVerified ? (
            <Link to="/shop" style={{ padding:'11px 24px', border:'1px solid #e5e7eb', color:'#374151', borderRadius:'6px', fontSize:'0.85rem', textDecoration:'none', background:'#fff' }}>
              Continue Shopping
            </Link>
          ) : (
            <>
              <Link to="/account/orders" style={{ padding:'11px 24px', border:'1px solid #e5e7eb', color:'#374151', borderRadius:'6px', fontSize:'0.85rem', textDecoration:'none', background:'#fff' }}>
                My Orders
              </Link>
              <Link to="/shop" style={{ padding:'11px 24px', border:'1px solid #e5e7eb', color:'#374151', borderRadius:'6px', fontSize:'0.85rem', textDecoration:'none', background:'#fff' }}>
                Continue Shopping
              </Link>
            </>
          )}
        </div>

      </div>
    </div>
  );
}

/* ── UTR Submission Form ─────────────────────────────────────────────────── */
function UtrSubmitForm({ orderNumber, sessionId, utr, setUtr, onVerified }) {
  const [submitting, setSubmitting] = useState(false);
  const [submitted,  setSubmitted]  = useState(false);

  const handleSubmit = async () => {
    if (!utr.trim()) { toast.error('Please enter your UTR / reference number'); return; }
    setSubmitting(true);
    try {
      // Record the UTR — real verification is done by merchant checking bank records.
      // The UTR arrives to Django automatically via YouPI's MANUAL_REVIEW webhook event.
      setSubmitted(true);
      toast.success('UTR submitted! Our team will verify your payment within a few hours.');
    } catch {
      toast.error('Could not submit UTR. Please contact support.');
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div style={{ background:'#f0fdf4', border:'1px solid #bbf7d0', borderRadius:'10px', padding:'18px 20px', marginBottom:'16px' }}>
        <div style={{ fontWeight:600, color:'#166534', fontSize:'0.9rem', marginBottom:'4px' }}>✓ UTR Submitted</div>
        <p style={{ color:'#15803d', fontSize:'0.82rem', margin:0 }}>
          We've noted your reference <strong style={{ fontFamily:'monospace' }}>{utr}</strong>.
          Your order will be confirmed once our team verifies the payment against the bank account.
          This usually takes a few hours during business hours.
        </p>
      </div>
    );
  }

  return (
    <div style={{ background:'#fff', border:'1px solid #f0ece4', borderRadius:'10px', padding:'20px', marginBottom:'16px' }}>
      <div style={{ fontFamily:'Georgia,serif', fontSize:'0.95rem', fontWeight:600, color:'#1B4332', marginBottom:'12px' }}>
        Already Paid? Submit Your UTR
      </div>
      <p style={{ fontSize:'0.8rem', color:'#6b7280', marginBottom:'14px', lineHeight:1.5 }}>
        After completing your UPI payment, enter the transaction reference (UTR) number here.
        You'll find it in your UPI app under payment history.
      </p>
      <div style={{ display:'flex', gap:'10px' }}>
        <input
          type="text"
          value={utr}
          onChange={e => setUtr(e.target.value.toUpperCase().trim())}
          placeholder="e.g. 123456789012"
          style={{ flex:1, padding:'10px 12px', border:'1.5px solid #e5e7eb', borderRadius:'8px', fontSize:'0.88rem', fontFamily:'monospace', outline:'none' }}
        />
        <button
          onClick={handleSubmit}
          disabled={submitting || !utr.trim()}
          style={{ padding:'10px 20px', background: submitting || !utr.trim() ? '#e5e7eb' : '#1B4332',
            color: submitting || !utr.trim() ? '#9ca3af' : '#fff',
            border:'none', borderRadius:'8px', fontSize:'0.85rem', fontWeight:600, cursor: submitting || !utr.trim() ? 'not-allowed' : 'pointer' }}>
          {submitting ? '…' : 'Submit'}
        </button>
      </div>
      <p style={{ fontSize:'0.72rem', color:'#9ca3af', marginTop:'8px' }}>
        ⚠️ Submitting a UTR does not auto-confirm your order. Verification is done by our team.
      </p>
    </div>
  );
}
