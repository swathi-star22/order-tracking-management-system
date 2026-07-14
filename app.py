from flask import Flask, render_template, request, redirect, session, jsonify
import mysql.connector
import os
from werkzeug.utils import secure_filename


app = Flask(__name__)
app.secret_key = "secret123"

# AFTER app is created
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ==================================================
# DATABASE CONNECTION
# ==================================================
def get_connection():

    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Swathi@2215",
        database="order_tracking9_db"
    )

# ==================================================
# HOME PAGE
# ==================================================
@app.route("/")
def home():

    # If admin already logged in → go to admin dashboard
    if session.get("role") == "admin":
        return redirect("/admin_dashboard")

    # If customer already logged in → go to customer dashboard
    if session.get("role") == "customer":
        return redirect("/customer_dashboard")

    # otherwise show home page
    return render_template("home.html")
# ==================================================
# LOGIN
# ==================================================
@app.route("/login", methods=["GET", "POST"])
def login():

    session.pop("role", None)   # ⭐ ADD THIS LINE ONLY

    if request.method == "POST":

        username = request.form.get(
            "username"
        )

        password = request.form.get(
            "password"
        )

        conn = get_connection()

        cursor = conn.cursor(
            dictionary=True
        )

        cursor.execute("""
            SELECT *
            FROM users
            WHERE username=%s
            AND password=%s
        """, (
            username,
            password
        ))

        user = cursor.fetchone()

        if user:

            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            if user["role"] == "customer":

                cursor.execute("""
                    SELECT customer_id
                    FROM customers
                    WHERE user_id=%s
                """, (
                    user["user_id"],
                ))

                customer = cursor.fetchone()

                if customer:
                    session["customer_id"] = customer["customer_id"]

                conn.close()

                return redirect(
                    "/customer_dashboard"
                )

            conn.close()

            return redirect(
                "/admin_dashboard"
            )

        conn.close()

        return render_template(
            "login.html",
            error="Invalid username or password"
        )

    return render_template(
        "login.html"
    )

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        username = request.form.get("username")
        new_password = request.form.get("new_password")

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE users
            SET password=%s
            WHERE username=%s
        """, (new_password, username))

        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("forgot_password.html")
# ==================================================
# SIGNUP
# ==================================================
@app.route(
    "/signup",
    methods=["GET", "POST"]
)
def signup():

    if request.method == "POST":

        customer_name = (
            request.form.get(
                "customer_name"
            )
        )

        username = (
            request.form.get(
                "username"
            )
        )

        email = (
            request.form.get(
                "email"
            )
        )

        phone = (
            request.form.get(
                "phone"
            )
        )

        address = (
            request.form.get(
                "address"
            )
        )

        password = (
            request.form.get(
                "password"
            )
        )

        conn = get_connection()
        cursor = conn.cursor()

        # INSERT USER
        cursor.execute("""
            INSERT INTO users
            (
                username,
                email,
                password,
                role
            )
            VALUES
            (%s,%s,%s,%s)
        """, (
            username,
            email,
            password,
            "customer"
        ))

        user_id = (
            cursor.lastrowid
        )

        # INSERT CUSTOMER
        cursor.execute("""
            INSERT INTO customers
            (
                user_id,
                customer_name,
                phone,
                address
            )
            VALUES
            (%s,%s,%s,%s)
        """, (
            user_id,
            customer_name,
            phone,
            address
        ))

        conn.commit()
        conn.close()

        return redirect("/")

    return render_template(
        "signup.html"
    )


# ==================================================
# ADMIN DASHBOARD
# ==================================================
@app.route(
    "/admin_dashboard"
)
def admin_dashboard():

    if (
        session.get("role")
        != "admin"
    ):

        return redirect("/")

    conn = get_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    cursor.execute("""
        SELECT
            o.order_id,
            c.customer_name,
            c.phone,
            o.total_amount,
            o.order_status,
            o.order_date
        FROM orders o
        JOIN customers c
        ON o.customer_id =
        c.customer_id
        ORDER BY
        o.order_id DESC
    """)

    orders = cursor.fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        orders=orders
    )


# ==================================================
# UPDATE STATUS
# ==================================================
@app.route(
    "/update_status/<int:order_id>",
    methods=["POST"]
)
def update_status(order_id):

    if (
        session.get("role")
        != "admin"
    ):

        return redirect("/")

    status = request.form.get(
        "status"
    )

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE orders
        SET order_status=%s
        WHERE order_id=%s
    """, (
        status,
        order_id
    ))

    cursor.execute("""
        INSERT INTO
        delivery_status
        (
            order_id,
            current_status
        )
        VALUES
        (%s,%s)
    """, (
        order_id,
        status
    ))

    conn.commit()
    conn.close()

    return redirect(
        "/admin_dashboard"
    )
    # ==================================================
