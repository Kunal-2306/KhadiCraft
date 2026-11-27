from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = 'Create an admin superuser for KhadiCraft'

    def add_arguments(self, parser):
        parser.add_argument('--email', default='admin@khadicraft.com')
        parser.add_argument('--password', default='Admin@123')
        parser.add_argument('--name', default='Admin')

    def handle(self, *args, **options):
        email = options['email']
        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f'User {email} already exists.'))
            return
        user = User.objects.create_superuser(
            email=email,
            password=options['password'],
            name=options['name'],
        )
        self.stdout.write(self.style.SUCCESS(
            f'Admin user created: {email} / {options["password"]}'
        ))
