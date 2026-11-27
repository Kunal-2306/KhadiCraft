# YOUPI_AUDIT.md — Integration Audit Report

**Project:** KhadiCraft × YouPI-PG V2  
**Audit date:** 2026-11-27  
**Auditor:** Kiro (read-only, no files modified)  
**Scope:** YouPI-PG source code + KhadiCraft frontend + Django backend  

---

## 1. What YouPI-PG Is

YouPI-PG is a self-hosted UPI payment gateway that works without Razorpay, Cashfree, or any other aggregator. Instead of routing through a payment processor, it:

1. Generates a UPI QR code pointing directly to your personal/business UPI VPA (e.g. `merchant@ybl`).
2. Monitors incoming bank alerts — via Android SMS, Gmail, or Google Messages Web — to detect when the customer's money lands.
3. Sends a signed HMAC-SHA256 webhook to your backend when a payment is observed.

The project **explicitly and repeatedly states** it is experimental and not production-certified. That warning is not a disclaimer buried in fine print — it is repeated in the README, ARCHITECTURE.md, SECURITY_AUDIT.md, SECURITY_REMEDIATION_REPORT.md, and DEPLOYMENT_CHECKLIST.md.

---

## 2. Services Inventory

### 2.1 Required Services (core payment flow)

| Service | Port | Purpose |
|---|---|---|
| **payment-api** | 6100 | The only truly required service. Runs the state machine, queue engine, timers, webhook dispatch, and all REST/SSE endpoints. |
| **checkout-portal** | 7000 | The hosted checkout page customers interact with. Required unless you build your own checkout UI from scratch against the REST API. |
| **merchant-admin** | 6001 | Required for initial setup: register your merchant, configure your UPI VPA, get your API key and webhook secret, pair WhatsApp. |

### 2.2 Optional Services

| Service | Port | Purpose | Needed? |
|---|---|---|---|
| **control-center** | 8090 | Local process supervisor — starts/stops/logs all other services. Useful locally, unnecessary in a cloud deployment where the host manages processes. | No |
| **coin-wallet-store** | 5000 | Demo reference store. Only needed to test the integration. | No |
| **payment-help** | 3000 | Customer-facing help portal. Nice to have; not on the payment critical path. | No |
| **sms-observer** | 6002 | Connects to Google Messages Web via headless Chrome CDP to read SMS from a PC browser. Requires a physical Android phone kept unlocked and connected. | No — but reduces payment detection reliability without it |
| **gmail-observer** | 6003 | Polls Gmail for bank transaction emails using Google Cloud OAuth2. Requires Google Cloud credentials. | No — same caveat |
| **android-observer** | N/A | Native Android APK (`com.youpi.observer`) that reads cellular SMS and push notifications. Most reliable observation channel. | No — but this is the most reliable observer |

**Minimum viable deployment for KhadiCraft:** `payment-api` + `checkout-portal` + `merchant-admin`. Without at least one observer (Android APK, Gmail, or SMS), payments will not be automatically detected and the gateway will time out waiting.

---

## 3. Node.js Version Compatibility

| Requirement | Detail |
|---|---|
| **Stated minimum** | `>= 24.22.1` (package.json `engines` field) |
| **Actual minimum** | Node 22.13.0 — the README notes that `node:sqlite` (`DatabaseSync`) was unflagged in 22.13.0, so 22.5.0–22.12.x require `--experimental-sqlite`. |
| **Your current version** | `v22.13.1` |
| **Verdict** | ✅ Your Node version meets the actual runtime minimum. It does NOT meet the `package.json` engines declaration of `>= 24.22.1`, which means `npm install` may warn or fail depending on npm version. You will need to either upgrade Node to 24 LTS or add `--engine-strict=false` / `legacy-peer-deps` to your install command. |

---

## 4. Render Deployment Support

**Yes, YouPI-PG ships a `render.yaml`.** However, there are critical caveats:

