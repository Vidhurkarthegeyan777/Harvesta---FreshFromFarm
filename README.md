# FreshFromFarm

A Streamlit marketplace that connects farmers directly with customers: no middlemen,
better prices for farmers, lower prices for customers, and less produce wasted.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. On first start a SQLite database is created at
`data/freshfromfarm.db` with demo data (set `FFM_DB=/path/to/file.db` to use another file;
delete the file to reset the demo).

**Python 3.10–3.13.** Avoid Python 3.15 pre-releases for now: pyarrow, which Streamlit
needs, does not install on them yet.

### Demo accounts

| Role | Email | Password |
|---|---|---|
| Customer | priya@customer.test | demo1234 |
| Farmer | ramesh@farm.test (also lakshmi@…, gurpreet@…) | demo1234 |
| Farmer awaiting approval | anita@farm.test | demo1234 |
| Admin | admin@freshfromfarm.test | admin1234 |

## What each role can do

- **Customers**: browse and filter produce (category, location, organic, save-from-waste deals),
  see the shop price next to the farm price, add to cart, check out (cash/UPI on delivery),
  track and cancel orders, rate a farm after delivery, see how much they saved.
- **Farmers**: list produce with price, stock, harvest and best-before dates; hide or edit listings;
  accept → dispatch → deliver orders or cancel with a reason; dashboard with earnings, payout due,
  extra earned compared with the mandi, low-stock and expiring alerts, best sellers.
- **Admins**: approve or reject new farms, suspend/restore accounts, view and cancel any order,
  download orders as CSV, maintain the mandi/shop reference prices, see platform and impact figures.
- **Everyone** (signed in or not): the market-price comparison page.

## Business rules (all in `ffm/logic.py`, constants at the top)

| Rule | Value |
|---|---|
| Bulk discount | 5% for 10+ units, 10% for 25+ units of one item |
| Save-from-waste discount | 20% when best-before is within 2 days; past best-before is hidden |
| Offers | the best single offer applies to a line; they do not stack |
| Delivery | ₹30 per farm order, free from ₹500 per farm (after discounts) |
| Platform fee | 2% of the farm order, deducted from the farmer's payout (customer doesn't pay it) |
| Orders | one cart becomes one order per farm; stock is checked and reduced in one transaction |
| Cancelling | customer or farmer while *placed/accepted*; admin up to *dispatched*; stock is returned. Farmers and admins must give a reason |
| Farmers | new farms are hidden from customers until an admin approves them |

## Project layout

```
app.py              navigation per role
ffm/db.py           SQLite schema, connection helpers, demo data
ffm/auth.py         sign-up, sign-in, PBKDF2 password hashing
ffm/logic.py        catalogue, pricing, checkout, orders, dashboards, admin actions
ffm/ui.py           shared Streamlit helpers (session, formatting, charts)
views/              one file per page
tests/test_logic.py rule tests:  python -m pytest -q
```

## Not included (would be needed for a real launch)

Online payment gateway, SMS/email notifications, delivery-partner tracking, product photos,
and a hosted database instead of a local SQLite file.
