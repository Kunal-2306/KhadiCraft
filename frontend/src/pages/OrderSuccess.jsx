import { useState, useEffect, useCallback } from 'react';
import { Link, useParams } from 'react-router-dom';
import { orderAPI, paymentAPI } from '../services/api';
import { useCartStore } from '../context/cartStore';
import { useAuthStore } from '../context/authStore';
import { getImageUrl } from '../utils/imageUrl';
import toast from 'react-hot-toast';

function loadRazorpayScript() {
  return new Promise((resolve) => {
    if (document.getElementById('razorpay-script')) { resolve(true); return; }
    const s = document.createElement('script');
    s.id = 'razorpay-script';
    s.src = 'https://checkout.razorpay.com/v1/checkout.js';
    s.onload = () => resolve(true);
    s.onerror = () => resolve(false);
    document.body.appendChild(s);
  });
}

const card = {
  background: '#fff',
  border: '1px solid #f0ece4',
  borderRadius: '10px',
  padding: '24px',
  marginBottom: '16px',
};

const sectionHeading = {
  fontFamily: 'Georgia,serif',
  fontSize: '1rem',
  fontWeight: 600,
  color: '#1B4332',
  marginBottom: '14px',
  paddingBottom: '8px',
  borderBottom: '1px solid #f0ece4',
};

