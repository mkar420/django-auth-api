import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from products.models import Product


class Command(BaseCommand):
    help = 'Load products from products_data.csv into the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='products_data.csv',
            help='Path to CSV file (default: products_data.csv in project root)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing products before loading',
        )

    def handle(self, *args, **options):
        csv_path = Path(options['file'])
        if not csv_path.is_absolute():
            csv_path = settings.BASE_DIR / csv_path

        if not csv_path.exists():
            self.stderr.write(self.style.ERROR(f'File not found: {csv_path}'))
            return

        if options['clear']:
            count = Product.objects.count()
            Product.objects.all().delete()
            self.stdout.write(f'Cleared {count} existing products.')

        created = 0
        with open(csv_path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                Product.objects.update_or_create(
                    id=int(row['id']),
                    defaults={
                        'product_name': row['product_name'],
                        'product_description': row['product_description'],
                        'category': row['category'],
                        'tags': row['tags'],
                    },
                )
                created += 1

        self.stdout.write(
            self.style.SUCCESS(f'Successfully loaded {created} products from {csv_path}')
        )
