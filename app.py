"""BigBrew Inventory & Sales Management System (Flask + SQLite).

Run:  pip install flask
      python app.py        ->  http://127.0.0.1:5000
"""
import functools
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash

import config

MYSQL = config.DB_ENGINE.lower() == "mysql"
if MYSQL:
    import pymysql
    import pymysql.cursors
    DB_ERRORS = (pymysql.MySQLError,)
else:
    DB_ERRORS = (sqlite3.Error,)
LOCK = " FOR UPDATE" if MYSQL else ""

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config.update(SECRET_KEY="change-this-secret-key", DATABASE=BASE_DIR / "bigbrew.db")

# True  = a sale also reduces the beverage's own stock (ready cups) besides its recipe ingredients.
# False = a sale only reduces the recipe ingredients (cups, beans, syrup...).
DEDUCT_BEVERAGE_STOCK = True

CATEGORIES = ["Milk Tea", "Iced Coffee", "Fruit Tea", "Praf", "Chocolate Drinks", "Specialty",
              "Coffee Beans", "Tea & Powders", "Cups & Packaging", "Syrups & Dairy"]
SIZES = ["Medio", "Grande", "Hot", "N/A"]


# ---------- database ----------
class DB:
    """Maliit na wrapper para pareho ang gamit sa SQLite at MySQL."""

    def __init__(self):
        if MYSQL:
            self.conn = pymysql.connect(cursorclass=pymysql.cursors.DictCursor, autocommit=True,
                                        charset="utf8mb4", **config.MYSQL)
        else:
            self.conn = sqlite3.connect(app.config["DATABASE"], isolation_level=None)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")

    def execute(self, sql, args=()):
        if MYSQL:
            cur = self.conn.cursor()
            cur.execute(sql.replace("?", "%s"), tuple(args))
            return cur
        return self.conn.execute(sql, args)

    def begin(self):
        if MYSQL:
            self.conn.begin()
        else:
            self.conn.execute("BEGIN IMMEDIATE")

    def commit(self):
        self.conn.commit() if MYSQL else self.conn.execute("COMMIT")

    def rollback(self):
        self.conn.rollback() if MYSQL else self.conn.execute("ROLLBACK")

    def close(self):
        self.conn.close()


def get_db():
    if "db" not in g:
        g.db = DB()
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()


@contextmanager
def tx():
    db = get_db()
    db.begin()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def q(sql, args=()):
    return get_db().execute(sql, args).fetchall()


def q1(sql, args=()):
    return get_db().execute(sql, args).fetchone()


# ---------- auth / helpers ----------
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


app.jinja_env.globals["csrf"] = lambda: Markup(
    f'<input type="hidden" name="_csrf" value="{csrf_token()}">')
app.jinja_env.filters["peso"] = lambda v: f"₱{float(v or 0):,.2f}"
app.jinja_env.globals.update(CATEGORIES=CATEGORIES, SIZES=SIZES)


@app.before_request
def load_user():
    g.user = None
    if session.get("uid"):
        g.user = q1("SELECT * FROM users WHERE user_id=? AND is_active=1", (session["uid"],))
    if request.method == "POST" and request.form.get("_csrf") != session.get("_csrf"):
        abort(400)


def login_required(admin=False):
    def deco(f):
        @functools.wraps(f)
        def wrapper(*a, **k):
            if not g.user:
                return redirect(url_for("login", next=request.path))
            if admin and g.user["role"] != "admin":
                abort(403)
            return f(*a, **k)
        return wrapper
    return deco


def stock_needs(items):
    """items = [(product_id, qty)] -> {product_id: units of stock required}"""
    need = {}
    for pid, qty in items:
        if DEDUCT_BEVERAGE_STOCK:
            need[pid] = need.get(pid, 0) + qty
        for r in q("SELECT ingredient_product_id i, quantity_per_sale n FROM product_ingredients "
                   "WHERE beverage_product_id=?", (pid,)):
            need[r["i"]] = need.get(r["i"], 0) + r["n"] * qty
    return need


