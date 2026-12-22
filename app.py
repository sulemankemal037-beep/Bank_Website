from flask import Flask, render_template, request, redirect, session
import json
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "bank_demo_secret_key_change_later"

FILE = Path("accounts.json")
USER_FILE = Path("users.json")

def load_accounts():
    if FILE.exists():
        return json.loads(FILE.read_text())
    return {}

def save_accounts(accounts):
    FILE.write_text(json.dumps(accounts, indent=4))

def load_users():
    if USER_FILE.exists():
        return json.loads(USER_FILE.read_text())
    return {}

def save_users(users):
    USER_FILE.write_text(json.dumps(users, indent=4))

@app.route("/")
def home():
    if "username" not in session:
        return redirect("/login")
    return render_template("index.html", accounts=load_accounts())

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        users = load_users()
        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or len(password) < 8:
            return "Username required and password must be at least 8 characters!"

        if username in users:
            return "Username already exists!"

        users[username] = generate_password_hash(password)
        save_users(users)
        return redirect("/login")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        users = load_users()
        username = request.form["username"].strip()
        password = request.form["password"]

        if username in users and check_password_hash(users[username], password):
            session["username"] = username
            return redirect("/")

        return "Invalid username or password!"

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/create", methods=["POST"])
def create():
    if "username" not in session:
        return redirect("/login")

    accounts = load_accounts()
    number = request.form["number"].strip()
    name = request.form["name"].strip()

    try:
        balance = float(request.form["balance"])
    except ValueError:
        return "Invalid balance!"

    if not number or not name or balance < 0:
        return "Invalid account details!"

    if number in accounts:
        return "Account already exists!"

    accounts[number] = {"name": name, "balance": balance}
    save_accounts(accounts)
    return redirect("/")

@app.route("/deposit", methods=["POST"])
def deposit():
    if "username" not in session:
        return redirect("/login")

    accounts = load_accounts()
    number = request.form["number"].strip()

    try:
        amount = float(request.form["amount"])
    except ValueError:
        return "Invalid amount!"

    if number not in accounts:
        return "Account not found!"
    if amount <= 0:
        return "Invalid amount!"

    accounts[number]["balance"] += amount
    save_accounts(accounts)
    return redirect("/")

@app.route("/withdraw", methods=["POST"])
def withdraw():
    if "username" not in session:
        return redirect("/login")

    accounts = load_accounts()
    number = request.form["number"].strip()

    try:
        amount = float(request.form["amount"])
    except ValueError:
        return "Invalid amount!"

    if number not in accounts:
        return "Account not found!"
    if amount <= 0:
        return "Invalid amount!"
    if amount > accounts[number]["balance"]:
        return "Insufficient balance!"

    accounts[number]["balance"] -= amount
    save_accounts(accounts)
    return redirect("/")

@app.route("/search", methods=["POST"])
def search():
    if "username" not in session:
        return redirect("/login")

    accounts = load_accounts()
    number = request.form["number"].strip()

    if number not in accounts:
        return "Account not found!"

    return render_template(
        "index.html",
        accounts=accounts,
        searched=accounts[number],
        searched_number=number
    )

@app.route("/delete", methods=["POST"])
def delete():
    if "username" not in session:
        return redirect("/login")

    accounts = load_accounts()
    number = request.form["number"].strip()

    if number not in accounts:
        return "Account not found!"

    del accounts[number]
    save_accounts(accounts)
    return redirect("/")

if __name__ == "__main__":
    app.run()
