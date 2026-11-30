/**
 * Admin — YouPI UPI Configuration
 * Configure the merchant UPI VPA (bank account) that receives customer payments.
 */
import { useState, useEffect } from 'react';
import { youpiAPI } from '../../services/api';
import toast from 'react-hot-toast';

const inp = {
  width: '100%', padding: '10px 13px', border: '1.5px solid #e5e7eb',
  borderRadius: '8px', fontSize: '0.9rem', outline: 'none', boxSizing: 'border-box',
};

export default function AdminUpiConfig() {
  const [accounts,  setAccounts]  = useState([]);
  const [loading,   setLoading]   = useState(true);
  const [upiId,     setUpiId]     = useState('');
  const [payeeName, setPayeeName] = useState('KhadiCraft by Goldy');
  const [saving,    setSaving]    = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const r = await youpiAPI.getConfig();
      const data = r.data.data?.data ?? r.data.data ?? r.data;
      setAccounts(Array.isArray(data?.accounts) ? data.accounts : []);
    } catch (e) {
      toast.error('Could not load UPI config — is YouPI running?');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleSave = async () => {
    if (!upiId.trim()) { toast.error('Enter a UPI ID'); return; }
    if (!upiId.includes('@')) { toast.error('UPI ID must contain @ (e.g. yourname@ybl)'); return; }
    setSaving(true);
    try {
      await youpiAPI.setUpiId({ upi_id: upiId.trim(), payee_name: payeeName.trim() });
      toast.success('UPI ID configured!');
      setUpiId('');
      load();
    } catch (e) {
      toast.error(e.response?.data?.message || 'Failed to save UPI ID');
    } finally {
      setSaving(false);
    }
  };

  const active = accounts.find(a => a.isActive);

  return (
    <div style={{ padding: '32px 24px', maxWidth: '700px' }}>
      <h2 style={{ fontFamily: 'Georgia,serif', fontSize: '1.5rem', fontWeight: 400, marginBottom: '6px' }}>
        UPI Payment Configuration
      </h2>
      <p style={{ color: '#6b7280', fontSize: '0.88rem', marginBottom: '28px' }}>
        Configure the merchant UPI ID (VPA) where customers will send payments.
        Money goes directly into your linked bank account — no intermediary.
      </p>

      {/* Current active VPA */}
      <div style={{ background: active ? '#f0fdf4' : '#fffbeb', border: `1px solid ${active ? '#bbf7d0' : '#fde68a'}`, borderRadius: '10px', padding: '20px', marginBottom: '24px' }}>
        <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: active ? '#166534' : '#92400e', marginBottom: '6px', fontWeight: 600 }}>
          {active ? '✅ Active UPI Account' : '⚠️ No UPI Account Configured'}
        </div>
        {active ? (
          <>
            <div style={{ fontFamily: 'monospace', fontSize: '1.3rem', fontWeight: 700, color: '#1B4332' }}>{active.upiId}</div>
            <div style={{ fontSize: '0.82rem', color: '#6b7280', marginTop: '4px' }}>{active.payeeName}</div>
            <div style={{ marginTop: '12px', fontSize: '0.78rem', color: '#059669', background: '#dcfce7', display: 'inline-block', padding: '3px 10px', borderRadius: '20px' }}>
              Payments will be received in the bank account linked to this UPI ID
            </div>
          </>
        ) : (
          <div style={{ color: '#92400e', fontSize: '0.85rem' }}>
            YouPI is using a placeholder UPI ID. Add your real UPI ID below to receive actual payments.
          </div>
        )}
      </div>

      {/* Add new UPI ID form */}
      <div style={{ background: '#fff', border: '1px solid #f0ece4', borderRadius: '10px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ fontFamily: 'Georgia,serif', fontSize: '1rem', fontWeight: 600, marginBottom: '16px', color: '#1B4332' }}>
          {active ? 'Add Another UPI Account' : 'Configure Your UPI ID'}
        </div>

        <div style={{ display: 'grid', gap: '14px' }}>
          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 600, color: '#374151', display: 'block', marginBottom: '5px' }}>
              UPI ID / VPA *
            </label>
            <input
              style={inp}
              placeholder="yourname@ybl  or  yourbusiness@okaxis"
              value={upiId}
              onChange={e => setUpiId(e.target.value)}
            />
            <div style={{ fontSize: '0.72rem', color: '#9ca3af', marginTop: '5px' }}>
              Found in your bank app / PhonePe / GPay settings. Format: name@bankcode
            </div>
          </div>

          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 600, color: '#374151', display: 'block', marginBottom: '5px' }}>
              Payee Name (shown on customer QR)
            </label>
            <input
              style={inp}
              placeholder="KhadiCraft by Goldy"
              value={payeeName}
              onChange={e => setPayeeName(e.target.value)}
            />
          </div>

          <button
            onClick={handleSave}
            disabled={saving || !upiId.trim()}
            style={{ padding: '12px', background: saving || !upiId.trim() ? '#e5e7eb' : '#1B4332',
              color: saving || !upiId.trim() ? '#9ca3af' : '#fff',
              border: 'none', borderRadius: '8px', fontSize: '0.9rem', fontWeight: 600,
              cursor: saving || !upiId.trim() ? 'not-allowed' : 'pointer' }}>
            {saving ? 'Saving…' : '✓ Save UPI ID'}
          </button>
        </div>
      </div>

      {/* All accounts */}
      {accounts.length > 0 && (
        <div style={{ background: '#fff', border: '1px solid #f0ece4', borderRadius: '10px', padding: '24px' }}>
          <div style={{ fontFamily: 'Georgia,serif', fontSize: '1rem', fontWeight: 600, marginBottom: '16px', color: '#1B4332' }}>
            All UPI Accounts
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {accounts.map(a => (
              <div key={a.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                padding: '12px 16px', background: a.isActive ? '#f0fdf4' : '#f9fafb',
                border: `1px solid ${a.isActive ? '#bbf7d0' : '#e5e7eb'}`, borderRadius: '8px' }}>
                <div>
                  <div style={{ fontFamily: 'monospace', fontWeight: 600, color: '#374151' }}>{a.upiId}</div>
                  <div style={{ fontSize: '0.78rem', color: '#9ca3af' }}>{a.payeeName}</div>
                </div>
                {a.isActive && (
                  <span style={{ fontSize: '0.72rem', background: '#dcfce7', color: '#166534', padding: '3px 10px', borderRadius: '20px', fontWeight: 700 }}>
                    ACTIVE
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Instructions */}
      <div style={{ marginTop: '24px', background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '20px' }}>
        <div style={{ fontWeight: 600, fontSize: '0.88rem', color: '#374151', marginBottom: '10px' }}>📋 How UPI Direct Works</div>
        <ol style={{ margin: 0, paddingLeft: '20px', fontSize: '0.82rem', color: '#6b7280', lineHeight: 2 }}>
          <li>Customer selects "UPI Direct" and clicks Pay</li>
          <li>YouPI generates a QR code using your UPI ID above</li>
          <li>Customer scans the QR with any UPI app (GPay, PhonePe, Paytm)</li>
          <li>Money is credited directly to your bank account</li>
          <li>Customer submits their UTR (transaction reference)</li>
          <li>You check your bank statement and confirm the payment in Admin → Orders</li>
          <li>Order status changes to Confirmed automatically</li>
        </ol>
        <div style={{ marginTop: '12px', fontSize: '0.78rem', color: '#dc2626', background: '#fef2f2', padding: '8px 12px', borderRadius: '6px' }}>
          ⚠️ Never mark an order as paid until you've verified the amount in your actual bank account.
          UTR submission by the customer is not proof of payment.
        </div>
      </div>
    </div>
  );
}
