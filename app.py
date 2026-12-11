import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
database_url = os.getenv("DATABASE_URL", "sqlite:///ecommerce.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="user")

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, default="")
    price = db.Column(db.Float, nullable=False)
    image_url = db.Column(db.String(500), default="")
    stock = db.Column(db.Integer, nullable=False, default=0)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    customer_name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.Text, nullable=False)
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default="Placed")
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    user = db.relationship("User", backref="orders")
    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=True)
    product_name = db.Column(db.String(150), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)

def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None

@app.context_processor
def inject_user():
    return {"current_user": current_user()}

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return redirect(url_for("login"))
        if user.role != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    query = Product.query
    if q:
        query = query.filter(Product.name.ilike(f"%{q}%"))
    products = query.order_by(Product.id.desc()).all()
    return render_template("index.html", products=products, q=q)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter your name, a valid email, and a password of at least 6 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome, {user.name}!", "success")
            return redirect(url_for("admin_dashboard" if user.role == "admin" else "index"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

def cart_data():
    cart = session.get("cart", {})
    rows, total = [], 0
    for pid, qty in cart.items():
        product = db.session.get(Product, int(pid))
        if product and int(qty) > 0:
            subtotal = product.price * int(qty)
            rows.append({"product": product, "quantity": int(qty), "subtotal": subtotal})
            total += subtotal
    return rows, total

@app.route("/cart")
def cart():
    rows, total = cart_data()
    return render_template("cart.html", rows=rows, total=total)

@app.post("/cart/add/<int:product_id>")
def add_to_cart(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        abort(404)
    if product.stock < 1:
        flash("This product is currently out of stock.", "warning")
    else:
        cart = session.get("cart", {})
        cart[str(product_id)] = min(int(cart.get(str(product_id), 0)) + 1, product.stock)
        session["cart"] = cart
        flash("Product added to your cart.", "success")
    return redirect(request.referrer or url_for("index"))

@app.post("/cart/update/<int:product_id>")
def update_cart(product_id):
    product = db.session.get(Product, product_id)
    cart = session.get("cart", {})
    qty = request.form.get("quantity", "1", type=int)
    if not product or qty <= 0:
        cart.pop(str(product_id), None)
    else:
        cart[str(product_id)] = min(qty, product.stock)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.post("/cart/remove/<int:product_id>")
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    rows, total = cart_data()
    if not rows:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("cart"))
    if request.method == "POST":
        name = request.form.get("customer_name", "").strip()
        address = request.form.get("address", "").strip()
        if not name or not address:
            flash("Please complete your delivery details.", "danger")
            return render_template("checkout.html", rows=rows, total=total)
        for row in rows:
            if row["quantity"] > row["product"].stock:
                flash(f"Not enough stock for {row['product'].name}. Please update your cart.", "danger")
                return redirect(url_for("cart"))
        order = Order(user_id=current_user().id, customer_name=name, address=address, total=total)
        db.session.add(order)
        db.session.flush()
        for row in rows:
            product = row["product"]
            product.stock -= row["quantity"]
            db.session.add(OrderItem(order_id=order.id, product_id=product.id,
                                     product_name=product.name, quantity=row["quantity"],
                                     unit_price=product.price))
        db.session.commit()
        session["cart"] = {}
        flash("Your order has been placed successfully.", "success")
        return redirect(url_for("order_detail", order_id=order.id))
    return render_template("checkout.html", rows=rows, total=total)

@app.route("/orders")
@login_required
def my_orders():
    orders = Order.query.filter_by(user_id=current_user().id).order_by(Order.created_at.desc()).all()
    return render_template("orders.html", orders=orders)

@app.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = db.session.get(Order, order_id)
    if not order or (order.user_id != current_user().id and current_user().role != "admin"):
        abort(404)
    return render_template("order_detail.html", order=order)

@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin.html", products=Product.query.order_by(Product.id.desc()).all(),
                           orders=Order.query.order_by(Order.created_at.desc()).all(),
                           users=User.query.count())

@app.route("/admin/products/new", methods=["GET", "POST"])
@admin_required
def product_new():
    if request.method == "POST":
        try:
            product = Product(name=request.form["name"].strip(),
                              description=request.form.get("description", "").strip(),
                              price=float(request.form["price"]),
                              image_url=request.form.get("image_url", "").strip(),
                              stock=int(request.form["stock"]))
            if not product.name or product.price < 0 or product.stock < 0:
                raise ValueError()
            db.session.add(product)
            db.session.commit()
            flash("Product added.", "success")
            return redirect(url_for("admin_dashboard"))
        except (ValueError, KeyError):
            flash("Please enter valid product details.", "danger")
    return render_template("product_form.html", product=None)

@app.route("/admin/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(product_id):
    product = db.get_or_404(Product, product_id)
    if request.method == "POST":
        try:
            product.name = request.form["name"].strip()
            product.description = request.form.get("description", "").strip()
            product.price = float(request.form["price"])
            product.image_url = request.form.get("image_url", "").strip()
            product.stock = int(request.form["stock"])
            if not product.name or product.price < 0 or product.stock < 0:
                raise ValueError()
            db.session.commit()
            flash("Product updated.", "success")
            return redirect(url_for("admin_dashboard"))
        except (ValueError, KeyError):
            flash("Please enter valid product details.", "danger")
    return render_template("product_form.html", product=product)

@app.post("/admin/products/<int:product_id>/delete")
@admin_required
def product_delete(product_id):
    product = db.get_or_404(Product, product_id)
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "info")
    return redirect(url_for("admin_dashboard"))

@app.post("/admin/orders/<int:order_id>/status")
@admin_required
def update_order_status(order_id):
    order = db.get_or_404(Order, order_id)
    status = request.form.get("status")
    if status not in {"Placed", "Processing", "Shipped", "Delivered", "Cancelled"}:
        abort(400)
    order.status = status
    db.session.commit()
    flash(f"Order #{order.id} status updated.", "success")
    return redirect(url_for("admin_dashboard"))

# JSON API endpoints for products and orders.
@app.get("/api/products")
def api_products():
    products = Product.query.order_by(Product.id.desc()).all()
    return jsonify([{"id": p.id, "name": p.name, "description": p.description,
                     "price": p.price, "stock": p.stock, "image_url": p.image_url} for p in products])

@app.get("/api/orders")
@login_required
def api_orders():
    query = Order.query if current_user().role == "admin" else Order.query.filter_by(user_id=current_user().id)
    orders = query.order_by(Order.created_at.desc()).all()
    return jsonify([{"id": o.id, "customer_name": o.customer_name, "total": o.total,
                     "status": o.status, "created_at": o.created_at.isoformat() if o.created_at else None}
                    for o in orders])

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The page or item could not be found."), 404

with app.app_context():
    db.create_all()
    # First-run convenience: create a demo admin if it does not exist.
    admin_email = os.getenv("ADMIN_EMAIL", "admin@shop.local")
    if not User.query.filter_by(email=admin_email).first():
        db.session.add(User(name="Store Admin", email=admin_email,
                            password_hash=generate_password_hash(os.getenv("ADMIN_PASSWORD", "Admin@123")),
                            role="admin"))
        db.session.commit()
    if Product.query.count() == 0:
        db.session.add_all([
            Product(name="Classic Backpack", description="Everyday backpack with multiple compartments.", price=899, stock=12, image_url="https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=700"),
            Product(name="Wireless Headphones", description="Comfortable headphones for music and calls.", price=1499, stock=8, image_url="https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=700"),
            Product(name="Smart Watch", description="A clean everyday watch with a modern look.", price=2199, stock=6, image_url="https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=700"),
            Product(name="Running Shoes", description="Lightweight shoes for daily activity.", price=1799, stock=10, image_url="https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=700")
        ])
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
