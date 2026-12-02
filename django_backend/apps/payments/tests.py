import hashlib
import hmac
import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

import requests
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.orders.models import Order
from apps.payments.models import Payment, RazorpayQRCode, WebhookDelivery

User = get_user_model()


def _mock_response(status_code=200, json_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = json.dumps(json_data or {})
    return resp


@override_settings(
    RAZORPAY_KEY_ID='rzp_test_key123',
    RAZORPAY_KEY_SECRET='rzp_test_secret123',
    RAZORPAY_WEBHOOK_SECRET='whsec_test_123',
    RAZORPAY_QR_EXPIRY_MINUTES=15,
)
class RazorpayQRPaymentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='buyer@khadicraft.test',
            password='Password123!',
            name='Test Buyer',
        )
        self.client.force_authenticate(user=self.user)
        self.order = Order.objects.create(
            user=self.user,
            order_number='KC-TEST-1001',
            payment_method='razorpay_qr',
            payment_status='pending',
            status='pending',
            subtotal=Decimal('1000.00'),
            shipping_cost=Decimal('0.00'),
            tax=Decimal('180.00'),
            total=Decimal('1180.00'),
        )
        self.expected_paise = 118000

    def _create_qr(self):
        close_ts = int((timezone.now() + timedelta(minutes=15)).timestamp())
        qr_payload = {
            'id': 'qr_test_001',
            'entity': 'qr_code',
            'status': 'active',
            'payment_amount': self.expected_paise,
            'image_url': 'https://rzp.io/i/test_qr_001',
            'close_by': close_ts,
        }
        with patch('apps.payments.razorpay_qr_service.requests.request', return_value=_mock_response(200, qr_payload)) as mock_req:
            res = self.client.post('/api/payments/razorpay-qr/create', {'order_id': self.order.id, 'amount': 1}, format='json')
            return res, mock_req

    def test_1_successful_qr_payment_and_backend_amount_enforcement(self):
        res, mock_req = self._create_qr()
        self.assertEqual(res.status_code, 200)
        # Verify backend ignored manipulated frontend amount (1) and sent 118000 paise
        sent_json = mock_req.call_args.kwargs['json']
        self.assertEqual(sent_json['payment_amount'], self.expected_paise)
        self.assertEqual(sent_json['usage'], 'single_use')

        qr_resp = {'id': 'qr_test_001', 'status': 'closed', 'close_reason': 'paid'}
        payments_resp = {
            'entity': 'collection',
            'count': 1,
            'items': [{'id': 'pay_test_001', 'amount': self.expected_paise, 'currency': 'INR', 'status': 'captured'}],
        }
        with patch('apps.payments.razorpay_qr_service.requests.request', side_effect=[
            _mock_response(200, qr_resp),
            _mock_response(200, payments_resp),
        ]):
            status_res = self.client.get('/api/payments/razorpay-qr/status/qr_test_001')

        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data['status'], 'paid')
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.order.status, 'confirmed')
        self.assertEqual(self.order.payment_id, 'pay_test_001')

    def test_2_failed_payment_keeps_order_unpaid(self):
        self._create_qr()
        qr_resp = {'id': 'qr_test_001', 'status': 'active'}
        payments_resp = {
            'entity': 'collection',
            'count': 1,
            'items': [{
                'id': 'pay_fail_001', 'amount': self.expected_paise, 'currency': 'INR',
                'status': 'failed', 'error_description': 'Insufficient funds',
            }],
        }
        with patch('apps.payments.razorpay_qr_service.requests.request', side_effect=[
            _mock_response(200, qr_resp),
            _mock_response(200, payments_resp),
        ]):
            status_res = self.client.get('/api/payments/razorpay-qr/status/qr_test_001')

        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data['failure_reason'], 'Insufficient funds')
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'pending')

    def test_3_expired_qr_code(self):
        self._create_qr()
        qr_resp = {'id': 'qr_test_001', 'status': 'closed', 'close_reason': 'expired'}
        payments_resp = {'entity': 'collection', 'count': 0, 'items': []}
        with patch('apps.payments.razorpay_qr_service.requests.request', side_effect=[
            _mock_response(200, qr_resp),
            _mock_response(200, payments_resp),
        ]):
            status_res = self.client.get('/api/payments/razorpay-qr/status/qr_test_001')

        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data['status'], 'expired')
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'pending')

    def test_4_cancel_qr_payment(self):
        self._create_qr()
        with patch('apps.payments.razorpay_qr_service.requests.request', return_value=_mock_response(200, {'id': 'qr_test_001', 'status': 'closed'})):
            cancel_res = self.client.post('/api/payments/razorpay-qr/cancel', {'qr_id': 'qr_test_001'}, format='json')

        self.assertEqual(cancel_res.status_code, 200)
        self.assertEqual(cancel_res.data['status'], 'cancelled')
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'pending')

    def test_5_duplicate_webhook_notification_is_idempotent(self):
        self._create_qr()
        body = json.dumps({
            'event': 'qr_code.credited',
            'payload': {
                'qr_code': {'entity': {'id': 'qr_test_001', 'status': 'closed'}},
                'payment': {'entity': {'id': 'pay_wh_001', 'amount': self.expected_paise, 'currency': 'INR', 'status': 'captured'}},
            },
        }).encode('utf-8')
        sig = hmac.new(b'whsec_test_123', body, hashlib.sha256).hexdigest()

        res1 = self.client.post(
            '/api/payments/razorpay-qr/webhook', data=body, content_type='application/json',
            HTTP_X_RAZORPAY_SIGNATURE=sig, HTTP_X_RAZORPAY_EVENT_ID='evt_001',
        )
        res2 = self.client.post(
            '/api/payments/razorpay-qr/webhook', data=body, content_type='application/json',
            HTTP_X_RAZORPAY_SIGNATURE=sig, HTTP_X_RAZORPAY_EVENT_ID='evt_001',
        )
        self.assertEqual(res1.status_code, 200)
        self.assertTrue(res1.data['processed'])
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.data['duplicate'])
        self.assertFalse(res2.data['processed'])
        self.assertEqual(WebhookDelivery.objects.filter(delivery_id='evt_001').count(), 1)

    def test_6_incorrect_payment_amount_rejected(self):
        self._create_qr()
        qr_resp = {'id': 'qr_test_001', 'status': 'closed', 'close_reason': 'paid'}
        payments_resp = {
            'entity': 'collection',
            'count': 1,
            'items': [{'id': 'pay_bad_amt', 'amount': 100, 'currency': 'INR', 'status': 'captured'}],
        }
        with patch('apps.payments.razorpay_qr_service.requests.request', side_effect=[
            _mock_response(200, qr_resp),
            _mock_response(200, payments_resp),
        ]):
            status_res = self.client.get('/api/payments/razorpay-qr/status/qr_test_001')

        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data['status'], 'failed')
        self.assertIn('mismatch', status_res.data['failure_reason'].lower())
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'pending')

    def test_7_network_failure_during_verification(self):
        self._create_qr()
        with patch('apps.payments.razorpay_qr_service.requests.request', side_effect=requests.Timeout('timed out')), \
             patch('django.core.handlers.base.log_response'):
            status_res = self.client.get('/api/payments/razorpay-qr/status/qr_test_001')

        self.assertEqual(status_res.status_code, 502)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'pending')

    def test_8_checkout_refresh_reuses_active_qr_idempotently(self):
        res1, _ = self._create_qr()
        with patch('apps.payments.razorpay_qr_service.requests.request') as mock_req:
            res2 = self.client.post('/api/payments/razorpay-qr/create', {'order_id': self.order.id}, format='json')
            mock_req.assert_not_called()

        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res1.data['qr_id'], res2.data['qr_id'])
        self.assertEqual(RazorpayQRCode.objects.filter(order=self.order).count(), 1)
        self.assertEqual(Payment.objects.filter(order=self.order).count(), 1)

    def test_invalid_webhook_signature_rejected(self):
        body = json.dumps({'event': 'qr_code.credited'}).encode('utf-8')
        res = self.client.post(
            '/api/payments/razorpay-qr/webhook', data=body, content_type='application/json',
            HTTP_X_RAZORPAY_SIGNATURE='invalid_sig',
        )
        self.assertEqual(res.status_code, 400)


