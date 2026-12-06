# Viva Guide - RetailEdge

Read this once, then open the code and find each thing. Everything is simple on purpose.

## 1. What is the project, in two lines
A website for a shop. The shopkeeper adds products, makes bills for customers, the stock
reduces automatically, and the owner can see sales reports.

## 2. Which technology and why
- **Python**: the language we learned, easy to read.
- **Flask**: a small Python library to make websites. Each page is one Python function.
- **SQLite**: a database that comes inside Python. No server to install, the data is one file (`retailedge.db`). Good for a demo and a small shop.
- **HTML/CSS**: the page structure and the colours.
- **Jinja2 templates**: HTML pages with small Python-like parts, like `{% for p in products %}`, so Flask can put database data into the page.
- **A little JavaScript**: only on the billing page, to add rows and show the total while typing.

(If sir asks "why not MySQL?": SQLite needs no setup and works the same way with SQL queries. The synopsis can move to MySQL later with small changes in `database.py`.)

## 3. How the code is organised
```
app.py          -> the pages (routes) + logic
database.py     -> tables, sample data
templates/      -> HTML pages (base.html is the common menu)
static/         -> style.css
```
**Flow of one request:** Browser opens a URL -> Flask finds the `@app.route` function -> function
reads/writes the database -> returns an HTML page with `render_template`.

## 4. Database tables (5)
| Table | Purpose | Important columns |
|-------|---------|-------------------|
| users | who can log in | username, password_hash, role |
| products | items for sale | name, price, gst_percent, stock, reorder_level |
| bills | one row per sale | bill_date, customer_name, subtotal, gst_total, total |
| bill_items | the lines inside a bill | bill_id, product_id, quantity, price, amount |
| stock_log | history of stock changes | product_id, change, reason |

Relationship: one bill has many bill_items (one-to-many). One product can be in many bill_items.
`bill_items.bill_id` and `bill_items.product_id` are foreign keys.

## 5. Module by module (what to say)
**Login** - `login()` in app.py. Takes username and password, reads the user from the database,
compares the password using `check_password_hash`. Passwords are stored scrambled (hashed), never as plain text.
On success the user is saved in `session` (Flask's way of remembering who is logged in).

**Roles** - two decorators: `login_required` (must be logged in) and `owner_required` (must be the owner).
A decorator is a line like `@owner_required` above a function that checks something before the function runs.

**Products** - `products()`, `add_product()`, `edit_product()`, `delete_product()`. This is CRUD
(Create, Read, Update, Delete) with SQL INSERT, SELECT, UPDATE, DELETE. Search uses `LIKE`.
A product that is already on a bill cannot be deleted so old bills do not break.

**Billing** - `billing()`. For each product row: check stock, price x quantity = line price, GST = line price x gst% / 100.
Add everything for the totals, save one row in `bills` and one row per item in `bill_items`,
reduce `products.stock`, write a row in `stock_log`. Then show the invoice page. The user can print or
save it as PDF with the browser's Print button.

**Stock** - `stock()`. Shows each product with OK or Low. Owner can add stock (UPDATE stock = stock + qty).
Low means `stock <= reorder_level`.

**Sales Reports** - `reports()`. Uses SQL `SUM`, `COUNT`, `GROUP BY` and `ORDER BY` for total sales,
daily sales and top products. The date filter adds a `WHERE` condition.

## 6. Questions sir may ask
- **What is Flask?** A small Python framework to build websites.
- **What is a route?** A URL linked to a Python function.
- **What is a session?** Flask remembers the logged-in user between pages using it.
- **Why hash passwords?** So even if someone sees the database, they cannot read the passwords.
- **What is `?` in the SQL?** A placeholder. The value is passed separately, which stops SQL injection.
- **What is a foreign key?** A column that points to the id in another table, like `bill_items.bill_id` -> `bills.id`.
- **How does stock reduce?** In `billing()`, after saving the bill: `UPDATE products SET stock = stock - qty`.
- **How is GST calculated?** `price x qty x gst% / 100` per item, then added to the subtotal.
- **How do you stop selling more than stock?** `billing()` compares qty with `product["stock"]` and shows an error.
- **Difference between Owner and Biller?** Owner: everything. Biller: only billing and viewing.
- **What can be added later?** Customer dues, AI sales prediction, multi-branch, mobile-friendly app, MySQL.
- **What are the limits now?** One shop, SQLite file database, no online hosting yet.

## 7. Demo order (5 minutes)
1. Login as owner. Show the dashboard (low stock alerts).
2. Products: search, add a product.
3. Billing: make a bill with 2 items, show the invoice.
4. Stock: show the stock reduced, add stock, show the history.
5. Reports: show totals and top products.
6. Logout, login as biller: show that Reports and Add Product are blocked.