def to_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def to_float(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", msg="Only the admin has access to this."), 403


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", msg="The page you are looking for does not exist."), 404


# ---------- login ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = q1("SELECT * FROM users WHERE username=? AND is_active=1", (request.form["username"].strip(),))
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session.clear()
            session["uid"] = u["user_id"]
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("dashboard"))
        flash("Mali ang username o password.", "error")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- dashboard ----------
@app.route("/")
@login_required()
def dashboard():
    today = datetime.now().strftime("%Y-%m-%d")
    week = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(6, -1, -1)]
    by_day = {str(r["d"]): float(r["t"]) for r in q(
        "SELECT CAST(DATE(sale_datetime) AS CHAR) d, SUM(total_amount) t FROM sales "
        "WHERE status='COMPLETED' AND DATE(sale_datetime)>=? GROUP BY d", (week[0],))}
    chart = [(d[5:], by_day.get(d, 0)) for d in week]
    stats = q1("SELECT COUNT(*) n, COALESCE(SUM(total_amount),0) t FROM sales WHERE status='COMPLETED'")
    today_stats = q1("SELECT COUNT(*) n, COALESCE(SUM(total_amount),0) t FROM sales "
                     "WHERE status='COMPLETED' AND DATE(sale_datetime)=?", (today,))
    low = q("SELECT * FROM products WHERE is_active=1 AND quantity_in_stock<=reorder_level "
            "ORDER BY quantity_in_stock*1.0/NULLIF(reorder_level,0), name")
    top = q("SELECT p.name, SUM(si.quantity) qty, SUM(si.line_subtotal) amt FROM sale_items si "
            "JOIN sales s ON s.sale_id=si.sale_id JOIN products p ON p.product_id=si.product_id "
            "WHERE s.status='COMPLETED' GROUP BY p.product_id ORDER BY qty DESC LIMIT 5")
    recent = q("SELECT s.*, u.full_name FROM sales s JOIN users u ON u.user_id=s.user_id "
               "ORDER BY sale_datetime DESC LIMIT 5")
    return render_template("dashboard.html", stats=stats, today_stats=today_stats, chart=chart,
                           max_day=max([c[1] for c in chart] + [1]), low=low, top=top, recent=recent)


# ---------- POS / sales ----------
@app.route("/pos", methods=["GET", "POST"])
@login_required()
def pos():
    bevs = q("SELECT * FROM products WHERE item_type='BEVERAGE' AND is_active=1 ORDER BY "
             "CASE category WHEN 'Milk Tea' THEN 1 WHEN 'Iced Coffee' THEN 2 WHEN 'Fruit Tea' THEN 3 "
             "WHEN 'Praf' THEN 4 ELSE 5 END, SUBSTR(product_code, 1, 8), unit_price")
    if request.method == "POST":
        items = [(p["product_id"], to_int(request.form.get(f"qty_{p['product_id']}")))
                 for p in bevs]
        items = [(pid, n) for pid, n in items if n > 0]
        if not items:
            flash("Choose at least one drink first.", "error")
            return redirect(url_for("pos"))
        prices = {p["product_id"]: p for p in bevs}
        try:
            with tx() as db:
                need = stock_needs(items)
                short = []
                for pid, n in need.items():
                    row = db.execute("SELECT name, quantity_in_stock s FROM products WHERE product_id=?" + LOCK, (pid,)).fetchone()
                    if row["s"] < n:
                        short.append(f"{row['name']} (kailangan {n}, may {row['s']})")
                if short:
                    raise ValueError("Insufficient stock: " + "; ".join(short))
                total = sum(prices[pid]["unit_price"] * n for pid, n in items)
                sid = db.execute("INSERT INTO sales(user_id, total_amount) VALUES(?,?)",
                                 (g.user["user_id"], total)).lastrowid
                for pid, n in items:
                    p = prices[pid]
                    db.execute("INSERT INTO sale_items(sale_id,product_id,quantity,unit_price_at_sale,"
                               "cup_size_at_sale,line_subtotal) VALUES(?,?,?,?,?,?)",
                               (sid, pid, n, p["unit_price"], p["cup_size"], p["unit_price"] * n))
                for pid, n in need.items():
                    db.execute("UPDATE products SET quantity_in_stock=quantity_in_stock-? WHERE product_id=?", (n, pid))
            flash(f"Sale #{sid} recorded. Total: ₱{total:,.2f}", "ok")
            return redirect(url_for("sale_detail", sale_id=sid))
        except ValueError as e:
            flash(str(e), "error")
            return redirect(url_for("pos"))
    return render_template("pos.html", bevs=bevs)