| Item | Detail |
|---|---|
| **render.yaml exists** | Yes — `youpi-pg/YouPI-PG-main/render.yaml` |
| **Plan** | Free tier (`plan: free`) |
| **Database** | SQLite fallback (`USE_SQLITE_FALLBACK=true`). No persistent disk is configured. |
| **Critical problem** | Render's free tier has an **ephemeral filesystem**. SQLite data is wiped on every deploy or restart. All payment sessions, merchant config, API keys, and webhook secrets are lost. |
| **Fix required** | Either add a Render persistent disk (paid) or switch `DATABASE_URL` to a PostgreSQL instance (Render free PostgreSQL or external). |
| **Port topology** | Render maps one service to one port. YouPI-PG runs 7 services across 7 ports. Each service needs its own Render web service, or you must use Vercel Services (which `vercel.json` already configures). |
| **Start command** | `node scripts/start-render-demo.js` — this starts all services in one process for demo purposes. It is not production-grade process management. |

**Vercel is better supported.** The `vercel.json` already defines all 7 services as Vercel Services with proper internal URL bindings. YouPI-PG was clearly designed to be deployed on Vercel, not Render.

---

## 5. Persistent Storage Requirements

| Data | Storage | Notes |
|---|---|---|
| Payment sessions, queue state, timers | SQLite WAL (`data/youpi_pg.sqlite`) | Must survive restarts. Ephemeral disk = data loss. |
| Merchant config, API keys, webhook secrets | Same SQLite file | Lost on restart with ephemeral disk. |
| Auto-generated secrets | `data/.secrets/` directory | `ADMIN_API_TOKEN`, `OBSERVER_API_TOKEN`, `COIN_STORE_WEBHOOK_SECRET`, `ANDROID_ENROLLMENT_SECRET` are written here if not set via env vars. Lost on ephemeral restarts. |
| Bank observation logs | Same SQLite file | Historical audit trail. |
| WhatsApp session | Stored in Baileys session files | Persistent pairing state — lost on ephemeral disk. |
| Encryption master key | Env var or generated | Must be stable. Rotating it invalidates all encrypted records. |

**Bottom line:** You need a persistent volume or external PostgreSQL. Free Render + SQLite = data loss on every restart.

---

## 6. Payment Verification Reliability

This is the most important section for your decision.

### How verification works

When a customer pays via UPI, money goes directly to your bank account. YouPI-PG detects this by watching for bank alert messages — SMS notifications, push notifications, or Gmail alerts — and parsing the amount and UTR (transaction reference) from them.

### Reliability assessment

| Concern | Detail |
|---|---|
| **Observers are not bank APIs** | SMS/email parsing can break if your bank changes its alert format. No integration test can protect against this. |
| **Amount matching is fragile** | The queue ensures only one active session at a time per VPA, which reduces (but does not eliminate) misattribution. If two customers happen to pay the exact same amount within the observation window, attribution could be wrong. |
| **`OBSERVED_SUCCESS` ≠ settled** | The `OBSERVED_SUCCESS` webhook event means "an alert matching this amount was received." It does NOT mean the money is in your account. The docs explicitly warn: **do not fulfill orders on `OBSERVED_SUCCESS`**. |
| **`RECONCILED` is the only safe fulfillment trigger** | `RECONCILED` is only emitted after an admin manually imports a bank statement CSV and one line matches the session. There is **no automatic reconciliation** and no bank API. |
| **`MANUAL_UPI` mode** | The `PAYMENT_INTEGRATION_GUIDE.md` describes a `MANUAL_UPI` flow where customers submit their own UTR, and an admin manually checks the bank and approves. This is the safer flow for a small business — but it requires human effort per order. |
| **Official project warning** | From `SECURITY_AUDIT.md`: *"Status: EXPERIMENTAL; NOT APPROVED FOR REAL-MONEY PRODUCTION."* From `SECURITY_REMEDIATION_REPORT.md`: *"Do not use the current gateway as a source of payment settlement truth."* |

### Verdict for KhadiCraft

YouPI-PG's automatic verification is **not reliable enough to use as the sole confirmation for order fulfillment** in a production store. The safe path is:

- Use `MANUAL_UPI` mode — customer submits their UTR, your admin checks the actual bank statement, then marks the order verified.
- Or keep Razorpay for now and use YouPI-PG only for internal testing.

---

## 7. How to Connect the Checkout to Your React Frontend

The integration has two parts: a server-side session creation call and a client-side SDK invocation.

### Step 1 — Server creates the session (Django backend)

