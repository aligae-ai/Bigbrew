"""BigBrew - load the full printed menu (Milktea / Iced Coffee / Fruit Tea / Praf) into bigbrew.db.

Usage:   python migrate_menu.py            (uses bigbrew.db beside this file)
         python migrate_menu.py path/to/other.db

Safe to run more than once. It:
  1. makes a backup copy  (bigbrew.db.bak-YYYYmmdd-HHMMSS)
  2. allows the new 'Praf' category in the products table (CHECK constraint)
  3. adds every flavor in 2 sizes: 16oz = Medio, 22oz = Grande
  4. re-uses / renames the old demo drinks that match a menu flavor (keeps their sales history)
  5. hides (is_active = 0) the old demo drinks that are NOT on the menu - nothing is deleted
  6. gives each new drink a recipe (cup + 1 base ingredient) so stock deduction works
"""
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

DB = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "bigbrew.db"

# size -> (cup_size, label, price by category, cup ingredient code, base multiplier)
SIZES = [("M", "Medio", "ING-CUP-16", 1), ("G", "Grande", "ING-CUP-22", 2)]

# category -> (code prefix, name suffix, price Medio, price Grande, base ingredient code, flavors in menu order)
MENU = {
    "Milk Tea": ("MT", " Milk Tea", 29, 39, "ING-TEA-01", [
        "Okinawa", "Matcha", "Cheesecake", "Choco Kisses", "Red Velvet", "Double Dutch",
        "Choco Hazelnut", "Cookies & Cream", "Brown Sugar", "Taro", "Winter Melon",
        "Chocolate", "Strawberry", "Dark Choco", "Salted Caramel"]),
    "Iced Coffee": ("IC", "", 29, 39, "ING-BEAN-01", [
        "Kape Brusko", "Kape Caramel", "Kape Fudge", "Kape Macch", "Kape Moca", "Kape Vanilla",
        "Kape Matcha", "Kape Spanish", "Kape Vietnamese"]),
    "Fruit Tea": ("FT", " Fruit Tea", 29, 39, "ING-TEA-01", [
        "Blueberry", "Green Apple", "Kiwi", "Lemon", "Lychee", "Mango", "Strawberry",
        "Passion Fruit", "Watermelon"]),
    "Praf": ("PF", " Praf", 49, 59, "ING-SYR-01", [
        "Taro", "Melon Dew", "Java Chip", "Chocolate", "Choco Hazelnut", "Caramel Macch", "Matcha",
        "Strawberry", "Vanilla Coffee", "Cookies & Cream", "Creamy Avocado", "Cheesecake",
        "Coffee Jelly", "Moca"]),
}

# old demo drink code -> (category, flavor, size letter) : re-used because it is on the menu
LEGACY = {
    "BB-IC-01M": ("Iced Coffee", "Kape Spanish", "M"), "BB-IC-01G": ("Iced Coffee", "Kape Spanish", "G"),
    "BB-IC-02M": ("Iced Coffee", "Kape Macch", "M"),   "BB-IC-02G": ("Iced Coffee", "Kape Macch", "G"),
    "BB-MT-01M": ("Milk Tea", "Okinawa", "M"),         "BB-MT-01G": ("Milk Tea", "Okinawa", "G"),
    "BB-MT-02M": ("Milk Tea", "Winter Melon", "M"),
    "BB-FT-01M": ("Fruit Tea", "Strawberry", "M"),     "BB-FT-01G": ("Fruit Tea", "Lychee", "G"),
    "BB-CH-01M": ("Milk Tea", "Dark Choco", "M"),
}
# the old demo names - a row is only treated as an old demo drink if its name still matches
LEGACY_NAMES = {
    "BB-IC-01M": "Iced Spanish Latte (Medio)", "BB-IC-01G": "Iced Spanish Latte (Grande)",
    "BB-IC-02M": "Iced Caramel Macchiato (Medio)", "BB-IC-02G": "Iced Caramel Macchiato (Grande)",
    "BB-MT-01M": "Okinawa Milk Tea (Medio)", "BB-MT-01G": "Okinawa Milk Tea (Grande)",
    "BB-MT-02M": "Wintermelon Milk Tea (Medio)",
    "BB-FT-01M": "Strawberry Fruit Tea (Medio)", "BB-FT-01G": "Lychee Fruit Tea (Grande)",
    "BB-CH-01M": "Dark Choco Overload (Medio)",
}
# old demo drinks that are not on the menu -> hidden
RETIRE = {"BB-CH-01G": "Belgian Chocolate (Grande)", "BB-SP-01H": "Hot Matcha Espresso (Hot)",
          "BB-SP-02G": "Cream Cheese Oreo Craze (Grande)"}

START_STOCK, REORDER = 30, 10   # for brand-new drinks (edit later in Products)


