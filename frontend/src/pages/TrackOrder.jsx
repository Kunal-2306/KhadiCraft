import { useState } from 'react';
import { orderAPI } from '../services/api';

export default function TrackOrder() {
  const [query,   setQuery]   = useState('');
  const [order,   setOrder]   = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');

  const FLOW        = ['pending', 'confirmed', 'processing', 'ready', 'dispatched', 'delivered'];
  const FLOW_LABELS = { pending: 'Order Placed', confirmed: 'Confirmed', processing: 'Being Prepared', ready: 'Ready to Ship', dispatched: 'Shipped', delivered: 'Delivered' };
  const FLOW_ICONS  = { pending: '🕐', confirmed: '✅', processing: '⚙️', ready: '📦', dispatched: '🚚', delivered: '🏠' };
  const STATUS_COLOR = { pending: '#f59e0b', confirmed: '#3b82f6', processing: '#8b5cf6', ready: '#10b981', dispatched: '#6366f1', delivered: '#059669', cancelled: '#ef4444' };

  const track = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError('');
    setOrder(null);
    try {
      const res = await orderAPI.show(query.trim());
      // Interceptor wraps { order: {...} } → res.data.data = { data: <order> }
      const data = res.data.data?.data ?? res.data.data;
      if (!data || !data.order_number) throw new Error('not found');
      setOrder(data);
    } catch (err) {
      setError(err.response?.data?.message || 'Order not found. Check the order number and make sure you are logged in.');
    } finally {
      setLoading(false);
    }
  };

  const currentIdx = order ? FLOW.indexOf(order.status) : -1;

  return (
    <div style={{ padding: '60px 8%', maxWidth: '700px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{ textAlign: 'center', marginBottom: '40px' }}>
        <div style={{ fontSize: '3rem', marginBottom: '12px' }}>📦</div>
        <h1 style={{ fontFamily: 'Georgia,serif', fontSize: '2rem', fontWeight: 400, marginBottom: '8px' }}>Track Your Order</h1>
        <p style={{ color: '#6b7280', fontSize: '0.88rem' }}>Enter your order number to see the latest status</p>
      </div>

      {/* Search form */}
      <form onSubmit={track} style={{ display: 'flex', gap: '10px', marginBottom: '32px' }}>
        <input
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Order number e.g. ORD-3295AD8E3A5C"
          style={{ flex: 1, padding: '12px 16px', border: '1.5px solid #e5e7eb', borderRadius: '6px', fontSize: '0.9rem', outline: 'none', fontFamily: 'inherit' }}
        />
        <button type="submit" disabled={loading}
          style={{ padding: '12px 28px', background: '#1B4332', color: '#fff', border: 'none', borderRadius: '6px', fontSize: '0.88rem', fontWeight: 600, cursor: loading ? 'not-allowed' : 'pointer' }}>
          {loading ? 'Tracking…' : '🔍 Track'}
        </button>
      </form>

      {/* Error */}
      {error && (
        <div style={{ background: '#fef2f2', border: '1px solid #fecaca', borderRadius: '8px', padding: '16px', color: '#dc2626', fontSize: '0.85rem', marginBottom: '20px', textAlign: 'center' }}>
          {error}
        </div>
      )}

      {/* Order card */}
      {order && (
        <div style={{ background: '#fff', border: '1px solid #f0ece4', borderRadius: '12px', padding: '28px' }}>

          {/* Order header */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px', marginBottom: '28px' }}>
            <div>
              <div style={{ fontFamily: 'monospace', fontSize: '1.1rem', fontWeight: 700, color: '#1B4332', marginBottom: '4px' }}>{order.order_number}</div>
              <div style={{ fontSize: '0.82rem', color: '#6b7280' }}>
                Placed: {new Date(order.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}
              </div>
            </div>
            <span style={{
              padding: '5px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 600,
              background: (STATUS_COLOR[order.status] || '#6b7280') + '22',
              color: STATUS_COLOR[order.status] || '#6b7280',
              textTransform: 'capitalize',
            }}>
              {order.status}
            </span>
          </div>

          {/* Progress tracker */}
          {order.status !== 'cancelled' && (
            <div style={{ marginBottom: '28px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', position: 'relative' }}>
                {/* grey track */}
                <div style={{ position: 'absolute', top: '14px', left: '0', right: '0', height: '2px', background: '#e5e7eb', zIndex: 0 }} />
                {/* green fill */}
                <div style={{ position: 'absolute', top: '14px', left: '0', height: '2px', background: '#1B4332', zIndex: 0, width: `${Math.max(0, currentIdx / (FLOW.length - 1) * 100)}%`, transition: 'width .4s ease' }} />
                {FLOW.map((s, i) => (
                  <div key={s} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flex: 1, position: 'relative', zIndex: 1 }}>
                    <div style={{
                      width: '30px', height: '30px', borderRadius: '50%',
                      background: i <= currentIdx ? '#1B4332' : '#e5e7eb',
                      color: i <= currentIdx ? '#fff' : '#9ca3af',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: '0.85rem', marginBottom: '8px', transition: 'background .3s',
                    }}>
                      {i < currentIdx ? '✓' : FLOW_ICONS[s]}
                    </div>
                    <div style={{
                      fontSize: '0.65rem', textAlign: 'center',
                      color: i === currentIdx ? '#1B4332' : i < currentIdx ? '#374151' : '#9ca3af',
                      fontWeight: i === currentIdx ? 700 : 400,
                      maxWidth: '60px',
                    }}>
                      {FLOW_LABELS[s]}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {order.status === 'cancelled' && (
            <div style={{ background: '#fef2f2', border: '1px solid #fecaca', borderRadius: '8px', padding: '12px 16px', fontSize: '0.85rem', color: '#dc2626', marginBottom: '20px' }}>
              ❌ This order has been cancelled.
            </div>
          )}

          {/* Shipment info */}
          {(order.tracking_number || order.courier) && (
            <div style={{ padding: '14px', background: '#f0fdf4', borderRadius: '8px', border: '1px solid #bbf7d0', marginBottom: '20px' }}>
              <div style={{ fontSize: '0.78rem', color: '#166534', fontWeight: 600, marginBottom: '4px' }}>🚚 Shipment Tracking</div>
              {order.courier && <div style={{ fontSize: '0.83rem', color: '#374151' }}>Courier: <strong>{order.courier}</strong></div>}
              {order.tracking_number && <div style={{ fontSize: '0.83rem', color: '#374151' }}>Tracking No: <strong>{order.tracking_number}</strong></div>}
              {order.estimated_delivery && <div style={{ fontSize: '0.8rem', color: '#6b7280', marginTop: '4px' }}>Estimated delivery: {new Date(order.estimated_delivery).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}</div>}
            </div>
          )}

          {/* Delivery address */}
          {order.shipping_address && (
            <div style={{ padding: '14px', background: '#f9fafb', borderRadius: '8px', border: '1px solid #f0ece4', marginBottom: '20px' }}>
              <div style={{ fontSize: '0.78rem', color: '#9ca3af', fontWeight: 600, marginBottom: '6px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Delivering to</div>
              <div style={{ fontSize: '0.85rem', color: '#374151', lineHeight: 1.7 }}>
                <strong>{order.shipping_address.full_name}</strong> · {order.shipping_address.phone}<br />
                {order.shipping_address.address_line1}, {order.shipping_address.city}, {order.shipping_address.state} — {order.shipping_address.pincode}
              </div>
            </div>
          )}

          {/* Items */}
          <div style={{ borderTop: '1px solid #f0ece4', paddingTop: '20px' }}>
            <div style={{ fontSize: '0.78rem', fontWeight: 600, color: '#9ca3af', marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Items</div>
            {Array.isArray(order.items) && order.items.length > 0 ? order.items.map((item, idx) => (
              <div key={item.id ?? idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0', borderBottom: '1px solid #f9fafb', fontSize: '0.83rem' }}>
                <span style={{ color: '#374151' }}>{item.product_name} ×{item.quantity}</span>
                <span style={{ fontWeight: 600 }}>₹{Number(item.total).toLocaleString()}</span>
              </div>
            )) : (
              <div style={{ fontSize: '0.83rem', color: '#9ca3af', padding: '8px 0' }}>No item details available.</div>
            )}

            {/* Totals */}
            <div style={{ marginTop: '12px', display: 'grid', gap: '6px' }}>
              {[
                ['Subtotal',  `₹${Number(order.subtotal || 0).toLocaleString()}`],
                ['Shipping',  Number(order.shipping_cost) === 0 ? 'FREE' : `₹${Number(order.shipping_cost).toLocaleString()}`],
                ['GST',       `₹${Number(order.tax || 0).toLocaleString()}`],
              ].map(([l, v]) => (
                <div key={l} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', color: '#6b7280' }}>
                  <span>{l}</span><span>{v}</span>
                </div>
              ))}
              <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700, fontSize: '0.95rem', borderTop: '1px solid #f0ece4', paddingTop: '8px', marginTop: '4px' }}>
                <span>Total</span><span style={{ color: '#1B4332' }}>₹{Number(order.total || 0).toLocaleString()}</span>
              </div>
            </div>
          </div>

          {/* Payment */}
          <div style={{ marginTop: '16px', display: 'flex', gap: '24px', fontSize: '0.82rem', color: '#6b7280', paddingTop: '16px', borderTop: '1px solid #f0ece4' }}>
            <span>Payment: <strong style={{ color: '#374151', textTransform: 'capitalize' }}>
              {order.payment_method === 'cod' ? 'Cash on Delivery' : order.payment_method === 'upi' ? 'UPI' : order.payment_method === 'online' ? 'Card / Net Banking' : order.payment_method}
            </strong></span>
            <span>Status: <strong style={{ color: order.payment_status === 'paid' ? '#059669' : '#f59e0b', textTransform: 'capitalize' }}>{order.payment_status}</strong></span>
          </div>
        </div>
      )}
    </div>
  );
}