Your Django backend calls YouPI-PG's `POST /api/v1/payments` endpoint server-to-server with your merchant API key. It gets back a `checkoutUrl`.

```python
# In your Django payments view — server side only
import requests

response = requests.post(
    f"{YOUPI_API_URL}/api/v1/payments",
    headers={
        "Content-Type": "application/json",
        "X-Merchant-Key": YOUPI_MERCHANT_API_KEY,  # server-side only, never in browser
    },
    json={
        "orderId": str(order.order_number),
        "amount": str(order.total),
        "currency": "INR",
        "returnUrl": f"{CUSTOMER_RETURN_URL}/order-success/{order.order_number}",
    },
    timeout=10,
)
checkout_url = response.json()["checkoutUrl"]
# Return checkoutUrl to the frontend
```

### Step 2 — React frontend opens the checkout

Your existing `Checkout.jsx` currently integrates Razorpay via `window.Razorpay`. You would replace that with the YouPI SDK:

```jsx
// In Checkout.jsx — load the YouPI.js SDK once
useEffect(() => {
  const script = document.createElement('script');
  script.src = `${YOUPI_CHECKOUT_PORTAL_URL}/youpi.js`;
  script.setAttribute('data-youpi-key', merchantPublicKey);
  document.head.appendChild(script);
}, []);

// When customer confirms order:
const handleYoupiPayment = (checkoutUrl) => {
  window.Youpi.pay({
    checkoutUrl,  // server-issued URL — never constructed client-side
    handler: (response) => {
      // Browser callback — DO NOT fulfill the order here
      // Just update UI to show "Payment submitted, verifying..."
      navigate(`/order-pending/${orderId}`);
    },
    onClose: () => {
      toast.error('Payment cancelled');
    },
  });
};
```

**Critical rule:** `window.Youpi.pay()` browser callbacks do not prove payment. They only mean the checkout modal closed with a reported status. Never mark an order as paid based on this callback.

### Step 3 — What changes in your existing Checkout.jsx

Your current checkout (`src/pages/Checkout.jsx`) has three steps: address → payment method → review. The payment logic is in the `placeOrder` function which calls `orderAPI.place()` then `paymentAPI.createOrder()`.

Required changes:
1. Add a "UPI via YouPI" payment method option alongside COD/UPI/Card.
2. When the customer selects YouPI UPI, the `placeOrder` function must call your Django backend to create a YouPI session and get back a `checkoutUrl`.
3. Open the YouPI modal using the `checkoutUrl`.
4. On modal close/callback, redirect to an "order pending" page — not "order success".

The existing COD and Razorpay flows can stay untouched.

---

## 8. How to Connect Payment Confirmation to Your Django Backend

### The webhook flow

YouPI-PG calls your Django backend's webhook endpoint when a payment event occurs. Your Django backend must:

1. Expose a public HTTPS webhook endpoint (e.g. `POST /api/payments/youpi-webhook/`).
2. Verify the HMAC-SHA256 signature using the raw request body.
3. Act only on `RECONCILED` events (or `MANUAL_REVIEW` if using manual UTR flow).

### Django webhook handler (Python — matches YouPI docs)

```python
import hmac
import hashlib
import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse

@csrf_exempt
def youpi_webhook(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    raw_body = request.body
    signature = request.headers.get('X-Gateway-Signature', '')
    secret = settings.YOUPI_WEBHOOK_SECRET.encode('utf-8')

    expected = 'sha256=' + hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return JsonResponse({'error': 'Invalid signature'}, status=401)

    # Deduplicate by delivery ID
    delivery_id = request.headers.get('X-Gateway-Delivery-Id', '')
    if WebhookDelivery.objects.filter(delivery_id=delivery_id).exists():
        return JsonResponse({'received': True})  # already processed
    WebhookDelivery.objects.create(delivery_id=delivery_id)

    payload = json.loads(raw_body.decode('utf-8'))
    event = payload.get('event')
    order_id = payload.get('orderId')
    amount = payload.get('amount')
    utr = payload.get('utr')
    settlement_state = payload.get('settlementState')

    if event == 'RECONCILED' and settlement_state == 'RECONCILED':
        # Verify order exists and amount matches before fulfilling
        try:
            order = Order.objects.get(order_number=order_id, status='pending')
            if str(order.total) == amount:
                order.status = 'confirmed'
                order.save()
        except Order.DoesNotExist:
            pass

    return JsonResponse({'received': True})
```