# CUSTOMER DASHBOARD
# ==================================================
@app.route("/customer_dashboard")
def customer_dashboard():

    if (
        session.get("role")
        != "customer"
    ):
        return redirect("/")

    customer_id = session.get(
        "customer_id"
    )

    conn = get_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    # PRODUCTS
    cursor.execute("""
        SELECT *
        FROM products
        ORDER BY
        product_id ASC
    """)

    products = (
        cursor.fetchall()
    )

    # ORDERS
    cursor.execute("""
        SELECT *
        FROM orders
        WHERE customer_id=%s
        ORDER BY
        order_id DESC
    """, (
        customer_id,
    ))

    orders = (
        cursor.fetchall()
    )

    conn.close()

    return render_template(
        "customer_dashboard.html",
        products=products,
        orders=orders
    )


# ==================================================
# PLACE ORDER
# ==================================================
@app.route(
    "/place_order",
    methods=["POST"]
)
def place_order():

    if (
        session.get("role")
        != "customer"
    ):
        return redirect("/")

    customer_id = session.get(
        "customer_id"
    )

    product_id = request.form.get(
        "product_id"
    )

    quantity = int(
        request.form.get(
            "quantity", 1
        )
    )

    conn = get_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    # GET PRODUCT
    cursor.execute("""
        SELECT *
        FROM products
        WHERE product_id=%s
    """, (
        product_id,
    ))

    product = (
        cursor.fetchone()
    )

    if not product:

        conn.close()

        return """
        Product not found
        """

    total_amount = (
        float(product["price"])
        * quantity
    )

    # INSERT ORDER
    cursor.execute("""
        INSERT INTO orders
        (
            customer_id,
            total_amount,
            order_status
        )
        VALUES
        (%s,%s,%s)
    """, (
        customer_id,
        total_amount,
        "Placed"
    ))

    order_id = (
        cursor.lastrowid
    )

    # ORDER ITEM
    cursor.execute("""
        INSERT INTO
        order_items
        (
            order_id,
            product_id,
            quantity,
            price
        )
        VALUES
        (%s,%s,%s,%s)
    """, (
        order_id,
        product_id,
        quantity,
        product["price"]
    ))

    # SHIPMENT
    tracking_number = (
        f"TRK{order_id}"
    )

    cursor.execute("""
        INSERT INTO
        shipments
        (
            order_id,
            courier_name,
            tracking_number,
            expected_delivery
        )
        VALUES
        (
            %s,
            %s,
            %s,
            DATE_ADD(
                CURDATE(),
                INTERVAL 4 DAY
            )
        )
    """, (
        order_id,
        "BlueDart",
        tracking_number
    ))

    # DELIVERY STATUS
    cursor.execute("""
        INSERT INTO
        delivery_status
        (
            order_id,
            current_status
        )
        VALUES
        (%s,%s)
    """, (
        order_id,
        "Placed"
    ))

    conn.commit()
    conn.close()

    return redirect(
        "/customer_dashboard"
    )


# ==================================================
# ADD TO CART
# ==================================================
@app.route(
    "/add_to_cart/<int:product_id>"
)
def add_to_cart(product_id):

    if (
        session.get("role")
        != "customer"
    ):
        return redirect("/")

    customer_id = session.get(
        "customer_id"
    )

    conn = get_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    # CHECK EXISTS
    cursor.execute("""
        SELECT *
        FROM cart
        WHERE
        customer_id=%s
        AND product_id=%s
    """, (
        customer_id,
        product_id
    ))

    existing = (
        cursor.fetchone()
    )

    if existing:

        cursor.execute("""
            UPDATE cart
            SET quantity =
            quantity + 1
            WHERE
            customer_id=%s
            AND product_id=%s
        """, (
            customer_id,
            product_id
        ))

    else:

        cursor.execute("""
            INSERT INTO cart
            (
                customer_id,
                product_id,
                quantity
            )
            VALUES
            (%s,%s,%s)
        """, (
            customer_id,
            product_id,
            1
        ))

    conn.commit()
    conn.close()

    return redirect(
        "/customer_dashboard"
    )


