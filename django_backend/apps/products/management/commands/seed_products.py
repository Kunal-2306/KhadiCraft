"""
Management command: python manage.py seed_products

Seeds the database with initial product catalogue.
Safe to run multiple times — uses get_or_create so it never duplicates.
"""
from django.core.management.base import BaseCommand
from apps.products.models import Category, FabricType, Product, ProductVariant, ProductImage


CATEGORIES = [
    dict(pk=1, name="Kurtas & Sets",       slug="kurtas-sets",       sort_order=1),
    dict(pk=2, name="Blazers & Jackets",   slug="blazers-jackets",   sort_order=2),
    dict(pk=3, name="Dupattas & Stoles",   slug="dupattas-stoles",   sort_order=3),
    dict(pk=4, name="Fabrics",             slug="fabrics",           sort_order=4),
    dict(pk=5, name="Dresses",             slug="dresses",           sort_order=5),
    dict(pk=6, name="Shirts",              slug="shirts",            sort_order=6),
]

FABRIC_TYPES = [
    dict(pk=1, name="Pure Cotton Khadi",  season="All Season"),
    dict(pk=2, name="Linen Blend Khadi",  season="Summer"),
    dict(pk=3, name="Silk Cotton Blend",  season="Winter"),
    dict(pk=4, name="Handspun Raw Khadi", season="All Season"),
    dict(pk=5, name="Wool Khadi",         season="Winter"),
]

