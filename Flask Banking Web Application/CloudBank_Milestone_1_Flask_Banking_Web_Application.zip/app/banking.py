from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import secrets
import sqlite3
import string
from uuid import uuid4

from werkzeug.security import generate_password_hash

from .db import get_db


class BankingError(ValueError):
    """A user-correctable banking or form validation error."""


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_amount_to_cents(raw_value):
    try:
        amount = Decimal(str(raw_value).strip())
    except (InvalidOperation, ValueError, AttributeError):
        raise BankingError("Enter a valid amount.")
    if not amount.is_finite() or amount <= 0:
        raise BankingError("Amount must be greater than zero.")
    if amount.as_tuple().exponent < -2:
        raise BankingError("Use no more than two decimal places.")
    if amount > Decimal("9999999999.99"):
        raise BankingError("The amount is above the allowed limit.")
    return int(amount * 100)


def format_money(cents):
    value = Decimal(int(cents or 0)) / Decimal(100)
    return f"₹{value:,.2f}"


def _new_account_number():
    digits = "".join(secrets.choice(string.digits) for _ in range(10))
    return f"CB{digits}"


def get_user_by_id(user_id):
    row = get_db().execute(
        "SELECT * FROM users WHERE user_id = ?", (user_id,)
    ).fetchone()
    return dict(row) if row else None


def get_user_by_email(email):
    row = get_db().execute(
        "SELECT * FROM users WHERE email = ? COLLATE NOCASE", (email.strip().lower(),)
    ).fetchone()
    return dict(row) if row else None


def get_user_by_account_number(account_number):
    row = get_db().execute(
        "SELECT * FROM users WHERE account_number = ?", (account_number.strip().upper(),)
    ).fetchone()
    return dict(row) if row else None


def create_user(full_name, email, password):
    connection = get_db()
    for _attempt in range(5):
        account_number = _new_account_number()
        user_id = str(uuid4())
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """INSERT INTO users
                   (user_id, full_name, email, password_hash, account_number, balance_cents, created_at)
                   VALUES (?, ?, ?, ?, ?, 0, ?)""",
                (user_id, full_name.strip(), email.strip().lower(),
                 generate_password_hash(password), account_number, utc_now()),
            )
            connection.commit()
            return get_user_by_id(user_id)
        except sqlite3.IntegrityError:
            connection.rollback()
            if get_user_by_email(email):
                raise BankingError("An account with this email already exists.")
    raise BankingError("A new account number could not be generated. Please try again.")


def update_profile(user_id, full_name, email):
    try:
        get_db().execute(
            "UPDATE users SET full_name = ?, email = ? WHERE user_id = ?",
            (full_name.strip(), email.strip().lower(), user_id),
        )
    except sqlite3.IntegrityError:
        raise BankingError("That email address is already used by another account.")
    return get_user_by_id(user_id)


def _write_transaction(connection, user_id, transaction_type, amount_cents,
                       description, counterparty_account, reference, balance_after_cents):
    connection.execute(
        """INSERT INTO transactions
           (transaction_id, user_id, transaction_type, amount_cents, description,
            counterparty_account, reference, balance_after_cents, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'COMPLETED', ?)""",
        (str(uuid4()), user_id, transaction_type, amount_cents, description,
         counterparty_account, reference, balance_after_cents, utc_now()),
    )


def record_deposit(user_id, amount_cents):
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        user = connection.execute(
            "SELECT balance_cents FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        if not user:
            raise BankingError("The account could not be found.")
        new_balance = int(user["balance_cents"]) + amount_cents
        connection.execute(
            "UPDATE users SET balance_cents = ? WHERE user_id = ?", (new_balance, user_id)
        )
        _write_transaction(connection, user_id, "DEPOSIT", amount_cents,
                           "Deposit", None, str(uuid4()), new_balance)
        connection.commit()
        return new_balance
    except Exception:
        connection.rollback()
        raise


def record_withdrawal(user_id, amount_cents):
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        user = connection.execute(
            "SELECT balance_cents FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        if not user:
            raise BankingError("The account could not be found.")
        current_balance = int(user["balance_cents"])
        if amount_cents > current_balance:
            raise BankingError("Insufficient balance. The withdrawal was not processed.")
        new_balance = current_balance - amount_cents
        connection.execute(
            "UPDATE users SET balance_cents = ? WHERE user_id = ?", (new_balance, user_id)
        )
        _write_transaction(connection, user_id, "WITHDRAWAL", amount_cents,
                           "Withdrawal", None, str(uuid4()), new_balance)
        connection.commit()
        return new_balance
    except Exception:
        connection.rollback()
        raise


def record_transfer(sender_id, recipient_account_number, amount_cents):
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        sender = connection.execute(
            "SELECT * FROM users WHERE user_id = ?", (sender_id,)
        ).fetchone()
        recipient = connection.execute(
            "SELECT * FROM users WHERE account_number = ?",
            (recipient_account_number.strip().upper(),),
        ).fetchone()
        if not sender:
            raise BankingError("The sending account could not be found.")
        if not recipient:
            raise BankingError("The destination account could not be found.")
        if sender["user_id"] == recipient["user_id"]:
            raise BankingError("You cannot transfer money to your own account.")
        sender_balance = int(sender["balance_cents"])
        if amount_cents > sender_balance:
            raise BankingError("Insufficient balance. The transfer was not processed.")

        sender_new_balance = sender_balance - amount_cents
        recipient_new_balance = int(recipient["balance_cents"]) + amount_cents
        connection.execute(
            "UPDATE users SET balance_cents = ? WHERE user_id = ?",
            (sender_new_balance, sender_id),
        )
        connection.execute(
            "UPDATE users SET balance_cents = ? WHERE user_id = ?",
            (recipient_new_balance, recipient["user_id"]),
        )
        reference = str(uuid4())
        _write_transaction(
            connection, sender_id, "TRANSFER_SENT", amount_cents,
            f"Transfer to {recipient['full_name']}", recipient["account_number"],
            reference, sender_new_balance,
        )
        _write_transaction(
            connection, recipient["user_id"], "TRANSFER_RECEIVED", amount_cents,
            f"Transfer from {sender['full_name']}", sender["account_number"],
            reference, recipient_new_balance,
        )
        connection.commit()
        return sender_new_balance
    except Exception:
        connection.rollback()
        raise


def list_transactions(user_id, limit=100):
    rows = get_db().execute(
        """SELECT * FROM transactions WHERE user_id = ?
           ORDER BY created_at DESC, rowid DESC LIMIT ?""",
        (user_id, limit),
    ).fetchall()
    return [dict(row) for row in rows]


def get_dashboard_summary(user_id):
    row = get_db().execute(
        """SELECT
            COALESCE(SUM(CASE WHEN transaction_type = 'DEPOSIT' THEN amount_cents ELSE 0 END), 0) AS deposits,
            COALESCE(SUM(CASE WHEN transaction_type = 'WITHDRAWAL' THEN amount_cents ELSE 0 END), 0) AS withdrawals,
            COALESCE(SUM(CASE WHEN transaction_type = 'TRANSFER_SENT' THEN amount_cents ELSE 0 END), 0) AS transfers_sent,
            COALESCE(SUM(CASE WHEN transaction_type = 'TRANSFER_RECEIVED' THEN amount_cents ELSE 0 END), 0) AS transfers_received,
            COUNT(*) AS transaction_count
           FROM transactions WHERE user_id = ? AND status = 'COMPLETED'""",
        (user_id,),
    ).fetchone()
    return dict(row)
