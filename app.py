
from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from functools import wraps

app = Flask(__name__)
app.secret_key = "smartbite_secret_key"

# DEMO ADMIN LOGIN DETAILS
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "smartbite123"


# ACTUAL COLLEGE CANTEEN MENU
menu = {
    "Pani Puri": 40,
    "Masala Puri": 45,
    "Bhel Puri": 45,
    "Nippat Masala": 50,
    "Chakli Bhel": 50,
    "Boti Masala": 40,
    "Samosa Masala": 40,
    "Aloo Puri": 40,
    "Aloo Dahi Puri": 40,
    "Dahi Puri": 40,
    "Dahi Boondi": 40,
    "Vada Pav": 40,
    "Samosa Chaat": 40,
    "Kachoori Chaat": 40,
    "Buttermilk": 20,
    "Lemon Tea": 15,
    "Green Tea": 20,
    "Ginger Tea": 15,
    "Tea": 15,
    "Coffee": 20,
    "Badam Milk": 20,
    "Horlicks/Boost": 20
}


# MENU ITEM IMAGES
menu_images = {
    "Pani Puri": "pani_puri.jpg",
    "Masala Puri": "masala_puri.jpg",
    "Bhel Puri": "bhel_puri.jpg",
    "Nippat Masala": "nippat_masala.jpg",
    "Chakli Bhel": "chakli_bhel.jpg",
    "Boti Masala": "boti_masala.jpg",
    "Samosa Masala": "samosa_masala.jpg",
    "Aloo Puri": "aloo_puri.jpg",
    "Aloo Dahi Puri": "aloo_dahi_puri.jpg",
    "Dahi Puri": "dahi_puri.jpg",
    "Dahi Boondi": "dahi_boondi.jpg",
    "Vada Pav": "vada_pav.jpg",
    "Samosa Chaat": "samosa_chaat.jpg",
    "Kachoori Chaat": "kachoori_chaat.jpg",
    "Buttermilk": "buttermilk.jpg",
    "Lemon Tea": "lemon_tea.jpg",
    "Green Tea": "green_tea.jpg",
    "Ginger Tea": "ginger_tea.jpg",
    "Tea": "tea.jpg",
    "Coffee": "coffee.jpg",
    "Badam Milk": "badam_milk.jpg",
    "Horlicks/Boost": "horlicks_boost.jpg"
}


# ADMIN LOGIN PROTECTION
def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return function(*args, **kwargs)
    return wrapper