PRODUCTS = [
    dict(pk=2,  cat=1, fab=1, name="Handloom Kurta Set",      slug="handloom-kurta-set",      sku="KC-002", price="1299.00", sale_price=None,     stock=25, featured=True,  unit="piece", img="products/product_2_v2.jpg",  tags=["kurta","cotton","festive","handloom"],   desc="A beautifully crafted handloom kurta set made from 100% pure cotton khadi. Comes with matching palazzo pants."),
    dict(pk=3,  cat=2, fab=2, name="Khadi Blazer",             slug="khadi-blazer",             sku="KC-003", price="3499.00", sale_price="2999.00",stock=15, featured=True,  unit="piece", img="products/product_3_v2.jpg",  tags=["blazer","formal","linen","khadi"],       desc="A sharp, structured blazer crafted from linen blend khadi. Ideal for formal meetings and smart-casual outings."),
    dict(pk=4,  cat=3, fab=3, name="Silk Khadi Dupatta",       slug="silk-khadi-dupatta",       sku="KC-004", price="899.00",  sale_price=None,     stock=40, featured=True,  unit="piece", img="products/product_4_v2.jpg",  tags=["dupatta","silk","accessories"],          desc="An elegant dupatta woven from a luxurious blend of silk and khadi cotton."),
    dict(pk=5,  cat=4, fab=4, name="Raw Khadi Thaan",          slug="raw-khadi-thaan",          sku="KC-005", price="280.00",  sale_price=None,     stock=200,featured=True,  unit="metre", img="products/product_5_v2.jpg",  tags=["fabric","thaan","raw","handspun"],       desc="Authentic handspun and handwoven raw khadi thaan, sold by the metre. Width: 44 inches."),
    dict(pk=6,  cat=1, fab=1, name="Cotton Anarkali Kurta",    slug="cotton-anarkali-kurta",    sku="KC-006", price="1599.00", sale_price="1399.00",stock=20, featured=False, unit="piece", img="products/product_6_v2.jpg",  tags=["anarkali","kurta","cotton","festive"],   desc="A graceful flared anarkali-style kurta crafted from pure khadi cotton."),
    dict(pk=7,  cat=6, fab=1, name="Khadi Cotton Shirt",       slug="khadi-cotton-shirt",       sku="KC-007", price="999.00",  sale_price=None,     stock=30, featured=False, unit="piece", img="products/product_7_v2.jpg",  tags=["shirt","men","cotton","khadi"],          desc="A classic full-sleeve shirt made from 100% handwoven khadi cotton."),
    dict(pk=8,  cat=1, fab=2, name="Linen Khadi Co-ord Set",   slug="linen-khadi-coord-set",    sku="KC-008", price="2199.00", sale_price="1899.00",stock=18, featured=False, unit="piece", img="products/product_8_v2.jpg",  tags=["coord","women","linen","casual"],        desc="A chic co-ord set featuring a boxy top and wide-leg trousers, crafted from linen blend khadi."),
    dict(pk=9,  cat=4, fab=1, name="Khadi Cotton Fabric",      slug="khadi-cotton-fabric",      sku="KC-009", price="220.00",  sale_price=None,     stock=300,featured=False, unit="metre", img="products/product_9_v2.jpg",  tags=["fabric","cotton","plain","material"],    desc="Smooth plain-weave khadi cotton fabric for stitching kurtas, dresses, and home furnishings."),
    dict(pk=10, cat=2, fab=1, name="Nehru Jacket",             slug="nehru-jacket",             sku="KC-010", price="1899.00", sale_price=None,     stock=22, featured=False, unit="piece", img="products/product_10_v2.jpg", tags=["nehru","jacket","ethnic","men"],         desc="A timeless Nehru-collar jacket in pure khadi cotton."),
    dict(pk=11, cat=3, fab=1, name="Khadi Stole",              slug="khadi-stole",              sku="KC-011", price="499.00",  sale_price=None,     stock=60, featured=False, unit="piece", img="products/product_11_v2.jpg", tags=["stole","accessories","cotton"],          desc="A versatile handwoven khadi stole. Soft and breathable, perfect for year-round use."),
    dict(pk=12, cat=5, fab=1, name="Khadi Maxi Dress",         slug="khadi-maxi-dress",         sku="KC-012", price="1799.00", sale_price="1499.00",stock=16, featured=False, unit="piece", img="products/product_12_v2.jpg", tags=["dress","maxi","women","summer"],         desc="A flowy, relaxed-fit maxi dress in pure khadi cotton."),
    dict(pk=13, cat=4, fab=5, name="Wool Khadi Fabric",        slug="wool-khadi-fabric",        sku="KC-013", price="650.00",  sale_price=None,     stock=120,featured=False, unit="metre", img="products/product_13_v2.jpg", tags=["wool","fabric","winter","warm"],         desc="Handwoven wool khadi thaan for winter wear. Width: 44 inches."),
    dict(pk=14, cat=1, fab=1, name="Straight Fit Kurta",       slug="straight-fit-kurta",       sku="KC-014", price="899.00",  sale_price=None,     stock=35, featured=False, unit="piece", img="products/product_14_v2.jpg", tags=["kurta","straight","casual","cotton"],    desc="A minimalist straight-cut kurta in pure khadi cotton."),
    dict(pk=15, cat=6, fab=2, name="Linen Khadi Shirt",        slug="linen-khadi-shirt",        sku="KC-015", price="1199.00", sale_price=None,     stock=28, featured=False, unit="piece", img="products/product_15_v2.jpg", tags=["shirt","linen","casual","half-sleeve"],  desc="A breezy half-sleeve shirt in linen blend khadi."),
    dict(pk=16, cat=3, fab=3, name="Silk Khadi Stole",         slug="silk-khadi-stole",         sku="KC-016", price="1299.00", sale_price=None,     stock=35, featured=False, unit="piece", img="products/product_16_v2.jpg", tags=["stole","silk","accessories","luxury"],   desc="A shimmering silk-cotton blend stole with a natural handwoven texture."),
    dict(pk=17, cat=2, fab=1, name="Khadi Waistcoat",          slug="khadi-waistcoat",          sku="KC-017", price="1499.00", sale_price=None,     stock=20, featured=False, unit="piece", img="products/product_17_v2.jpg", tags=["waistcoat","jacket","ethnic","men"],     desc="A tailored waistcoat in pure khadi cotton with classic five-button closure."),
    dict(pk=18, cat=5, fab=1, name="Khadi Wrap Dress",         slug="khadi-wrap-dress",         sku="KC-018", price="1699.00", sale_price="1499.00",stock=18, featured=False, unit="piece", img="products/product_18_v2.jpg", tags=["dress","wrap","women","elegant"],        desc="A flattering wrap-style dress in soft khadi cotton."),
    dict(pk=19, cat=1, fab=1, name="Embroidered Kurta",        slug="embroidered-kurta",        sku="KC-019", price="2199.00", sale_price=None,     stock=12, featured=False, unit="piece", img="products/product_19_v2.jpg", tags=["kurta","embroidered","handcraft","luxury"],desc="A beautifully hand-embroidered khadi kurta with delicate chikankari-inspired motifs."),
    dict(pk=20, cat=4, fab=1, name="Dyed Khadi Fabric",        slug="dyed-khadi-fabric",        sku="KC-020", price="320.00",  sale_price=None,     stock=180,featured=False, unit="metre", img="products/product_20_v2.jpg", tags=["fabric","dyed","natural","cotton"],      desc="Handwoven khadi fabric dyed with natural plant-based dyes."),
    dict(pk=21, cat=6, fab=1, name="Mandarin Collar Shirt",    slug="mandarin-collar-shirt",    sku="KC-021", price="1099.00", sale_price=None,     stock=25, featured=False, unit="piece", img="products/product_21_v2.jpg", tags=["shirt","mandarin","formal","khadi"],     desc="A refined full-sleeve khadi shirt with a distinctive mandarin collar."),
]