@app.route("/sales")
@login_required()
def sales():
    d1, d2, st = request.args.get("from", ""), request.args.get("to", ""), request.args.get("status", "")
    sql, args = ("SELECT s.*, u.full_name, (SELECT SUM(quantity) FROM sale_items WHERE sale_id=s.sale_id) item_count "
                 "FROM sales s JOIN users u ON u.user_id=s.user_id WHERE 1=1"), []
    if d1:
        sql += " AND DATE(sale_datetime)>=?"; args.append(d1)
    if d2:
        sql += " AND DATE(sale_datetime)<=?"; args.append(d2)
    if st in ("COMPLETED", "VOID"):
        sql += " AND s.status=?"; args.append(st)
    rows = q(sql + " ORDER BY sale_datetime DESC", args)
    total = sum(r["total_amount"] for r in rows if r["status"] == "COMPLETED")
    return render_template("sales.html", rows=rows, total=total, d1=d1, d2=d2, st=st)


@app.route("/sales/<int:sale_id>")
@login_required()
def sale_detail(sale_id):
    s = q1("SELECT s.*, u.full_name FROM sales s JOIN users u ON u.user_id=s.user_id WHERE sale_id=?", (sale_id,))
    if not s:
        abort(404)
    items = q("SELECT si.*, p.name FROM sale_items si JOIN products p ON p.product_id=si.product_id "
              "WHERE sale_id=?", (sale_id,))
    return render_template("sale.html", s=s, items=items)


@app.route("/sales/<int:sale_id>/receipt")
@login_required()
def receipt(sale_id):
    s = q1("SELECT s.*, u.full_name FROM sales s JOIN users u ON u.user_id=s.user_id WHERE sale_id=?", (sale_id,))
    if not s:
        abort(404)
    items = q("SELECT si.*, p.name FROM sale_items si JOIN products p ON p.product_id=si.product_id "
              "WHERE sale_id=?", (sale_id,))
    return render_template("receipt.html", s=s, items=items)


@app.route("/sales/<int:sale_id>/void", methods=["POST"])
@login_required(admin=True)
def void_sale(sale_id):
    s = q1("SELECT * FROM sales WHERE sale_id=?", (sale_id,))
    if not s or s["status"] == "VOID":
        abort(404)
    with tx() as db:
        items = [(r["product_id"], r["quantity"]) for r in
                 db.execute("SELECT product_id, quantity FROM sale_items WHERE sale_id=?", (sale_id,))]
        for pid, n in stock_needs(items).items():
            db.execute("UPDATE products SET quantity_in_stock=quantity_in_stock+? WHERE product_id=?", (n, pid))
        db.execute("UPDATE sales SET status='VOID' WHERE sale_id=?", (sale_id,))
    flash(f"Sale #{sale_id} Voided and stock returned.", "ok")
    return redirect(url_for("sale_detail", sale_id=sale_id))


# ---------- products / inventory ----------
@app.route("/products")
@login_required()
def products():
    text, cat, typ = request.args.get("q", "").strip(), request.args.get("category", ""), request.args.get("type", "")
    low_only = request.args.get("low") == "1"
    sql, args = "SELECT * FROM products WHERE 1=1", []
    if text:
        sql += " AND (name LIKE ? OR product_code LIKE ?)"; args += [f"%{text}%"] * 2
    if cat:
        sql += " AND category=?"; args.append(cat)
    if typ in ("BEVERAGE", "INGREDIENT"):
        sql += " AND item_type=?"; args.append(typ)
    if low_only:
        sql += " AND quantity_in_stock<=reorder_level"
    return render_template("products.html", rows=q(sql + " ORDER BY item_type, category, name", args),
                           text=text, cat=cat, typ=typ, low_only=low_only)