# CREATE DATABASE AND UPDATE OLD DATABASE SAFELY
def create_database():

    conn = sqlite3.connect("smartbite.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            roll_number TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    """)

    # Add email_id column if it does not already exist
    cursor.execute("PRAGMA table_info(orders)")
    columns = [column[1] for column in cursor.fetchall()]

    if "email_id" not in columns:
        cursor.execute("""
            ALTER TABLE orders
            ADD COLUMN email_id TEXT
        """)
    # Add payment_method column if it does not exist
    cursor.execute("PRAGMA table_info(orders)")
    columns = [column[1] for column in cursor.fetchall()]

    if "payment_method" not in columns:
        cursor.execute("""
            ALTER TABLE orders
            ADD COLUMN payment_method TEXT DEFAULT 'Not recorded'
        """)

    # Add payment_status column if it does not exist
    cursor.execute("PRAGMA table_info(orders)")
    columns = [column[1] for column in cursor.fetchall()]

    if "payment_status" not in columns:
        cursor.execute("""
            ALTER TABLE orders
            ADD COLUMN payment_status TEXT DEFAULT 'Not recorded'
        """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# HOME PAGE
@app.route("/")
def home():
    return render_template(
        "index.html",
        menu=menu,
        menu_images=menu_images
    )


# ADD TO CART
@app.route("/add/<path:item_name>", methods=["POST"])
def add_to_cart(item_name):

    if item_name not in menu:
        return redirect(url_for("home"))

    cart = session.get("cart", {})

    if isinstance(cart, list):
        cart = {}

    cart[item_name] = cart.get(item_name, 0) + 1
    session["cart"] = cart

    return redirect(url_for("home"))


# VIEW CART
@app.route("/cart")
def view_cart():

    cart = session.get("cart", {})

    if isinstance(cart, list):
        cart = {}

    items = []
    total = 0

    for name, quantity in cart.items():

        if name in menu and quantity > 0:

            price = menu[name]
            subtotal = price * quantity

            items.append({
                "name": name,
                "price": price,
                "quantity": quantity,
                "subtotal": subtotal
            })

            total += subtotal

    return render_template(
        "cart.html",
        items=items,
        total=total
    )


# UPDATE CART QUANTITY
@app.route("/update/<path:item_name>/<action>", methods=["POST"])
def update_quantity(item_name, action):

    cart = session.get("cart", {})

    if isinstance(cart, list):
        cart = {}

    if item_name in cart:

        if action == "increase":
            cart[item_name] += 1

        elif action == "decrease":
            cart[item_name] -= 1

            if cart[item_name] <= 0:
                del cart[item_name]

    session["cart"] = cart

    return redirect(url_for("view_cart"))


# REMOVE ITEM
@app.route("/remove/<path:item_name>", methods=["POST"])
def remove_item(item_name):

    cart = session.get("cart", {})

    if isinstance(cart, list):
        cart = {}

    cart.pop(item_name, None)
    session["cart"] = cart

    return redirect(url_for("view_cart"))


# CLEAR CART
@app.route("/clear_cart", methods=["POST"])
def clear_cart():

    session["cart"] = {}

    return redirect(url_for("view_cart"))


# CHECKOUT

@app.route("/checkout", methods=["GET", "POST"])
def checkout():

    cart = session.get("cart", {})

    if not cart:
        return redirect(url_for("home"))

    total = sum(
        menu[item] * quantity
        for item, quantity in cart.items()
        if item in menu
    )

    if request.method == "POST":

        email_id = request.form.get("email_id", "").strip()
        roll_number = request.form.get("roll_number", "").strip()

        if not email_id or not roll_number:
            return render_template(
                "checkout.html",
                total=total,
                error="Please enter all details."
            )

        session["pending_order"] = {
            "email_id": email_id,
            "roll_number": roll_number
        }

        return redirect(url_for("payment_options"))

    return render_template("checkout.html", total=total, error=None)


# PAYMENT OPTIONS

@app.route("/payment-options")
def payment_options():

    if not session.get("pending_order"):
        return redirect(url_for("checkout"))

    cart = session.get("cart", {})

    if not cart:
        return redirect(url_for("home"))

    total = sum(
        menu[item] * quantity
        for item, quantity in cart.items()
        if item in menu
    )

    return render_template("payment_options.html", total=total)


# SAVE ORDER FUNCTION

def save_order(payment_method, payment_status):

    pending_order = session.get("pending_order")
    cart = session.get("cart", {})

    if not pending_order or not cart:
        return redirect(url_for("checkout"))

    email_id = pending_order["email_id"]
    roll_number = pending_order["roll_number"]

    total = sum(
        menu[item] * quantity
        for item, quantity in cart.items()
        if item in menu
    )

    conn = sqlite3.connect("smartbite.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO orders
        (student_name, roll_number, total, status,
         email_id, payment_method, payment_status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        email_id,
        roll_number,
        total,
        "Pending",
        email_id,
        payment_method,
        payment_status
    ))

    order_id = cursor.lastrowid

    for item, quantity in cart.items():

        if item in menu:
            cursor.execute("""
                INSERT INTO order_items
                (order_id, item_name, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (order_id, item, quantity, menu[item]))

    conn.commit()
    conn.close()

    session.pop("cart", None)
    session.pop("pending_order", None)
    session.pop("payment_method", None)

    return render_template(
        "success.html",
        order_id=order_id,
        student_name=email_id,
        total=total
    )


# SELECT PAYMENT METHOD


@app.route("/select-payment", methods=["POST"])
def select_payment():

    choice = request.form.get("payment_method")

    if not session.get("pending_order"):
        return redirect(url_for("checkout"))

    if choice == "online":
        return redirect(url_for("upi_apps"))

    elif choice == "qr":
        session["payment_method"] = "Scan QR Code (Demo)"
        return redirect(url_for("demo_payment"))

    elif choice == "cash":
        return save_order(
            "Cash at Canteen",
            "Pay at Canteen"
        )

    return redirect(url_for("payment_options"))

# UPI APP SELECTION

@app.route("/upi-apps")
def upi_apps():

    if not session.get("pending_order"):
        return redirect(url_for("checkout"))

    return render_template("upi_apps.html")


@app.route("/upi-payment", methods=["POST"])
def upi_payment():

    if not session.get("pending_order"):
        return redirect(url_for("checkout"))

    upi_app = request.form.get("upi_app")

    allowed_apps = ["Google Pay", "PhonePe", "Paytm"]

    if upi_app not in allowed_apps:
        return redirect(url_for("upi_apps"))

    session["payment_method"] = upi_app + " (Demo)"

    return redirect(url_for("demo_payment"))

    


# DEMO PAYMENT PAGE

@app.route("/demo-payment")
def demo_payment():

    if not session.get("pending_order"):
        return redirect(url_for("checkout"))

    cart = session.get("cart", {})

    if not cart:
        return redirect(url_for("home"))

    total = sum(
        menu[item] * quantity
        for item, quantity in cart.items()
        if item in menu
    )

    return render_template(
        "payment.html",
        total=total,
        payment_method=session.get("payment_method", "Demo Payment")
    )


# CONFIRM DEMO PAYMENT

@app.route("/confirm-demo-payment", methods=["POST"])
def confirm_demo_payment():

    payment_method = session.get(
        "payment_method",
        "Demo Payment"
    )

    return save_order(
        payment_method,
        "Demo Payment Confirmed"
    )


# ADMIN LOGIN
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin_orders"))

    error = None

    if request.method == "POST":

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_orders"))
        else:
            error = "Invalid username or password."

    return render_template(
        "admin_login.html",
        error=error
    )


# ADMIN DASHBOARD
@app.route("/admin")
@admin_required
def admin_orders():

    conn = sqlite3.connect("smartbite.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM orders
        ORDER BY id DESC
    """)
    orders = cursor.fetchall()

    cursor.execute("""
        SELECT * FROM order_items
        ORDER BY id
    """)
    items = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]

    cursor.execute("SELECT COALESCE(SUM(total), 0) FROM orders")
    total_revenue = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM orders
        WHERE status = 'Pending'
    """)
    pending_orders = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM orders
        WHERE status = 'Preparing'
    """)
    preparing_orders = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM orders
        WHERE status = 'Ready'
    """)
    ready_orders = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "admin_orders.html",
        orders=orders,
        items=items,
        total_orders=total_orders,
        total_revenue=total_revenue,
        pending_orders=pending_orders,
        preparing_orders=preparing_orders,
        ready_orders=ready_orders
    )


# UPDATE ORDER STATUS
@app.route("/update_status/<int:order_id>", methods=["POST"])
@admin_required
def update_status(order_id):

    status = request.form.get("status")

    allowed_statuses = [
        "Pending",
        "Preparing",
        "Ready"
    ]

    if status not in allowed_statuses:
        return redirect(url_for("admin_orders"))

    conn = sqlite3.connect("smartbite.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE orders
        SET status = ?
        WHERE id = ?
    """, (status, order_id))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_orders"))


