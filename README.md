# ShopEase — E-Commerce Web Application

A beginner-friendly full-stack store built with Flask, SQLAlchemy, HTML, CSS, JavaScript and a relational database.

## Features
- Product catalogue, search, stock display and shopping cart
- Registration and login with hashed passwords
- Role-based access: User and Admin
- Checkout and order creation
- User order history and order status tracking
- Admin product create/read/update/delete
- Admin order status management
- JSON APIs: `GET /api/products`, `GET /api/orders`
- SQLite by default; supports MySQL and PostgreSQL through `DATABASE_URL`

## Run on Windows
1. Install Python 3.10 or newer.
2. Extract this ZIP and open the folder in VS Code.
3. Open Terminal in the project folder.
4. Create and activate a virtual environment:

```powershell
py -m venv venv
.\venv\Scripts\activate
```

5. Install packages:

```powershell
pip install -r requirements.txt
```

6. Copy `.env.example` to `.env` and change `SECRET_KEY` and admin credentials. SQLite works without any database setup.
7. Run:

```powershell
python app.py
```

8. Open http://127.0.0.1:5000

## Demo admin
On first run, a demo administrator is created:
- Email: `admin@shop.local`
- Password: `Admin@123`

Change these in `.env` before using the app beyond local testing. The admin account is only created automatically if that email does not already exist.

## MySQL setup (optional)
1. Create a database in MySQL:

```sql
CREATE DATABASE ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. In `.env`, set:

```env
DATABASE_URL=mysql+pymysql://YOUR_USERNAME:YOUR_PASSWORD@localhost/ecommerce_db
```

3. Restart `python app.py`; SQLAlchemy creates the tables.

## PostgreSQL setup (optional)
Create a database, then set:

```env
DATABASE_URL=postgresql+psycopg://YOUR_USERNAME:YOUR_PASSWORD@localhost/ecommerce_db
```

## Main routes
| Route | Purpose |
|---|---|
| `/` | Product catalogue |
| `/register` | Create user account |
| `/login` | Login |
| `/cart` | Shopping cart |
| `/checkout` | Checkout (login required) |
| `/orders` | User order history |
| `/admin` | Admin dashboard |
| `/api/products` | Product JSON API |
| `/api/orders` | Authenticated order JSON API |

## Project structure
```text
ecommerce_web_app/
├── app.py
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── cart.html
│   ├── checkout.html
│   ├── orders.html
│   ├── order_detail.html
│   ├── admin.html
│   ├── product_form.html
│   └── error.html
└── static/
    ├── css/style.css
    └── js/main.js
```

## Important before public deployment
This is a learning project starter, not a production commerce platform. Before public deployment, add CSRF protection, secure cookie settings, database migrations, payment-provider integration, rate limiting, input validation, HTTPS, backups and production server configuration. Never use the demo admin password on a public website.
