"""
From the screenshot:
- product_16_v2.jpg (ID 36) shows the BEIGE FLORAL SAREE but is named "Khadi Wool Collarless Jacket"
- product_17_v2.jpg (ID 37) shows the BROWN JACKET but is named "Khadi Handwoven Floral Saree"

These names need to be swapped to match their images.
"""
import sqlite3, json

con = sqlite3.connect(r'django_backend\khadicraft_db.sqlite3')
con.row_factory = sqlite3.Row

# Print current state first
print("BEFORE:")
for r in con.execute("select p.id, p.name, p.category_id, pi.image_path from products p join product_images pi on pi.product_id=p.id where p.id in (36,37) order by p.id"):
    print(f"  ID {r['id']}: {r['name']}  |  image: {r['image_path']}  |  cat_id: {r['category_id']}")

cur = con.cursor()

# ID 36 → image product_16_v2.jpg = BEIGE FLORAL SAREE → correct name + category
cur.execute("""
    UPDATE products SET
        name=?,
        slug=?,
        category_id=?,
        short_description=?,
        description=?,
        tags=?
    WHERE id=36
""", (
    "Khadi Handwoven Floral Saree",
    "khadi-handwoven-floral-saree-beige",
    14,  # Dresses (saree)
    "Handwoven khadi saree in natural beige with hand-painted black floral motifs and rust border",
    "A graceful handwoven khadi saree in natural beige with hand-painted botanical floral motifs in black and a warm rust contrast border. The raw khadi texture and artisan brushwork create a saree rooted in Indian craft tradition. Comes with matching blouse piece.",
    json.dumps(["saree", "hand-painted", "floral", "handwoven", "beige", "women", "artisan"]),
))
cur.execute("UPDATE product_images SET alt_text=? WHERE product_id=36",
            ("Khadi Handwoven Floral Saree with Black Motifs and Rust Border",))

# ID 37 → image product_17_v2.jpg = BROWN COLLARLESS JACKET → correct name + category
cur.execute("""
    UPDATE products SET
        name=?,
        slug=?,
        category_id=?,
        short_description=?,
        description=?,
        tags=?
    WHERE id=37
""", (
    "Khadi Wool Collarless Jacket",
    "khadi-wool-collarless-jacket",
    11,  # Blazers & Jackets
    "Full-sleeve collarless jacket in brown khadi wool blend with herringbone weave",
    "A sharp full-sleeve collarless jacket in brown khadi wool blend with herringbone weave. Features a clean button-front closure and relaxed structured silhouette. Ideal for layering over kurtas or shirts during cooler months and festivals.",
    json.dumps(["jacket", "wool", "collarless", "brown", "full-sleeve", "men", "winter"]),
))
cur.execute("UPDATE product_images SET alt_text=? WHERE product_id=37",
            ("Khadi Wool Collarless Jacket in Brown",))

con.commit()

print("\nAFTER:")
for r in con.execute("select p.id, p.name, p.category_id, pi.image_path from products p join product_images pi on pi.product_id=p.id where p.id in (36,37) order by p.id"):
    print(f"  ID {r['id']}: {r['name']}  |  image: {r['image_path']}  |  cat_id: {r['category_id']}")

con.close()
print("\n✅ Swap fixed.")