VARIANTS = [
    dict(product_pk=2,  size="S",  color="Natural White", hex="#F5F0E8", sku="KC-002-S-W",  stock=5),
    dict(product_pk=2,  size="M",  color="Natural White", hex="#F5F0E8", sku="KC-002-M-W",  stock=8),
    dict(product_pk=2,  size="L",  color="Natural White", hex="#F5F0E8", sku="KC-002-L-W",  stock=7),
    dict(product_pk=2,  size="XL", color="Forest Green",  hex="#1B4332", sku="KC-002-XL-G", stock=5),
    dict(product_pk=3,  size="M",  color="Charcoal",      hex="#2C2C2A", sku="KC-003-M-C",  stock=5),
    dict(product_pk=3,  size="L",  color="Charcoal",      hex="#2C2C2A", sku="KC-003-L-C",  stock=5),
    dict(product_pk=3,  size="XL", color="Forest Green",  hex="#1B4332", sku="KC-003-XL-G", stock=5),
    dict(product_pk=7,  size="S",  color="Natural White", hex="#F5F0E8", sku="KC-007-S",    stock=8),
    dict(product_pk=7,  size="M",  color="Natural White", hex="#F5F0E8", sku="KC-007-M",    stock=10),
    dict(product_pk=7,  size="L",  color="Natural White", hex="#F5F0E8", sku="KC-007-L",    stock=7),
    dict(product_pk=7,  size="XL", color="Natural White", hex="#F5F0E8", sku="KC-007-XL",   stock=5),
    dict(product_pk=10, size="M",  color="Natural White", hex="#F5F0E8", sku="KC-010-M",    stock=7),
    dict(product_pk=10, size="L",  color="Natural White", hex="#F5F0E8", sku="KC-010-L",    stock=8),
    dict(product_pk=10, size="XL", color="Natural White", hex="#F5F0E8", sku="KC-010-XL",   stock=7),
    dict(product_pk=14, size="S",  color="Natural White", hex="#F5F0E8", sku="KC-014-S",    stock=8),
    dict(product_pk=14, size="M",  color="Natural White", hex="#F5F0E8", sku="KC-014-M",    stock=12),
    dict(product_pk=14, size="L",  color="Natural White", hex="#F5F0E8", sku="KC-014-L",    stock=10),
    dict(product_pk=14, size="XL", color="Natural White", hex="#F5F0E8", sku="KC-014-XL",   stock=5),
]


class Command(BaseCommand):
    help = 'Seed the database with initial KhadiCraft product catalogue'

    def handle(self, *args, **options):
        self.stdout.write('Seeding categories...')
        cats = {}
        for c in CATEGORIES:
            obj, created = Category.objects.get_or_create(
                slug=c['slug'],
                defaults=dict(name=c['name'], sort_order=c['sort_order'],
                              is_active=True, show_in_menu=True)
            )
            cats[c['pk']] = obj
            if created:
                self.stdout.write(f'  + Category: {obj.name}')

        self.stdout.write('Seeding fabric types...')
        fabs = {}
        for f in FABRIC_TYPES:
            obj, created = FabricType.objects.get_or_create(
                name=f['name'],
                defaults=dict(season=f['season'], is_active=True)
            )
            fabs[f['pk']] = obj
            if created:
                self.stdout.write(f'  + FabricType: {obj.name}')

        self.stdout.write('Seeding products...')
        prods = {}
        for p in PRODUCTS:
            defaults = dict(
                name=p['name'],
                category=cats[p['cat']],
                fabric_type=fabs[p['fab']],
                sku=p['sku'],
                short_description=p['desc'][:120],
                description=p['desc'],
                price=p['price'],
                sale_price=p.get('sale_price'),
                stock=p['stock'],
                unit=p['unit'],
                thumbnail=p['img'],
                is_active=True,
                is_featured=p['featured'],
                is_custom_available=(p['unit'] == 'piece'),
                is_wholesale_available=True,
                wholesale_min_qty=10,
                tags=p['tags'],
                product_type='fabric_meter' if p['unit'] == 'metre' else 'variable',
            )
            obj, created = Product.objects.get_or_create(slug=p['slug'], defaults=defaults)
            if not created:
                # Update thumbnail in case it changed
                Product.objects.filter(slug=p['slug']).update(thumbnail=p['img'], is_active=True)
            prods[p['pk']] = obj
            if created:
                self.stdout.write(f'  + Product: {obj.name}')

        self.stdout.write('Seeding product images...')
        for p in PRODUCTS:
            prod = prods[p['pk']]
            ProductImage.objects.get_or_create(
                product=prod,
                image_path=p['img'],
                defaults=dict(alt_text=p['name'], sort_order=0, is_primary=True)
            )

        self.stdout.write('Seeding variants...')
        for v in VARIANTS:
            prod = prods[v['product_pk']]
            ProductVariant.objects.get_or_create(
                product=prod,
                sku=v['sku'],
                defaults=dict(
                    size=v['size'],
                    color=v['color'],
                    color_hex=v['hex'],
                    stock=v['stock'],
                    is_active=True,
                )
            )

        total = Product.objects.filter(is_active=True).count()
        self.stdout.write(self.style.SUCCESS(
            f'\n✅ Done! {total} active products in database.'
        ))
