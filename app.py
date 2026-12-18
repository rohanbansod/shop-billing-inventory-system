"""
app.py
------
The main file of RetailEdge (Shop Billing and Inventory System).
Flask works like this: each @app.route(...) function is one web page.
The browser asks for a URL, the function runs, and it returns a page (HTML).

Modules (same as the approved synopsis):
  1. Login / Users (self-registration, one workspace per shop, staff accounts)
  2. Products   3. Billing   4. Stock   5. Sales Reports

Every shop keeps its own data: each logged-in user carries a shop_id in the
session, and every query is filtered by it.
"""
import os
import re
import sqlite3
from datetime import datetime, date, timedelta
from functools import wraps

from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash)
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db, init_db

app = Flask(__name__)
# Needed by Flask to keep the login session safe. On a real server set the
# RETAILEDGE_SECRET environment variable instead of using this default.
app.secret_key = os.environ.get("RETAILEDGE_SECRET", "change-this-secret-key")

USERNAME_PATTERN = re.compile(r"[a-z0-9._]{3,20}")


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


def shop_id():
    """The shop of the person logged in. Every query is filtered by this."""
    return session["shop_id"]


def start_session(user, shop_name):
    """Remember who is logged in, and which shop they belong to."""
    session.clear()
    session["user"] = user["username"]
    session["name"] = user["full_name"]
    session["role"] = user["role"]
    session["shop_id"] = user["shop_id"]
    session["shop"] = shop_name


def check_new_credentials(username, password):
    """Rules for a username and password. Returns an error text or None."""
    if not USERNAME_PATTERN.fullmatch(username):
        return ("Use 3 to 20 characters for the username: letters, numbers, "
                "dot or underscore (no spaces).")
    if len(password) < 6:
        return "The password needs at least 6 characters."
    return None


@app.context_processor
def inject_layout_values():
    """Values every page needs: active menu item, initials, shop name, date."""
    name = session.get("name", "")
    initials = "".join(part[0] for part in name.split()[:2]).upper() or "RE"
    return {
        "active": request.endpoint,
        "initials": initials,
        "today": datetime.now().strftime("%d %b %Y"),
        "shop_name": session.get("shop", ""),
    }


@app.template_filter("money")
def money(value):
    """12345.6 -> '12,345.60' so amounts are easy to read."""
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return "0.00"


# ---------------------------------------------------------------------------
# Module 1: Login, Registration and Logout
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        shop = None
        if user is not None:
            shop = db.execute("SELECT name FROM shops WHERE id = ?", (user["shop_id"],)).fetchone()
        db.close()
        # check_password_hash compares the typed password with the stored (hashed) one
        if user and shop and check_password_hash(user["password_hash"], password):
            start_session(user, shop["name"])
            return redirect(url_for("dashboard"))
        flash("Wrong username or password. Try again.", "error")
        return render_template("login.html", username=username)

    if "user" in session:
        return redirect(url_for("dashboard"))
    # After registering we send the new username here so it is already filled in
    return render_template("login.html", username=request.args.get("username", ""))


