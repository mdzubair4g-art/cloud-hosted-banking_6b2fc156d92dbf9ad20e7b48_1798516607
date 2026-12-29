import re
import tempfile
import unittest
from pathlib import Path

from app import create_app


class CloudBankApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = str(Path(self.temp_dir.name) / "cloudbank-test.sqlite3")
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret-key-that-is-long-enough",
            "DATABASE": self.database,
            "SESSION_COOKIE_SECURE": False,
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf_token(self, client, path):
        response = client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="_csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match, "The page should include a CSRF token.")
        return match.group(1).decode()

    def register(self, client, full_name, email):
        token = self.csrf_token(client, "/register")
        response = client.post("/register", data={
            "_csrf_token": token,
            "full_name": full_name,
            "email": email,
            "password": "StrongPass123",
            "confirm_password": "StrongPass123",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"ACCOUNT OVERVIEW", response.data)
        return response

    def test_registration_creates_account_and_dashboard(self):
        response = self.register(self.client, "Aarav Sharma", "aarav@example.com")
        self.assertIn(b"Aarav", response.data)
        self.assertRegex(response.data, rb"CB[0-9]{10}")
        self.assertIn(b"TOTAL AVAILABLE BALANCE", response.data)

    def test_duplicate_email_is_rejected(self):
        self.register(self.client, "Aarav Sharma", "aarav@example.com")
        second_client = self.app.test_client()
        token = self.csrf_token(second_client, "/register")
        response = second_client.post("/register", data={
            "_csrf_token": token,
            "full_name": "Another User",
            "email": "AARAV@example.com",
            "password": "StrongPass123",
            "confirm_password": "StrongPass123",
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"already exists", response.data)

    def test_login_and_logout(self):
        self.register(self.client, "Aarav Sharma", "aarav@example.com")
        token = self.csrf_token(self.client, "/dashboard")
        response = self.client.post("/logout", data={"_csrf_token": token}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your money,", response.data)
        login_token = self.csrf_token(self.client, "/login")
        response = self.client.post("/login", data={
            "_csrf_token": login_token,
            "email": "aarav@example.com",
            "password": "StrongPass123",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"ACCOUNT OVERVIEW", response.data)

    def test_csrf_protection_rejects_post_without_token(self):
        response = self.client.post("/login", data={"email": "nobody@example.com", "password": "x"})
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"could not be verified", response.data)

    def test_deposit_withdrawal_and_analytics(self):
        self.register(self.client, "Aarav Sharma", "aarav@example.com")
        token = self.csrf_token(self.client, "/dashboard")
        self.client.post("/deposit", data={"_csrf_token": token, "amount": "1000.00"})
        self.client.post("/withdraw", data={"_csrf_token": token, "amount": "250.00"})
        response = self.client.get("/dashboard")
        self.assertIn(b"\xe2\x82\xb9750.00", response.data)
        self.assertIn(b"\xe2\x82\xb91,000.00", response.data)
        self.assertIn(b"\xe2\x82\xb9250.00", response.data)
        self.assertIn(b"Latest transactions", response.data)

    def test_insufficient_withdrawal_does_not_change_balance(self):
        self.register(self.client, "Aarav Sharma", "aarav@example.com")
        token = self.csrf_token(self.client, "/dashboard")
        self.client.post("/deposit", data={"_csrf_token": token, "amount": "20.00"})
        response = self.client.post("/withdraw", data={"_csrf_token": token, "amount": "30.00"}, follow_redirects=True)
        self.assertIn(b"Insufficient balance", response.data)
        self.assertIn(b"\xe2\x82\xb920.00", response.data)

    def test_transfer_is_recorded_for_both_users(self):
        sender = self.app.test_client()
        recipient = self.app.test_client()
        self.register(sender, "Sender One", "sender@example.com")
        sender_page = sender.get("/dashboard")
        sender_account = re.search(rb"Account number <b>(CB[0-9]{10})</b>", sender_page.data).group(1).decode()
        self.register(recipient, "Recipient Two", "recipient@example.com")
        recipient_page = recipient.get("/dashboard")
        recipient_account = re.search(rb"Account number <b>(CB[0-9]{10})</b>", recipient_page.data).group(1).decode()
        self.assertNotEqual(sender_account, recipient_account)

        sender_token = self.csrf_token(sender, "/dashboard")
        sender.post("/deposit", data={"_csrf_token": sender_token, "amount": "500.00"})
        sender.post("/transfer", data={
            "_csrf_token": sender_token,
            "account_number": recipient_account,
            "amount": "125.50",
        })
        sender_dashboard = sender.get("/dashboard")
        recipient_dashboard = recipient.get("/dashboard")
        self.assertIn(b"\xe2\x82\xb9374.50", sender_dashboard.data)
        self.assertIn(b"\xe2\x82\xb9125.50", recipient_dashboard.data)
        self.assertIn(b"Transfer to Recipient Two", sender.get("/transactions").data)
        self.assertIn(b"Transfer from Sender One", recipient.get("/transactions").data)

    def test_insufficient_transfer_does_not_affect_either_account(self):
        sender = self.app.test_client()
        recipient = self.app.test_client()
        self.register(sender, "Sender One", "sender@example.com")
        sender_page = sender.get("/dashboard")
        sender_account = re.search(rb"Account number <b>(CB[0-9]{10})</b>", sender_page.data).group(1).decode()
        self.register(recipient, "Recipient Two", "recipient@example.com")
        recipient_page = recipient.get("/dashboard")
        recipient_account = re.search(rb"Account number <b>(CB[0-9]{10})</b>", recipient_page.data).group(1).decode()
        sender_token = self.csrf_token(sender, "/dashboard")
        sender.post("/deposit", data={"_csrf_token": sender_token, "amount": "20.00"})
        response = sender.post("/transfer", data={
            "_csrf_token": sender_token,
            "account_number": recipient_account,
            "amount": "30.00",
        }, follow_redirects=True)
        self.assertIn(b"Insufficient balance", response.data)
        self.assertIn(b"\xe2\x82\xb920.00", sender.get("/dashboard").data)
        self.assertIn(b"\xe2\x82\xb90.00", recipient.get("/dashboard").data)
        self.assertNotIn(b"TRANSFER_SENT", sender.get("/transactions").data)

    def test_invalid_transfer_and_unsupported_amount_are_rejected(self):
        self.register(self.client, "Aarav Sharma", "aarav@example.com")
        token = self.csrf_token(self.client, "/dashboard")
        response = self.client.post("/deposit", data={"_csrf_token": token, "amount": "10.999"}, follow_redirects=True)
        self.assertIn(b"no more than two decimal places", response.data)
        response = self.client.post("/transfer", data={
            "_csrf_token": token, "account_number": "CB0000000000", "amount": "1.00"
        }, follow_redirects=True)
        self.assertIn(b"destination account could not be found", response.data)

    def test_account_profile_can_be_updated(self):
        self.register(self.client, "Aarav Sharma", "aarav@example.com")
        token = self.csrf_token(self.client, "/account")
        response = self.client.post("/account", data={
            "_csrf_token": token,
            "full_name": "Aarav S.",
            "email": "aarav.new@example.com",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Aarav S.", response.data)
        self.assertIn(b"aarav.new@example.com", response.data)

    def test_private_pages_require_login(self):
        response = self.client.get("/dashboard", follow_redirects=True)
        self.assertIn(b"Sign in to CloudBank", response.data)
        response = self.client.get("/transactions", follow_redirects=True)
        self.assertIn(b"Sign in to CloudBank", response.data)


if __name__ == "__main__":
    unittest.main()
