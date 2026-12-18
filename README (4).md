# RetailEdge: Shop Billing and Inventory System

A web application that helps a shop manage its products, create GST bills, track stock and view sales reports.

> MCA Semester 1 mini project | Student: Rohan Bansod | Guide: Prof. Ashwajeet Samudre

## Features
- **Registration**: a new shop owner creates an account with a shop name; the shop gets its own workspace
- **Secure login** with two roles: Shop Owner and Biller (passwords stored hashed, never as plain text)
- **Separate shop data**: every product, bill, stock entry and report belongs to one shop, so two shops on the
  same copy of the app can never see each other's records
- **Staff accounts**: the owner adds billers, and a biller can only open that owner's shop
- **Product management**: add, edit, delete and search products with price and GST %
- **Billing**: a point-of-sale screen with product search, a live cart, automatic GST calculation and a printable invoice
- **Stock control**: live stock levels, add stock, low-stock alerts and stock history
- **Sales reports**: total sales, daily sales, top-selling products, date filter (Owner only)
- **Dashboard**: today's sales, bills count, a 7-day sales chart, low-stock items and recent bills

## Tech Stack
| Part | Technology |
|------|------------|
| Language | Python 3 |
| Web framework | Flask |
| Database | SQLite |
| Front end | HTML, CSS, a little JavaScript |

All tools are free and open source. No internet connection is needed: the CSS, icons and fonts are all local.

## Screenshots

| | |
|---|---|
| **Login** <br> ![Login](docs/screenshots/01-login.png) | **Register a new shop** <br> ![Register](docs/screenshots/02-register.png) |
| **Dashboard** <br> ![Dashboard](docs/screenshots/03-dashboard.png) | **Billing (point of sale)** <br> ![Billing](docs/screenshots/04-billing.png) |
| **Products** <br> ![Products](docs/screenshots/05-products.png) | **Stock** <br> ![Stock](docs/screenshots/06-stock.png) |
| **Sales reports** <br> ![Reports](docs/screenshots/07-reports.png) | **Invoice** <br> ![Invoice](docs/screenshots/08-invoice.png) |
| **Staff accounts** <br> ![Staff](docs/screenshots/09-staff.png) | |

## How to run on Windows (for beginners)

**Step 1. Install Python (one time).**
Go to https://www.python.org/downloads/ and download Python 3. Run the installer.
**Tick the box "Add Python to PATH"** on the first screen, then click Install.

**Step 2. Download this project.**
On this GitHub page click the green **Code** button, then **Download ZIP**.
Right click the ZIP, choose **Extract All**.

**Step 3. Open a terminal in the project folder.**
Open the extracted folder in File Explorer, click the address bar at the top, type `cmd` and press Enter.

**Step 4. Install Flask (one time).** Type this and press Enter:
```
pip install -r requirements.txt
```

**Step 5. Start the app.**
```
python app.py
```

**Step 6. Open it in the browser.**
Go to http://127.0.0.1:5000

To stop the app, go back to the black window and press Ctrl + C.

## Creating your own shop
Open the app, click **Create an account** under the login form, and fill in your name, shop name,
username and password. That creates a new shop with you as its Owner, and the shop starts empty:
add your products, then start billing. Sign in afterwards with the same username and password.

To add a helper at the counter, the owner opens **Staff** and creates a biller account. A biller can
make bills and see products and stock, but cannot change prices or open the sales reports.

## Login details (demo accounts for the college presentation)
| Role | Username | Password |
|------|----------|----------|
| Shop Owner | owner | owner123 |
| Biller | biller | biller123 |

These two accounts belong to the seeded demo shop, so they always have the sample products and are
never touched by new registrations.

The Owner can do everything. The Biller can make bills and view products and stock, but cannot
add/edit/delete products, add stock or see Sales Reports.

## Sample data
On the first run the app creates the database file `retailedge.db` with a demo shop and 10 sample
products (two of them have low stock so you can see the alerts). To start fresh, close the app,
delete `retailedge.db` and run it again.

## Project files
| File | What it does |
|------|--------------|
| `app.py` | All the pages (routes) and the main logic |
| `database.py` | Creates the tables (including `shops`) and sample data, opens the database |
| `templates/` | The HTML pages (`base.html` is the common layout, `_icons.html` holds the inline SVG icons) |
| `static/style.css` | Colours and layout |
| `docs/VIVA_GUIDE.md` | Simple explanation of the code structure |
| `docs/screenshots/` | The screenshots used above |

## Database tables
| Table | Purpose |
|-------|---------|
| `shops` | one row per shop |
| `users` | who can log in, with `shop_id` and role (owner/biller) |
| `products` | items for sale, with `shop_id` |
| `bills` | one row per sale, with `shop_id` |
| `bill_items` | the lines inside a bill |
| `stock_log` | history of every stock change |

An older database file made before shops existed is upgraded automatically on start: its rows are
attached to the demo shop, so nothing is lost.

## Future work (planned for later semesters)
Customer dues, sales prediction with AI, multi-branch support, an online hosted version, mobile app.