@override_settings(
    RAZORPAY_KEY_ID='rzp_test_key123',
    RAZORPAY_KEY_SECRET='rzp_test_secret123',
    RAZORPAY_KEY='rzp_test_key123',
    RAZORPAY_SECRET='rzp_test_secret123',
)
class RazorpayCheckoutPaymentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='checkout@khadicraft.test',
            password='Password123!',
            name='Checkout Buyer',
        )
        self.other_user = User.objects.create_user(
            email='other@khadicraft.test',
            password='Password123!',
            name='Other Buyer',
        )
        self.client.force_authenticate(user=self.user)
        self.order = Order.objects.create(
            user=self.user,
            order_number='KC-RZP-2001',
            payment_method='razorpay',
            payment_status='pending',
            status='pending',
            subtotal=Decimal('1500.00'),
            shipping_cost=Decimal('0.00'),
            tax=Decimal('270.00'),
            total=Decimal('1770.00'),
        )
        self.expected_paise = 177000

    def _make_signature(self, rzp_order_id: str, rzp_payment_id: str) -> str:
        msg = f'{rzp_order_id}|{rzp_payment_id}'.encode('utf-8')
        return hmac.new(b'rzp_test_secret123', msg, hashlib.sha256).hexdigest()

    def test_create_order_uses_server_amount_and_verifies_signature(self):
        mock_rzp_order = {'id': 'order_rzp_001', 'amount': self.expected_paise, 'currency': 'INR'}
        with patch('apps.payments.views.razorpay.Client') as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_client.order.create.return_value = mock_rzp_order

            res = self.client.post(
                '/api/payments/create-order',
                {'order_id': self.order.id, 'amount': 1, 'currency': 'INR'},
                format='json',
            )

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['razorpay_order_id'], 'order_rzp_001')
        self.assertEqual(res.data['razorpay_key_id'], 'rzp_test_key123')
        self.assertEqual(res.data['amount'], self.expected_paise)
        sent_payload = mock_client.order.create.call_args.args[0]
        self.assertEqual(sent_payload['amount'], self.expected_paise)
        self.assertEqual(sent_payload['currency'], 'INR')

        # Status should be pending before verification
        st_pending = self.client.get(f'/api/payments/status/{self.order.order_number}')
        self.assertEqual(st_pending.status_code, 200)
        self.assertEqual(st_pending.data['payment_status'], 'pending')

        # Verify payment with real HMAC SHA256 signature via SDK
        sig = self._make_signature('order_rzp_001', 'pay_rzp_001')
        verify_res = self.client.post(
            '/api/payments/verify',
            {
                'razorpay_order_id': 'order_rzp_001',
                'razorpay_payment_id': 'pay_rzp_001',
                'razorpay_signature': sig,
            },
            format='json',
        )
        self.assertEqual(verify_res.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.order.status, 'confirmed')
        self.assertEqual(self.order.payment_id, 'pay_rzp_001')

        # Duplicate verification with same payment_id is idempotent
        dup_res = self.client.post(
            '/api/payments/verify',
            {
                'razorpay_order_id': 'order_rzp_001',
                'razorpay_payment_id': 'pay_rzp_001',
                'razorpay_signature': sig,
            },
            format='json',
        )
        self.assertEqual(dup_res.status_code, 200)
        self.assertTrue(dup_res.data.get('already_verified'))

        # Duplicate verification with different payment_id is rejected
        dup_conflict = self.client.post(
            '/api/payments/verify',
            {
                'razorpay_order_id': 'order_rzp_001',
                'razorpay_payment_id': 'pay_rzp_999',
                'razorpay_signature': self._make_signature('order_rzp_001', 'pay_rzp_999'),
            },
            format='json',
        )
        self.assertEqual(dup_conflict.status_code, 409)

        # Status should now be paid
        st_paid = self.client.get(f'/api/payments/status/{self.order.id}')
        self.assertEqual(st_paid.status_code, 200)
        self.assertEqual(st_paid.data['payment_status'], 'paid')

    def test_invalid_signature_marks_payment_failed(self):
        mock_rzp_order = {'id': 'order_rzp_002', 'amount': self.expected_paise, 'currency': 'INR'}
        with patch('apps.payments.views.razorpay.Client') as mock_client_cls:
            mock_client_cls.return_value.order.create.return_value = mock_rzp_order
            self.client.post('/api/payments/create-order', {'order_id': self.order.id}, format='json')

        bad_res = self.client.post(
            '/api/payments/verify',
            {
                'razorpay_order_id': 'order_rzp_002',
                'razorpay_payment_id': 'pay_rzp_bad',
                'razorpay_signature': 'invalid_signature',
            },
            format='json',
        )
        self.assertEqual(bad_res.status_code, 400)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'failed')
        self.assertEqual(self.order.status, 'pending')

        st_failed = self.client.get(f'/api/payments/status/{self.order.order_number}')
        self.assertEqual(st_failed.status_code, 200)
        self.assertEqual(st_failed.data['payment_status'], 'failed')

    def test_order_ownership_enforced(self):
        self.client.force_authenticate(user=self.other_user)
        res = self.client.post('/api/payments/create-order', {'order_id': self.order.id}, format='json')
        self.assertEqual(res.status_code, 404)
        st = self.client.get(f'/api/payments/status/{self.order.order_number}')
        self.assertEqual(st.status_code, 404)
