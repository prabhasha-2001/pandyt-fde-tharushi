import os
import re
import secrets
import time
from datetime import date, datetime

import mysql.connector
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

# Secret key is used to sign the session cookie.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Database settings come from environment variables.
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "reasetrack")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "reasetrack")

# Admin login details come from environment variables (never saved in GitHub).
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
if not ADMIN_PASSWORD:
    raise RuntimeError("ADMIN_PASSWORD is not set. Please add it to your .env file.")
ADMIN_PASSWORD_HASH = generate_password_hash(ADMIN_PASSWORD)

# The only repair statuses used by the system.
STATUSES = [
    "Received",
    "In Repair",
    "Waiting for Parts",
    "Ready for Collection",
    "Completed",
    "Status Confirmation Pending",
]

# Sample repair orders. These are added only when the table is empty.
# (job_number, customer_name, phone, device_name, repair_status)
SAMPLE_ORDERS = [
    ("101", "Nimal Perera", "555-0101", "Phone screen", "Ready for Collection"),
    ("102", "Sara Khan", "555-0102", "Laptop battery", "Waiting for Parts"),
    ("103", "Nimal Perera", "555-0103", "Phone charging port", "In Repair"),
    ("104", "Lake View Hotel", "555-0104", "Tablet screen", "Ready for Collection"),
    ("105", "Amal Silva", None, "Laptop keyboard", "In Repair"),
    ("106", "Sara Khan", "555-0102", "Phone battery", None),
]
SAMPLE_ORDER_DATE = date(2026, 12, 28)

# One clear message for every failed customer verification.
VERIFY_ERROR = (
    "Sorry, we could not verify those details. Please check your job number, "
    "customer name and mobile number. If your phone number is missing or has "
    "changed, please contact the admin for help."
)