def product_from_form():
    f = request.form
    return (f["product_code"].strip(), f["name"].strip(), f["category"], f["item_type"], f["cup_size"],
            f["unit"].strip() or "cup", to_float(f["unit_price"]), to_int(f["quantity_in_stock"]),
            to_int(f["reorder_level"]))


@app.route("/products/new", methods=["GET", "POST"])
@login_required(admin=True)
def product_new():
    if request.method == "POST":
        try:
            get_db().execute("INSERT INTO products(product_code,name,category,item_type,cup_size,unit,"
                             "unit_price,quantity_in_stock,reorder_level) VALUES(?,?,?,?,?,?,?,?,?)",
                             product_from_form())
            flash("Product added.", "ok")
            return redirect(url_for("products"))
        except DB_ERRORS as e:
            flash(f"Not saved: {e}", "error")
    return render_template("product_form.html", p=request.form or None, recipe=[], ingredients=[])


@app.route("/products/<int:pid>/edit", methods=["GET", "POST"])
@login_required(admin=True)
def product_edit(pid):
    p = q1("SELECT * FROM products WHERE product_id=?", (pid,))
    if not p:
        abort(404)
    if request.method == "POST":
        try:
            get_db().execute("UPDATE products SET product_code=?,name=?,category=?,item_type=?,cup_size=?,unit=?,"
                             "unit_price=?,quantity_in_stock=?,reorder_level=? WHERE product_id=?",
                             product_from_form() + (pid,))
            flash("Product updated.", "ok")
            return redirect(url_for("products"))
        except DB_ERRORS as e:
            flash(f"Not saved: {e}", "error")
    recipe = q("SELECT r.recipe_id, r.quantity_per_sale, i.name, i.unit FROM product_ingredients r "
               "JOIN products i ON i.product_id=r.ingredient_product_id WHERE r.beverage_product_id=?", (pid,))
    ingredients = q("SELECT product_id, name FROM products WHERE item_type='INGREDIENT' ORDER BY name")
    return render_template("product_form.html", p=p, recipe=recipe, ingredients=ingredients)


@app.route("/products/<int:pid>/toggle", methods=["POST"])
@login_required(admin=True)
def product_toggle(pid):
    get_db().execute("UPDATE products SET is_active=1-is_active WHERE product_id=?", (pid,))
    return redirect(request.referrer or url_for("products"))


@app.route("/products/<int:pid>/recipe", methods=["POST"])
@login_required(admin=True)
def recipe_add(pid):
    try:
        get_db().execute("INSERT INTO product_ingredients(beverage_product_id,ingredient_product_id,quantity_per_sale)"
                         " VALUES(?,?,?)", (pid, to_int(request.form["ingredient"]), to_int(request.form["qty"], 1)))
    except DB_ERRORS:
        flash("That ingredient is already in the recipe, or the quantity is invalid.", "error")
    return redirect(url_for("product_edit", pid=pid))


@app.route("/recipe/<int:rid>/delete", methods=["POST"])
@login_required(admin=True)
def recipe_delete(rid):
    r = q1("SELECT beverage_product_id b FROM product_ingredients WHERE recipe_id=?", (rid,))
    if not r:
        abort(404)
    get_db().execute("DELETE FROM product_ingredients WHERE recipe_id=?", (rid,))
    return redirect(url_for("product_edit", pid=r["b"]))


