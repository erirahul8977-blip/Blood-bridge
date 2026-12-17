"""Application factory and command-line setup for BloodBridge."""

import sqlite3

import click
from flask import Flask, redirect, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.security import generate_password_hash

from config import Config
from database import get_db, init_app as init_database, init_db
from models.security import clean_text, valid_email


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    CSRFProtect(app)
    init_database(app)

    from routes import admin, auth, donor, main, recipient

    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(donor.bp)
    app.register_blueprint(recipient.bp)
    app.register_blueprint(admin.bp)

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Administrator name")
    @click.option("--email", prompt="Administrator email")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(name, email, password):
        """Create an administrator using a securely hashed password."""
        name = clean_text(name, maximum=100)
        email = email.strip().lower()
        if not name or not valid_email(email):
            raise click.ClickException("Enter a valid administrator name and email address.")
        if len(password) < 12:
            raise click.ClickException("Administrator password must contain at least 12 characters.")
        try:
            get_db().execute(
                "INSERT INTO Users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                (name.strip(), email, generate_password_hash(password)),
            )
            get_db().commit()
        except sqlite3.IntegrityError as error:
            raise click.ClickException("Could not create administrator: email may already exist.") from error
        click.echo("Administrator account created.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Add reusable donor/recipient demo accounts and inventory examples."""
        init_db()
        connection = get_db()
        examples = (
            ("Demo Donor", "donor@example.com", "donor", "555-0101"),
            ("Demo Recipient", "recipient@example.com", "recipient", "555-0102"),
        )
        for name, email, role, phone in examples:
            existing = connection.execute("SELECT id FROM Users WHERE email = ?", (email,)).fetchone()
            if existing:
                continue
            cursor = connection.execute(
                "INSERT INTO Users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (name, email, generate_password_hash("DemoPass123!"), role),
            )
            if role == "donor":
                connection.execute(
                    """INSERT INTO Donors (user_id, phone, age, city, blood_group, available)
                       VALUES (?, ?, 28, 'Springfield', 'O+', 1)""", (cursor.lastrowid, phone)
                )
                connection.execute("UPDATE BloodInventory SET units = 4 WHERE blood_group = 'O+'")
            else:
                connection.execute(
                    "INSERT INTO Recipients (user_id, phone, city) VALUES (?, ?, 'Springfield')",
                    (cursor.lastrowid, phone),
                )
        connection.commit()
        click.echo("Demo donor and recipient ready. Password for both: DemoPass123!")

    @app.context_processor
    def inject_template_values():
        return {"blood_groups": ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")}

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/favicon.ico")
    def favicon():
        return redirect(url_for("static", filename="images/bloodbridge-icon.svg"))

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return "Request could not be verified. Reload the page and try again.", 400

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", False))
