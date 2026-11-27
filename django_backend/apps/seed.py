"""
Run with: python manage.py shell < apps/seed.py
Or:       python -c "exec(open('apps/seed.py').read())"
"""
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'khadicraft.settings')
django.setup()

from apps.products.models import Category, FabricType, Product, ProductVariant, ProductImage
from apps.banners.models import Banner
from apps.settings.models import Setting
from django.utils.text import slugify

print("🌱 Seeding KhadiCraft database...")

# ── Clear existing ────────────────────────────────────────────
ProductVariant.objects.all().delete()
ProductImage.objects.all().delete()
Product.objects.all().delete()
Category.objects.all().delete()
FabricType.objects.all().delete()
Banner.objects.all().delete()
print("   Cleared existing data")

# ── Fabric Types ──────────────────────────────────────────────
fabrics = {}
fabric_data = [
    ("Khadi Cotton",  "Pure handspun and handwoven cotton khadi",   "Hand wash in cold water, dry in shade",          "All Season"),
    ("Khadi Silk",    "Fine handwoven silk khadi with natural sheen","Dry clean recommended, store in muslin cloth",   "Winter/Festive"),
    ("Khadi Linen",   "Breathable linen-blend khadi fabric",        "Machine wash gentle, iron while damp",           "Summer"),
    ("Khadi Wool",    "Warm handspun wool khadi for winters",        "Dry clean only, store with naphthalene balls",   "Winter"),
    ("Khadi Silk-Cotton", "Luxurious silk-cotton blend khadi",      "Hand wash cold, do not wring, dry flat",         "All Season"),
    ("Raw Khadi",     "Unprocessed handspun khadi with texture",     "Hand wash cold, natural drying preferred",       "All Season"),
]
for name, desc, care, season in fabric_data:
    f = FabricType.objects.create(name=name, description=desc, care_instructions=care, season=season, is_active=True)
    fabrics[name] = f
print(f"   Created {len(fabrics)} fabric types")

# ── Categories ────────────────────────────────────────────────
cats = {}
cat_data = [
    ("Kurtas & Kurtis",   "kurtas-kurtis",   None),
    ("Sarees",            "sarees",           None),
    ("Suits & Sets",      "suits-sets",       None),
    ("Fabric by Metre",   "fabric-metre",     None),
    ("Sherwanis",         "sherwanis",        None),
    ("Dupattas & Stoles", "dupattas-stoles",  None),
    ("Accessories",       "accessories",      None),
    ("Winter Wear",       "winter-wear",      None),
]
for name, slug, parent in cat_data:
    c = Category.objects.create(
        name=name, slug=slug, is_active=True,
        show_in_menu=True, sort_order=cat_data.index((name, slug, parent))
    )
    cats[slug] = c
print(f"   Created {len(cats)} categories")

