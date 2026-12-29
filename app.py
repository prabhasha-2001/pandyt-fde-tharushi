import os
import secrets

from flask import Flask, render_template

app = Flask(__name__)

# Secret key is used to sign the session cookie.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# The only repair statuses used by the system.
STATUSES = [
    "Received",
    "In Repair",
    "Waiting for Parts",
    "Ready for Collection",
    "Completed",
    "Status Confirmation Pending",
]

# One clear message for every failed customer verification.
VERIFY_ERROR = (
    "Sorry, we could not verify those details. Please check your job number, "
    "customer name and mobile number. If your phone number is missing or has "
    "changed, please contact the admin for help."
)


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


@app.route("/customer")
def customer():
    return "Customer Portal will be added soon."


@app.route("/login")
def login():
    return "Admin Login will be added soon."


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
