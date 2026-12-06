"""
app.py
------
The main file of RetailEdge (Shop Billing and Inventory System).
Flask works like this: each @app.route(...) function is one web page.
The browser asks for a URL, the function runs, and it returns a page (HTML).

Modules (same as the approved synopsis):
  1. Login / Users   2. Products   3. Billing   4. Stock   5. Sales Reports
"""
from datetime import datetime, date
from functools import wraps

from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash)
from werkzeug.security import check_password_hash

from database import get_db, init_db

app = Flask(__name__)
app.secret_key = "change-this-secret-key"   # needed by Flask to keep the login session safe


# ---------------------------------------------------------------------------
# Helpers: login checks
# ---------------------------------------------------------------------------
def login_required(view):
    """Decorator: a page with this can only be opened after logging in."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def owner_required(view):
    """Decorator: only the Shop Owner can open the page (not the Biller)."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        if session["role"] != "owner":
            flash("Only the Shop Owner can open that page.", "error")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# Module 1: Login and Logout
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        db.close()
        # check_password_hash compares the typed password with the stored (scrambled) one
        if user and check_password_hash(user["password_hash"], password):
            session["user"] = user["username"]
            session["name"] = user["full_name"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Dashboard: quick numbers + low stock alerts
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    today = date.today().isoformat()
    today_sales = db.execute(
        "SELECT COALESCE(SUM(total),0) FROM bills WHERE bill_date LIKE ?", (today + "%",)).fetchone()[0]
    today_bills = db.execute(
        "SELECT COUNT(*) FROM bills WHERE bill_date LIKE ?", (today + "%",)).fetchone()[0]
    total_products = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    low_stock = db.execute(
        "SELECT * FROM products WHERE stock <= reorder_level ORDER BY stock").fetchall()
    recent_bills = db.execute(
        "SELECT * FROM bills ORDER BY id DESC LIMIT 5").fetchall()
    db.close()
    return render_template("dashboard.html", today_sales=today_sales,
                           today_bills=today_bills, total_products=total_products,
                           low_stock=low_stock, recent_bills=recent_bills)


# ---------------------------------------------------------------------------
# Module 2: Products (add, edit, delete, search)
# ---------------------------------------------------------------------------
@app.route("/products")
@login_required
def products():
    search = request.args.get("q", "").strip()
    db = get_db()
    if search:
        rows = db.execute(
            "SELECT * FROM products WHERE name LIKE ? OR category LIKE ? ORDER BY name",
            ("%" + search + "%", "%" + search + "%")).fetchall()
    else:
        rows = db.execute("SELECT * FROM products ORDER BY name").fetchall()
    db.close()
    return render_template("products.html", products=rows, search=search)


@app.route("/products/add", methods=["GET", "POST"])
@owner_required
def add_product():
    if request.method == "POST":
        db = get_db()
        cur = db.execute(
            """INSERT INTO products (name, category, price, gst_percent, stock, reorder_level)
               VALUES (?,?,?,?,?,?)""",
            (request.form["name"].strip(), request.form["category"].strip(),
             float(request.form["price"]), float(request.form["gst_percent"]),
             int(request.form["stock"]), int(request.form["reorder_level"])))
        # also note the opening stock in the stock history
        if int(request.form["stock"]) > 0:
            db.execute("INSERT INTO stock_log (product_id, change, reason, log_date) VALUES (?,?,?,?)",
                       (cur.lastrowid, int(request.form["stock"]), "Opening stock", now()))
        db.commit()
        db.close()
        flash("Product added.", "success")
        return redirect(url_for("products"))
    return render_template("product_form.html", product=None)


@app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@owner_required
def edit_product(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        db.close()
        return redirect(url_for("products"))
    if request.method == "POST":
        db.execute(
            """UPDATE products SET name=?, category=?, price=?, gst_percent=?, reorder_level=?
               WHERE id=?""",
            (request.form["name"].strip(), request.form["category"].strip(),
             float(request.form["price"]), float(request.form["gst_percent"]),
             int(request.form["reorder_level"]), product_id))
        db.commit()
        db.close()
        flash("Product updated.", "success")
        return redirect(url_for("products"))
    db.close()
    return render_template("product_form.html", product=product)


@app.route("/products/<int:product_id>/delete", methods=["POST"])
@owner_required
def delete_product(product_id):
    db = get_db()
    # A product that is already on a bill cannot be deleted (it would break old bills)
    used = db.execute("SELECT COUNT(*) FROM bill_items WHERE product_id = ?", (product_id,)).fetchone()[0]
    if used:
        flash("This product is on past bills, so it cannot be deleted.", "error")
    else:
        db.execute("DELETE FROM stock_log WHERE product_id = ?", (product_id,))
        db.execute("DELETE FROM products WHERE id = ?", (product_id,))
        db.commit()
        flash("Product deleted.", "success")
    db.close()
    return redirect(url_for("products"))


# ---------------------------------------------------------------------------
# Module 3: Billing (the main screen)
# ---------------------------------------------------------------------------
@app.route("/billing", methods=["GET", "POST"])
@login_required
def billing():
    db = get_db()
    if request.method == "POST":
        customer = request.form.get("customer_name", "").strip() or "Walk-in Customer"
        product_ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")

        items = []          # the lines of this bill
        subtotal = 0.0
        gst_total = 0.0

        for pid, qty in zip(product_ids, quantities):
            if not pid or not qty:
                continue
            qty = int(qty)
            product = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if product is None or qty <= 0:
                continue
            # Do not sell more than what is in stock
            if qty > product["stock"]:
                flash(f"Not enough stock for {product['name']} (only {product['stock']} left).", "error")
                products_list = db.execute("SELECT * FROM products WHERE stock > 0 ORDER BY name").fetchall()
                db.close()
                return render_template("billing.html", products=products_list)
            line_price = product["price"] * qty                 # price before tax
            line_gst = line_price * product["gst_percent"] / 100  # tax amount
            subtotal += line_price
            gst_total += line_gst
            items.append((product, qty, line_price + line_gst))

        if not items:
            flash("Add at least one product to the bill.", "error")
            products_list = db.execute("SELECT * FROM products WHERE stock > 0 ORDER BY name").fetchall()
            db.close()
            return render_template("billing.html", products=products_list)

        total = round(subtotal + gst_total, 2)
        cur = db.execute(
            """INSERT INTO bills (bill_date, customer_name, subtotal, gst_total, total, created_by)
               VALUES (?,?,?,?,?,?)""",
            (now(), customer, round(subtotal, 2), round(gst_total, 2), total, session["user"]))
        bill_id = cur.lastrowid

        for product, qty, amount in items:
            db.execute(
                """INSERT INTO bill_items (bill_id, product_id, product_name, quantity,
                                           price, gst_percent, amount)
                   VALUES (?,?,?,?,?,?,?)""",
                (bill_id, product["id"], product["name"], qty,
                 product["price"], product["gst_percent"], round(amount, 2)))
            # reduce the stock and write it in the history
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (qty, product["id"]))
            db.execute("INSERT INTO stock_log (product_id, change, reason, log_date) VALUES (?,?,?,?)",
                       (product["id"], -qty, f"Sold on bill #{bill_id}", now()))
        db.commit()
        db.close()
        return redirect(url_for("invoice", bill_id=bill_id))

    products_list = db.execute("SELECT * FROM products WHERE stock > 0 ORDER BY name").fetchall()
    db.close()
    return render_template("billing.html", products=products_list)


@app.route("/invoice/<int:bill_id>")
@login_required
def invoice(bill_id):
    db = get_db()
    bill = db.execute("SELECT * FROM bills WHERE id = ?", (bill_id,)).fetchone()
    items = db.execute("SELECT * FROM bill_items WHERE bill_id = ?", (bill_id,)).fetchall()
    db.close()
    if bill is None:
        return redirect(url_for("billing"))
    return render_template("invoice.html", bill=bill, items=items)


# ---------------------------------------------------------------------------
# Module 4: Stock (view levels, add new stock, see history)
# ---------------------------------------------------------------------------
@app.route("/stock", methods=["GET", "POST"])
@login_required
def stock():
    db = get_db()
    if request.method == "POST":
        # Only the owner may add stock
        if session["role"] != "owner":
            db.close()
            flash("Only the Shop Owner can add stock.", "error")
            return redirect(url_for("stock"))
        product_id = int(request.form["product_id"])
        quantity = int(request.form["quantity"])
        if quantity > 0:
            db.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (quantity, product_id))
            db.execute("INSERT INTO stock_log (product_id, change, reason, log_date) VALUES (?,?,?,?)",
                       (product_id, quantity, "Stock added", now()))
            db.commit()
            flash("Stock updated.", "success")
        else:
            flash("Quantity must be more than 0.", "error")
        return redirect(url_for("stock"))

    products_list = db.execute("SELECT * FROM products ORDER BY name").fetchall()
    history = db.execute(
        """SELECT stock_log.*, products.name FROM stock_log
           JOIN products ON products.id = stock_log.product_id
           ORDER BY stock_log.id DESC LIMIT 15""").fetchall()
    db.close()
    return render_template("stock.html", products=products_list, history=history)


