import os
import secrets

from flask import Flask, render_template

app = Flask(__name__)

# Secret key is used to sign the session cookie.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)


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
