/**
 * Run once after starting YouPI to configure dev mode.
 * Sets: test mode on (10 hours), false narrative GREEN, confirms UPI account.
 */
const ADMIN = 'a56f83e1aebe22d29532bc3500f9ef4cad6058dae65fcd45a321750bd93cf530';
const MID   = '00000000-0000-0000-0000-000000000001';
const aH    = { 'Authorization': `Bearer ${ADMIN}`, 'Content-Type': 'application/json', 'X-Merchant-Id': MID };
const BASE  = 'http://localhost:6100';

// 1. Enable dev test mode (600 minutes)
const r1 = await fetch(`${BASE}/api/v1/admin/dev/test-mode`, {
  method: 'POST', headers: aH,
  body: JSON.stringify({ enabled: true })
});
const d1 = await r1.json();
console.log(`Test mode: ${r1.status} | enabled=${d1.enabled} | remaining=${d1.remainingSeconds}s`);

// 2. Enable false narrative GREEN (bypasses observer health)
const r2 = await fetch(`${BASE}/api/v1/admin/dev/false-narrative`, {
  method: 'POST', headers: aH,
  body: JSON.stringify({ mode: 'GREEN', durationMinutes: 600 })
});
const d2 = await r2.json();
console.log(`False narrative: ${r2.status} | ${d2.narrative || d2.tier} | ${d2.remainingSeconds}s`);

// 3. Confirm active UPI account
const r3 = await fetch(`${BASE}/api/v1/admin/upi-accounts`, { headers: aH });
const d3 = await r3.json();
const active = d3.accounts?.find(a => a.isActive);
console.log(`Active UPI: ${active?.upiId} | payee: ${active?.payeeName}`);

console.log('\n✅ Dev mode ready. OTP will appear in checkout page response (devOtp field).');
console.log('   Phone: 7409202312  → OTP shown in browser network tab response');