# ==================================================
# VIEW CART
# ==================================================
@app.route("/cart")
def cart():

    if (
        session.get("role")
        != "customer"
    ):
        return redirect("/")

    customer_id = session.get(
        "customer_id"
    )

    conn = get_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    cursor.execute("""
        SELECT
            c.cart_id,
            c.quantity,
            p.product_id,
            p.product_name,
            p.brand,
            p.price,
            p.image
        FROM cart c
        JOIN products p
        ON c.product_id =
        p.product_id
        WHERE
        c.customer_id=%s
    """, (
        customer_id,
    ))

    cart_items = (
        cursor.fetchall()
    )

    conn.close()

    return render_template(
        "cart.html",
        cart_items=cart_items
    )


# ==================================================
# REMOVE CART
# ==================================================
@app.route(
    "/remove_cart/<int:cart_id>"
)
def remove_cart(cart_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM cart
        WHERE cart_id=%s
    """, (
        cart_id,
    ))

    conn.commit()
    conn.close()

    return redirect("/cart")
    # ==================================================
# ADD TO WISHLIST
# ==================================================
@app.route(
    "/add_to_wishlist/<int:product_id>"
)
def add_to_wishlist(product_id):

    if session.get("role") != "customer":
        return redirect("/")

    customer_id = session.get(
        "customer_id"
    )

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO wishlist
        (
            customer_id,
            product_id
        )
        SELECT %s, %s
        WHERE NOT EXISTS (
            SELECT 1
            FROM wishlist
            WHERE customer_id=%s
            AND product_id=%s
        )
    """, (
        customer_id,
        product_id,
        customer_id,
        product_id
    ))

    conn.commit()
    conn.close()

    return redirect("/wishlist")

# ==================================================
# VIEW WISHLIST
# ==================================================
@app.route("/wishlist")
def wishlist():

    if session.get("role") != "customer":
        return redirect("/")

    customer_id = session.get(
        "customer_id"
    )

    conn = get_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    cursor.execute("""
        SELECT
            w.wishlist_id,
            p.product_id,
            p.product_name,
            p.brand,
            p.price,
            p.image
        FROM wishlist w
        JOIN products p
        ON w.product_id =
        p.product_id
        WHERE w.customer_id=%s
        ORDER BY w.wishlist_id DESC
    """, (
        customer_id,
    ))

    wishlist_items = (
        cursor.fetchall()
    )

    conn.close()

    return render_template(
        "wishlist.html",
        wishlist_items=wishlist_items
    )

