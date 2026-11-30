import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { profileAPI, orderAPI, paymentAPI, youpiAPI } from '../services/api';
import { useCartStore } from '../context/cartStore';
import { useAuthStore } from '../context/authStore';
import toast from 'react-hot-toast';

const RAZORPAY_KEY = import.meta.env.VITE_RAZORPAY_KEY || 'rzp_test_RuNrgdCHsyUsJ8';
const ADDR_EMPTY = { full_name:'', phone:'', address_line1:'', address_line2:'', city:'', state:'', pincode:'', is_default:false };
const inp = { width:'100%', padding:'9px 12px', border:'1.5px solid #e5e7eb', borderRadius:'8px', fontSize:'0.85rem', outline:'none', fontFamily:'inherit', boxSizing:'border-box' };
const lbl = { fontSize:'0.78rem', fontWeight:500, color:'#374151', display:'block', marginBottom:'5px' };

function loadRazorpayScript() {
  return new Promise(resolve => {
    if (document.getElementById('razorpay-script')) { resolve(true); return; }
    const s = document.createElement('script');
    s.id = 'razorpay-script';
    s.src = 'https://checkout.razorpay.com/v1/checkout.js';
    s.onload  = () => resolve(true);
    s.onerror = () => resolve(false);
    document.body.appendChild(s);
  });
}