# ── Products ──────────────────────────────────────────────────
products_data = [
    # (name, category_slug, fabric_name, price, sale_price, stock, is_featured, product_type, description, tags)
    ("Pure Khadi Cotton Kurta",          "kurtas-kurtis",  "Khadi Cotton",      1299, 999,  45, True,  "simple",
     "Classic straight-cut kurta in pure handspun khadi cotton. Breathable, comfortable and perfect for daily wear. Comes with matching cotton pyjama.",
     ["kurta", "cotton", "daily-wear", "men"]),

    ("Handwoven Khadi Silk Saree",        "sarees",         "Khadi Silk",        4999, 3999, 20, True,  "simple",
     "Elegant handwoven khadi silk saree with intricate zari border. Each piece is unique, crafted by skilled artisans from Varanasi. Comes with matching blouse piece.",
     ["saree", "silk", "festive", "women", "wedding"]),

    ("Khadi Linen Shirt",                 "kurtas-kurtis",  "Khadi Linen",       1599, None, 60, False, "simple",
     "Lightweight linen-blend khadi shirt, perfect for summers. Available in natural off-white and earthy tones. Features mandarin collar and wooden buttons.",
     ["shirt", "linen", "summer", "men"]),

    ("Embroidered Khadi Suit Set",        "suits-sets",     "Khadi Cotton",      3499, 2799, 15, True,  "variable",
     "Three-piece khadi cotton suit set with delicate hand embroidery on the yoke. Includes kurta, bottom and dupatta. Perfect for festive occasions.",
     ["suit", "embroidery", "festive", "women", "set"]),

    ("Raw Khadi Fabric - Per Metre",      "fabric-metre",   "Raw Khadi",          280, None, 200, False, "fabric_meter",
     "Unprocessed natural khadi fabric sold per metre. Ideal for custom tailoring. Width: 44 inches. Available in natural white and grey shades.",
     ["fabric", "raw", "tailoring", "per-metre"]),

    ("Khadi Silk Dupatta",                "dupattas-stoles","Khadi Silk",         899, 699,  35, False, "simple",
     "Lightweight khadi silk dupatta with hand-block printed borders. Adds elegance to any outfit. Available in multiple colors.",
     ["dupatta", "silk", "women", "accessory"]),

    ("Khadi Wool Shawl",                  "winter-wear",    "Khadi Wool",        2199, 1799, 25, True,  "simple",
     "Warm and cozy handspun khadi wool shawl. Perfect for chilly winters. Features traditional motifs woven into the fabric.",
     ["shawl", "wool", "winter", "unisex"]),

    ("Khadi Cotton Kurta Set - Women",    "suits-sets",     "Khadi Cotton",      1899, 1499, 40, True,  "variable",
     "Comfortable women's kurta set in pure khadi cotton. A-line kurta with palazzo pants. Available in earthy tones and pastel shades.",
     ["kurta", "set", "women", "cotton", "casual"]),

    ("Handloom Khadi Silk-Cotton Saree",  "sarees",         "Khadi Silk-Cotton", 3799, 2999, 12, False, "simple",
     "Beautiful silk-cotton blend saree with traditional handloom weave. Lightweight yet lustrous, perfect for all occasions.",
     ["saree", "silk-cotton", "handloom", "women"]),

    ("Khadi Nehru Jacket",                "accessories",    "Khadi Cotton",      2499, 1999, 30, False, "variable",
     "Classic Nehru-collar jacket in khadi cotton. A timeless piece that elevates any ethnic or fusion outfit. Fully lined with cotton.",
     ["jacket", "nehru", "men", "festive"]),

    ("Block Print Khadi Kurta",           "kurtas-kurtis",  "Khadi Cotton",      1499, 1199, 55, True,  "simple",
     "Hand block-printed kurta in khadi cotton. Each print is done by hand, making every piece unique. Relaxed fit, perfect for casual and semi-formal wear.",
     ["kurta", "block-print", "men", "casual"]),

    ("Khadi Linen Fabric - Per Metre",    "fabric-metre",   "Khadi Linen",        350, None, 150, False, "fabric_meter",
     "Premium linen-blend khadi fabric per metre. Ideal for shirts, kurtas and summer garments. Width: 44 inches.",
     ["fabric", "linen", "tailoring", "per-metre"]),

    ("Khadi Cotton Anarkali",             "suits-sets",     "Khadi Cotton",      2799, 2299, 18, True,  "variable",
     "Flowing Anarkali-style kurta in pure khadi cotton with hand embroidery at the hem and neckline. Comes with churidar and dupatta.",
     ["anarkali", "kurta", "women", "festive", "embroidery"]),

    ("Handwoven Stole",                   "dupattas-stoles","Khadi Silk",         699, None, 50, False, "simple",
     "Fine handwoven khadi silk stole. Versatile accessory for men and women. Can be worn as a scarf, stole or dupatta.",
     ["stole", "silk", "unisex", "accessory"]),

    ("Khadi Wool Jacket",                 "winter-wear",    "Khadi Wool",        3999, 3299, 10, False, "variable",
     "Tailored khadi wool jacket for winters. Features traditional kantha stitching on the collar and cuffs. Warm, stylish and sustainable.",
     ["jacket", "wool", "winter", "men", "women"]),

    ("Natural Dye Khadi Saree",           "sarees",         "Khadi Cotton",      2999, None, 22, True,  "simple",
     "Khadi cotton saree dyed with natural plant-based colors. Completely chemical-free. Features a simple woven border. Each piece varies slightly in shade.",
     ["saree", "natural-dye", "cotton", "women", "eco-friendly"]),

    ("Khadi Silk Sherwani",               "sherwanis",      "Khadi Silk",        7999, 6499, 8,  True,  "variable",
     "Regal khadi silk sherwani with intricate hand embroidery and zari work. Perfect for weddings and special occasions. Comes with churidar.",
     ["sherwani", "silk", "men", "wedding", "festive"]),

    ("Khadi Cotton Pyjama Set",           "kurtas-kurtis",  "Khadi Cotton",       899, 749,  70, False, "simple",
     "Comfortable khadi cotton pyjama set for loungewear. Soft, breathable and perfect for home wear. Drawstring waist for a comfortable fit.",
     ["pyjama", "cotton", "men", "loungewear"]),

    ("Handblock Printed Khadi Dupatta",   "dupattas-stoles","Khadi Cotton",        599, 449,  45, False, "simple",
     "Hand block-printed khadi cotton dupatta with vegetable dyes. Each print is unique. Pairs beautifully with any suit or salwar.",
     ["dupatta", "block-print", "cotton", "women"]),

    ("Khadi Silk Fabric - Per Metre",     "fabric-metre",   "Khadi Silk",         650, None, 80,  False, "fabric_meter",
     "Pure khadi silk fabric per metre for premium tailoring. Natural sheen and smooth texture. Width: 36 inches.",
     ["fabric", "silk", "tailoring", "per-metre"]),
]

