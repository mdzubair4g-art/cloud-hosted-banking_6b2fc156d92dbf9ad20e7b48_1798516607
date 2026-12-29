import re
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from .banking import (
    BankingError,
    create_user,
    get_dashboard_summary,
    get_user_by_email,
    get_user_by_id,
    list_transactions,
    parse_amount_to_cents,
    record_deposit,
    record_transfer,
    record_withdrawal,
    update_profile,
)

main = Blueprint("main", __name__)
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "info")
            return redirect(url_for("main.login"))
        user = get_user_by_id(session["user_id"])
        if user is None or user["account_status"] != "ACTIVE":
            session.clear()
            flash("Your session has expired. Please sign in again.", "info")
            return redirect(url_for("main.login"))
        return view(*args, **kwargs)
    return wrapped


@main.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")


@main.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        if not full_name or len(full_name) > 100:
            flash("Enter your name (up to 100 characters).", "error")
        elif not EMAIL_PATTERN.match(email) or len(email) > 254:
            flash("Enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Use a password with at least 8 characters.", "error")
        elif password != confirm_password:
            flash("The passwords do not match.", "error")
        else:
            try:
                user = create_user(full_name, email, password)
                session.clear()
                session["user_id"] = user["user_id"]
                session.permanent = True
                flash("Your CloudBank account is ready.", "success")
                return redirect(url_for("main.dashboard"))
            except BankingError as error:
                flash(str(error), "error")
        return render_template("register.html", full_name=full_name, email=email), 400
    return render_template("register.html")


@main.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_user_by_email(email)
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Email or password is incorrect.", "error")
            return render_template("login.html", email=email), 401
        if user["account_status"] != "ACTIVE":
            flash("This account is not active.", "error")
            return render_template("login.html", email=email), 403
        session.clear()
        session["user_id"] = user["user_id"]
        session.permanent = True
        flash("You are signed in.", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("login.html")


@main.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))


@main.route("/dashboard")
@login_required
def dashboard():
    user = get_user_by_id(session["user_id"])
    transactions = list_transactions(user["user_id"], limit=6)
    summary = get_dashboard_summary(user["user_id"])
    chart_values = [summary["deposits"], summary["withdrawals"],
                    summary["transfers_sent"], summary["transfers_received"]]
    chart_max = max(chart_values + [1])
    return render_template(
        "dashboard.html", user=user, transactions=transactions,
        summary=summary, chart_max=chart_max,
    )


@main.route("/account", methods=["GET", "POST"])
@login_required
def account():
    user = get_user_by_id(session["user_id"])
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        if not full_name or len(full_name) > 100:
            flash("Enter your name (up to 100 characters).", "error")
        elif not EMAIL_PATTERN.match(email) or len(email) > 254:
            flash("Enter a valid email address.", "error")
        else:
            try:
                update_profile(user["user_id"], full_name, email)
                flash("Your account details have been updated.", "success")
                return redirect(url_for("main.account"))
            except BankingError as error:
                flash(str(error), "error")
        user = {**user, "full_name": full_name, "email": email}
        return render_template("account.html", user=user), 400
    return render_template("account.html", user=user)


@main.route("/deposit", methods=["POST"])
@login_required
def deposit():
    try:
        amount = parse_amount_to_cents(request.form.get("amount", ""))
        record_deposit(session["user_id"], amount)
        flash("Deposit recorded successfully.", "success")
    except BankingError as error:
        flash(str(error), "error")
    return redirect(url_for("main.dashboard"))


@main.route("/withdraw", methods=["POST"])
@login_required
def withdraw():
    try:
        amount = parse_amount_to_cents(request.form.get("amount", ""))
        record_withdrawal(session["user_id"], amount)
        flash("Withdrawal recorded successfully.", "success")
    except BankingError as error:
        flash(str(error), "error")
    return redirect(url_for("main.dashboard"))


@main.route("/transfer", methods=["POST"])
@login_required
def transfer():
    try:
        amount = parse_amount_to_cents(request.form.get("amount", ""))
        account_number = request.form.get("account_number", "").strip().upper()
        if not account_number:
            raise BankingError("Enter the destination account number.")
        record_transfer(session["user_id"], account_number, amount)
        flash("Transfer completed successfully.", "success")
    except BankingError as error:
        flash(str(error), "error")
    return redirect(url_for("main.dashboard"))


@main.route("/transactions")
@login_required
def transactions():
    items = list_transactions(session["user_id"], limit=100)
    return render_template("transactions.html", transactions=items)
