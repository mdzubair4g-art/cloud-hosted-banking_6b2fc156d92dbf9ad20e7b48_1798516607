# CloudBank — Milestone 1 Submission

**Deliverable:** Flask Banking Web Application  
**Scope:** Milestone 1 only — Web Application Development and Setup  
**Technology:** Python, Flask, HTML, CSS, SQLite

CloudBank is a responsive banking web application for the SkillWallet academic project. It provides customer registration and login, account profile management, deposits, withdrawals, transfers between CloudBank demo accounts, transaction history, and a basic analytics dashboard.

> **Academic demo only:** This application uses a local SQLite database. It does not connect to real bank accounts, payment services, or real money.

## Features

- Customer registration with unique email and generated CloudBank account number.
- Sign in and sign out using password hashes and Flask sessions.
- Update account name and email details.
- Record deposits and withdrawals with positive-amount validation.
- Prevent withdrawals and transfers that exceed the available balance.
- Transfer funds between two registered demo accounts. The sender debit and recipient credit are committed together as one database transaction.
- Review up to 100 recent transactions and their status.
- Dashboard showing account balance, deposits, withdrawals, transfers in/out, transaction count, and recent activity.
- Responsive layouts for desktop and mobile screens.
- CSRF protection on POST requests, HttpOnly/SameSite session cookies, parameterized SQL, and basic browser security headers.

## Requirements

- Python 3.10 or later.
- A web browser.
- Internet is needed only to install Flask if it is not already installed.

## Run on Windows

**Quick start:** after extracting the ZIP, double-click `start_cloudbank_windows.bat`. It creates a virtual environment, installs Flask if needed, generates a temporary development secret, and starts the application. Open `http://127.0.0.1:5000` in the browser. Keep the command window open while using CloudBank.

**Manual setup (PowerShell):**

1. Extract the ZIP file to a folder.
2. Open that folder in Visual Studio Code or PowerShell.
3. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

4. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt and run:

   ```cmd
   .venv\Scripts\activate.bat
   ```

5. Install Flask:

   ```powershell
   python -m pip install -r requirements.txt
   ```

6. (Recommended) Set a secret key for the session cookies:

   ```powershell
   $env:FLASK_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
   ```

7. Start the application:

   ```powershell
   python run.py
   ```

8. Open this address in the browser:

   ```text
   http://127.0.0.1:5000
   ```

## Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export FLASK_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python run.py
```

Then open `http://127.0.0.1:5000`.

## Demonstration workflow

1. Select **Open an account** and register a first customer.
2. On the overview page, record a deposit (for example, `1000.00`).
3. Open **Account** to review the account number and profile details.
4. Sign out and register a second customer in another browser/private window. Record the second account number.
5. Sign back in as the first customer and transfer an amount to the second account number.
6. Sign in as the second customer and confirm the received amount.
7. Review **Transactions** and the dashboard analytics for both accounts.

## Data location

The application creates its local database automatically at `instance/cloudbank.sqlite3` the first time it runs. This file is generated locally and is excluded from the ZIP by design. The database will contain the accounts and demo transactions created on your computer.

## Run the automated tests

After installing dependencies, run:

```bash
python -m unittest discover -s tests -v
```

The test suite covers registration, duplicate email protection, login/logout, CSRF validation, deposits, withdrawals, insufficient balance handling, transfers, transaction history, profile updates, and login protection for private pages.

## Uploading the Milestone 1 deliverable

On SkillWallet, open **#1 — Flask Banking Web Application** and upload this ZIP file as the application source package. This is the actual Flask project, not only a milestone summary. Keep it under Milestone 1; do not attach it to the AWS Environment Setup or DynamoDB/SNS milestone cards.

## Milestone 1 scope

See [MILESTONE_1_SCOPE.md](MILESTONE_1_SCOPE.md) for a requirement-to-feature mapping against pages 8–10 of the SkillWallet brief. AWS account setup (Milestone 2) and DynamoDB/SNS integration (Milestone 3) are intentionally not included in this first-milestone submission.