### New Django URL entry needed

```python
# In django_backend/khadicraft/api_urls.py
path('payments/youpi-webhook', YoupiWebhookView.as_view(), name='youpi-webhook'),
```

### New Django env vars needed

```
YOUPI_API_URL=https://your-youpi-instance.onrender.com
YOUPI_MERCHANT_ID=your-merchant-uuid
YOUPI_MERCHANT_API_KEY=your-server-side-api-key   # never in frontend
YOUPI_WEBHOOK_SECRET=your-webhook-hmac-secret      # never in frontend
```

---

## 9. Changes Required to Existing KhadiCraft Files

| File | Change Required | Effort |
|---|---|---|
| `frontend/src/pages/Checkout.jsx` | Add YouPI UPI as a payment option; replace Razorpay modal with `window.Youpi.pay()` call; redirect to "pending" not "success" on callback | Medium |
| `frontend/src/services/api.js` | Add `youpiAPI.createSession(orderId)` to call the Django endpoint that creates the YouPI session | Small |
| `frontend/.env` | No secrets — YouPI merchant key must NOT go in frontend env vars | None |
| `django_backend/apps/payments/views.py` | Add `CreateYoupiSessionView` and `YoupiWebhookView` | Medium |
| `django_backend/apps/payments/models.py` | Add `WebhookDelivery` model for delivery-ID deduplication | Small |
| `django_backend/apps/payments/urls.py` | Register the two new endpoints | Small |
| `django_backend/.env` | Add `YOUPI_API_URL`, `YOUPI_MERCHANT_ID`, `YOUPI_MERCHANT_API_KEY`, `YOUPI_WEBHOOK_SECRET` | Small |
| `django_backend/khadicraft/settings.py` | Read the four new env vars | Small |

---

## 10. Summary Findings

### Can you use it?

| Question | Answer |
|---|---|
| Does it support Render? | Partially — `render.yaml` exists but SQLite on ephemeral disk is not viable. Persistent disk or PostgreSQL required. |
| Does it support Vercel? | Yes — `vercel.json` with full multi-service bindings is included. |
| Which Node.js version? | Requires Node 22.13.0 minimum (runs on your current v22.13.1). Package.json declares 24.22.1; npm will warn. |
| What persistent storage? | SQLite WAL file on a persistent disk, or PostgreSQL. Free Render ephemeral disk is not usable. |
| Is automatic payment verification reliable enough for production? | **No.** Observer-based SMS/email parsing is experimental. The project's own docs say not to use it as settlement truth. |
| Is there a safer verification mode? | Yes — `MANUAL_UPI` mode where customers submit their UTR and an admin verifies against the actual bank statement. |
| How to connect to React frontend? | Load `youpi.js` from the checkout portal URL; call `window.Youpi.pay({ checkoutUrl })` with a server-issued URL. Never construct the checkout URL client-side. |
| How to connect to Django backend? | Add a `POST /api/v1/payments` call in a Django view to create sessions; add a webhook endpoint that verifies HMAC-SHA256 and acts only on `RECONCILED` events. |
| Changes to existing checkout? | Moderate — add YouPI as a payment option in `Checkout.jsx`; existing COD and Razorpay flows are untouched. |

### Recommendation

YouPI-PG is worth integrating for **UPI QR checkout** because it eliminates Razorpay's 2–3% fee. However:

1. Use `MANUAL_UPI` mode (customer submits UTR → admin verifies) until you have thoroughly tested observer reliability on your specific bank.
2. Deploy YouPI-PG on Vercel (not Render free tier) using the included `vercel.json`.
3. Keep Razorpay active as a fallback payment method in `Checkout.jsx`. Do not remove it.
4. Never put `YOUPI_MERCHANT_API_KEY` or `YOUPI_WEBHOOK_SECRET` in any frontend environment variable.
5. Upgrade Node.js to 24 LTS before running `npm install` in the youpi-pg directory, or the engines check will produce warnings/errors.

---

*This report is read-only. No files were modified, no dependencies installed, no credentials generated.*
