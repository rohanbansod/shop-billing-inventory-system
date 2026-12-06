# RetailEdge: Shop Billing and Inventory System

A web application that helps a shop manage its products, create GST bills, track stock and view sales reports.

> MCA Semester 1 mini project | Student: Rohan Bansod | Guide: Prof. Ashwajeet Samudre

## Features
- **Secure login** with two roles: Shop Owner and Biller
- **Product management**: add, edit, delete and search products with price and GST %
- **Billing**: multi-item bills, automatic GST calculation, printable invoice (save as PDF)
- **Stock control**: live stock levels, add stock, low-stock alerts and stock history
- **Sales reports**: total sales, daily sales, top-selling products, date filter (Owner only)
- **Dashboard**: today's sales, bills count, low-stock items, recent bills

## Tech Stack
| Part | Technology |
|------|------------|
| Language | Python 3 |
| Web framework | Flask |
| Database | SQLite |
| Front end | HTML, CSS, a little JavaScript |

All tools are free and open source.

## Screenshots
_Screenshots will be added after the demo run: Login, Dashboard, Products, Billing, Stock, Sales Reports._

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
| `docs/VIVA_GUIDE.md` | Simple explanation of the code structure |

## Future work (planned for later semesters)
Customer dues, sales prediction with AI, multi-branch support, mobile-friendly design.