function formatCurrency(val) {
  return '₹' + Number(val ?? 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function paymentLabel(method) {
  if (!method) return '—';
  const map = {
    cod: 'Cash on Delivery 💵',
    upi: 'UPI / QR Code 📱',
    razorpay_qr: 'Razorpay UPI QR 📱',
    razorpay: 'Razorpay Online 💳',
    online: 'Card / Net Banking 💳',
  };
  return map[method.toLowerCase()] ?? (method.charAt(0).toUpperCase() + method.slice(1));
}

function PaymentStatusBadge({ status }) {
  const styles = {
    paid:    { background: '#f0fdf4', color: '#15803d', border: '1px solid #bbf7d0' },
    pending: { background: '#fefce8', color: '#a16207', border: '1px solid #fde68a' },
    failed:  { background: '#fef2f2', color: '#dc2626', border: '1px solid #fecaca' },
  };
  const labels = { paid: 'Paid ✓', pending: 'Pending', failed: 'Failed' };
  const key = status?.toLowerCase() ?? 'pending';
  const style = styles[key] ?? styles.pending;
  return (
    <span style={{ ...style, padding: '3px 10px', borderRadius: '20px', fontSize: '0.78rem', fontWeight: 600 }}>
      {labels[key] ?? status}
    </span>
  );
}

export default function OrderSuccess() {
  const { number } = useParams();
  const clearCart = useCartStore(s => s.clearCart);
  const user = useAuthStore(s => s.user);
  const [order, setOrder] = useState(null);
  const [paymentInfo, setPaymentInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [retrying, setRetrying] = useState(false);
  const [error, setError] = useState(null);

  const fetchOrderAndStatus = useCallback(() => {
    if (!number) return;
    setLoading(true);
    Promise.all([
      orderAPI.show(number),
      paymentAPI.getStatus(number).catch(() => null),
    ])
      .then(([res, statusRes]) => {
        const ord = res.data.data?.data ?? res.data.data;
        setOrder(ord);
        if (statusRes) {
          const st = statusRes.data.data?.data ?? statusRes.data.data ?? statusRes.data;
          setPaymentInfo(st);
        }
      })
      .catch(() => {
        setError('Could not load order details. Please check your orders page.');
      })
      .finally(() => setLoading(false));
  }, [number]);

  useEffect(() => {
    fetchOrderAndStatus();
  }, [fetchOrderAndStatus]);

  const handleRetryPayment = async () => {
    if (!order || retrying) return;
    setRetrying(true);
    const loaded = await loadRazorpayScript();
    if (!loaded) {
      toast.error('Razorpay Checkout failed to load. Please try again.');
      setRetrying(false);
      return;
    }

    let rzpOrder;
    try {
      const rzpRes = await paymentAPI.createOrder({ order_id: order.id, currency: 'INR' });
      rzpOrder = rzpRes.data.data?.data ?? rzpRes.data.data ?? rzpRes.data;
    } catch (err) {
      toast.error(err.response?.data?.message || 'Unable to initiate payment.');
      setRetrying(false);
      return;
    }

    const rzpKey = rzpOrder?.razorpay_key_id || rzpOrder?.razorpay_key || import.meta.env.VITE_RAZORPAY_KEY_ID || '';
    if (!rzpKey || !rzpOrder?.razorpay_order_id) {
      toast.error('Payment gateway is not configured.');
      setRetrying(false);
      return;
    }

    const addr = order.shipping_address ?? {};
    const options = {
      key:         rzpKey,
      amount:      rzpOrder.amount,
      currency:    rzpOrder.currency || 'INR',
      name:        'KhadiCraft by Goldy',
      description: `Order ${order.order_number}`,
      order_id:    rzpOrder.razorpay_order_id,
      prefill:     { name: addr.full_name || user?.name || '', email: user?.email || '', contact: addr.phone || '' },
      theme:       { color: '#1B4332' },
      handler: async (response) => {
        try {
          await paymentAPI.verify({
            razorpay_payment_id: response.razorpay_payment_id,
            razorpay_order_id:   response.razorpay_order_id,
            razorpay_signature:  response.razorpay_signature,
          });
          clearCart();
          toast.success('Payment verified! Order confirmed. 🎉');
          fetchOrderAndStatus();
        } catch (err) {
          toast.error(err.response?.data?.message || 'Payment verification failed.');
          fetchOrderAndStatus();
        } finally {
          setRetrying(false);
        }
      },
      modal: {
        ondismiss: () => {
          toast('Payment cancelled.', { icon: 'ℹ️' });
          setRetrying(false);
        },
      },
    };
    const rzp = new window.Razorpay(options);
    rzp.on('payment.failed', async (resp) => {
      const reason = resp?.error?.description || 'Payment failed';
      await paymentAPI.markFailed({
        razorpay_order_id:   rzpOrder.razorpay_order_id,
        razorpay_payment_id: resp?.error?.metadata?.payment_id || '',
        reason,
      }).catch(() => {});
      toast.error(`Payment failed: ${reason}`);
      setRetrying(false);
      fetchOrderAndStatus();
    });
    rzp.open();
  };

  if (loading) {
    return (
      <div style={{ minHeight: '80vh', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: '16px' }}>
        <div style={{
          width: '44px', height: '44px', border: '3px solid #e5e7eb',
          borderTop: '3px solid #1B4332', borderRadius: '50%',
          animation: 'spin 0.8s linear infinite',
        }} />
        <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
        <p style={{ color: '#9ca3af', fontSize: '0.9rem' }}>Loading your order…</p>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ minHeight: '80vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '40px 20px' }}>
        <div style={{ textAlign: 'center', maxWidth: '480px' }}>
          <div style={{ fontSize: '3rem', marginBottom: '16px' }}>⚠️</div>
          <h2 style={{ fontFamily: 'Georgia,serif', fontWeight: 400, marginBottom: '10px', color: '#374151' }}>Something went wrong</h2>
          <p style={{ color: '#6b7280', fontSize: '0.9rem', marginBottom: '24px' }}>{error}</p>
          <Link to="/account/orders" style={{ padding: '11px 24px', background: '#1B4332', color: '#fff', borderRadius: '4px', fontSize: '0.85rem', textDecoration: 'none' }}>
            View My Orders
          </Link>
        </div>
      </div>
    );
  }

  const addr = order?.shipping_address ?? {};
  const items = order?.items ?? [];
  const effectivePaymentStatus = paymentInfo?.payment_status ?? order?.payment_status ?? 'pending';
  const isOnlinePendingOrFailed =
    order?.payment_method &&
    order.payment_method !== 'cod' &&
    effectivePaymentStatus !== 'paid';

  return (
    <div style={{ minHeight: '80vh', padding: '40px 20px' }}>
      <div style={{ maxWidth: '680px', margin: '0 auto' }}>

        {/* ── Header ── */}
        <div style={{ textAlign: 'center', marginBottom: '32px' }}>
          <div style={{
            width: '80px', height: '80px', borderRadius: '50%',
            background: effectivePaymentStatus === 'failed' ? '#fef2f2' : isOnlinePendingOrFailed ? '#fefce8' : '#f0fdf4',
            border: `2px solid ${effectivePaymentStatus === 'failed' ? '#fecaca' : isOnlinePendingOrFailed ? '#fde68a' : '#bbf7d0'}`,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: '2.5rem', margin: '0 auto 20px',
          }}>
            {effectivePaymentStatus === 'failed' ? '❌' : isOnlinePendingOrFailed ? '⏳' : '✅'}
          </div>
          <h1 style={{ fontFamily: 'Georgia,serif', fontSize: '2rem', fontWeight: 400, margin: '0 0 8px' }}>
            {effectivePaymentStatus === 'failed'
              ? 'Payment Failed'
              : isOnlinePendingOrFailed
                ? 'Payment Pending'
                : 'Order Confirmed!'}
          </h1>
          <p style={{ color: '#6b7280', fontSize: '0.9rem', margin: '0 0 16px' }}>
            {effectivePaymentStatus === 'failed'
              ? 'Your payment could not be completed. You can retry payment below.'
              : isOnlinePendingOrFailed
                ? 'Your order is saved. Complete your payment to confirm your order.'
                : 'Thank you! Your order has been placed successfully.'}
          </p>

          {isOnlinePendingOrFailed && order?.status !== 'cancelled' && (
            <div style={{ marginBottom: '16px' }}>
              <button
                onClick={handleRetryPayment}
                disabled={retrying}
                style={{
                  padding: '12px 28px',
                  background: retrying ? '#4a7c63' : '#1B4332',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '6px',
                  fontSize: '0.9rem',
                  fontWeight: 600,
                  cursor: retrying ? 'not-allowed' : 'pointer',
                }}
              >
                {retrying ? '⏳ Opening Razorpay...' : `💳 Pay Now · ${formatCurrency(order?.total)}`}
              </button>
            </div>
          )}

          {/* Order number box */}
          <div style={{ display: 'inline-block', background: '#f9fafb', border: '1px solid #f0ece4', borderRadius: '8px', padding: '12px 24px', marginBottom: '8px' }}>
            <div style={{ fontSize: '0.68rem', color: '#9ca3af', letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: '4px' }}>Order Number</div>
            <div style={{ fontFamily: 'monospace', fontSize: '1.2rem', fontWeight: 700, color: '#1B4332' }}>
              {order?.order_number ?? number}
            </div>
          </div>

          <div style={{ marginTop: '10px', fontSize: '0.82rem', color: '#6b7280' }}>
            🚚 Estimated delivery: <strong>5–7 business days</strong>
          </div>
        </div>

        {/* ── Order Items ── */}
        <div style={card}>
          <div style={sectionHeading}>Order Items</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {items.map((item, idx) => (
              <div key={idx} style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
                {/* Thumbnail */}
                <div style={{
                  width: '62px', height: '72px', borderRadius: '6px', flexShrink: 0,
                  background: '#f9fafb', border: '1px solid #f0ece4',
                  overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: '1.6rem',
                }}>
                  {item.thumbnail
                    ? <img src={getImageUrl(null, item.thumbnail)} alt={item.product_name} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                    : '🏷️'}
                </div>

                {/* Info */}
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', color: '#111827', marginBottom: '2px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {item.product_name}
                  </div>
                  {item.variant_info && (
                    <div style={{ fontSize: '0.78rem', color: '#9ca3af', marginBottom: '4px' }}>{item.variant_info}</div>
                  )}
                  <div style={{ fontSize: '0.82rem', color: '#6b7280' }}>
                    {item.quantity} × {formatCurrency(item.price)}
                  </div>
                </div>

                {/* Total */}
                <div style={{ fontWeight: 600, fontSize: '0.9rem', color: '#1B4332', whiteSpace: 'nowrap' }}>
                  {formatCurrency(item.total)}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* ── Order Summary ── */}
        <div style={card}>
          <div style={sectionHeading}>Order Summary</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '0.88rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: '#6b7280' }}>
              <span>Subtotal</span>
              <span>{formatCurrency(order?.subtotal)}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: '#6b7280' }}>
              <span>Shipping</span>
              <span style={Number(order?.shipping_cost) === 0 ? { color: '#15803d', fontWeight: 500 } : {}}>
                {Number(order?.shipping_cost) === 0 ? 'FREE' : formatCurrency(order?.shipping_cost)}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: '#6b7280' }}>
              <span>GST</span>
              <span>{formatCurrency(order?.tax)}</span>
            </div>
            <div style={{ height: '1px', background: '#f0ece4', margin: '4px 0' }} />
            <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700, fontSize: '1rem', color: '#111827' }}>
              <span>Total</span>
              <span style={{ color: '#1B4332' }}>{formatCurrency(order?.total)}</span>
            </div>
          </div>
        </div>

        {/* ── Delivery Address + Payment ── (side by side on wide screens, stacked on narrow) */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '16px', marginBottom: '16px' }}>

          {/* Delivery Address */}
          <div style={{ ...card, marginBottom: 0 }}>
            <div style={sectionHeading}>Delivery Address</div>
            <div style={{ fontSize: '0.88rem', color: '#374151', lineHeight: 1.7 }}>
              <div style={{ fontWeight: 600, color: '#111827' }}>{addr.full_name}</div>
              <div>{addr.phone}</div>
              <div>{addr.address_line1}</div>
              {addr.address_line2 && <div>{addr.address_line2}</div>}
              <div>{[addr.city, addr.state, addr.pincode].filter(Boolean).join(', ')}</div>
            </div>
          </div>

          {/* Payment */}
          <div style={{ ...card, marginBottom: 0 }}>
            <div style={sectionHeading}>Payment</div>
            <div style={{ fontSize: '0.88rem', color: '#374151', lineHeight: 1.9 }}>
              <div style={{ marginBottom: '8px' }}>
                <span style={{ color: '#9ca3af', fontSize: '0.75rem', display: 'block', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Method</span>
                <span style={{ fontWeight: 500 }}>{paymentLabel(order?.payment_method)}</span>
              </div>
              <div>
                <span style={{ color: '#9ca3af', fontSize: '0.75rem', display: 'block', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '4px' }}>Status</span>
                <PaymentStatusBadge status={effectivePaymentStatus} />
              </div>
            </div>
          </div>
        </div>

        {/* ── CTA Buttons ── */}
        <div style={{ display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap', marginTop: '8px' }}>
          <Link
            to={`/account/orders/${order?.order_number ?? number}`}
            style={{ padding: '12px 28px', background: '#1B4332', color: '#fff', borderRadius: '4px', fontSize: '0.85rem', fontWeight: 500, textDecoration: 'none' }}
          >
            Track Order →
          </Link>
          <Link
            to="/shop"
            style={{ padding: '12px 28px', border: '1.5px solid #e5e7eb', color: '#374151', borderRadius: '4px', fontSize: '0.85rem', textDecoration: 'none', background: '#fff' }}
          >
            Continue Shopping
          </Link>
        </div>

      </div>
    </div>
  );
}
