from django.core.management.base import BaseCommand
from apps.settings.models import Setting

DEFAULTS = [
    ('site.name', 'KhadiCraft by Goldy', 'site', 'text', 'Site Name'),
    ('site.tagline', 'Pure. Handwoven. Timeless.', 'site', 'text', 'Tagline'),
    ('site.email', 'info@khadicraft.com', 'site', 'email', 'Contact Email'),
    ('site.phone', '+91-9999999999', 'site', 'text', 'Phone'),
    ('site.address', 'Rampur Maniharan, Saharanpur, UP, India', 'site', 'text', 'Address'),
    ('shipping.free_above', '999', 'shipping', 'number', 'Free Shipping Above (₹)'),
    ('shipping.cost', '50', 'shipping', 'number', 'Shipping Cost (₹)'),
    ('shipping.gst_rate', '18', 'shipping', 'number', 'GST Rate (%)'),
    ('payment.razorpay_key', '', 'payment', 'text', 'Razorpay Key'),
    ('payment.razorpay_secret', '', 'payment', 'password', 'Razorpay Secret'),
    ('seo.meta_title', 'KhadiCraft - Handwoven Khadi Fabric', 'seo', 'text', 'Meta Title'),
    ('seo.meta_description', 'Buy authentic handwoven khadi fabric and get custom tailoring.', 'seo', 'text', 'Meta Description'),
]


class Command(BaseCommand):
    help = 'Seed default site settings'

    def handle(self, *args, **options):
        for key, value, group, type_, label in DEFAULTS:
            Setting.objects.get_or_create(key=key, defaults={
                'value': value, 'group': group, 'type': type_, 'label': label
            })
            self.stdout.write(f'  Setting: {key}')
        self.stdout.write(self.style.SUCCESS('Settings seeded.'))