def allow_praf(db):
    sql = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='products'").fetchone()[0]
    if "'Praf'" in sql:
        return False
    new_sql = sql.replace("'Fruit Tea',", "'Fruit Tea',\n            'Praf',", 1) \
                 .replace("CREATE TABLE products (", "CREATE TABLE products_new (", 1) \
                 .replace('CREATE TABLE "products" (', "CREATE TABLE products_new (", 1)
    assert "products_new" in new_sql and "'Praf'" in new_sql, "unexpected products table definition"
    idx = [r[0] for r in db.execute(
        "SELECT sql FROM sqlite_master WHERE type='index' AND tbl_name='products' AND sql IS NOT NULL")]
    db.execute("PRAGMA foreign_keys = OFF")
    db.execute("BEGIN")
    db.execute(new_sql)
    db.execute("INSERT INTO products_new SELECT * FROM products")
    db.execute("DROP TABLE products")
    db.execute("ALTER TABLE products_new RENAME TO products")
    for s in idx:
        db.execute(s)
    bad = db.execute("PRAGMA foreign_key_check").fetchall()
    if bad:
        db.execute("ROLLBACK")
        raise RuntimeError(f"foreign key problems, rolled back: {bad}")
    db.execute("COMMIT")
    db.execute("PRAGMA foreign_keys = ON")
    return True


def main():
    if not DB.exists():
        sys.exit(f"Cannot find {DB}")
    backup = DB.with_name(f"{DB.name}.bak-{datetime.now():%Y%m%d-%H%M%S}")
    shutil.copy2(DB, backup)
    print("Backup:", backup.name)

    db = sqlite3.connect(DB, isolation_level=None)
    db.row_factory = sqlite3.Row
    print("Praf category enabled." if allow_praf(db) else "Praf category already enabled.")
    db.execute("PRAGMA foreign_keys = ON")

    ing = {r["product_code"]: r["product_id"] for r in
           db.execute("SELECT product_id, product_code FROM products WHERE item_type='INGREDIENT'")}
    for need in ("ING-CUP-16", "ING-CUP-22", "ING-TEA-01", "ING-BEAN-01", "ING-SYR-01"):
        if need not in ing:
            sys.exit(f"Missing ingredient {need} - cannot create recipes.")

    db.execute("BEGIN")
    # free the old codes first so renaming can never collide
    legacy_ids = {}
    for code, target in LEGACY.items():
        r = db.execute("SELECT product_id FROM products WHERE product_code=? AND name=?", (code, LEGACY_NAMES[code])).fetchone()
        if r:
            legacy_ids[target] = r["product_id"]
            db.execute("UPDATE products SET product_code=? WHERE product_id=?", (f"TMP-{r['product_id']}", r["product_id"]))

    added = updated = 0
    for cat, (pre, suffix, p_m, p_g, base, flavors) in MENU.items():
        for n, flavor in enumerate(flavors, 1):
            for letter, size, cup_code, mult in SIZES:
                code = f"BB-{pre}-{n:02d}{letter}"
                name = f"{flavor}{suffix} ({size})"
                price = p_m if letter == "M" else p_g
                pid = legacy_ids.get((cat, flavor, letter))
                if pid is None:
                    r = db.execute("SELECT product_id FROM products WHERE product_code=?", (code,)).fetchone()
                    pid = r["product_id"] if r else None
                if pid is not None:
                    db.execute("UPDATE products SET product_code=?, name=?, category=?, item_type='BEVERAGE', cup_size=?,"
                               " unit='cup', unit_price=?, is_active=1 WHERE product_id=?",
                               (code, name, cat, size, price, pid))
                    updated += 1
                else:
                    pid = db.execute(
                        "INSERT INTO products(product_code,name,category,item_type,cup_size,unit,unit_price,"
                        "quantity_in_stock,reorder_level) VALUES(?,?,?,?,?,?,?,?,?)",
                        (code, name, cat, "BEVERAGE", size, "cup", price, START_STOCK, REORDER)).lastrowid
                    db.execute("INSERT OR IGNORE INTO product_ingredients(beverage_product_id,ingredient_product_id,quantity_per_sale)"
                               " VALUES(?,?,1)", (pid, ing[cup_code]))
                    db.execute("INSERT OR IGNORE INTO product_ingredients(beverage_product_id,ingredient_product_id,quantity_per_sale)"
                               " VALUES(?,?,?)", (pid, ing[base], mult))
                    added += 1

    for code, old_name in RETIRE.items():
        db.execute("UPDATE products SET is_active=0 WHERE product_code=? AND name=?", (code, old_name))
    # any legacy row that could not be mapped keeps a TMP code - make it readable and hide it
    for r in db.execute("SELECT product_id FROM products WHERE product_code LIKE 'TMP-%'").fetchall():
        db.execute("UPDATE products SET product_code=?, is_active=0 WHERE product_id=?",
                   (f"OLD-{r['product_id']}", r["product_id"]))
    db.execute("COMMIT")

    print(f"New drinks added: {added}   Existing rows updated/re-used: {updated}")
    for cat in MENU:
        n = db.execute("SELECT COUNT(*) FROM products WHERE category=? AND item_type='BEVERAGE' AND is_active=1", (cat,)).fetchone()[0]
        print(f"  {cat:12s} {n} active items")
    db.close()


if __name__ == "__main__":
    main()