@app.route("/register", methods=["GET", "POST"])
def register():
    """A new shop owner creates a shop and its owner login.

    Two things are created together: a new shop (its own workspace) and the
    owner account inside it. The password is saved as a hash (scrambled),
    never as plain text, so even someone reading the database file cannot
    read it. The new shop starts empty and cannot see any other shop's data.
    """
    if "user" in session:
        return redirect(url_for("dashboard"))

    errors = {}
    form = {"full_name": "", "shop_name": "", "username": ""}

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        shop_name = request.form.get("shop_name", "").strip()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        form = {"full_name": full_name, "shop_name": shop_name, "username": username}

        if len(full_name) < 2:
            errors["full_name"] = "Please enter your full name."
        if len(shop_name) < 2:
            errors["shop_name"] = "Please enter your shop name."
        else:
            if len(shop_name) > 60:
                errors["shop_name"] = "Keep the shop name under 60 characters."
        problem = check_new_credentials(username, password)
        if problem:
            errors["username" if "username" in problem else "password"] = problem
        if password and password != confirm:
            errors["confirm_password"] = "The two passwords do not match."

        db = get_db()
        if "username" not in errors:
            taken = db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
            if taken:
                errors["username"] = "That username is already taken. Please pick another."

        if not errors:
            try:
                shop_cur = db.execute("INSERT INTO shops (name, created_at) VALUES (?,?)",
                                      (shop_name, now()))
                db.execute(
                    """INSERT INTO users (shop_id, username, password_hash, full_name, role)
                       VALUES (?,?,?,?,?)""",
                    (shop_cur.lastrowid, username, generate_password_hash(password),
                     full_name, "owner"))
                db.commit()
            except sqlite3.IntegrityError:
                # Two people registered the same username at the same moment
                db.rollback()
                errors["username"] = "That username is already taken. Please pick another."
        db.close()

        if not errors:
            flash(f"{shop_name} is ready. Sign in with your new username.", "success")
            return redirect(url_for("login", username=username))

    return render_template("register.html", errors=errors, form=form)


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
        "SELECT COALESCE(SUM(total),0) FROM bills WHERE shop_id = ? AND date(bill_date) = ?",
        (shop_id(), today)).fetchone()[0]
    today_bills = db.execute(
        "SELECT COUNT(*) FROM bills WHERE shop_id = ? AND date(bill_date) = ?",
        (shop_id(), today)).fetchone()[0]
    total_products = db.execute(
        "SELECT COUNT(*) FROM products WHERE shop_id = ?", (shop_id(),)).fetchone()[0]
    low_stock = db.execute(
        "SELECT * FROM products WHERE shop_id = ? AND stock <= reorder_level ORDER BY stock",
        (shop_id(),)).fetchall()
    recent_bills = db.execute(
        "SELECT * FROM bills WHERE shop_id = ? ORDER BY id DESC LIMIT 5",
        (shop_id(),)).fetchall()

    # Last 7 days of sales, for the small bar chart
    week = []
    for offset in range(6, -1, -1):
        day = date.today() - timedelta(days=offset)
        sales = db.execute(
            "SELECT COALESCE(SUM(total),0) FROM bills WHERE shop_id = ? AND date(bill_date) = ?",
            (shop_id(), day.isoformat())).fetchone()[0]
        week.append({"label": day.strftime("%a"), "date": day.isoformat(), "sales": sales})
    week_total = sum(day["sales"] for day in week)
    db.close()

    avg_bill = (today_sales / today_bills) if today_bills else 0
    return render_template("dashboard.html", today_sales=today_sales,
                           today_bills=today_bills, total_products=total_products,
                           low_stock=low_stock, recent_bills=recent_bills,
                           week=week, week_total=week_total, avg_bill=avg_bill)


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
            """SELECT * FROM products WHERE shop_id = ? AND (name LIKE ? OR category LIKE ?)
               ORDER BY name""",
            (shop_id(), "%" + search + "%", "%" + search + "%")).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM products WHERE shop_id = ? ORDER BY name", (shop_id(),)).fetchall()
    db.close()
    return render_template("products.html", products=rows, search=search)