# ---------------------------------------------------------------------------
# Module 5: Sales Reports (owner only)
# ---------------------------------------------------------------------------
@app.route("/reports")
@owner_required
def reports():
    # The user can pick a date range. By default we show everything.
    start = request.args.get("start", "")
    end = request.args.get("end", "")
    where = "WHERE 1=1"
    params = []
    if start:
        where += " AND date(bill_date) >= ?"
        params.append(start)
    if end:
        where += " AND date(bill_date) <= ?"
        params.append(end)

    db = get_db()
    summary = db.execute(
        f"SELECT COUNT(*) AS bills, COALESCE(SUM(total),0) AS sales, COALESCE(SUM(gst_total),0) AS gst "
        f"FROM bills {where}", params).fetchone()
    daily = db.execute(
        f"SELECT date(bill_date) AS day, COUNT(*) AS bills, SUM(total) AS sales "
        f"FROM bills {where} GROUP BY day ORDER BY day DESC LIMIT 14", params).fetchall()
    top_products = db.execute(
        f"""SELECT product_name, SUM(quantity) AS qty, SUM(amount) AS amount
            FROM bill_items WHERE bill_id IN (SELECT id FROM bills {where})
            GROUP BY product_name ORDER BY qty DESC LIMIT 5""", params).fetchall()
    all_bills = db.execute(
        f"SELECT * FROM bills {where} ORDER BY id DESC LIMIT 50", params).fetchall()
    db.close()

    # biggest day, used to draw the bars at the correct length
    max_sales = max([d["sales"] for d in daily], default=1) or 1
    return render_template("reports.html", summary=summary, daily=daily,
                           top_products=top_products, all_bills=all_bills,
                           max_sales=max_sales, start=start, end=end)


def now():
    """Current date and time as text, e.g. 2026-12-11 14:30:05"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Start the app
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()                 # create tables + sample data if needed
    app.run(debug=True)       # open http://127.0.0.1:5000 in the browser
