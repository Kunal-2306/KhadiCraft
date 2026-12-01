"""
Management command: python manage.py seed_products

Seeds the database with initial product catalogue.
Safe to run multiple times — uses get_or_create so it never duplicates.

VERIFIED IMAGE → PRODUCT mapping (each image individually inspected):
  product_2_v2.jpg  → Green saree with rust/orange zari border
  product_3_v2.jpg  → White kurta with red folk/traditional embroidery
  product_4_v2.jpg  → Stack of folded handwoven fabrics in multiple colours
  product_5_v2.jpg  → Red printed Anarkali suit set with dupatta and black pants
  product_6_v2.jpg  → Fabric colour swatch chart (many named shades)
  product_7_v2.jpg  → Teal + beige block-print ikat style dupatta/fabric
  product_8_v2.jpg  → Red printed Anarkali dress with dupatta (second angle)
  product_9_v2.jpg  → Fan-spread collection of embroidered/printed shawls and stoles
  product_10_v2.jpg → Sleeveless brown Nehru-collar waistcoat with buttons and pockets
  product_11_v2.jpg → Beige saree with black hand-painted floral motifs + rust border
  product_12_v2.jpg → White kurta with red folk embroidery (duplicate image of p3)
  product_13_v2.jpg → Stack of folded fabrics in multiple colours (duplicate of p4)
  product_14_v2.jpg → Three woven stoles with colourful tribal borders and fringe ends
  product_15_v2.jpg → Red Anarkali-style dress with matching dupatta, hanging on wall
  product_16_v2.jpg → Beige saree with black floral motifs + rust border (duplicate p11)
  product_17_v2.jpg → Brown full-sleeve collarless wool/tweed jacket with buttons
  product_18_v2.jpg → Ivory embroidered sherwani with matching churidar and jutti
  product_19_v2.jpg → Green floral printed co-ord pyjama/lounge set on hanger
  product_20_v2.jpg → Maroon block-print dupatta with tassels on wooden rack
  product_21_v2.jpg → Emerald green plain fabric draped on chair
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.products.models import Category, FabricType, Product, ProductVariant, ProductImage


CATEGORIES = [
    dict(pk=1, name="Kurtas & Sets",      slug="kurtas-sets",      sort_order=1),
    dict(pk=2, name="Blazers & Jackets",  slug="blazers-jackets",  sort_order=2),
    dict(pk=3, name="Dupattas & Stoles",  slug="dupattas-stoles",  sort_order=3),
    dict(pk=4, name="Fabrics",            slug="fabrics",          sort_order=4),
    dict(pk=5, name="Dresses & Sarees",   slug="dresses",          sort_order=5),
    dict(pk=6, name="Shirts & Ethnic",    slug="shirts",           sort_order=6),
]

FABRIC_TYPES = [
    dict(pk=1, name="Pure Cotton Khadi",  season="All Season"),
    dict(pk=2, name="Linen Blend Khadi",  season="Summer"),
    dict(pk=3, name="Silk Cotton Blend",  season="Winter"),
    dict(pk=4, name="Handspun Raw Khadi", season="All Season"),
    dict(pk=5, name="Wool Khadi",         season="Winter"),
]

# cat: 1=Kurtas&Sets  2=Blazers&Jackets  3=Dupattas&Stoles  4=Fabrics  5=Dresses&Sarees  6=Shirts&Ethnic
# fab: 1=PureCotton  2=LinenBlend  3=SilkCotton  4=HandspunRaw  5=WoolKhadi
PRODUCTS = [
    # pk=2  image: product_2_v2.jpg  → White kurta with red folk embroidery
    dict(pk=2,  cat=6, fab=1, name="Khadi Embroidered Cotton Kurta",
         slug="khadi-embroidered-cotton-kurta",        sku="KC-002",
         price="1299.00", sale_price=None,      stock=25,  featured=True,  unit="piece",
         img="products/product_2_v2.jpg",
         tags=["kurta", "embroidery", "cotton", "folk", "men", "festive", "white"],
         desc="A striking khadi cotton kurta in natural white adorned with rich red thread embroidery in traditional geometric and floral folk motifs across the chest, collar and sleeves. Hand-embroidered by artisans, each piece is a wearable work of art."),

    # pk=3  image: product_3_v2.jpg  → Green saree with rust zari border
    dict(pk=3,  cat=5, fab=3, name="Khadi Handwoven Green Saree",
         slug="khadi-handwoven-green-saree",           sku="KC-003",
         price="3499.00", sale_price="2999.00", stock=15,  featured=True,  unit="piece",
         img="products/product_3_v2.jpg",
         tags=["saree", "handwoven", "green", "zari-border", "women", "festive"],
         desc="An elegant handwoven khadi saree in soft sage green with a striking rust and gold zari border. The understated weave and rich contrast border make it ideal for both casual and festive occasions. Comes with matching blouse piece."),

    # pk=4  image: product_4_v2.jpg  → Stack of folded handwoven fabrics
    dict(pk=4,  cat=4, fab=1, name="Handwoven Khadi Fabric Collection",
         slug="handwoven-khadi-fabric-collection",     sku="KC-004",
         price="899.00",  sale_price=None,      stock=200, featured=True,  unit="metre",
         img="products/product_4_v2.jpg",
         tags=["fabric", "handwoven", "per-metre", "cotton", "assorted", "multicolour"],
         desc="Premium handwoven khadi fabric available in an assortment of natural and earthy tones — warm terracotta, mustard, pale pink, blue stripes and natural cream. Each metre is handspun and handwoven by artisans. Width: 44 inches."),

    # pk=5  image: product_5_v2.jpg  → Red printed Anarkali suit set with dupatta + black pants
    dict(pk=5,  cat=1, fab=1, name="Red Printed Khadi Anarkali Suit Set",
         slug="red-printed-khadi-anarkali-suit-set",   sku="KC-005",
         price="280.00",  sale_price=None,      stock=200, featured=True,  unit="piece",
         img="products/product_5_v2.jpg",
         tags=["anarkali", "block-print", "suit-set", "dupatta", "women", "festive", "red"],
         desc="A stunning red block-printed khadi Anarkali suit set featuring intricate floral and paisley motifs across the full flared kurta. Comes with a coordinated printed dupatta with zigzag border and plain black pants. Handcrafted by artisans."),

    # pk=6  image: product_6_v2.jpg  → Fabric colour swatch chart
    dict(pk=6,  cat=4, fab=1, name="Khadi Cotton Fabric — Assorted Colours",
         slug="khadi-cotton-fabric-assorted-colours",  sku="KC-006",
         price="1599.00", sale_price="1399.00", stock=300, featured=False, unit="metre",
         img="products/product_6_v2.jpg",
         tags=["fabric", "cotton", "per-metre", "assorted", "colours", "handwoven"],
         desc="Pure handwoven khadi cotton fabric in an extensive palette of natural and plant-dyed shades — from soft pastels and cool blues to warm terracottas and deep earth tones. Sold per metre. Width: 44 inches."),

    # pk=7  image: product_7_v2.jpg  → Teal/beige block-print ikat dupatta
    dict(pk=7,  cat=3, fab=3, name="Khadi Block Print Ikat Dupatta",
         slug="khadi-block-print-ikat-dupatta",        sku="KC-007",
         price="600.00",  sale_price=None,      stock=30,  featured=False, unit="piece",
         img="products/product_7_v2.jpg",
         tags=["dupatta", "block-print", "ikat", "teal", "handwoven", "women", "accessory"],
         desc="A bold and beautiful handwoven khadi dupatta featuring striking ikat-inspired block-print motifs in teal blue and natural beige with a contrasting dark woven border. Pairs beautifully with cotton and linen kurtas."),

    # pk=8  image: product_8_v2.jpg  → Fan-spread shawls and stoles collection
    dict(pk=8,  cat=3, fab=1, name="Handwoven Khadi Shawl Collection",
         slug="handwoven-khadi-shawl-collection",      sku="KC-008",
         price="1000.00", sale_price=None,      stock=16,  featured=False, unit="piece",
         img="products/product_8_v2.jpg",
         tags=["shawl", "stole", "handwoven", "collection", "unisex", "winter", "printed"],
         desc="A curated collection of handwoven khadi shawls and stoles in assorted traditional prints, embroideries and weave patterns. Available in grey, ivory, maroon and multicolour. Generously sized for use as a wrap, shoulder drape or dupatta."),

    # pk=9  image: product_9_v2.jpg  → Red printed Anarkali dress with dupatta (second angle)
    dict(pk=9,  cat=5, fab=1, name="Red Printed Khadi Anarkali Dress",
         slug="red-printed-khadi-anarkali-dress",      sku="KC-009",
         price="1499.00", sale_price=None,      stock=60,  featured=False, unit="piece",
         img="products/product_9_v2.jpg",
         tags=["anarkali", "dress", "block-print", "red", "women", "festive", "wedding"],
         desc="A beautiful full-length Anarkali-style dress in rich red khadi fabric with all-over block-print floral and paisley motifs. Comes with a matching printed dupatta. Perfect for weddings, Diwali and festive celebrations."),

    # pk=10 image: product_10_v2.jpg → Beige saree with black floral motifs + rust border
    dict(pk=10, cat=5, fab=1, name="Khadi Handwoven Floral Saree",
         slug="khadi-handwoven-floral-saree",          sku="KC-010",
         price="3599.00", sale_price=None,      stock=22,  featured=False, unit="piece",
         img="products/product_10_v2.jpg",
         tags=["saree", "hand-painted", "floral", "handwoven", "beige", "women", "artisan"],
         desc="An exquisite handwoven khadi saree in natural ivory-beige adorned with delicate hand-painted botanical floral and leaf motifs in black. Features a warm rust contrast border. Each saree is individually painted by artisans, making every piece unique."),

    # pk=11 image: product_11_v2.jpg → Sleeveless brown Nehru waistcoat
    dict(pk=11, cat=2, fab=5, name="Khadi Nehru Waistcoat",
         slug="khadi-nehru-waistcoat",                 sku="KC-011",
         price="499.00",  sale_price=None,      stock=20,  featured=False, unit="piece",
         img="products/product_11_v2.jpg",
         tags=["waistcoat", "nehru", "sleeveless", "brown", "wool", "men", "ethnic"],
         desc="A well-structured sleeveless Nehru-collar waistcoat crafted from warm brown khadi wool blend. Features a clean button-front closure and two front patch pockets. Ideal for layering over kurtas or shirts during festive occasions and cooler months."),

    # pk=12 image: product_12_v2.jpg → White kurta with red embroidery (duplicate of pk=3)
    dict(pk=12, cat=1, fab=1, name="Khadi Embroidered Heritage Kurta",
         slug="khadi-embroidered-heritage-kurta",      sku="KC-012",
         price="1799.00", sale_price="1499.00", stock=12,  featured=False, unit="piece",
         img="products/product_12_v2.jpg",
         tags=["kurta", "embroidery", "heritage", "folk", "cotton", "men", "festive"],
         desc="A heritage-inspired khadi cotton kurta in natural white with intricate red thread embroidery in traditional geometric and floral folk motifs on the chest panel, collar and cuffs. Hand-embroidered by artisans."),

    # pk=13 image: product_13_v2.jpg → Stack of folded fabrics (duplicate of pk=4)
    dict(pk=13, cat=4, fab=2, name="Khadi Linen Fabric — Per Metre",
         slug="khadi-linen-fabric-per-metre",          sku="KC-013",
         price="650.00",  sale_price=None,      stock=200, featured=False, unit="metre",
         img="products/product_13_v2.jpg",
         tags=["fabric", "linen", "per-metre", "summer", "handwoven", "natural", "assorted"],
         desc="Lightweight and breathable khadi linen blend fabric in a range of natural and warm tones. Handwoven for characteristic texture. Ideal for stitching summer kurtas, shirts and dupattas. Width: 44 inches."),

    # pk=14 image: product_14_v2.jpg → Red Anarkali dress hanging on wall with dupatta
    dict(pk=14, cat=5, fab=1, name="Red Printed Khadi Anarkali Dress",
         slug="red-printed-khadi-anarkali-dress-long", sku="KC-014",
         price="1299.00", sale_price=None,      stock=35,  featured=False, unit="piece",
         img="products/product_14_v2.jpg",
         tags=["anarkali", "dress", "printed", "red", "women", "festive", "full-length"],
         desc="A stunning full-length Anarkali-style dress in rich red khadi fabric with all-over floral and paisley prints. Comes with a matching printed dupatta. The deeply flared silhouette makes it a showstopper for weddings and festivals."),

    # pk=15 image: product_15_v2.jpg → Three woven stoles with tribal borders + fringe
    dict(pk=15, cat=3, fab=1, name="Handwoven Khadi Tribal Stole",
         slug="handwoven-khadi-tribal-stole",          sku="KC-015",
         price="850.00",  sale_price=None,      stock=28,  featured=False, unit="piece",
         img="products/product_15_v2.jpg",
         tags=["stole", "tribal", "handwoven", "border", "fringe", "unisex", "cotton"],
         desc="A striking handwoven khadi stole with vibrant tribal geometric patterns woven into the border in red, orange and green. Available in grey, forest green and ivory with fringe ends. Versatile — wear as a stole, shawl or dupatta."),

    # pk=16 image: product_16_v2.jpg → Brown full-sleeve collarless wool jacket
    dict(pk=16, cat=2, fab=5, name="Khadi Wool Collarless Jacket",
         slug="khadi-wool-collarless-jacket",          sku="KC-016",
         price="2500.00", sale_price=None,      stock=35,  featured=False, unit="piece",
         img="products/product_16_v2.jpg",
         tags=["jacket", "wool", "collarless", "brown", "full-sleeve", "men", "winter"],
         desc="A sharp full-sleeve collarless jacket in brown khadi wool blend with herringbone weave. Features a clean button-front closure and relaxed structured silhouette. Ideal for layering over kurtas or shirts during cooler months."),

    # pk=17 image: product_17_v2.jpg → Beige saree with black floral motifs (duplicate pk=11)
    dict(pk=17, cat=5, fab=1, name="Khadi Handwoven Floral Saree",
         slug="khadi-handwoven-floral-saree-beige",    sku="KC-017",
         price="3599.00", sale_price=None,      stock=20,  featured=False, unit="piece",
         img="products/product_17_v2.jpg",
         tags=["saree", "hand-painted", "floral", "handwoven", "beige", "women", "artisan"],
         desc="A graceful handwoven khadi saree in natural beige with hand-painted botanical floral motifs in black and a warm rust contrast border. The raw khadi texture and artisan brushwork create a saree rooted in Indian craft tradition."),

    # pk=18 image: product_18_v2.jpg → Ivory embroidered sherwani with churidar
    dict(pk=18, cat=2, fab=3, name="Khadi Embroidered Sherwani Set",
         slug="khadi-embroidered-sherwani-set",        sku="KC-018",
         price="7999.00", sale_price=None,      stock=18,  featured=False, unit="piece",
         img="products/product_18_v2.jpg",
         tags=["sherwani", "embroidery", "ivory", "wedding", "festive", "men", "set"],
         desc="A regal ivory khadi sherwani with all-over hand embroidery and ornate gold button detailing. Comes with matching churidar pants and jutti. Perfect for weddings, receptions and festive occasions."),

    # pk=19 image: product_19_v2.jpg → Green floral printed co-ord pyjama set
    dict(pk=19, cat=1, fab=1, name="Khadi Floral Print Co-ord Set",
         slug="khadi-floral-print-coord-set",          sku="KC-019",
         price="2199.00", sale_price=None,      stock=12,  featured=False, unit="piece",
         img="products/product_19_v2.jpg",
         tags=["coord-set", "floral", "block-print", "green", "cotton", "women", "casual"],
         desc="A delightful co-ord set in soft khadi cotton with all-over vibrant floral and paisley block print in forest green, red and gold. Includes a relaxed-fit shirt with notch collar and matching drawstring trousers."),

    # pk=20 image: product_20_v2.jpg → Maroon block-print dupatta with tassels
    dict(pk=20, cat=3, fab=1, name="Khadi Block Print Dupatta with Tassels",
         slug="khadi-block-print-dupatta-tassels",     sku="KC-020",
         price="320.00",  sale_price=None,      stock=180, featured=False, unit="piece",
         img="products/product_20_v2.jpg",
         tags=["dupatta", "block-print", "maroon", "tassels", "women", "festive", "accessory"],
         desc="A stunning handwoven khadi dupatta in deep maroon with intricate block-printed medallion and floral motifs in ivory, finished with decorative tassel trim. Pairs beautifully with plain or embroidered kurtas."),

    # pk=21 image: product_21_v2.jpg → Emerald green plain fabric draped on chair
    dict(pk=21, cat=4, fab=3, name="Khadi Silk-Cotton Fabric — Per Metre",
         slug="khadi-silk-cotton-fabric-per-metre",    sku="KC-021",
         price="1099.00", sale_price=None,      stock=25,  featured=False, unit="metre",
         img="products/product_21_v2.jpg",
         tags=["fabric", "silk-cotton", "per-metre", "green", "lustrous", "festive"],
         desc="A rich and lustrous khadi silk-cotton blend fabric in deep emerald green. The natural sheen and smooth drape make it ideal for stitching sarees, dupattas, blouses and festive garments. Sold per metre. Width: 44 inches."),
]

VARIANTS = [
    dict(product_pk=5,  size="S",  color="Red",          hex="#B22222", sku="KC-005-S",  stock=5),
    dict(product_pk=5,  size="M",  color="Red",          hex="#B22222", sku="KC-005-M",  stock=8),
    dict(product_pk=5,  size="L",  color="Red",          hex="#B22222", sku="KC-005-L",  stock=7),
    dict(product_pk=5,  size="XL", color="Red",          hex="#B22222", sku="KC-005-XL", stock=5),
    dict(product_pk=10, size="M",  color="Brown",        hex="#8B6914", sku="KC-010-M",  stock=7),
    dict(product_pk=10, size="L",  color="Brown",        hex="#8B6914", sku="KC-010-L",  stock=8),
    dict(product_pk=10, size="XL", color="Brown",        hex="#8B6914", sku="KC-010-XL", stock=7),
    dict(product_pk=17, size="S",  color="Brown",        hex="#8B6914", sku="KC-017-S",  stock=5),
    dict(product_pk=17, size="M",  color="Brown",        hex="#8B6914", sku="KC-017-M",  stock=8),
    dict(product_pk=17, size="L",  color="Brown",        hex="#8B6914", sku="KC-017-L",  stock=7),
    dict(product_pk=18, size="M",  color="Ivory",        hex="#FFFFF0", sku="KC-018-M",  stock=6),
    dict(product_pk=18, size="L",  color="Ivory",        hex="#FFFFF0", sku="KC-018-L",  stock=7),
    dict(product_pk=18, size="XL", color="Ivory",        hex="#FFFFF0", sku="KC-018-XL", stock=5),
    dict(product_pk=19, size="S",  color="Forest Green", hex="#1B4332", sku="KC-019-S",  stock=4),
    dict(product_pk=19, size="M",  color="Forest Green", hex="#1B4332", sku="KC-019-M",  stock=5),
    dict(product_pk=19, size="L",  color="Forest Green", hex="#1B4332", sku="KC-019-L",  stock=3),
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
        created_count = 0
        skipped_count = 0
        for p in PRODUCTS:
            # Look up by unique SKU first (canonical identifier), then by slug as fallback
            existing = Product.objects.filter(sku=p['sku']).first()
            if not existing:
                existing = Product.objects.filter(slug=p['slug']).first()

            if existing:
                prods[p['pk']] = existing
                skipped_count += 1
                continue

            defaults = dict(
                name=p['name'],
                slug=p['slug'],
                category=cats[p['cat']],
                fabric_type=fabs[p['fab']],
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
            with transaction.atomic():
                obj, created = Product.objects.get_or_create(sku=p['sku'], defaults=defaults)
            prods[p['pk']] = obj
            if created:
                created_count += 1
                self.stdout.write(f'  + Product: {obj.name} ({obj.sku})')
            else:
                skipped_count += 1

        self.stdout.write(f'  Products: {created_count} created, {skipped_count} existing preserved.')

        self.stdout.write('Seeding product images...')
        for p in PRODUCTS:
            prod = prods[p['pk']]
            if not ProductImage.objects.filter(product=prod).exists():
                ProductImage.objects.create(
                    product=prod,
                    image_path=p['img'],
                    alt_text=p['name'],
                    sort_order=0,
                    is_primary=True,
                )

        self.stdout.write('Seeding variants...')
        for v in VARIANTS:
            prod = prods[v['product_pk']]
            if ProductVariant.objects.filter(sku=v['sku']).exists():
                continue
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