@app.route("/products/add", methods=["GET", "POST"])
@owner_required
def add_product():
    if request.method == "POST":
        db = get_db()
        cur = db.execute(
            """INSERT INTO products (shop_id, name, category, price, gst_percent, stock, reorder_level)
               VALUES (?,?,?,?,?,?,?)""",
            (shop_id(), request.form["name"].strip(), request.form["category"].strip(),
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
    product = db.execute("SELECT * FROM products WHERE id = ? AND shop_id = ?",
                         (product_id, shop_id())).fetchone()
    if product is None:
        db.close()
        flash("That product is not in your shop.", "error")
        return redirect(url_for("products"))
    if request.method == "POST":
        db.execute(
            """UPDATE products SET name=?, category=?, price=?, gst_percent=?, reorder_level=?
               WHERE id=? AND shop_id=?""",
            (request.form["name"].strip(), request.form["category"].strip(),
             float(request.form["price"]), float(request.form["gst_percent"]),
             int(request.form["reorder_level"]), product_id, shop_id()))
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
    used = db.execute(
        """SELECT COUNT(*) FROM bill_items
           WHERE product_id = ? AND bill_id IN (SELECT id FROM bills WHERE shop_id = ?)""",
        (product_id, shop_id())).fetchone()[0]
    if used:
        flash("This product is on past bills, so it cannot be deleted.", "error")
    else:
        db.execute("""DELETE FROM stock_log WHERE product_id IN
                      (SELECT id FROM products WHERE id = ? AND shop_id = ?)""",
                   (product_id, shop_id()))
        db.execute("DELETE FROM products WHERE id = ? AND shop_id = ?", (product_id, shop_id()))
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
            try:
                qty = int(qty)
            except ValueError:
                continue
            product = db.execute("SELECT * FROM products WHERE id = ? AND shop_id = ?",
                                 (pid, shop_id())).fetchone()
            if product is None or qty <= 0:
                continue
            # Do not sell more than what is in stock
            if qty > product["stock"]:
                flash(f"Not enough stock for {product['name']} (only {product['stock']} left).", "error")
                products_list = db.execute(
                    "SELECT * FROM products WHERE shop_id = ? AND stock > 0 ORDER BY name",
                    (shop_id(),)).fetchall()
                db.close()
                return render_template("billing.html", products=products_list)
            line_price = product["price"] * qty                 # price before tax
            line_gst = line_price * product["gst_percent"] / 100  # tax amount
            subtotal += line_price
            gst_total += line_gst
            items.append((product, qty, line_price + line_gst))

        if not items:
            flash("Add at least one product to the bill.", "error")
            products_list = db.execute(
                "SELECT * FROM products WHERE shop_id = ? AND stock > 0 ORDER BY name",
                (shop_id(),)).fetchall()
            db.close()
            return render_template("billing.html", products=products_list)

        total = round(subtotal + gst_total, 2)
        cur = db.execute(
            """INSERT INTO bills (shop_id, bill_date, customer_name, subtotal, gst_total, total, created_by)
               VALUES (?,?,?,?,?,?,?)""",
            (shop_id(), now(), customer, round(subtotal, 2), round(gst_total, 2), total,
             session["user"]))
        bill_id = cur.lastrowid

        for product, qty, amount in items:
            db.execute(
                """INSERT INTO bill_items (bill_id, product_id, product_name, quantity,
                                           price, gst_percent, amount)
                   VALUES (?,?,?,?,?,?,?)""",
                (bill_id, product["id"], product["name"], qty,
                 product["price"], product["gst_percent"], round(amount, 2)))
            # reduce the stock and write it in the history
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ? AND shop_id = ?",
                       (qty, product["id"], shop_id()))
            db.execute("INSERT INTO stock_log (product_id, change, reason, log_date) VALUES (?,?,?,?)",
                       (product["id"], -qty, f"Sold on bill #{bill_id}", now()))
        db.commit()
        db.close()
        flash(f"Bill #{bill_id} created.", "success")
        return redirect(url_for("invoice", bill_id=bill_id))

    products_list = db.execute(
        "SELECT * FROM products WHERE shop_id = ? AND stock > 0 ORDER BY name",
        (shop_id(),)).fetchall()
    db.close()
    return render_template("billing.html", products=products_list)


@app.route("/invoice/<int:bill_id>")
@login_required
def invoice(bill_id):
    db = get_db()
    bill = db.execute("SELECT * FROM bills WHERE id = ? AND shop_id = ?",
                      (bill_id, shop_id())).fetchone()
    if bill is None:
        db.close()
        flash("That bill is not in your shop.", "error")
        return redirect(url_for("billing"))
    items = db.execute("SELECT * FROM bill_items WHERE bill_id = ?", (bill_id,)).fetchall()
    db.close()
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
        owned = db.execute("SELECT 1 FROM products WHERE id = ? AND shop_id = ?",
                           (product_id, shop_id())).fetchone()
        if owned is None:
            db.close()
            flash("That product is not in your shop.", "error")
            return redirect(url_for("stock"))
        if quantity > 0:
            db.execute("UPDATE products SET stock = stock + ? WHERE id = ? AND shop_id = ?",
                       (quantity, product_id, shop_id()))
            db.execute("INSERT INTO stock_log (product_id, change, reason, log_date) VALUES (?,?,?,?)",
                       (product_id, quantity, "Stock added", now()))
            db.commit()
            flash("Stock updated.", "success")
        else:
            flash("Quantity must be more than 0.", "error")
        return redirect(url_for("stock"))

    products_list = db.execute(
        "SELECT * FROM products WHERE shop_id = ? ORDER BY stock ASC, name",
        (shop_id(),)).fetchall()
    history = db.execute(
        """SELECT stock_log.*, products.name FROM stock_log
           JOIN products ON products.id = stock_log.product_id
           WHERE products.shop_id = ?
           ORDER BY stock_log.id DESC LIMIT 15""", (shop_id(),)).fetchall()
    db.close()

    total_units = sum(p["stock"] for p in products_list)
    low_count = sum(1 for p in products_list if p["stock"] <= p["reorder_level"])
    out_count = sum(1 for p in products_list if p["stock"] == 0)
    return render_template("stock.html", products=products_list, history=history,
                           total_units=total_units, low_count=low_count, out_count=out_count)


# ---------------------------------------------------------------------------
# Module 5: Sales Reports (owner only)
# ---------------------------------------------------------------------------
@app.route("/reports")
@owner_required
def reports():
    # The user can pick a date range. By default we show everything.
    start = request.args.get("start", "")
    end = request.args.get("end", "")
    where = "WHERE shop_id = ?"
    params = [shop_id()]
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
    avg_bill = (summary["sales"] / summary["bills"]) if summary["bills"] else 0
    return render_template("reports.html", summary=summary, daily=daily,
                           top_products=top_products, all_bills=all_bills,
                           max_sales=max_sales, start=start, end=end, avg_bill=avg_bill)


# ---------------------------------------------------------------------------
# Staff: the owner adds a biller to this shop only (owner only)
# ---------------------------------------------------------------------------
@app.route("/staff")
@owner_required
def staff():
    db = get_db()
    people = db.execute(
        "SELECT * FROM users WHERE shop_id = ? ORDER BY role, username", (shop_id(),)).fetchall()
    db.close()
    return render_template("staff.html", people=people, errors={}, form={})


@app.route("/staff/add", methods=["POST"])
@owner_required
def add_staff():
    full_name = request.form.get("full_name", "").strip()
    username = request.form.get("username", "").strip().lower()
    password = request.form.get("password", "")
    errors = {}
    form = {"full_name": full_name, "username": username}

    if len(full_name) < 2:
        errors["full_name"] = "Please enter the person's name."
    problem = check_new_credentials(username, password)
    if problem:
        errors["username" if "username" in problem else "password"] = problem

    db = get_db()
    if "username" not in errors:
        if db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            errors["username"] = "That username is already taken."
    if not errors:
        try:
            db.execute(
                """INSERT INTO users (shop_id, username, password_hash, full_name, role)
                   VALUES (?,?,?,?,?)""",
                (shop_id(), username, generate_password_hash(password), full_name, "biller"))
            db.commit()
            flash(f"{full_name} can now sign in as a biller of this shop.", "success")
        except sqlite3.IntegrityError:
            db.rollback()
            errors["username"] = "That username is already taken."
    if errors:
        people = db.execute(
            "SELECT * FROM users WHERE shop_id = ? ORDER BY role, username", (shop_id(),)).fetchall()
        db.close()
        return render_template("staff.html", people=people, errors=errors, form=form), 400
    db.close()
    return redirect(url_for("staff"))


@app.route("/staff/<int:user_id>/remove", methods=["POST"])
@owner_required
def remove_staff(user_id):
    db = get_db()
    person = db.execute("SELECT * FROM users WHERE id = ? AND shop_id = ?",
                        (user_id, shop_id())).fetchone()
    if person is None:
        flash("That account is not in your shop.", "error")
    elif person["role"] == "owner":
        flash("The owner account cannot be removed.", "error")
    else:
        db.execute("DELETE FROM users WHERE id = ? AND shop_id = ?", (user_id, shop_id()))
        db.commit()
        flash(f"{person['full_name']} can no longer sign in.", "success")
    db.close()
    return redirect(url_for("staff"))


def now():
    """Current date and time as text, e.g. 2026-12-11 14:30:05"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Start the app
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()                 # create tables + sample data if needed
    app.run(debug=True)       # open http://127.0.0.1:5000 in the browser
