import re
import json
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from apps.utils import success_response, error_response

# Knowledge base
KB = {
    r'hours|timing|open|close|time': (
        "We're open Monday–Saturday, 9 AM – 7 PM IST. "
        "Sunday by appointment only."
    ),
    r'location|address|shop|store|where': (
        "We're located at Rampur Maniharan, Saharanpur, Uttar Pradesh, India."
    ),
    r'delivery|shipping|dispatch': (
        "Standard delivery takes 5–7 business days. "
        "Free shipping on orders above ₹999."
    ),
    r'return|refund|exchange': (
        "We accept returns within 7 days of delivery for unused items in original packaging."
    ),
    r'custom|tailor|stitching|made.to.measure': (
        "Yes! We offer custom tailoring. Book a measurement appointment or submit a custom order online."
    ),
    r'wholesale|bulk|b2b': (
        "We offer wholesale pricing for bulk orders. Apply through the Wholesale section or contact us."
    ),
    r'payment|pay|razorpay|cod|cash': (
        "We accept Cash on Delivery, UPI, Net Banking, and online payments via Razorpay."
    ),
    r'track|order status|where.*order': (
        "You can track your order from the Orders section in your account dashboard."
    ),
    r'fabric|khadi|material|cloth': (
        "We specialise in authentic handwoven Khadi fabrics — cotton, silk, and wool blends."
    ),
    r'contact|phone|email|reach|support': (
        "You can reach us at support@khadicraft.com or call +91-XXXXXXXXXX during business hours."
    ),
}


def keyword_response(message: str):
    msg_lower = message.lower()
    for pattern, reply in KB.items():
        if re.search(pattern, msg_lower):
            return reply
    return None


def claude_response(message: str, history: list):
    api_key = settings.ANTHROPIC_API_KEY
    if not api_key or api_key.startswith('sk-ant-xxxx'):
        return None

    messages = []
    for h in history[-6:]:  # last 3 turns
        if h.get('role') in ('user', 'assistant'):
            messages.append({'role': h['role'], 'content': h['content']})
    messages.append({'role': 'user', 'content': message})

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model='claude-haiku-4-5',
            max_tokens=250,
            system=(
                "You are a helpful assistant for KhadiCraft by Goldy, "
                "a handwoven khadi fabric and custom tailoring shop in India. "
                "Answer concisely about products, ordering, delivery, and tailoring services."
            ),
            messages=messages,
        )
        return resp.content[0].text
    except Exception:
        return None


FALLBACK_RESPONSES = [
    "I'm here to help! You can ask me about our products, delivery, custom tailoring, or appointments.",
    "For detailed assistance, please contact our support team at support@khadicraft.com.",
    "I can help with questions about our khadi products, pricing, delivery, and tailoring services.",
]


class ChatbotView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        message = request.data.get('message', '').strip()
        history = request.data.get('history', [])

        if not message:
            return error_response('Message is required.', status=422)

        # Tier 1: KB
        reply = keyword_response(message)

        # Tier 2: Claude
        if not reply:
            reply = claude_response(message, history)

        # Tier 3: Fallback
        if not reply:
            import hashlib
            idx = int(hashlib.md5(message.encode()).hexdigest(), 16) % len(FALLBACK_RESPONSES)
            reply = FALLBACK_RESPONSES[idx]

        return success_response({'reply': reply, 'message': message})
