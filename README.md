# RetailEdge - Shop Billing and Inventory System

A web app for a shop to manage products, make GST bills, track stock and see sales reports.
MCA Semester 1 mini project by Rohan Bansod, guide: Prof. Ashwajeet Samudre.

## Modules
1. **Login / Users** - Shop Owner and Biller roles
2. **Products** - add, edit, delete, search products with price and GST %
3. **Billing** - make a bill with many items, GST is added, stock goes down automatically, printable invoice
4. **Stock** - see stock levels, add new stock, low-stock alerts, stock history
5. **Sales Reports** - total sales, daily sales, top products, all bills, date filter (Owner only)

## Tech stack
Python 3, Flask (web framework), SQLite (database), HTML + CSS + a little JavaScript.
All free.

## Screenshots
![Dashboard](docs/screenshots/dashboard.png)
![Billing](docs/screenshots/billing.png)
![Reports](docs/screenshots/reports.png)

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

## Login details (demo)
| Role | Username | Password |
|------|----------|----------|
| Shop Owner | owner | owner123 |
| Biller | biller | biller123 |

The Owner can do everything. The Biller can make bills and view products and stock, but cannot
add/edit/delete products, add stock or see Sales Reports.

## Sample data
On the first run the app creates the database file `retailedge.db` with 10 sample products
(two of them have low stock so you can see the alerts). To start fresh, close the app, delete
`retailedge.db` and run it again.

## Project files
| File | What it does |
|------|--------------|
| `app.py` | All the pages (routes) and the main logic |
| `database.py` | Creates the tables and sample data, opens the database |
| `templates/` | The HTML pages |
| `static/style.css` | Colours and layout |
| `docs/VIVA_GUIDE.md` | Simple explanation of the code for the viva |

## Future work (planned for later semesters)
Customer dues, sales prediction with AI, multi-branch support, mobile-friendly design.