# ==================================================
# REMOVE WISHLIST
# ==================================================
@app.route(
    "/remove_wishlist/<int:wishlist_id>"
)
def remove_wishlist(
    wishlist_id
):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM
        wishlist
        WHERE
        wishlist_id=%s
    """, (
        wishlist_id,
    ))

    conn.commit()
    conn.close()

    return redirect(
        "/wishlist"
    )


# ==================================================
# TRACK ORDER
# ==================================================
@app.route("/track_order")
def track_order():

    if (
        session.get("role")
        != "customer"
    ):
        return redirect("/")

    customer_id = session.get(
        "customer_id"
    )

    conn = get_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    cursor.execute("""
        SELECT
            o.order_id,
            o.total_amount,
            o.order_status,
            s.courier_name,
            s.tracking_number,
            s.expected_delivery
        FROM orders o
        LEFT JOIN shipments s
        ON o.order_id =
        s.order_id
        WHERE
        o.customer_id=%s
        ORDER BY
        o.order_id DESC
    """, (
        customer_id,
    ))

    orders = (
        cursor.fetchall()
    )

    conn.close()

    return render_template(
        "trackorder.html",
        orders=orders
    )


# ==================================================
# AI CHATBOT PAGE
# ==================================================

@app.route("/chatbot")
def chatbot():

    return """
    <h1 style='font-size:80px;color:red'>
    CHITTI ROUTE TEST
    </h1>
    """

# ==================================================
# AI ASSISTANT API
# ================================================
@app.route("/ask_ai", methods=["POST"])
def ask_ai():

    try:

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        data = request.get_json()

        message = data.get(
            "message", ""
        ).lower().strip()

        response = """
        🤖 I couldn't understand that.

        <br><br>

        Try asking:

        <br>• Show electronics products
        <br>• Recommend fashion products
        <br>• Best products under 5000
        <br>• Cheapest products
        <br>• Show me products
        <br>• Orders
        <br>• Cart
        <br>• Wishlist
        <br>• Project Information
        <br>• Hi
        """

        # ================= GREETING =================
        if message in [
            "hi",
            "hello",
            "hey",
            "hii",
            "good morning",
            "good evening"
        ]:

            response = """
            👋 Hello! Welcome to
            <b>Smart Order Tracking System</b>

            <br><br>

            I can help you with:

            <br>🛍 Products
            <br>📦 Orders
            <br>🛒 Cart
            <br>❤️ Wishlist
            <br>🚚 Order Tracking
            <br>🤖 Project Information

            <br><br>

            Ask me anything 😊
            """

        # ================= ELECTRONICS =================
        elif (
            "electronics" in message
            or "electronic" in message
        ):

            cursor.execute("""
            SELECT product_name
            FROM products
            WHERE category='Electronics'
            """)

            products = cursor.fetchall()

            product_list = ""

            for p in products:

                product_list += (
                    f"🛍 {p['product_name']}<br>"
                )

            response = f"""
            ⚡ <b>Electronics Products</b>

            <br><br>

            {product_list}
            """

        # ================= FASHION =================
        elif (
            "fashion" in message
            or "fashion products" in message
        ):

            cursor.execute("""
            SELECT product_name
            FROM products
            WHERE category='Fashion'
            """)

            products = cursor.fetchall()

            product_list = ""

            for p in products:

                product_list += (
                    f"👗 {p['product_name']}<br>"
                )

            response = f"""
            👗 <b>Fashion Products</b>

            <br><br>

            {product_list}
            """

        # ================= PRODUCTS UNDER 5000 =================
        elif (
            "under 5000" in message
            or "best products under 5000" in message
        ):

            cursor.execute("""
            SELECT product_name, price
            FROM products
            WHERE price <= 5000
            """)

            products = cursor.fetchall()

            product_list = ""

            for p in products:

                product_list += (
                    f"🛍 {p['product_name']}"
                    f" - ₹{p['price']}<br>"
                )

            response = f"""
            💰 <b>Products Under ₹5000</b>

            <br><br>

            {product_list}
            """

        # ================= CHEAPEST PRODUCTS =================
        elif "cheapest" in message:

            cursor.execute("""
            SELECT product_name, price
            FROM products
            ORDER BY price ASC
            LIMIT 5
            """)

            products = cursor.fetchall()

            product_list = ""

            for p in products:

                product_list += (
                    f"🛍 {p['product_name']}"
                    f" - ₹{p['price']}<br>"
                )

            response = f"""
            💸 <b>Cheapest Products</b>

            <br><br>

            {product_list}
            """

        # ================= SHOW PRODUCTS =================
        elif (
            "show me products" in message
            or "products" in message
            or "show products" in message
            or "shop products" in message
        ):

            cursor.execute("""
            SELECT product_name
            FROM products
            LIMIT 20
            """)

            products = cursor.fetchall()

            product_list = ""

            for p in products:

                product_list += (
                    f"🛍 {p['product_name']}<br>"
                )

            response = f"""
            🛍 <b>Available Products</b>

            <br><br>

            {product_list}

            <br>

            Visit Shop Products section
            to explore more.
            """

        # ================= PRODUCT COUNT =================
        elif (
            "how many products" in message
            or "number of products" in message
        ):

            cursor.execute("""
            SELECT COUNT(*) AS total
            FROM products
            """)

            total_products = cursor.fetchone()

            response = f"""
            🛍 Total products available:

            <br><br>

            <b>{total_products['total']}</b>
            """

        # ================= ORDERS =================
        elif (
            "orders" in message
            or "order" in message
            or "view my order" in message
            or "my order" in message
        ):

            response = """
            📦 <b>Orders Section</b>

            <br><br>

            You can:

            <br>✅ View placed orders
            <br>✅ Track order status
            <br>✅ Monitor delivery updates

            <br><br>

            Open Orders page
            from Customer Panel.
            """

        # ================= CART =================
        elif "cart" in message:

            response = """
            🛒 <b>Cart Section</b>

            <br><br>

            Cart helps save products
            before purchase.

            <br><br>

            Features:

            <br>✅ Add products
            <br>✅ Remove products
            <br>✅ Buy Now
            """

        # ================= WISHLIST =================
        elif (
            "wishlist" in message
            or "wish list" in message
        ):

            response = """
            ❤️ <b>Wishlist</b>

            <br><br>

            Wishlist helps save
            favourite products
            for future purchase.
            """

        # ================= TRACK ORDER =================
        elif (
            "track" in message
            or "tracking" in message
            or "track order" in message
        ):

            response = """
            🚚 <b>Order Tracking</b>

            <br><br>

            Track delivery status.

            <br><br>

            Example:

            <br>📦 Order Placed
            <br>🚚 Shipped
            <br>📍 Out for Delivery
            <br>✅ Delivered
            """

        # ================= PROJECT =================
        elif (
            "project" in message
            or "project information" in message
            or "what is this project" in message
        ):

            response = """
            📦 <b>Smart Order Tracking System</b>

            <br><br>

            This project helps users:

            <br>🛍 Shop Products
            <br>🛒 Manage Cart
            <br>❤️ Wishlist
            <br>📦 Place Orders
            <br>🚚 Track Deliveries

            <br><br>

            Features:

            <br>✅ Login & Signup
            <br>✅ Forgot Password
            <br>✅ Product Shopping
            <br>✅ Buy Now
            <br>✅ Orders
            <br>✅ Tracking
            <br>✅ Admin Dashboard
            <br>✅ AI Assistant
            """

        # ================= FEATURES =================
        elif (
            "feature" in message
            or "features" in message
        ):

            response = """
            🚀 <b>Project Features</b>

            <br><br>

            🛍 Product Shopping
            <br>🛒 Add to Cart
            <br>❤️ Wishlist
            <br>📦 Orders
            <br>🚚 Order Tracking
            <br>🔐 Login & Signup
            <br>🔑 Forgot Password
            <br>🤖 AI Assistant
            <br>🧑‍💼 Admin Dashboard
            """

        # ================= THANK YOU =================
        elif message in [
            "thanks",
            "thank you",
            "tq"
        ]:

            response = """
            😊 You're welcome!

            <br><br>

            Happy Shopping 🛍️
            """

        cursor.close()
        conn.close()

        return jsonify({
            "response": response
        })

    except Exception as e:

        return jsonify({
            "response":
            f"❌ Error: {str(e)}"
        })


@app.route("/add_product", methods=["GET", "POST"])
def add_product():

    # only admin allowed
    if session.get("role") != "admin":
        return redirect("/")

    if request.method == "POST":

        name = request.form["product_name"]
        price = request.form["price"]
        brand = request.form["brand"]
        category = request.form["category"]
        description = request.form["description"]
        quantity = request.form["quantity"]
        rating = request.form["rating"]

        image = request.form.get("image", "")

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO products
            (
                product_name,
                brand,
                category,
                description,
                price,
                quantity,
                rating,
                image
            )
            VALUES
            (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            name,
            brand,
            category,
            description,
            price,
            quantity,
            rating,
            image
        ))

        conn.commit()
        conn.close()

        return redirect("/admin_dashboard")

    return render_template("add_product.html")

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    error = None

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT * FROM users
            WHERE username=%s AND password=%s AND role='admin'
        """, (username, password))

        admin = cursor.fetchone()
        conn.close()

        if admin:
            session['user_id'] = admin['user_id']
            session['role'] = admin['role']   # ⭐ THIS IS IMPORTANT
            return redirect('/admin_dashboard')
        else:
            error = "Invalid admin username or password"

    return render_template('admin_login.html', error=error)

@app.route("/buy_now/<int:product_id>/<int:quantity>")
def buy_now(product_id, quantity):

    if session.get("role") != "customer":
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    customer_id = session.get("customer_id")

    cursor.execute("SELECT price FROM products WHERE product_id=%s", (product_id,))
    product = cursor.fetchone()

    if not product:
        return "Product not found"

    total = product[0] * quantity

    cursor.execute("""
        INSERT INTO orders (customer_id, total_amount, order_status)
        VALUES (%s, %s, 'Placed')
    """, (customer_id, total))

    order_id = cursor.lastrowid

    cursor.execute("""
        INSERT INTO order_items (order_id, product_id, quantity, price)
        VALUES (%s, %s, %s, %s)
    """, (order_id, product_id, quantity, product[0]))

    conn.commit()
    conn.close()

    return redirect("/customer_dashboard")

# ==================================================
# LOGOUT
# ==================================================
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

# ==================================================
# RUN APP
# ==================================================
if __name__ == "__main__":

    app.run(
        debug=True
    )