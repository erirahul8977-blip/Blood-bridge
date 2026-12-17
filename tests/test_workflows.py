"""End-to-end route tests for the core BloodBridge workflows."""

import os
import tempfile
import unittest
from datetime import date

from werkzeug.security import check_password_hash

from app import create_app
from database import get_db, init_db


class BloodBridgeWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.sqlite")
        self.app = create_app({
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-key-not-for-production",
            "DATABASE": self.database_path,
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            init_db()

    def tearDown(self):
        self.temp_dir.cleanup()

    def register_donor(self, email="donor@example.com"):
        return self.client.post("/register/donor", data={
            "name": "Alex Donor", "email": email, "phone": "555-0123",
            "age": "25", "city": "Springfield", "blood_group": "O+",
            "password": "DonorPass123!",
        }, follow_redirects=True)

    def register_recipient(self, email="recipient@example.com"):
        return self.client.post("/register/recipient", data={
            "name": "Riley Recipient", "email": email, "phone": "555-0456",
            "city": "Springfield", "password": "RecipientPass123!",
        }, follow_redirects=True)

    def create_admin(self):
        with self.app.app_context():
            get_db().execute(
                "INSERT INTO Users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                ("Casey Admin", "admin@example.com", self.hash_password("AdminPass123!")),
            )
            get_db().commit()

    @staticmethod
    def hash_password(password):
        from werkzeug.security import generate_password_hash
        return generate_password_hash(password)

    def login(self, email, password):
        return self.client.post("/login", data={"email": email, "password": password}, follow_redirects=True)

    def test_registration_password_hash_and_login_logout(self):
        response = self.register_donor()
        self.assertIn(b"Your account is ready", response.data)
        with self.app.app_context():
            stored_hash = get_db().execute(
                "SELECT password_hash FROM Users WHERE email = ?", ("donor@example.com",)
            ).fetchone()["password_hash"]
        self.assertTrue(check_password_hash(stored_hash, "DonorPass123!"))
        self.assertNotEqual(stored_hash, "DonorPass123!")
        self.assertIn(b"Email or password is incorrect", self.login("donor@example.com", "incorrect").data)
        self.assertIn(b"Donor dashboard", self.login("donor@example.com", "DonorPass123!").data)
        logout = self.client.post("/logout", follow_redirects=True)
        self.assertIn(b"You have been logged out", logout.data)

    def test_recipient_donor_search_and_request(self):
        self.register_donor()
        self.register_recipient()
        self.login("recipient@example.com", "RecipientPass123!")
        search = self.client.get("/donors?blood_group=O%2B&city=Springfield")
        self.assertEqual(search.status_code, 200)
        self.assertIn(b"Alex", search.data)
        self.assertNotIn(b"555-0123", search.data)
        response = self.client.post("/recipient/request", data={
            "blood_group": "O+", "units": "2", "hospital": "Community Hospital",
            "city": "Springfield", "details": "Demonstration request",
        }, follow_redirects=True)
        self.assertIn(b"Blood request submitted", response.data)
        self.assertIn(b"pending", response.data)

    def test_admin_review_stock_and_access_control(self):
        self.register_recipient()
        self.login("recipient@example.com", "RecipientPass123!")
        self.client.post("/recipient/request", data={
            "blood_group": "A+", "units": "2", "hospital": "City Hospital",
            "city": "Springfield", "details": "",
        })
        with self.app.app_context():
            get_db().execute("UPDATE BloodInventory SET units = 3 WHERE blood_group = 'A+'")
            get_db().commit()
        unauthorized = self.client.get("/admin/inventory", follow_redirects=True)
        self.assertIn(b"do not have permission", unauthorized.data)
        self.client.post("/logout")
        self.create_admin()
        self.login("admin@example.com", "AdminPass123!")
        with self.app.app_context():
            record_id = get_db().execute("SELECT id FROM BloodRequests").fetchone()["id"]
        approval = self.client.post(f"/admin/requests/{record_id}/approve", follow_redirects=True)
        self.assertIn(b"Request approved", approval.data)
        with self.app.app_context():
            stock = get_db().execute(
                "SELECT units FROM BloodInventory WHERE blood_group = 'A+'"
            ).fetchone()["units"]
            status = get_db().execute(
                "SELECT status FROM BloodRequests WHERE id = ?", (record_id,)
            ).fetchone()["status"]
        self.assertEqual(stock, 1)
        self.assertEqual(status, "approved")

    def test_reject_request_and_inventory_update(self):
        self.register_recipient()
        self.login("recipient@example.com", "RecipientPass123!")
        self.client.post("/recipient/request", data={
            "blood_group": "B-", "units": "1", "hospital": "North Clinic",
            "city": "Springfield", "details": "",
        })
        self.client.post("/logout")
        self.create_admin()
        self.login("admin@example.com", "AdminPass123!")
        with self.app.app_context():
            record_id = get_db().execute("SELECT id FROM BloodRequests").fetchone()["id"]
        response = self.client.post(f"/admin/requests/{record_id}/reject", follow_redirects=True)
        self.assertIn(b"Request rejected", response.data)
        self.client.post("/admin/inventory", data={"blood_group": "B-", "units": "8"})
        with self.app.app_context():
            row = get_db().execute(
                "SELECT units FROM BloodInventory WHERE blood_group = 'B-'"
            ).fetchone()
        self.assertEqual(row["units"], 8)

    def test_invalid_registration_and_insufficient_stock(self):
        response = self.client.post("/register/donor", data={
            "name": "Underage", "email": "young@example.com", "phone": "555-0000",
            "age": "17", "city": "Town", "blood_group": "O+", "password": "longpassword",
        }, follow_redirects=True)
        self.assertIn(b"at least 18 years old", response.data)
        self.register_recipient()
        self.login("recipient@example.com", "RecipientPass123!")
        self.client.post("/recipient/request", data={
            "blood_group": "AB-", "units": "2", "hospital": "City Hospital",
            "city": "Springfield", "details": "",
        })
        self.client.post("/logout")
        self.create_admin()
        self.login("admin@example.com", "AdminPass123!")
        with self.app.app_context():
            record_id = get_db().execute("SELECT id FROM BloodRequests").fetchone()["id"]
        response = self.client.post(f"/admin/requests/{record_id}/approve", follow_redirects=True)
        self.assertIn(b"Not enough recorded stock", response.data)
        with self.app.app_context():
            status = get_db().execute(
                "SELECT status FROM BloodRequests WHERE id = ?", (record_id,)
            ).fetchone()["status"]
        self.assertEqual(status, "pending")

    def test_admin_records_verified_donation_and_updates_donor_history(self):
        self.register_donor()
        with self.app.app_context():
            donor_id = get_db().execute("SELECT id FROM Donors").fetchone()["id"]
        self.create_admin()
        self.login("admin@example.com", "AdminPass123!")
        response = self.client.post(f"/admin/donors/{donor_id}/donations", data={
            "units": "1", "donated_on": date.today().isoformat(), "notes": "Verified demonstration entry",
        }, follow_redirects=True)
        self.assertIn(b"Donation record saved", response.data)
        self.client.post("/logout")
        self.login("donor@example.com", "DonorPass123!")
        dashboard = self.client.get("/donor/dashboard")
        self.assertIn(b"Verified demonstration entry", dashboard.data)
        with self.app.app_context():
            units = get_db().execute(
                "SELECT units FROM BloodInventory WHERE blood_group = 'O+'"
            ).fetchone()["units"]
        self.assertEqual(units, 1)

    def test_csrf_rejects_post_without_token(self):
        csrf_app = create_app({
            "TESTING": True,
            "WTF_CSRF_ENABLED": True,
            "SECRET_KEY": "csrf-test-key",
            "DATABASE": os.path.join(self.temp_dir.name, "csrf.sqlite"),
        })
        response = csrf_app.test_client().post("/login", data={"email": "x", "password": "y"})
        self.assertEqual(response.status_code, 400)

    def test_create_admin_cli_hashes_password(self):
        result = self.app.test_cli_runner().invoke(args=[
            "create-admin", "--name", "CLI Admin", "--email", "cli-admin@example.com",
            "--password", "VeryStrongPass123!",
        ])
        self.assertEqual(result.exit_code, 0, result.output)
        with self.app.app_context():
            admin = get_db().execute(
                "SELECT role, password_hash FROM Users WHERE email = ?",
                ("cli-admin@example.com",),
            ).fetchone()
        self.assertEqual(admin["role"], "admin")
        self.assertTrue(check_password_hash(admin["password_hash"], "VeryStrongPass123!"))

    def test_public_recipient_and_admin_pages_render(self):
        for path in ("/", "/about", "/contact", "/inventory"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        favicon_response = self.client.get("/favicon.ico", follow_redirects=True)
        self.assertEqual(favicon_response.status_code, 200)
        favicon_response.close()
        self.register_recipient()
        self.login("recipient@example.com", "RecipientPass123!")
        for path in ("/recipient/dashboard", "/recipient/request", "/donors", "/profile"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        self.client.post("/logout")
        self.create_admin()
        self.login("admin@example.com", "AdminPass123!")
        for path in (
            "/admin/dashboard", "/admin/donors", "/admin/recipients",
            "/admin/requests", "/admin/inventory",
        ):
            self.assertEqual(self.client.get(path).status_code, 200, path)


if __name__ == "__main__":
    unittest.main()
