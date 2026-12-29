# Milestone 1 — Web Application Development and Setup

This submission is scoped only to **Milestone 1** in the SkillWallet project brief.

## Requirements from the project brief

The Milestone 1 card (Week 1, page 8 of the supplied brief) requires a Flask banking application with a responsive HTML frontend and essential customer banking operations. It calls for secure authentication, session management, and transaction handling.

The matching deliverable (page 9) is a functional Flask-based banking web application that supports:

- User registration and login.
- Account management.
- Deposits and withdrawals.
- Transfers between customer accounts.
- Transaction history.
- A basic analytics dashboard.

## Where each requirement is implemented

| Requirement | Implementation |
|---|---|
| Flask application | `run.py`, `app/__init__.py`, `app/routes.py` |
| Responsive HTML frontend | `app/templates/`, `app/static/styles.css` |
| Registration and login | `/register`, `/login` routes; password hashes in SQLite |
| Session management | Flask signed sessions, session reset at authentication, 30-minute lifetime, HttpOnly and SameSite=Lax cookies |
| Account management | `/account` page; update customer name and email |
| Deposits and withdrawals | `/deposit`, `/withdraw`; amount validation and balance checks |
| Transfers | `/transfer`; atomic debit/credit and transaction records for both customers |
| Transaction history | `/transactions` page |
| Basic analytics dashboard | `/dashboard`; balance, deposit/withdrawal/transfer totals, activity bars and recent transactions |
| Transaction safety | SQLite transactions, foreign keys, non-negative balance constraint, and insufficient-balance checks |
| Request protection | CSRF tokens on POST forms and basic browser security headers |

## Milestone boundary

This first-milestone build uses a local SQLite database so the Flask application can be installed and demonstrated without an AWS account. The PDF assigns AWS environment setup to Milestone 2 and DynamoDB/boto3/SNS integration to Milestone 3. Those later tasks are intentionally not represented as completed in this package.

This is an academic demonstration application. It does not connect to real bank accounts, payment rails, or real money.

## Evaluation mapping

The evaluation criteria on page 10 allocate **20% to Flask Application Development**. The description evaluates the Flask backend, responsive HTML frontend, application structure, authentication, session management, and banking operations including registration, deposits, withdrawals, and transfers. These areas are implemented in this submission.
