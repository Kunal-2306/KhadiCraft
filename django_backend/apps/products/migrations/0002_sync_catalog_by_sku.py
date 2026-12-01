from decimal import Decimal
from django.db import migrations, transaction

from apps.products.management.commands.seed_products import CATEGORIES, FABRIC_TYPES, PRODUCTS


def sync_catalog_by_sku(apps, schema_editor):
    Category = apps.get_model('products', 'Category')
    FabricType = apps.get_model('products', 'FabricType')
    Product = apps.get_model('products', 'Product')
    ProductImage = apps.get_model('products', 'ProductImage')

    cats = {}
    for c in CATEGORIES:
        obj, _ = Category.objects.get_or_create(
            slug=c['slug'],
            defaults={
                'name': c['name'],
                'sort_order': c['sort_order'],
                'is_active': True,
                'show_in_menu': True,
            },
        )
        cats[c['pk']] = obj

    fabs = {}
    for f in FABRIC_TYPES:
        obj, _ = FabricType.objects.get_or_create(
            name=f['name'],
            defaults={
                'season': f['season'],
                'is_active': True,
            },
        )
        fabs[f['pk']] = obj

    target_slugs = {p['slug'] for p in PRODUCTS}

    with transaction.atomic():
        # Pass 1: temporarily rename any colliding slugs on target SKUs to avoid UNIQUE constraint errors
        for p in PRODUCTS:
            prod = Product.objects.filter(sku=p['sku']).first()
            if prod and prod.slug in target_slugs and prod.slug != p['slug']:
                prod.slug = f'__sync_tmp_{prod.pk}'
                prod.save(update_fields=['slug'])

        # Pass 2: update existing products matched by canonical SKU (preserving ID, SKU, stock, and relations)
        for p in PRODUCTS:
            price = Decimal(str(p['price']))
            sale_price = Decimal(str(p['sale_price'])) if p.get('sale_price') is not None else None
            product_type = 'fabric_meter' if p['unit'] == 'metre' else 'variable'

            prod = Product.objects.filter(sku=p['sku']).first()
            if prod:
                prod.name = p['name']
                prod.slug = p['slug']
                prod.category = cats[p['cat']]
                prod.fabric_type = fabs[p['fab']]
                prod.short_description = p['desc'][:120]
                prod.description = p['desc']
                prod.price = price
                prod.sale_price = sale_price
                prod.unit = p['unit']
                prod.product_type = product_type
                prod.tags = p['tags']
                prod.thumbnail = p['img']
                prod.is_active = True
                prod.save(update_fields=[
                    'name', 'slug', 'category', 'fabric_type',
                    'short_description', 'description', 'price', 'sale_price',
                    'unit', 'product_type', 'tags', 'thumbnail', 'is_active',
                ])
            else:
                prod = Product.objects.create(
                    sku=p['sku'],
                    name=p['name'],
                    slug=p['slug'],
                    category=cats[p['cat']],
                    fabric_type=fabs[p['fab']],
                    short_description=p['desc'][:120],
                    description=p['desc'],
                    price=price,
                    sale_price=sale_price,
                    stock=p['stock'],
                    unit=p['unit'],
                    product_type=product_type,
                    tags=p['tags'],
                    thumbnail=p['img'],
                    is_active=True,
                    is_featured=p['featured'],
                    is_custom_available=(p['unit'] == 'piece'),
                    is_wholesale_available=True,
                    wholesale_min_qty=10,
                )

            img_qs = ProductImage.objects.filter(product=prod, image_path=p['img'])
            if img_qs.exists():
                img_qs.update(alt_text=p['name'])
            elif not ProductImage.objects.filter(product=prod).exists():
                ProductImage.objects.create(
                    product=prod,
                    image_path=p['img'],
                    alt_text=p['name'],
                    sort_order=0,
                    is_primary=True,
                )


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(sync_catalog_by_sku, migrations.RunPython.noop),
    ]