# ---------- restocks ----------
@app.route("/restocks", methods=["GET", "POST"])
@login_required()
def restocks():
    if request.method == "POST":
        pid, sid, qty = to_int(request.form["product_id"]), to_int(request.form["supplier_id"]), to_int(request.form["qty"])
        if qty <= 0:
            flash("The quantity must be greater than 0.", "error")
        else:
            with tx() as db:
                db.execute("INSERT INTO restocks(product_id,supplier_id,user_id,quantity_received,notes) VALUES(?,?,?,?,?)",
                           (pid, sid, g.user["user_id"], qty, request.form["notes"].strip()))
                db.execute("UPDATE products SET quantity_in_stock=quantity_in_stock+? WHERE product_id=?", (qty, pid))
            flash("Restock recorded and stock updated.", "ok")
        return redirect(url_for("restocks"))
    rows = q("SELECT r.*, p.name product, s.name supplier, u.full_name FROM restocks r "
             "JOIN products p ON p.product_id=r.product_id JOIN suppliers s ON s.supplier_id=r.supplier_id "
             "JOIN users u ON u.user_id=r.user_id ORDER BY received_at DESC")
    return render_template("restocks.html", rows=rows,
                           products=q("SELECT product_id,name,quantity_in_stock FROM products WHERE is_active=1 ORDER BY item_type DESC, name"),
                           suppliers=q("SELECT supplier_id,name FROM suppliers WHERE is_active=1 ORDER BY name"))


# ---------- suppliers ----------
@app.route("/suppliers")
@login_required()
def suppliers():
    return render_template("suppliers.html", rows=q("SELECT * FROM suppliers ORDER BY is_active DESC, name"))


@app.route("/suppliers/new", methods=["GET", "POST"])
@app.route("/suppliers/<int:sid>/edit", methods=["GET", "POST"])
@login_required(admin=True)
def supplier_form(sid=None):
    s = q1("SELECT * FROM suppliers WHERE supplier_id=?", (sid,)) if sid else None
    if sid and not s:
        abort(404)
    if request.method == "POST":
        vals = (request.form["name"].strip(), request.form["business_contact"].strip(), request.form["notes"].strip())
        try:
            if sid:
                get_db().execute("UPDATE suppliers SET name=?,business_contact=?,notes=? WHERE supplier_id=?", vals + (sid,))
            else:
                get_db().execute("INSERT INTO suppliers(name,business_contact,notes) VALUES(?,?,?)", vals)
            flash("Supplier saved.", "ok")
            return redirect(url_for("suppliers"))
        except DB_ERRORS as e:
            flash(f"Not saved: {e}", "error")
    return render_template("supplier_form.html", s=s)


@app.route("/suppliers/<int:sid>/toggle", methods=["POST"])
@login_required(admin=True)
def supplier_toggle(sid):
    get_db().execute("UPDATE suppliers SET is_active=1-is_active WHERE supplier_id=?", (sid,))
    return redirect(url_for("suppliers"))


# ---------- users ----------
@app.route("/users", methods=["GET", "POST"])
@login_required(admin=True)
def users():
    if request.method == "POST":
        f = request.form
        if len(f["password"]) < 6:
            flash("The password must be at least 6 characters long.", "error")
        else:
            try:
                get_db().execute("INSERT INTO users(username,full_name,password_hash,role) VALUES(?,?,?,?)",
                                 (f["username"].strip(), f["full_name"].strip(),
                                  generate_password_hash(f["password"]), f["role"]))
                flash("User added.", "ok")
            except DB_ERRORS as e:
                flash(f"Not saved: {e}", "error")
        return redirect(url_for("users"))
    return render_template("users.html", rows=q("SELECT * FROM users ORDER BY is_active DESC, username"))


@app.route("/users/<int:uid>/toggle", methods=["POST"])
@login_required(admin=True)
def user_toggle(uid):
    if uid == g.user["user_id"]:
        flash("You cannot disable your own account.", "error")
    else:
        get_db().execute("UPDATE users SET is_active=1-is_active WHERE user_id=?", (uid,))
    return redirect(url_for("users"))


@app.route("/users/<int:uid>/password", methods=["POST"])
@login_required(admin=True)
def user_password(uid):
    if len(request.form["password"]) < 6:
        flash("The password must be at least 6 characters long.", "error")
    else:
        get_db().execute("UPDATE users SET password_hash=? WHERE user_id=?",
                         (generate_password_hash(request.form["password"]), uid))
        flash("Password updated.", "ok")
    return redirect(url_for("users"))


if __name__ == "__main__":
    app.run(debug=True)