created_products = []
for name, cat_slug, fabric_name, price, sale_price, stock, is_featured, ptype, desc, tags in products_data:
    slug = slugify(name)
    # ensure unique slug
    base = slug
    i = 1
    while Product.objects.filter(slug=slug).exists():
        slug = f"{base}-{i}"; i += 1

    p = Product.objects.create(
        name=name,
        slug=slug,
        category=cats.get(cat_slug),
        fabric_type=fabrics.get(fabric_name),
        price=price,
        sale_price=sale_price,
        stock=stock,
        is_active=True,
        is_featured=is_featured,
        product_type=ptype,
        description=desc,
        short_description=desc[:120] + "..." if len(desc) > 120 else desc,
        unit='metre' if ptype == 'fabric_meter' else 'piece',
        low_stock_alert=5,
        is_custom_available=cat_slug in ('kurtas-kurtis', 'suits-sets', 'sherwanis'),
        is_wholesale_available=ptype == 'fabric_meter',
        tags=tags,
    )
    created_products.append(p)

print(f"   Created {len(created_products)} products")

# ── Variants for variable products ───────────────────────────
size_colors = {
    "Embroidered Khadi Suit Set":       [("S","Sage Green","#8FAF8F",10), ("M","Sage Green","#8FAF8F",8), ("L","Mustard","#C5933A",7), ("XL","Mustard","#C5933A",5)],
    "Khadi Cotton Kurta Set - Women":   [("S","Dusty Rose","#D4918A",12), ("M","Dusty Rose","#D4918A",10), ("L","Sage","#8FAF8F",8), ("XL","Cream","#F5F0E8",10)],
    "Khadi Cotton Anarkali":            [("S","Indigo","#3D3B8E",6), ("M","Indigo","#3D3B8E",5), ("L","Forest Green","#1B4332",4), ("XL","Maroon","#800000",3)],
    "Khadi Nehru Jacket":               [("S","Off White","#F5F0E8",8), ("M","Off White","#F5F0E8",10), ("L","Charcoal","#36454F",7), ("XL","Charcoal","#36454F",5)],
    "Khadi Wool Jacket":                [("S","Camel","#C19A6B",3), ("M","Camel","#C19A6B",4), ("L","Grey","#808080",3)],
    "Khadi Silk Sherwani":              [("M","Ivory","#FFFFF0",3), ("L","Ivory","#FFFFF0",3), ("XL","Royal Blue","#2447A0",2)],
}

variant_count = 0
for p in created_products:
    if p.name in size_colors:
        for size, color, hex_code, stock in size_colors[p.name]:
            ProductVariant.objects.create(
                product=p, size=size, color=color,
                color_hex=hex_code, stock=stock,
                price=None, is_active=True,
            )
            variant_count += 1

print(f"   Created {variant_count} product variants")

# ── Banners ───────────────────────────────────────────────────
Banner.objects.create(
    title="Pure. Handwoven. Timeless.",
    subtitle="Discover our new collection of authentic khadi fabrics and handcrafted garments.",
    link="/shop",
    button_text="Shop Now",
    position="hero",
    is_active=True,
    sort_order=1,
)
Banner.objects.create(
    title="Custom Tailoring",
    subtitle="Get your dream outfit stitched by our master tailors.",
    link="/custom-tailoring",
    button_text="Book Now",
    position="hero",
    is_active=True,
    sort_order=2,
)
Banner.objects.create(
    title="Wholesale Available",
    subtitle="Special pricing for bulk orders. Apply for wholesale access today.",
    link="/wholesale",
    button_text="Apply Now",
    position="promo",
    is_active=True,
    sort_order=3,
)
print("   Created 3 banners")

# ── Site Settings ─────────────────────────────────────────────
settings_data = [
    ("site.name",          "KhadiCraft by Goldy",                    "text",    "general", "Site Name"),
    ("site.tagline",       "Pure. Handwoven. Timeless.",              "text",    "general", "Tagline"),
    ("site.phone",         "+91-9876543210",                          "text",    "general", "Phone"),
    ("site.email",         "support@khadicraft.com",                  "text",    "general", "Email"),
    ("site.address",       "Rampur Maniharan, Saharanpur, UP, India", "text",    "general", "Address"),
    ("site.currency",      "INR",                                     "text",    "general", "Currency"),
    ("site.currency_symbol","₹",                                      "text",    "general", "Currency Symbol"),
    ("shipping.free_above","999",                                      "number",  "shipping","Free Shipping Above"),
    ("shipping.base_cost", "50",                                       "number",  "shipping","Base Shipping Cost"),
    ("tax.gst_rate",       "18",                                       "number",  "tax",     "GST Rate (%)"),
    ("social.instagram",   "https://instagram.com/khadicraft",        "text",    "social",  "Instagram"),
    ("social.facebook",    "https://facebook.com/khadicraft",         "text",    "social",  "Facebook"),
    ("social.whatsapp",    "+91-9876543210",                          "text",    "social",  "WhatsApp"),
]
for key, value, stype, group, label in settings_data:
    Setting.objects.update_or_create(key=key, defaults={"value": value, "type": stype, "group": group, "label": label})
print(f"   Created {len(settings_data)} settings")

print()
print("✅ Seeding complete!")
print(f"   Categories : {Category.objects.count()}")
print(f"   Fabric Types: {FabricType.objects.count()}")
print(f"   Products   : {Product.objects.count()}")
print(f"   Variants   : {ProductVariant.objects.count()}")
print(f"   Banners    : {Banner.objects.count()}")
print(f"   Settings   : {Setting.objects.count()}")