def get_db_connection(use_database=True):
    """Open a new connection to MySQL."""
    settings = {
        "host": DB_HOST,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    if use_database:
        settings["database"] = DB_NAME
    return mysql.connector.connect(**settings)


def get_or_create_customer(cursor, name, phone):
    """Return the id of a matching customer, or add a new customer."""
    if phone is None:
        cursor.execute(
            "SELECT id FROM customers WHERE name = %s AND phone IS NULL",
            (name,),
        )
    else:
        cursor.execute(
            "SELECT id FROM customers WHERE name = %s AND phone = %s",
            (name, phone),
        )

    row = cursor.fetchone()
    if row is not None:
        return row[0]

    cursor.execute(
        "INSERT INTO customers (name, phone) VALUES (%s, %s)",
        (name, phone),
    )
    return cursor.lastrowid


def init_db():
    """Create the database, tables and sample data if they do not exist."""
    # Wait for MySQL (Docker may still be starting the database).
    connection = None
    for attempt in range(20):
        try:
            connection = get_db_connection(use_database=False)
            break
        except mysql.connector.Error:
            print("Waiting for MySQL...")
            time.sleep(2)

    if connection is None:
        raise RuntimeError("Could not connect to MySQL.")

    cursor = connection.cursor()

    # The database name is used in an SQL statement, so allow safe characters only.
    if not re.fullmatch(r"[A-Za-z0-9_]+", DB_NAME):
        raise RuntimeError("DB_NAME may only contain letters, numbers and underscores.")

    cursor.execute(
        "SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = %s",
        (DB_NAME,),
    )
    if cursor.fetchone() is None:
        cursor.execute(
            f"CREATE DATABASE `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )

    cursor.close()
    connection.close()

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            phone VARCHAR(30) NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS repair_orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            job_number VARCHAR(20) NOT NULL UNIQUE,
            customer_id INT NOT NULL,
            device_name VARCHAR(100) NOT NULL,
            repair_description TEXT NULL,
            order_placed_date DATE NOT NULL,
            promised_delivery_date DATE NULL,
            repair_status VARCHAR(50) NULL,
            CONSTRAINT fk_repair_orders_customers
                FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    # Add sample records only when there are no repair orders yet.
    cursor.execute("SELECT COUNT(*) FROM repair_orders")
    order_count = cursor.fetchone()[0]

    if order_count == 0:
        for job_number, name, phone, device_name, repair_status in SAMPLE_ORDERS:
            customer_id = get_or_create_customer(cursor, name, phone)
            cursor.execute("""
                INSERT INTO repair_orders
                    (job_number, customer_id, device_name, repair_description,
                     order_placed_date, promised_delivery_date, repair_status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                job_number,
                customer_id,
                device_name,
                None,
                SAMPLE_ORDER_DATE,
                None,
                repair_status,
            ))

    connection.commit()
    cursor.close()
    connection.close()


@app.template_filter("format_date")
def format_date(value, empty_text="Not set"):
    """Show dates as 2026/12/28."""
    if value is None:
        return empty_text
    return value.strftime("%Y/%m/%d")


@app.template_filter("status_class")
def status_class(status):
    """Pick a Bootstrap colour for each repair status."""
    classes = {
        "Received": "bg-secondary",
        "In Repair": "bg-primary",
        "Waiting for Parts": "bg-warning text-dark",
        "Ready for Collection": "bg-success",
        "Completed": "bg-success",
        "Status Confirmation Pending": "bg-info text-dark",
    }
    return classes.get(status, "bg-secondary")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/customer", methods=["GET", "POST"])
def customer():
    if request.method == "POST":
        job_number = request.form.get("job_number", "").strip()
        customer_name = request.form.get("customer_name", "").strip()
        mobile_number = request.form.get("mobile_number", "").strip()

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # All three details must match the same repair order.
        cursor.execute("""
            SELECT r.job_number, c.name AS customer_name, r.device_name,
                   r.repair_description, r.order_placed_date,
                   r.promised_delivery_date, r.repair_status
            FROM repair_orders r
            JOIN customers c ON r.customer_id = c.id
            WHERE r.job_number = %s
              AND c.name = %s
              AND c.phone = %s
        """, (job_number, customer_name, mobile_number))
        order = cursor.fetchone()

        cursor.close()
        connection.close()

        if order is None:
            # Never show customer details when verification fails.
            return render_template("customer.html", error=VERIFY_ERROR)

        return render_template("result.html", order=order)

    return render_template("customer.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        # Check the username and the hashed password.
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session.clear()
            session["admin_logged_in"] = True
            session["admin_username"] = ADMIN_USERNAME
            return redirect(url_for("dashboard"))

        return render_template("login.html", error="Invalid username or password.")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard")
def dashboard():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM repair_orders")
    total_orders = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM customers")
    total_customers = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM repair_orders WHERE repair_status IS NULL")
    missing_status = cursor.fetchone()["total"]

    # Count repair orders for each status.
    status_counts = []
    for status in STATUSES:
        cursor.execute(
            "SELECT COUNT(*) AS total FROM repair_orders WHERE repair_status = %s",
            (status,),
        )
        status_counts.append({"status": status, "total": cursor.fetchone()["total"]})

    # Orders that need admin attention (missing phone or missing status).
    cursor.execute("""
        SELECT r.id, r.job_number, c.name AS customer_name, c.phone, r.repair_status
        FROM repair_orders r
        JOIN customers c ON r.customer_id = c.id
        WHERE c.phone IS NULL OR r.repair_status IS NULL
        ORDER BY r.id
    """)
    attention_orders = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "dashboard.html",
        total_orders=total_orders,
        total_customers=total_customers,
        missing_status=missing_status,
        status_counts=status_counts,
        attention_orders=attention_orders,
    )


@app.route("/repairs")
def repairs():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("""
        SELECT r.id, r.job_number, c.name AS customer_name, c.phone,
               r.device_name, r.repair_description, r.order_placed_date,
               r.promised_delivery_date, r.repair_status
        FROM repair_orders r
        JOIN customers c ON r.customer_id = c.id
        ORDER BY r.id
    """)
    orders = cursor.fetchall()
    cursor.close()
    connection.close()

    return render_template("repairs.html", orders=orders, statuses=STATUSES)


@app.route("/repairs/add", methods=["GET", "POST"])
def add_repair():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    today = date.today().strftime("%Y-%m-%d")

    if request.method == "POST":
        # Read the form values.
        job_number = request.form.get("job_number", "").strip()
        customer_name = request.form.get("customer_name", "").strip()
        phone = request.form.get("phone", "").strip()
        device_name = request.form.get("device_name", "").strip()
        repair_description = request.form.get("repair_description", "").strip()
        order_placed_date = request.form.get("order_placed_date", "").strip()
        promised_delivery_date = request.form.get("promised_delivery_date", "").strip()
        repair_status = request.form.get("repair_status", "").strip()

        order = {
            "job_number": job_number,
            "customer_name": customer_name,
            "phone": phone,
            "device_name": device_name,
            "repair_description": repair_description,
            "order_placed_date": order_placed_date,
            "promised_delivery_date": promised_delivery_date,
            "repair_status": repair_status,
        }

        # Check the form values.
        error = None
        if not job_number or not customer_name or not device_name or not order_placed_date:
            error = "Please fill in all required fields."
        elif len(job_number) > 20 or len(customer_name) > 100 or len(phone) > 30 or len(device_name) > 100:
            error = "One or more fields are too long."
        elif repair_status and repair_status not in STATUSES:
            error = "Please choose a valid repair status."

        placed_date = None
        promised_date = None
        if error is None:
            try:
                placed_date = datetime.strptime(order_placed_date, "%Y-%m-%d").date()
                if promised_delivery_date:
                    promised_date = datetime.strptime(promised_delivery_date, "%Y-%m-%d").date()
            except ValueError:
                error = "Please enter valid dates."

        if error is None and promised_date is not None and promised_date < placed_date:
            error = "Promised delivery date cannot be before the order placed date."

        connection = get_db_connection()
        cursor = connection.cursor()

        # Job numbers must be unique.
        if error is None:
            cursor.execute("SELECT id FROM repair_orders WHERE job_number = %s", (job_number,))
            if cursor.fetchone() is not None:
                error = "This job number already exists. Please use a different job number."

        if error is not None:
            cursor.close()
            connection.close()
            return render_template(
                "add_repair.html",
                order=order,
                statuses=STATUSES,
                error=error,
                is_edit=False,
            )

        customer_id = get_or_create_customer(cursor, customer_name, phone or None)

        cursor.execute("""
            INSERT INTO repair_orders
                (job_number, customer_id, device_name, repair_description,
                 order_placed_date, promised_delivery_date, repair_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            job_number,
            customer_id,
            device_name,
            repair_description or None,
            placed_date,
            promised_date,
            repair_status or None,
        ))

        connection.commit()
        cursor.close()
        connection.close()

        flash("Repair order added successfully.", "success")
        return redirect(url_for("repairs"))

    # Empty form for a new repair order. Order placed date defaults to today.
    order = {
        "job_number": "",
        "customer_name": "",
        "phone": "",
        "device_name": "",
        "repair_description": "",
        "order_placed_date": today,
        "promised_delivery_date": "",
        "repair_status": "",
    }
    return render_template("add_repair.html", order=order, statuses=STATUSES, is_edit=False)


@app.route("/repairs/<int:order_id>/edit", methods=["GET", "POST"])
def edit_repair(order_id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT r.id, r.job_number, r.customer_id, c.name AS customer_name, c.phone,
               r.device_name, r.repair_description, r.order_placed_date,
               r.promised_delivery_date, r.repair_status
        FROM repair_orders r
        JOIN customers c ON r.customer_id = c.id
        WHERE r.id = %s
    """, (order_id,))
    existing = cursor.fetchone()

    if existing is None:
        cursor.close()
        connection.close()
        flash("Repair order not found.", "danger")
        return redirect(url_for("repairs"))

    # Check if this customer has other repair orders too.
    cursor.execute(
        "SELECT COUNT(*) AS total FROM repair_orders WHERE customer_id = %s AND id <> %s",
        (existing["customer_id"], order_id),
    )
    other_orders_count = cursor.fetchone()["total"]

    if request.method == "GET":
        order = {
            "id": existing["id"],
            "job_number": existing["job_number"],
            "customer_name": existing["customer_name"],
            "phone": existing["phone"] or "",
            "device_name": existing["device_name"],
            "repair_description": existing["repair_description"] or "",
            "order_placed_date": existing["order_placed_date"].strftime("%Y-%m-%d"),
            "promised_delivery_date": (
                existing["promised_delivery_date"].strftime("%Y-%m-%d")
                if existing["promised_delivery_date"]
                else ""
            ),
            "repair_status": existing["repair_status"] or "",
        }
    else:
        # Read the form values.
        job_number = request.form.get("job_number", "").strip()
        customer_name = request.form.get("customer_name", "").strip()
        phone = request.form.get("phone", "").strip()
        device_name = request.form.get("device_name", "").strip()
        repair_description = request.form.get("repair_description", "").strip()
        order_placed_date = request.form.get("order_placed_date", "").strip()
        promised_delivery_date = request.form.get("promised_delivery_date", "").strip()
        repair_status = request.form.get("repair_status", "").strip()

        order = {
            "id": order_id,
            "job_number": job_number,
            "customer_name": customer_name,
            "phone": phone,
            "device_name": device_name,
            "repair_description": repair_description,
            "order_placed_date": order_placed_date,
            "promised_delivery_date": promised_delivery_date,
            "repair_status": repair_status,
        }

        # Check the form values.
        error = None
        if not job_number or not customer_name or not device_name or not order_placed_date:
            error = "Please fill in all required fields."
        elif len(job_number) > 20 or len(customer_name) > 100 or len(phone) > 30 or len(device_name) > 100:
            error = "One or more fields are too long."
        elif repair_status and repair_status not in STATUSES:
            error = "Please choose a valid repair status."

        placed_date = None
        promised_date = None
        if error is None:
            try:
                placed_date = datetime.strptime(order_placed_date, "%Y-%m-%d").date()
                if promised_delivery_date:
                    promised_date = datetime.strptime(promised_delivery_date, "%Y-%m-%d").date()
            except ValueError:
                error = "Please enter valid dates."

        if error is None and promised_date is not None and promised_date < placed_date:
            error = "Promised delivery date cannot be before the order placed date."

        # The job number must not belong to another repair order.
        if error is None:
            cursor.execute(
                "SELECT id FROM repair_orders WHERE job_number = %s AND id <> %s",
                (job_number, order_id),
            )
            if cursor.fetchone() is not None:
                error = "This job number already exists. Please use a different job number."

        if error is not None:
            cursor.close()
            connection.close()
            return render_template(
                "add_repair.html",
                order=order,
                statuses=STATUSES,
                error=error,
                is_edit=True,
                other_orders_count=other_orders_count,
            )

        # Update the customer and the repair order.
        cursor.execute(
            "UPDATE customers SET name = %s, phone = %s WHERE id = %s",
            (customer_name, phone or None, existing["customer_id"]),
        )
        cursor.execute("""
            UPDATE repair_orders
            SET job_number = %s, device_name = %s, repair_description = %s,
                order_placed_date = %s, promised_delivery_date = %s, repair_status = %s
            WHERE id = %s
        """, (
            job_number,
            device_name,
            repair_description or None,
            placed_date,
            promised_date,
            repair_status or None,
            order_id,
        ))

        connection.commit()
        cursor.close()
        connection.close()

        flash("Repair order updated successfully.", "success")
        return redirect(url_for("repairs"))

    cursor.close()
    connection.close()

    return render_template(
        "add_repair.html",
        order=order,
        statuses=STATUSES,
        is_edit=True,
        other_orders_count=other_orders_count,
    )


@app.route("/repairs/<int:order_id>/delete", methods=["POST"])
def delete_repair(order_id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT customer_id FROM repair_orders WHERE id = %s", (order_id,))
    row = cursor.fetchone()

    if row is None:
        cursor.close()
        connection.close()
        flash("Repair order not found.", "danger")
        return redirect(url_for("repairs"))

    customer_id = row[0]

    cursor.execute("DELETE FROM repair_orders WHERE id = %s", (order_id,))

    # Remove the customer too if they have no other repair orders.
    cursor.execute("SELECT COUNT(*) FROM repair_orders WHERE customer_id = %s", (customer_id,))
    remaining_orders = cursor.fetchone()[0]
    if remaining_orders == 0:
        cursor.execute("DELETE FROM customers WHERE id = %s", (customer_id,))

    connection.commit()
    cursor.close()
    connection.close()

    flash("Repair order deleted.", "success")
    return redirect(url_for("repairs"))


@app.route("/repairs/<int:order_id>/status", methods=["POST"])
def update_status(order_id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    repair_status = request.form.get("repair_status", "").strip()

    if repair_status not in STATUSES:
        flash("Please choose a valid repair status.", "danger")
        return redirect(url_for("repairs"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT id FROM repair_orders WHERE id = %s", (order_id,))
    order = cursor.fetchone()

    if order is None:
        cursor.close()
        connection.close()
        flash("Repair order not found.", "danger")
        return redirect(url_for("repairs"))

    cursor.execute(
        "UPDATE repair_orders SET repair_status = %s WHERE id = %s",
        (repair_status, order_id),
    )
    connection.commit()
    cursor.close()
    connection.close()

    flash("Repair status updated successfully.", "success")
    return redirect(url_for("repairs"))


# Create the database, tables and sample data when the app starts.
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
