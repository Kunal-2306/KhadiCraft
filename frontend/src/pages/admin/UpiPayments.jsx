/**
 * Admin — UPI Payments
 * Lists all pending/completed UPI Direct payments.
 * Admins approve or reject after checking their bank account.
 */
import { useState, useEffect } from 'react';
import { youpiAPI } from '../../services/api';
import toast from 'react-hot-toast';

const STATUS_STYLE = {
  pending:  { bg: '#fffbeb', color: '#b45309', label: 'Pending' },
  paid:     { bg: '#f0fdf4', color: '#166534', label: 'Paid' },
  failed:   { bg: '#fef2f2', color: '#dc2626', label: 'Rejected' },
  refunded: { bg: '#eff6ff', color: '#2563eb', label: 'Refunded' },
};

function formatCurrency(v) {
  return '₹' + Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 });
}
function formatDate(d) {
  if (!d) return '—';
  return new Date(d).toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}

export default function AdminUpiPayments() {
  const [payments,   setPayments]   = useState([]);
  const [loading,    setLoading]    = useState(true);
  const [filter,     setFilter]     = useState('pending');
  const [verifying,  setVerifying]  = useState(null);  // payment id being actioned
  const [utrInputs,  setUtrInputs]  = useState({});    // { [paymentId]: utr string }

  const load = async () => {
    setLoading(true);
    try {
      const r = await youpiAPI.getPending({ status: filter || undefined });
      const d = r.data.data?.data ?? r.data.data ?? r.data;
      setPayments(Array.isArray(d?.payments) ? d.payments : []);
    } catch {
      toast.error('Could not load UPI payments.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [filter]);

  const handleAction = async (payment, action) => {
    const utr = utrInputs[payment.id] || payment.gateway_payment_id || '';
    if (action === 'approve' && !utr.trim()) {
      toast.error('Enter the UTR / transaction reference before approving.');
      return;
    }
    setVerifying(payment.id);
    try {
      await youpiAPI.adminVerify({
        order_number: payment.order_number,
        utr: utr.trim(),
        action,
      });
      toast.success(action === 'approve' ? '✅ Payment approved & order confirmed.' : 'Payment rejected.');
      load();
    } catch (e) {
      toast.error(e.response?.data?.message || 'Action failed.');
    } finally {
      setVerifying(null);
    }
  };

  const tabs = [
    { key: 'pending',  label: 'Pending' },
    { key: 'paid',     label: 'Approved' },
    { key: 'failed',   label: 'Rejected' },
    { key: '',         label: 'All' },
  ];

  return (
    <div style={{ padding: '32px 24px' }}>
      <h2 style={{ fontFamily: 'Georgia,serif', fontSize: '1.5rem', fontWeight: 400, marginBottom: '6px' }}>
        UPI Payments
      </h2>
      <p style={{ color: '#6b7280', fontSize: '0.88rem', marginBottom: '24px' }}>
        Review customer UPI payments. Verify each UTR against your bank statement before approving.
      </p>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '24px', flexWrap: 'wrap' }}>
        {tabs.map(t => (
          <button key={t.key} onClick={() => setFilter(t.key)}
            style={{ padding: '7px 18px', borderRadius: '20px', border: '1.5px solid', fontSize: '0.82rem', fontWeight: 500, cursor: 'pointer',
              borderColor: filter === t.key ? '#1B4332' : '#e5e7eb',
              background: filter === t.key ? '#1B4332' : '#fff',
              color: filter === t.key ? '#fff' : '#374151' }}>
            {t.label}
          </button>
        ))}
        <button onClick={load} style={{ marginLeft: 'auto', padding: '7px 14px', background: '#f9fafb', border: '1px solid #e5e7eb', borderRadius: '8px', cursor: 'pointer', fontSize: '0.82rem' }}>
          🔄 Refresh
        </button>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '48px', color: '#9ca3af' }}>Loading…</div>
      ) : payments.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '48px', color: '#9ca3af', background: '#f9fafb', borderRadius: '10px' }}>
          No {filter} payments found.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {payments.map(p => {
            const st = STATUS_STYLE[p.status] || STATUS_STYLE.pending;
            const submittedUtr = p.gateway_response?.utr_submitted_by_customer || p.gateway_payment_id || '';
            const isBusy = verifying === p.id;

            return (
              <div key={p.id} style={{ background: '#fff', border: '1px solid #f0ece4', borderRadius: '10px', padding: '20px' }}>
                {/* Header row */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '14px', flexWrap: 'wrap', gap: '8px' }}>
                  <div>
                    <div style={{ fontFamily: 'Georgia,serif', fontSize: '1rem', fontWeight: 600, color: '#1B4332' }}>
                      #{p.order_number}
                    </div>
                    <div style={{ fontSize: '0.78rem', color: '#9ca3af', marginTop: '2px' }}>
                      {formatDate(p.created_at)}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <div style={{ fontSize: '1.1rem', fontWeight: 700, color: '#1B4332' }}>
                      {formatCurrency(p.amount)}
                    </div>
                    <span style={{ fontSize: '0.72rem', background: st.bg, color: st.color, padding: '3px 10px', borderRadius: '20px', fontWeight: 700 }}>
                      {st.label}
                    </span>
                  </div>
                </div>

                {/* Customer info */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '10px', marginBottom: '14px' }}>
                  <div style={{ background: '#f9fafb', borderRadius: '8px', padding: '10px 12px' }}>
                    <div style={{ fontSize: '0.68rem', color: '#9ca3af', marginBottom: '2px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Customer</div>
                    <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{p.customer_name || '—'}</div>
                    <div style={{ fontSize: '0.75rem', color: '#6b7280' }}>{p.customer_email || '—'}</div>
                  </div>
                  <div style={{ background: '#f9fafb', borderRadius: '8px', padding: '10px 12px' }}>
                    <div style={{ fontSize: '0.68rem', color: '#9ca3af', marginBottom: '2px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Method</div>
                    <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{p.payment_method === 'upi_direct' ? 'UPI Direct' : p.payment_method}</div>
                  </div>
                  <div style={{ background: submittedUtr ? '#fffbeb' : '#f9fafb', borderRadius: '8px', padding: '10px 12px' }}>
                    <div style={{ fontSize: '0.68rem', color: '#9ca3af', marginBottom: '2px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>UTR (by customer)</div>
                    <div style={{ fontFamily: 'monospace', fontSize: '0.9rem', fontWeight: 700, color: submittedUtr ? '#b45309' : '#9ca3af' }}>
                      {submittedUtr || 'Not submitted yet'}
                    </div>
                  </div>
                </div>

                {/* Action area — only for pending */}
                {p.status === 'pending' && (
                  <div style={{ borderTop: '1px solid #f0ece4', paddingTop: '14px' }}>
                    <div style={{ fontSize: '0.78rem', color: '#374151', fontWeight: 500, marginBottom: '8px' }}>
                      ✅ After verifying in your bank app:
                    </div>
                    <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'flex-end' }}>
                      <div style={{ flex: 1, minWidth: '180px' }}>
                        <label style={{ fontSize: '0.72rem', color: '#6b7280', display: 'block', marginBottom: '4px' }}>
                          Confirm UTR (edit if needed)
                        </label>
                        <input
                          type="text"
                          placeholder={submittedUtr || 'Enter UTR from bank statement'}
                          value={utrInputs[p.id] !== undefined ? utrInputs[p.id] : submittedUtr}
                          onChange={e => setUtrInputs(prev => ({ ...prev, [p.id]: e.target.value }))}
                          style={{ width: '100%', padding: '8px 11px', border: '1.5px solid #e5e7eb', borderRadius: '7px', fontSize: '0.85rem', outline: 'none', boxSizing: 'border-box', fontFamily: 'monospace' }}
                        />
                      </div>
                      <button
                        onClick={() => handleAction(p, 'approve')}
                        disabled={isBusy}
                        style={{ padding: '9px 20px', background: isBusy ? '#9ca3af' : '#059669', color: '#fff', border: 'none', borderRadius: '7px', fontSize: '0.85rem', fontWeight: 600, cursor: isBusy ? 'not-allowed' : 'pointer', whiteSpace: 'nowrap' }}>
                        {isBusy ? '…' : '✅ Approve'}
                      </button>
                      <button
                        onClick={() => handleAction(p, 'reject')}
                        disabled={isBusy}
                        style={{ padding: '9px 20px', background: isBusy ? '#9ca3af' : '#fef2f2', color: '#dc2626', border: '1.5px solid #fca5a5', borderRadius: '7px', fontSize: '0.85rem', fontWeight: 600, cursor: isBusy ? 'not-allowed' : 'pointer', whiteSpace: 'nowrap' }}>
                        {isBusy ? '…' : '❌ Reject'}
                      </button>
                    </div>
                    <div style={{ fontSize: '0.7rem', color: '#9ca3af', marginTop: '8px' }}>
                      ⚠️ Only approve after confirming the payment in your actual bank account
                    </div>
                  </div>
                )}

                {/* Verified by info */}
                {p.status === 'paid' && p.gateway_response?.verified_by && (
                  <div style={{ borderTop: '1px solid #f0ece4', paddingTop: '10px', fontSize: '0.75rem', color: '#6b7280' }}>
                    Approved by <strong>{p.gateway_response.verified_by}</strong> on {formatDate(p.gateway_response.verified_at)}
                    {p.gateway_response.utr && <> · UTR: <strong style={{ fontFamily: 'monospace' }}>{p.gateway_response.utr}</strong></>}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
