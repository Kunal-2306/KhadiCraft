/**
 * Admin — Direct UPI Configuration
 * Stores merchant UPI ID in KhadiCraft's own Settings table.
 * No YOUPI server required.
 */
import { useState, useEffect } from 'react';
import { youpiAPI } from '../../services/api';
import toast from 'react-hot-toast';

const inp = {
  width: '100%', padding: '10px 13px', border: '1.5px solid #e5e7eb',
  borderRadius: '8px', fontSize: '0.9rem', outline: 'none', boxSizing: 'border-box',
  fontFamily: 'inherit',
};

export default function AdminUpiConfig() {
  const [upiId,     setUpiId]     = useState('');
  const [upiName,   setUpiName]   = useState('KhadiCraft by Goldy');
  const [current,   setCurrent]   = useState(null);  // { upi_id, upi_name }
  const [loading,   setLoading]   = useState(true);
  const [saving,    setSaving]    = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const r = await youpiAPI.getConfig();
      const d = r.data.data?.data ?? r.data.data ?? r.data;
      setCurrent({ upi_id: d?.upi_id || '', upi_name: d?.upi_name || '' });
    } catch {
      toast.error('Could not load UPI config.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleSave = async () => {
    if (!upiId.trim()) { toast.error('Enter a UPI ID'); return; }
    if (!upiId.includes('@')) { toast.error('UPI ID must contain @ (e.g. name@ybl)'); return; }
    setSaving(true);
    try {
      await youpiAPI.setUpiId({ upi_id: upiId.trim(), upi_name: upiName.trim() || 'KhadiCraft by Goldy' });
      toast.success('UPI ID saved!');
      setUpiId('');
      load();
    } catch (e) {
      toast.error(e.response?.data?.message || 'Failed to save UPI ID');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ padding: '32px 24px', maxWidth: '700px' }}>
      <h2 style={{ fontFamily: 'Georgia,serif', fontSize: '1.5rem', fontWeight: 400, marginBottom: '6px' }}>
        UPI Payment Configuration
      </h2>
      <p style={{ color: '#6b7280', fontSize: '0.88rem', marginBottom: '28px' }}>
        Set the merchant UPI ID customers scan to pay. Money goes directly into your linked bank account.
        No third-party gateway fees.
      </p>

      {/* Current active UPI ID */}
      {!loading && (
        <div style={{ background: current?.upi_id ? '#f0fdf4' : '#fffbeb', border: `1px solid ${current?.upi_id ? '#bbf7d0' : '#fde68a'}`, borderRadius: '10px', padding: '20px', marginBottom: '24px' }}>
          <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: current?.upi_id ? '#166534' : '#92400e', marginBottom: '6px', fontWeight: 600 }}>
            {current?.upi_id ? '✅ Active UPI ID' : '⚠️ No UPI ID Configured'}
          </div>
          {current?.upi_id ? (
            <>
              <div style={{ fontFamily: 'monospace', fontSize: '1.3rem', fontWeight: 700, color: '#1B4332' }}>{current.upi_id}</div>
              <div style={{ fontSize: '0.82rem', color: '#6b7280', marginTop: '4px' }}>{current.upi_name}</div>
              <div style={{ marginTop: '10px', fontSize: '0.75rem', color: '#059669', background: '#dcfce7', display: 'inline-block', padding: '3px 10px', borderRadius: '20px' }}>
                Customers will scan a QR for this UPI ID at checkout
              </div>
            </>
          ) : (
            <div style={{ color: '#92400e', fontSize: '0.85rem' }}>
              UPI Direct payments are disabled. Add your UPI ID below to enable them.
            </div>
          )}
        </div>
      )}

      {/* Configure form */}
      <div style={{ background: '#fff', border: '1px solid #f0ece4', borderRadius: '10px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ fontFamily: 'Georgia,serif', fontSize: '1rem', fontWeight: 600, marginBottom: '16px', color: '#1B4332' }}>
          {current?.upi_id ? 'Update UPI ID' : 'Configure Your UPI ID'}
        </div>
        <div style={{ display: 'grid', gap: '14px' }}>
          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 600, color: '#374151', display: 'block', marginBottom: '5px' }}>
              UPI ID / VPA *
            </label>
            <input
              style={inp}
              placeholder="e.g. yourname@ybl  or  yourbusiness@okaxis"
              value={upiId}
              onChange={e => setUpiId(e.target.value)}
            />
            <div style={{ fontSize: '0.72rem', color: '#9ca3af', marginTop: '5px' }}>
              Found in GPay → Profile, PhonePe → Profile, or your bank app UPI settings
            </div>
          </div>
          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 600, color: '#374151', display: 'block', marginBottom: '5px' }}>
              Payee Name (shown on customer QR)
            </label>
            <input
              style={inp}
              placeholder="KhadiCraft by Goldy"
              value={upiName}
              onChange={e => setUpiName(e.target.value)}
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

      {/* How it works */}
      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '20px' }}>
        <div style={{ fontWeight: 600, fontSize: '0.88rem', color: '#374151', marginBottom: '10px' }}>📋 How UPI Direct Works</div>
        <ol style={{ margin: 0, paddingLeft: '20px', fontSize: '0.82rem', color: '#6b7280', lineHeight: 2 }}>
          <li>Customer selects "UPI Direct" and verifies email via OTP</li>
          <li>KhadiCraft generates a QR using your UPI ID and the exact order amount</li>
          <li>Customer scans with any UPI app (GPay, PhonePe, Paytm, BHIM)</li>
          <li>Money lands directly in your bank account — zero gateway fees</li>
          <li>Customer submits their UTR (12-digit transaction reference)</li>
          <li>You check your bank statement — go to Admin → UPI Payments to verify</li>
          <li>Once you approve, the order status changes to Confirmed</li>
        </ol>
        <div style={{ marginTop: '12px', fontSize: '0.78rem', color: '#dc2626', background: '#fef2f2', padding: '8px 12px', borderRadius: '6px' }}>
          ⚠️ Never approve a payment without verifying the amount in your actual bank account.
          UTR submission by the customer is not proof of payment.
        </div>
      </div>
    </div>
  );
}