# ADMIN LOGOUT
@app.route("/admin-logout")
@admin_required
def admin_logout():

    session.pop("admin_logged_in", None)

    return redirect(url_for("admin_login"))


# STUDENT ORDER TRACKING
@app.route("/track-order", methods=["GET", "POST"])
def track_order():

    order = None
    items = []
    error = None

    if request.method == "POST":

        order_id = request.form.get("order_id", "").strip()
        roll_number = request.form.get("roll_number", "").strip()
        email_id = request.form.get("email_id", "").strip()

        conn = sqlite3.connect("smartbite.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Supports the old tracking form temporarily.
        # The tracking page will be updated to request email too.
        if email_id:
            cursor.execute("""
                SELECT * FROM orders
                WHERE id = ? AND roll_number = ? AND email_id = ?
            """, (order_id, roll_number, email_id))
        else:
            cursor.execute("""
                SELECT * FROM orders
                WHERE id = ? AND roll_number = ?
            """, (order_id, roll_number))

        order = cursor.fetchone()

        if order:

            cursor.execute("""
                SELECT * FROM order_items
                WHERE order_id = ?
            """, (order["id"],))

            items = cursor.fetchall()

        else:
            error = "Order not found. Please check your details."

        conn.close()

    return render_template(
        "tracking.html",
        order=order,
        items=items,
        error=error
    )

@app.route("/service-worker.js")
def service_worker():
    from flask import send_from_directory

    return send_from_directory(
        app.static_folder,
        "service-worker.js",
        mimetype="application/javascript"
    )
# RUN APPLICATION
if __name__ == "__main__":

    create_database()

    app.run(debug=True)