export default function Checkout() {
  const { items, total: totalFn, clearCart } = useCartStore();
  const total = totalFn();
  const user = useAuthStore(s => s.user);

  const [addresses,    setAddresses]    = useState([]);
  const [selAddr,      setSelAddr]      = useState(null);
  const [payment,      setPayment]      = useState('cod');
  const [step,         setStep]         = useState(1);
  const [placing,      setPlacing]      = useState(false);
  const [showAddrForm, setShowAddrForm] = useState(false);
  const [addrForm,     setAddrForm]     = useState(ADDR_EMPTY);
  const [savingAddr,   setSavingAddr]   = useState(false);

  // YouPI in-page modal state
  const [youpiModal,   setYoupiModal]   = useState(null);  // null | 'otp' | 'qr' | 'utr'
  const [youpiOrder,   setYoupiOrder]   = useState(null);
  const [youpiSession, setYoupiSession] = useState(null);
  const [youpiOtp,     setYoupiOtp]     = useState('');
  const [youpiUtr,     setYoupiUtr]     = useState('');
  const [youpiQrUrl,   setYoupiQrUrl]   = useState('');
  const [otpCooldown,  setOtpCooldown]  = useState(0);
  const [youpiLoading, setYoupiLoading] = useState(false);

  const navigate = useNavigate();

  const loadAddresses = () => {
    profileAPI.getAddresses().then(r => {
      const raw = r.data.data?.data ?? r.data.data ?? [];
      const addrs = Array.isArray(raw) ? raw : [];
      setAddresses(addrs);
      const def = addrs.find(a => a.is_default) || addrs[0];
      if (def) setSelAddr(def.id);
    }).catch(() => toast.error('Failed to load addresses'));
  };

  useEffect(() => { loadAddresses(); }, []);

  /* ── Save new address inline ── */
  const handleSaveAddress = async () => {
    const { full_name, phone, address_line1, city, state, pincode } = addrForm;
    if (!full_name || !phone || !address_line1 || !city || !state || !pincode) {
      toast.error('Please fill all required fields'); return;
    }
    setSavingAddr(true);
    try {
      await profileAPI.addAddress(addrForm);
      toast.success('Address saved!');
      setShowAddrForm(false);
      setAddrForm(ADDR_EMPTY);
      loadAddresses();
    } catch (err) {
      const errors = err.response?.data?.errors;
      if (errors) Object.values(errors).forEach(e => toast.error(Array.isArray(e) ? e[0] : e));
      else toast.error(err.response?.data?.message || 'Failed to save address');
    } finally {
      setSavingAddr(false);
    }
  };

  const setF = (k) => (e) => setAddrForm(f => ({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }));

  const shipping   = total >= 1000 ? 0 : 80;
  const gst        = Math.round(total * 0.18 * 100) / 100;
  const grandTotal = total + shipping + gst;

  /* ── Place order ── */
  const handlePlaceOrder = async () => {
    if (!selAddr) { toast.error('Select a delivery address'); return; }
    if (!items.length) { toast.error('Your cart is empty'); return; }
    if (payment === 'youpi') {
      await handleYoupiFlow();
    } else if (['upi', 'online', 'razorpay'].includes(payment)) {
      await handleRazorpayFlow();
    } else {
      await placeCodOrder();
    }
  };

  /* ── COD ── */
  const placeCodOrder = async () => {
    setPlacing(true);
    try {
      const res = await orderAPI.place({
        items: items.map(i => ({ product_id: i.product.id, variant_id: i.variant?.id || null, quantity: i.quantity })),
        payment_method: payment,
        shipping_address_id: selAddr,
      });
      clearCart();
      toast.success('Order placed successfully! 🎉');
      const placed = res.data.data?.data ?? res.data.data;
      navigate(`/order-success/${placed.order_number}`);
    } catch (err) {
      const errors = err.response?.data?.errors;
      if (errors) Object.values(errors).forEach(e => toast.error(Array.isArray(e) ? e[0] : e));
      else toast.error(err.response?.data?.message || 'Failed to place order');
    } finally {
      setPlacing(false);
    }
  };

  /* ── Razorpay ── */
  const handleRazorpayFlow = async () => {
    setPlacing(true);
    const loaded = await loadRazorpayScript();
    if (!loaded) { toast.error('Razorpay failed to load.'); setPlacing(false); return; }

    let order;
    try {
      const res = await orderAPI.place({
        items: items.map(i => ({ product_id: i.product.id, variant_id: i.variant?.id || null, quantity: i.quantity })),
        payment_method: payment,
        shipping_address_id: selAddr,
      });
      order = res.data.data?.data ?? res.data.data;
    } catch (err) {
      const errors = err.response?.data?.errors;
      if (errors) Object.values(errors).forEach(e => toast.error(Array.isArray(e) ? e[0] : e));
      else toast.error(err.response?.data?.message || 'Failed to create order');
      setPlacing(false); return;
    }

    let rzpOrder;
    try {
      const rzpRes = await paymentAPI.createOrder({ order_id: order.id, amount: order.total });
      rzpOrder = rzpRes.data.data;
    } catch {
      toast.error('Payment gateway error. Please try again.');
      setPlacing(false); return;
    }

    const addr = addresses.find(a => a.id === selAddr);
    const options = {
      key:         RAZORPAY_KEY,
      amount:      rzpOrder.amount,
      currency:    rzpOrder.currency || 'INR',
      name:        'KhadiCraft by Goldy',
      description: `Order ${order.order_number}`,
      order_id:    rzpOrder.razorpay_order_id,
      prefill:     { name: addr?.full_name || '', contact: addr?.phone || '' },
      theme:       { color: '#1B4332' },
      method: payment === 'upi' ? { upi: true, card: false, netbanking: false, wallet: false } : undefined,
      handler: async (response) => {
        try {
          await paymentAPI.verify({
            razorpay_payment_id: response.razorpay_payment_id,
            razorpay_order_id:   response.razorpay_order_id,
            razorpay_signature:  response.razorpay_signature,
            order_id:            order.id,
          });
          clearCart();
          toast.success('Payment successful! 🎉');
          navigate(`/order-success/${order.order_number}`);
        } catch { toast.error('Payment verification failed. Contact support.'); }
        setPlacing(false);
      },
      modal: {
        ondismiss: () => {
          toast('Payment cancelled. Your order is saved — pay later from My Orders.', { icon: 'ℹ️' });
          setPlacing(false);
          navigate(`/order-success/${order.order_number}`);
        }
      }
    };
    const rzp = new window.Razorpay(options);
    rzp.on('payment.failed', () => { toast.error('Payment failed.'); setPlacing(false); });
    rzp.open();
  };

  /* ── YouPI-PG — in-page Email OTP → QR → UTR flow ── */
  const _startOtpCooldown = () => {
    setOtpCooldown(60);
    const cd = setInterval(() => setOtpCooldown(s => {
      if (s <= 1) { clearInterval(cd); return 0; }
      return s - 1;
    }), 1000);
  };

  const handleYoupiFlow = async () => {
    setPlacing(true);

    // 1. Place the order
    let order;
    try {
      const res = await orderAPI.place({
        items: items.map(i => ({ product_id: i.product.id, variant_id: i.variant?.id || null, quantity: i.quantity })),
        payment_method: 'youpi_upi',
        shipping_address_id: selAddr,
      });
      order = res.data.data?.data ?? res.data.data;
    } catch (err) {
      const errors = err.response?.data?.errors;
      if (errors) Object.values(errors).forEach(e => toast.error(Array.isArray(e) ? e[0] : e));
      else toast.error(err.response?.data?.message || 'Failed to create order');
      setPlacing(false); return;
    }

    // 2. Create YouPI session (server-to-server — API key never reaches browser)
    let session;
    try {
      const sessRes = await youpiAPI.createSession({ order_id: order.id });
      const sd = sessRes.data.data?.data ?? sessRes.data.data ?? sessRes.data;
      session = { checkout_url: sd?.checkout_url, session_id: sd?.session_id, order_number: order.order_number };
    } catch (err) {
      const msg = err.response?.data?.message || 'UPI gateway error. Please try Cash on Delivery.';
      toast.error(msg);
      setPlacing(false); return;
    }

    // 3. Send checkout OTP via Brevo
    try {
      await youpiAPI.sendCheckoutOtp();
    } catch (err) {
      const msg = err.response?.data?.message || 'Could not send OTP. Try again.';
      toast.error(msg);
      setPlacing(false); return;
    }

    setYoupiOrder(order);
    setYoupiSession(session);
    setYoupiModal('otp');
    _startOtpCooldown();
    setPlacing(false);
  };

  const handleResendCheckoutOtp = async () => {
    if (otpCooldown > 0) return;
    setYoupiLoading(true);
    try {
      await youpiAPI.sendCheckoutOtp();
      toast.success('New OTP sent to your email!');
      _startOtpCooldown();
    } catch (err) {
      toast.error(err.response?.data?.message || 'Failed to resend OTP.');
    } finally {
      setYoupiLoading(false);
    }
  };

  const handleVerifyCheckoutOtp = async () => {
    if (!youpiOtp || youpiOtp.length !== 6) { toast.error('Enter the 6-digit OTP.'); return; }
    setYoupiLoading(true);
    try {
      await youpiAPI.verifyCheckoutOtp({ otp: youpiOtp });
      // Load QR SVG from backend proxy
      if (youpiSession?.session_id) {
        try {
          const qrRes = await youpiAPI.getQr(youpiSession.session_id);
          const blob = new Blob([qrRes.data], { type: 'image/svg+xml' });
          const url = URL.createObjectURL(blob);
          setYoupiQrUrl(url);
        } catch { /* non-fatal — QR may not be ready yet */ }
      }
      setYoupiOtp('');
      setYoupiModal('qr');
    } catch (err) {
      toast.error(err.response?.data?.message || 'Invalid OTP. Try again.');
    } finally {
      setYoupiLoading(false);
    }
  };

  const handleSubmitUtr = async () => {
    if (!youpiUtr.trim()) { toast.error('Enter your UPI transaction reference (UTR).'); return; }
    setYoupiLoading(true);
    try {
      await youpiAPI.submitUtr({ order_number: youpiOrder.order_number, utr: youpiUtr.trim() });
      clearCart();
      if (youpiQrUrl) URL.revokeObjectURL(youpiQrUrl);
      setYoupiModal(null);
      toast.success("Payment submitted! We'll confirm once verified.", { duration: 5000 });
      navigate(`/order-pending/${youpiOrder.order_number}${youpiSession?.session_id ? `?sid=${youpiSession.session_id}` : ''}`);
    } catch (err) {
      toast.error(err.response?.data?.message || 'Failed to submit UTR.');
    } finally {
      setYoupiLoading(false);
    }
  };

  const handleCloseYoupiModal = () => {
    if (youpiQrUrl) URL.revokeObjectURL(youpiQrUrl);
    setYoupiModal(null);
    setYoupiOtp('');
    setYoupiUtr('');
    setYoupiQrUrl('');
    if (youpiOrder) {
      navigate(`/order-pending/${youpiOrder.order_number}${youpiSession?.session_id ? `?sid=${youpiSession.session_id}` : ''}`);
    }
  };

  const selAddress = addresses.find(a => a.id === selAddr);

  return (
    <div style={{ padding:'40px 8%', maxWidth:'1100px', margin:'0 auto' }}>
      <h1 style={{ fontFamily:'Georgia,serif', fontSize:'1.8rem', marginBottom:'8px', fontWeight:400 }}>Checkout</h1>

      {/* Steps */}
      <div style={{ display:'flex', marginBottom:'32px' }}>
        {['Delivery Address','Payment','Review & Place'].map((s,i) => (
          <div key={s} style={{ flex:1, display:'flex', alignItems:'center' }}>
            <div style={{ display:'flex', alignItems:'center', gap:'8px', opacity:step < i+1 ? 0.4 : 1, cursor:step > i+1 ? 'pointer' : 'default' }}
              onClick={() => step > i+1 && setStep(i+1)}>
              <div style={{ width:'28px', height:'28px', borderRadius:'50%', background:step >= i+1 ? '#1B4332' : '#e5e7eb', color:step >= i+1 ? '#fff' : '#6b7280', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'0.78rem', fontWeight:600, flexShrink:0 }}>
                {step > i+1 ? '✓' : i+1}
              </div>
              <span style={{ fontSize:'0.82rem', fontWeight:step === i+1 ? 600 : 400 }}>{s}</span>
            </div>
            {i < 2 && <div style={{ flex:1, height:'1px', background:'#e5e7eb', margin:'0 10px' }}/>}
          </div>
        ))}
      </div>

      <div style={{ display:'grid', gridTemplateColumns:'1fr 320px', gap:'32px', alignItems:'start' }}>
        <div>
          {/* STEP 1 — Address */}
          {step === 1 && (
            <div style={{ background:'#fff', borderRadius:'10px', padding:'24px', border:'1px solid #f0ece4' }}>
              <h3 style={{ fontFamily:'Georgia,serif', fontSize:'1.1rem', marginBottom:'20px' }}>Select Delivery Address</h3>
              <div style={{ display:'grid', gap:'12px', marginBottom:'20px' }}>
                {addresses.map(addr => (
                  <label key={addr.id} style={{ display:'flex', gap:'12px', padding:'14px', border:`2px solid ${selAddr===addr.id?'#1B4332':'#e5e7eb'}`, borderRadius:'8px', cursor:'pointer', background:selAddr===addr.id?'#f0fdf4':'#fff', transition:'all .2s' }}>
                    <input type="radio" name="address" checked={selAddr===addr.id} onChange={() => setSelAddr(addr.id)} style={{ marginTop:'2px', accentColor:'#1B4332' }}/>
                    <div>
                      <div style={{ fontWeight:600, fontSize:'0.88rem', marginBottom:'3px' }}>{addr.full_name} · {addr.phone}</div>
                      <div style={{ fontSize:'0.82rem', color:'#6b7280', lineHeight:1.5 }}>
                        {addr.address_line1}{addr.address_line2 ? ', '+addr.address_line2 : ''}, {addr.city}, {addr.state} — {addr.pincode}
                      </div>
                      {addr.is_default && <span style={{ fontSize:'0.68rem', background:'#dcfce7', color:'#166534', padding:'2px 7px', borderRadius:'4px', marginTop:'4px', display:'inline-block' }}>Default</span>}
                    </div>
                  </label>
                ))}

                <button type="button" onClick={() => setShowAddrForm(v => !v)}
                  style={{ display:'block', width:'100%', padding:'12px', border:'1px dashed #d1d5db', borderRadius:'8px', textAlign:'center', color:'#1B4332', fontSize:'0.83rem', fontWeight:500, background:'#fff', cursor:'pointer' }}>
                  {showAddrForm ? '✕ Cancel' : '+ Add New Address'}
                </button>

                {showAddrForm && (
                  <div style={{ border:'1.5px solid #1B4332', borderRadius:'10px', padding:'20px', background:'#f9fdfb', display:'grid', gap:'12px' }}>
                    <div style={{ fontFamily:'Georgia,serif', fontSize:'0.95rem', fontWeight:600, color:'#1B4332', marginBottom:'4px' }}>New Address</div>
                    <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'10px' }}>
                      <div><label style={lbl}>Full Name *</label><input style={inp} placeholder="Recipient name" value={addrForm.full_name} onChange={setF('full_name')} /></div>
                      <div><label style={lbl}>Phone *</label><input style={inp} type="tel" placeholder="10-digit number" value={addrForm.phone} onChange={setF('phone')} /></div>
                    </div>
                    <div><label style={lbl}>Address Line 1 *</label><input style={inp} placeholder="House / Flat No., Street, Colony" value={addrForm.address_line1} onChange={setF('address_line1')} /></div>
                    <div><label style={lbl}>Address Line 2 (Optional)</label><input style={inp} placeholder="Landmark, Near…" value={addrForm.address_line2} onChange={setF('address_line2')} /></div>
                    <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr 1fr', gap:'10px' }}>
                      <div><label style={lbl}>City *</label><input style={inp} placeholder="City" value={addrForm.city} onChange={setF('city')} /></div>
                      <div><label style={lbl}>State *</label><input style={inp} placeholder="State" value={addrForm.state} onChange={setF('state')} /></div>
                      <div><label style={lbl}>Pincode *</label><input style={inp} placeholder="6 digits" maxLength={6} value={addrForm.pincode} onChange={setF('pincode')} /></div>
                    </div>
                    <label style={{ display:'flex', alignItems:'center', gap:'8px', cursor:'pointer', fontSize:'0.82rem' }}>
                      <input type="checkbox" checked={addrForm.is_default} onChange={setF('is_default')} style={{ accentColor:'#1B4332', width:'15px', height:'15px' }} />
                      Set as default address
                    </label>
                    <button onClick={handleSaveAddress} disabled={savingAddr}
                      style={{ padding:'11px', background:savingAddr?'#4a7c63':'#1B4332', color:'#fff', border:'none', borderRadius:'6px', fontSize:'0.85rem', fontWeight:600, cursor:savingAddr?'not-allowed':'pointer' }}>
                      {savingAddr ? 'Saving…' : '✓ Save Address'}
                    </button>
                  </div>
                )}
              </div>

              {addresses.length === 0 && !showAddrForm && (
                <div style={{ textAlign:'center', padding:'12px 0 4px', color:'#9ca3af', fontSize:'0.83rem' }}>
                  No addresses saved yet. Click <strong>"+ Add New Address"</strong> above.
                </div>
              )}

              <button onClick={() => selAddr && setStep(2)} disabled={!selAddr}
                style={{ marginTop:'8px', padding:'12px 28px', background:selAddr?'#1B4332':'#e5e7eb', color:selAddr?'#fff':'#9ca3af', border:'none', borderRadius:'6px', fontSize:'0.85rem', cursor:selAddr?'pointer':'not-allowed', fontWeight:500 }}>
                Continue to Payment →
              </button>
            </div>
          )}

          {/* STEP 2 — Payment */}
          {step === 2 && (
            <div style={{ background:'#fff', borderRadius:'10px', padding:'24px', border:'1px solid #f0ece4' }}>
              <h3 style={{ fontFamily:'Georgia,serif', fontSize:'1.1rem', marginBottom:'20px' }}>Select Payment Method</h3>
              <div style={{ display:'grid', gap:'12px', marginBottom:'24px' }}>
                {[
                  { key:'cod',    label:'Cash on Delivery',       desc:'Pay when your order arrives',                           icon:'💵', badge:null,       badgeColor:null },
                  { key:'youpi',  label:'UPI — Direct (No fees)', desc:'Scan QR with any UPI app · No transaction charges',      icon:'🏦', badge:'0% FEE',   badgeColor:'#f59e0b' },
                  { key:'upi',    label:'UPI via Razorpay',       desc:'PhonePe, GPay, Paytm, BHIM · Instant',                  icon:'📱', badge:'POPULAR',  badgeColor:'#059669' },
                  { key:'online', label:'Card / Net Banking',     desc:'Debit, Credit card, Net Banking via Razorpay',          icon:'💳', badge:'SECURE',   badgeColor:'#2563eb' },
                ].map(opt => (
                  <label key={opt.key} style={{ display:'flex', gap:'14px', padding:'16px', border:`2px solid ${payment===opt.key?'#1B4332':'#e5e7eb'}`, borderRadius:'8px', cursor:'pointer', background:payment===opt.key?'#f0fdf4':'#fff', transition:'all .2s', alignItems:'center' }}>
                    <input type="radio" name="payment" value={opt.key} checked={payment===opt.key} onChange={() => setPayment(opt.key)} style={{ accentColor:'#1B4332' }}/>
                    <span style={{ fontSize:'1.5rem' }}>{opt.icon}</span>
                    <div style={{ flex:1 }}>
                      <div style={{ fontWeight:500, fontSize:'0.88rem', display:'flex', alignItems:'center', gap:'8px' }}>
                        {opt.label}
                        {opt.badge && (
                          <span style={{ fontSize:'0.6rem', background: opt.badgeColor === '#f59e0b' ? '#fef3c7' : opt.badgeColor === '#059669' ? '#dcfce7' : '#dbeafe', color: opt.badgeColor, padding:'2px 6px', borderRadius:'4px', fontWeight:700, letterSpacing:'0.5px' }}>
                            {opt.badge}
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize:'0.75rem', color:'#6b7280', marginTop:'2px' }}>{opt.desc}</div>
                    </div>
                    {opt.key === 'youpi' && (
                      <div style={{ fontSize:'0.65rem', color:'#b45309' }}>🏦 KhadiCraft Pay</div>
                    )}
                    {['upi','online'].includes(opt.key) && (
                      <div style={{ fontSize:'0.65rem', color:'#059669' }}>🔒 Razorpay</div>
                    )}
                  </label>
                ))}
              </div>

              {payment === 'youpi' && (
                <div style={{ background:'#fffbeb', border:'1px solid #fde68a', borderRadius:'8px', padding:'12px 14px', fontSize:'0.8rem', color:'#92400e', marginBottom:'16px' }}>
                  <strong>🏦 Direct UPI — No gateway fees.</strong> You'll scan a QR code and enter your UPI transaction ID.
                  An admin verifies your payment against the actual bank account before your order is confirmed.
                  Your order will show as <em>"Pending Verification"</em> until then (usually within a few hours).
                </div>
              )}
              {['upi','online'].includes(payment) && (
                <div style={{ background:'#f0fdf4', border:'1px solid #bbf7d0', borderRadius:'8px', padding:'12px 14px', fontSize:'0.8rem', color:'#166534', marginBottom:'16px' }}>
                  🔒 <strong>Secured by Razorpay.</strong> Your payment is encrypted and processed safely.
                </div>
              )}

              <div style={{ display:'flex', gap:'10px' }}>
                <button onClick={() => setStep(1)} style={{ padding:'12px 20px', border:'1px solid #e5e7eb', background:'#fff', borderRadius:'6px', cursor:'pointer', fontSize:'0.85rem' }}>← Back</button>
                <button onClick={() => setStep(3)} style={{ padding:'12px 28px', background:'#1B4332', color:'#fff', border:'none', borderRadius:'6px', fontSize:'0.85rem', cursor:'pointer', fontWeight:500 }}>
                  Review Order →
                </button>
              </div>
            </div>
          )}

          {/* STEP 3 — Review */}
          {step === 3 && (
            <div style={{ background:'#fff', borderRadius:'10px', padding:'24px', border:'1px solid #f0ece4' }}>
              <h3 style={{ fontFamily:'Georgia,serif', fontSize:'1.1rem', marginBottom:'20px' }}>Review Your Order</h3>

              <div style={{ marginBottom:'20px', padding:'14px', background:'#f9fafb', borderRadius:'8px', display:'grid', gap:'4px' }}>
                <div style={{ fontSize:'0.7rem', color:'#9ca3af', textTransform:'uppercase', letterSpacing:'0.5px', marginBottom:'4px' }}>Delivering to</div>
                <div style={{ fontSize:'0.88rem', fontWeight:600 }}>{selAddress?.full_name} · {selAddress?.phone}</div>
                <div style={{ fontSize:'0.8rem', color:'#6b7280' }}>{selAddress?.address_line1}, {selAddress?.city}, {selAddress?.state} — {selAddress?.pincode}</div>
                <div style={{ fontSize:'0.8rem', color:'#374151', marginTop:'4px' }}>
                  Payment: <strong>
                    {payment === 'youpi'  ? 'UPI Direct — KhadiCraft Pay (No fees)' :
                     payment === 'upi'    ? 'UPI / QR (Razorpay)' :
                     payment === 'online' ? 'Card / Net Banking (Razorpay)' :
                                           'Cash on Delivery'}
                  </strong>
                </div>
              </div>

              <div style={{ display:'flex', flexDirection:'column', gap:'10px', marginBottom:'20px' }}>
                {items.map(item => (
                  <div key={item.key} style={{ display:'flex', gap:'12px', alignItems:'center', padding:'10px', background:'#f9fafb', borderRadius:'6px' }}>
                    <div style={{ width:'44px', height:'44px', background:'#f7f2ea', borderRadius:'6px', flexShrink:0, overflow:'hidden', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'1.1rem' }}>
                      {(item.product.thumbnail_url || item.product.thumbnail)
                        ? <img src={item.product.thumbnail_url || `http://localhost:8000/media/${item.product.thumbnail}`} style={{ width:'100%', height:'100%', objectFit:'cover' }} alt="" />
                        : '🏷️'}
                    </div>
                    <div style={{ flex:1 }}>
                      <div style={{ fontSize:'0.85rem', fontWeight:500 }}>{item.product.name}</div>
                      {item.variant && <div style={{ fontSize:'0.72rem', color:'#9ca3af' }}>{item.variant.size} · {item.variant.color}</div>}
                      <div style={{ fontSize:'0.75rem', color:'#9ca3af' }}>Qty: {item.quantity}</div>
                    </div>
                    <div style={{ fontWeight:600, fontSize:'0.9rem' }}>₹{(item.price * item.quantity).toLocaleString()}</div>
                  </div>
                ))}
              </div>

              {payment === 'youpi' && (
                <div style={{ background:'#fffbeb', border:'1px solid #fde68a', borderRadius:'8px', padding:'10px 14px', fontSize:'0.78rem', color:'#92400e', marginBottom:'14px' }}>
                  ℹ️ Your order will be held as <strong>"Pending Verification"</strong> until your UPI payment is confirmed by our team.
                </div>
              )}

              <div style={{ display:'flex', gap:'10px' }}>
                <button onClick={() => setStep(2)} style={{ padding:'12px 20px', border:'1px solid #e5e7eb', background:'#fff', borderRadius:'6px', cursor:'pointer', fontSize:'0.85rem' }}>← Back</button>
                <button onClick={handlePlaceOrder} disabled={placing}
                  style={{ flex:1, padding:'13px', background:placing?'#4a7c63':'#1B4332', color:'#fff', border:'none', borderRadius:'6px', fontSize:'0.9rem', cursor:placing?'not-allowed':'pointer', fontWeight:600, transition:'all .2s' }}>
                  {placing ? '⏳ Processing...' :
                   payment === 'youpi'  ? `🏦 Pay ₹${grandTotal.toLocaleString()} via UPI (Direct)` :
                   ['upi','online'].includes(payment) ? `💳 Pay ₹${grandTotal.toLocaleString()} via Razorpay` :
                   `✅ Place Order · ₹${grandTotal.toLocaleString()}`}
                </button>
              </div>
              {payment === 'youpi' && !placing && (
                <p style={{ textAlign:'center', fontSize:'0.72rem', color:'#9ca3af', marginTop:'10px' }}>
                  🏦 You'll scan a UPI QR — no gateway fees charged
                </p>
              )}
              {['upi','online'].includes(payment) && !placing && (
                <p style={{ textAlign:'center', fontSize:'0.72rem', color:'#9ca3af', marginTop:'10px' }}>
                  🔒 You'll be redirected to Razorpay's secure payment page
                </p>
              )}
            </div>
          )}
        </div>

        {/* Summary Sidebar */}        <div style={{ background:'#fff', borderRadius:'10px', padding:'20px', border:'1px solid #f0ece4', position:'sticky', top:'80px' }}>
          <h4 style={{ fontFamily:'Georgia,serif', fontSize:'1rem', marginBottom:'16px' }}>Order Summary</h4>
          {items.slice(0,3).map(item => (
            <div key={item.key} style={{ display:'flex', justifyContent:'space-between', fontSize:'0.8rem', color:'#6b7280', marginBottom:'6px' }}>
              <span style={{ maxWidth:'160px', overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{item.product.name} ×{item.quantity}</span>
              <span>₹{(item.price * item.quantity).toLocaleString()}</span>
            </div>
          ))}
          {items.length > 3 && <div style={{ fontSize:'0.75rem', color:'#9ca3af', marginBottom:'8px' }}>+{items.length-3} more items</div>}
          <div style={{ borderTop:'1px solid #f0ece4', paddingTop:'12px', marginTop:'8px', display:'grid', gap:'7px' }}>
            {[['Subtotal', `₹${total.toLocaleString()}`], ['Shipping', shipping===0?'FREE 🎉':'₹'+shipping], ['GST (18%)', `₹${gst}`]].map(([l,v]) => (
              <div key={l} style={{ display:'flex', justifyContent:'space-between', fontSize:'0.82rem', color:'#6b7280' }}><span>{l}</span><span>{v}</span></div>
            ))}
            <div style={{ display:'flex', justifyContent:'space-between', fontWeight:700, fontSize:'1rem', marginTop:'6px', paddingTop:'8px', borderTop:'1px solid #f0ece4', color:'#1B4332' }}>
              <span>Total</span><span>₹{grandTotal.toLocaleString()}</span>
            </div>
          </div>
          {shipping === 0 && <div style={{ marginTop:'10px', fontSize:'0.72rem', color:'#059669', textAlign:'center' }}>🎉 You qualify for FREE shipping!</div>}
          {payment === 'youpi' && (
            <div style={{ marginTop:'10px', fontSize:'0.72rem', color:'#b45309', textAlign:'center', background:'#fffbeb', padding:'6px 8px', borderRadius:'6px' }}>
              🏦 No gateway fee with UPI Direct
            </div>
          )}
        </div>
      </div>

      {/* ── KhadiCraft Email OTP + UPI Payment Modal ── */}
      {youpiModal && (
        <div style={{ position:'fixed', inset:0, background:'rgba(0,0,0,0.55)', zIndex:9999, display:'flex', alignItems:'center', justifyContent:'center', padding:'20px' }}>
          <div style={{ background:'#fff', borderRadius:'16px', padding:'36px', maxWidth:'420px', width:'100%', boxShadow:'0 20px 60px rgba(0,0,0,0.25)', position:'relative' }}>

            {/* Close */}
            <button onClick={handleCloseYoupiModal} style={{ position:'absolute', top:'16px', right:'18px', background:'none', border:'none', fontSize:'1.3rem', cursor:'pointer', color:'#9ca3af' }}>✕</button>

            {/* Brand */}
            <div style={{ display:'flex', alignItems:'center', gap:'10px', marginBottom:'24px', justifyContent:'center' }}>
              <div style={{ width:'34px', height:'34px', borderRadius:'50%', background:'#1B4332', color:'#fff', display:'flex', alignItems:'center', justifyContent:'center', fontFamily:'Georgia,serif', fontSize:'1rem', fontWeight:700 }}>K</div>
              <div>
                <div style={{ fontFamily:'Georgia,serif', fontSize:'1rem', color:'#1B4332', fontWeight:600 }}>KhadiCraft</div>
                <div style={{ fontSize:'0.58rem', color:'#C5933A', letterSpacing:'1.5px', textTransform:'uppercase' }}>by Goldy</div>
              </div>
            </div>

            {/* ── OTP Screen ── */}
            {youpiModal === 'otp' && (
              <div>
                <h2 style={{ fontFamily:'Georgia,serif', fontSize:'1.2rem', color:'#111827', textAlign:'center', marginBottom:'6px' }}>Verify Your Email</h2>
                <p style={{ fontSize:'0.83rem', color:'#6b7280', textAlign:'center', marginBottom:'24px', lineHeight:1.5 }}>
                  We've sent a 6-digit OTP to<br/>
                  <strong style={{ color:'#1B4332' }}>{user?.email}</strong>
                </p>
                <div style={{ marginBottom:'18px' }}>
                  <label style={{ fontSize:'0.78rem', fontWeight:500, color:'#374151', display:'block', marginBottom:'6px' }}>Enter OTP *</label>
                  <input
                    type="text"
                    inputMode="numeric"
                    maxLength={6}
                    placeholder="6-digit code"
                    value={youpiOtp}
                    onChange={e => setYoupiOtp(e.target.value.replace(/\D/g, ''))}
                    style={{ width:'100%', padding:'12px 14px', border:'1.5px solid #e5e7eb', borderRadius:'8px', fontSize:'1.3rem', letterSpacing:'8px', textAlign:'center', outline:'none', fontFamily:'monospace', boxSizing:'border-box' }}
                  />
                </div>
                <button
                  onClick={handleVerifyCheckoutOtp}
                  disabled={youpiLoading || youpiOtp.length !== 6}
                  style={{ width:'100%', padding:'13px', background: youpiLoading || youpiOtp.length !== 6 ? '#9ca3af' : '#1B4332', color:'#fff', border:'none', borderRadius:'8px', fontSize:'0.9rem', fontWeight:600, cursor: youpiLoading || youpiOtp.length !== 6 ? 'not-allowed' : 'pointer', marginBottom:'14px' }}
                >
                  {youpiLoading ? '⏳ Verifying…' : 'Verify & Show QR →'}
                </button>
                <div style={{ textAlign:'center', fontSize:'0.78rem', color:'#9ca3af' }}>
                  {otpCooldown > 0
                    ? `Resend OTP in ${otpCooldown}s`
                    : <button onClick={handleResendCheckoutOtp} disabled={youpiLoading} style={{ background:'none', border:'none', color:'#1B4332', cursor:'pointer', fontSize:'0.78rem', fontWeight:500, textDecoration:'underline' }}>Resend OTP</button>
                  }
                </div>
                <p style={{ fontSize:'0.7rem', color:'#d1d5db', textAlign:'center', marginTop:'10px' }}>OTP expires in 5 minutes · Check spam if not received</p>
              </div>
            )}

            {/* ── QR Screen ── */}
            {youpiModal === 'qr' && (
              <div>
                <h2 style={{ fontFamily:'Georgia,serif', fontSize:'1.2rem', color:'#111827', textAlign:'center', marginBottom:'4px' }}>Scan & Pay</h2>
                <p style={{ fontSize:'0.8rem', color:'#6b7280', textAlign:'center', marginBottom:'20px' }}>
                  Order <strong>#{youpiOrder?.order_number}</strong> · <strong style={{ color:'#1B4332' }}>₹{grandTotal.toLocaleString()}</strong>
                </p>

                <div style={{ display:'flex', justifyContent:'center', marginBottom:'16px' }}>
                  {youpiQrUrl
                    ? <img src={youpiQrUrl} alt="UPI QR Code" style={{ width:'200px', height:'200px', border:'1px solid #e5e7eb', borderRadius:'8px' }} />
                    : (
                      <div style={{ width:'200px', height:'200px', border:'2px dashed #e5e7eb', borderRadius:'8px', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', color:'#9ca3af', fontSize:'0.75rem', textAlign:'center', padding:'12px' }}>
                        <div style={{ fontSize:'2rem', marginBottom:'8px' }}>📱</div>
                        <div>QR loading…<br/>Open your UPI app and scan manually</div>
                      </div>
                    )
                  }
                </div>

                <div style={{ background:'#f0fdf4', border:'1px solid #bbf7d0', borderRadius:'8px', padding:'10px 14px', fontSize:'0.78rem', color:'#166534', marginBottom:'18px', lineHeight:1.6 }}>
                  1. Open any UPI app (GPay, PhonePe, Paytm, BHIM)<br/>
                  2. Scan the QR code above<br/>
                  3. Pay <strong>₹{grandTotal.toLocaleString()}</strong> exactly<br/>
                  4. Note the transaction ID and come back here
                </div>

                <button
                  onClick={() => setYoupiModal('utr')}
                  style={{ width:'100%', padding:'13px', background:'#1B4332', color:'#fff', border:'none', borderRadius:'8px', fontSize:'0.9rem', fontWeight:600, cursor:'pointer' }}
                >
                  I've Paid — Enter Transaction ID →
                </button>
              </div>
            )}

            {/* ── UTR Screen ── */}
            {youpiModal === 'utr' && (
              <div>
                <h2 style={{ fontFamily:'Georgia,serif', fontSize:'1.2rem', color:'#111827', textAlign:'center', marginBottom:'6px' }}>Enter Transaction Reference</h2>
                <p style={{ fontSize:'0.83rem', color:'#6b7280', textAlign:'center', marginBottom:'20px', lineHeight:1.5 }}>
                  Enter the UTR / transaction reference number shown in your UPI app after payment.
                </p>
                <div style={{ marginBottom:'18px' }}>
                  <label style={{ fontSize:'0.78rem', fontWeight:500, color:'#374151', display:'block', marginBottom:'6px' }}>UTR / Transaction Reference *</label>
                  <input
                    type="text"
                    placeholder="e.g. 123456789012"
                    value={youpiUtr}
                    onChange={e => setYoupiUtr(e.target.value)}
                    style={{ width:'100%', padding:'11px 14px', border:'1.5px solid #e5e7eb', borderRadius:'8px', fontSize:'0.9rem', outline:'none', fontFamily:'monospace', boxSizing:'border-box' }}
                  />
                </div>
                <div style={{ background:'#fffbeb', border:'1px solid #fde68a', borderRadius:'8px', padding:'10px 14px', fontSize:'0.75rem', color:'#92400e', marginBottom:'18px' }}>
                  ℹ️ Your order stays <strong>Pending Verification</strong> until our team confirms the payment in our bank account. This usually takes a few hours.
                </div>
                <div style={{ display:'flex', gap:'10px' }}>
                  <button onClick={() => setYoupiModal('qr')} style={{ padding:'12px 18px', border:'1px solid #e5e7eb', background:'#fff', borderRadius:'8px', fontSize:'0.85rem', cursor:'pointer' }}>← Back</button>
                  <button
                    onClick={handleSubmitUtr}
                    disabled={youpiLoading || !youpiUtr.trim()}
                    style={{ flex:1, padding:'12px', background: youpiLoading || !youpiUtr.trim() ? '#9ca3af' : '#1B4332', color:'#fff', border:'none', borderRadius:'8px', fontSize:'0.9rem', fontWeight:600, cursor: youpiLoading || !youpiUtr.trim() ? 'not-allowed' : 'pointer' }}
                  >
                    {youpiLoading ? '⏳ Submitting…' : 'Submit & Confirm →'}
                  </button>
                </div>
              </div>
            )}

          </div>
        </div>
      )}
    </div>
  );
}
