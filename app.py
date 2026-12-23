
from flask import Flask, render_template, request, redirect, session
import os
from decimal import Decimal, InvalidOperation
from dotenv import load_dotenv
import psycopg
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY is missing")


def get_db():
    return psycopg.connect(os.environ["DATABASE_URL"])


def get_user_id():
    return session.get("user_id")


def get_accounts(user_id):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT account_number, name, balance
                FROM accounts
                WHERE user_id = %s
                """,
                (user_id,)
            )
            rows = cur.fetchall()

    return {
        number: {"name": name, "balance": balance}
        for number, name, balance in rows
    }


@app.route("/")
def home():
    if not get_user_id():
        return redirect("/login")

    return render_template(
        "index.html",
        accounts=get_accounts(get_user_id())
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or len(password) < 8:
            return "Username required and password must be at least 8 characters!"

        password_hash = generate_password_hash(password)

        try:
            with get_db() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO users (username, password_hash)
                        VALUES (%s, %s)
                        """,
                        (username, password_hash)
                    )
        except psycopg.errors.UniqueViolation:
            return "Username already exists!"

        return redirect("/login")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, password_hash
                    FROM users
                    WHERE username = %s
                    """,
                    (username,)
                )
                user = cur.fetchone()

        if user and check_password_hash(user[1], password):
            session["user_id"] = user[0]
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
    user_id = get_user_id()

    if not user_id:
        return redirect("/login")

    number = request.form["number"].strip()
    name = request.form["name"].strip()

    try:
        balance = Decimal(request.form["balance"])
        if not balance.is_finite() or balance < 0:
            return "Invalid balance!"
    except (InvalidOperation, ValueError):
        return "Invalid balance!"

    if not number or not name:
        return "Invalid account details!"

    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO accounts
                    (account_number, name, balance, user_id)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (number, name, balance, user_id)
                )
    except psycopg.errors.UniqueViolation:
        return "Account already exists!"

    return redirect("/")


@app.route("/deposit", methods=["POST"])
def deposit():
    user_id = get_user_id()

    if not user_id:
        return redirect("/login")

    number = request.form["number"].strip()

    try:
        amount = Decimal(request.form["amount"])
        if not amount.is_finite() or amount <= 0:
            return "Invalid amount!"
    except (InvalidOperation, ValueError):
        return "Invalid amount!"

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE accounts
                SET balance = balance + %s
                WHERE account_number = %s
                AND user_id = %s
                """,
                (amount, number, user_id)
            )

            if cur.rowcount == 0:
                return "Account not found!"

    return redirect("/")


@app.route("/withdraw", methods=["POST"])
def withdraw():
    user_id = get_user_id()

    if not user_id:
        return redirect("/login")

    number = request.form["number"].strip()

    try:
        amount = Decimal(request.form["amount"])
        if not amount.is_finite() or amount <= 0:
            return "Invalid amount!"
    except (InvalidOperation, ValueError):
        return "Invalid amount!"

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE accounts
                SET balance = balance - %s
                WHERE account_number = %s
                AND user_id = %s
                AND balance >= %s
                """,
                (amount, number, user_id, amount)
            )

            if cur.rowcount == 0:
                cur.execute(
                    """
                    SELECT balance
                    FROM accounts
                    WHERE account_number = %s
                    AND user_id = %s
                    """,
                    (number, user_id)
                )

                if cur.fetchone() is None:
                    return "Account not found!"

                return "Insufficient balance!"

    return redirect("/")


@app.route("/search", methods=["POST"])
def search():
    user_id = get_user_id()

    if not user_id:
        return redirect("/login")

    number = request.form["number"].strip()

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT name, balance
                FROM accounts
                WHERE account_number = %s
                AND user_id = %s
                """,
                (number, user_id)
            )
            result = cur.fetchone()

    if not result:
        return "Account not found!"

    accounts = get_accounts(user_id)

    return render_template(
        "index.html",
        accounts=accounts,
        searched={"name": result[0], "balance": result[1]},
        searched_number=number
    )


@app.route("/delete", methods=["POST"])
def delete():
    user_id = get_user_id()

    if not user_id:
        return redirect("/login")

    number = request.form["number"].strip()

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM accounts
                WHERE account_number = %s
                AND user_id = %s
                """,
                (number, user_id)
            )

            if cur.rowcount == 0:
                return "Account not found!"

    return redirect("/")


if __name__ == "__main__":
    app.run()
