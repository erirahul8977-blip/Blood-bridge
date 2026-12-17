"""Registration, login, logout, and profile routes."""

import sqlite3

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db
from models.security import BLOOD_GROUPS, clean_text, login_required, valid_email, valid_phone

bp = Blueprint("auth", __name__)


def _registration_values(role):
    name = clean_text(request.form.get("name"), maximum=100)
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    city = clean_text(request.form.get("city"), maximum=100)
    password = request.form.get("password") or ""
    blood_group = request.form.get("blood_group", "")
    if not name or not valid_email(email) or not valid_phone(phone) or not city:
        return None, "Enter a valid name, email, phone number, and city."
    if len(password) < 8:
        return None, "Password must contain at least 8 characters."
    if role == "donor":
        try:
            age = int(request.form.get("age", ""))
        except ValueError:
            age = 0
        if not 18 <= age <= 100:
            return None, "Donors must be at least 18 years old; enter an age from 18 to 100."
        if blood_group not in BLOOD_GROUPS:
            return None, "Choose a valid blood group."
        return {
            "name": name, "email": email, "phone": phone, "city": city,
            "password": password, "age": age, "blood_group": blood_group,
            "phone_consent": int(request.form.get("phone_consent") == "on"),
        }, None
    return {"name": name, "email": email, "phone": phone, "city": city, "password": password}, None


@bp.route("/register/<role>", methods=("GET", "POST"))
def register(role):
    if role not in ("donor", "recipient"):
        return redirect(url_for("main.home"))
    if request.method == "POST":
        values, error = _registration_values(role)
        if error:
            flash(error, "error")
        else:
            connection = get_db()
            try:
                cursor = connection.execute(
                    "INSERT INTO Users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                    (values["name"], values["email"], generate_password_hash(values["password"]), role),
                )
                user_id = cursor.lastrowid
                if role == "donor":
                    connection.execute(
                        """INSERT INTO Donors (user_id, phone, age, city, blood_group, phone_consent)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (user_id, values["phone"], values["age"], values["city"],
                         values["blood_group"], values["phone_consent"]),
                    )
                else:
                    connection.execute(
                        "INSERT INTO Recipients (user_id, phone, city) VALUES (?, ?, ?)",
                        (user_id, values["phone"], values["city"]),
                    )
                connection.commit()
            except sqlite3.IntegrityError:
                connection.rollback()
                flash("An account with that email address already exists.", "error")
            else:
                flash("Your account is ready. Please log in.", "success")
                return redirect(url_for("auth.login"))
    return render_template("auth/register.html", role=role, blood_groups=BLOOD_GROUPS)


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        user = get_db().execute(
            "SELECT id, name, email, password_hash, role, is_active FROM Users WHERE email = ?",
            (email,),
        ).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Email or password is incorrect.", "error")
        elif not user["is_active"]:
            flash("This account is currently disabled. Contact an administrator.", "error")
        else:
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            flash("Welcome back, " + user["name"] + ".", "success")
            return redirect(url_for("main.dashboard"))
    return render_template("auth/login.html")


@bp.post("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))


@bp.route("/profile", methods=("GET", "POST"))
@login_required
def profile():
    connection = get_db()
    user = connection.execute("SELECT id, name, email, role FROM Users WHERE id = ?", (session["user_id"],)).fetchone()
    details = None
    if user["role"] == "donor":
        details = connection.execute("SELECT * FROM Donors WHERE user_id = ?", (user["id"],)).fetchone()
    elif user["role"] == "recipient":
        details = connection.execute("SELECT * FROM Recipients WHERE user_id = ?", (user["id"],)).fetchone()
    if request.method == "POST":
        name = clean_text(request.form.get("name"), maximum=100)
        phone = (request.form.get("phone") or "").strip()
        city = clean_text(request.form.get("city"), maximum=100)
        email = (request.form.get("email") or "").strip().lower()
        if not name or not valid_email(email) or not valid_phone(phone) or not city:
            flash("Enter a valid name, email, phone number, and city.", "error")
        else:
            try:
                connection.execute(
                    "UPDATE Users SET name = ?, email = ? WHERE id = ?",
                    (name, email, user["id"]),
                )
                if user["role"] == "donor":
                    age = int(request.form.get("age", ""))
                    blood_group = request.form.get("blood_group", "")
                    if not 18 <= age <= 100 or blood_group not in BLOOD_GROUPS:
                        raise ValueError
                    connection.execute(
                        """UPDATE Donors SET phone = ?, age = ?, city = ?, blood_group = ?,
                           phone_consent = ? WHERE user_id = ?""",
                        (phone, age, city, blood_group, int(request.form.get("phone_consent") == "on"), user["id"]),
                    )
                elif user["role"] == "recipient":
                    connection.execute(
                        "UPDATE Recipients SET phone = ?, city = ? WHERE user_id = ?",
                        (phone, city, user["id"]),
                    )
                connection.commit()
            except (ValueError, sqlite3.IntegrityError):
                connection.rollback()
                flash("Profile details are invalid or the email is already in use.", "error")
            else:
                session["name"] = name
                flash("Profile updated.", "success")
                return redirect(url_for("auth.profile"))
        user = connection.execute("SELECT id, name, email, role FROM Users WHERE id = ?", (session["user_id"],)).fetchone()
        details = (connection.execute("SELECT * FROM Donors WHERE user_id = ?", (user["id"],)).fetchone()
                   if user["role"] == "donor" else
                   connection.execute("SELECT * FROM Recipients WHERE user_id = ?", (user["id"],)).fetchone()
                   if user["role"] == "recipient" else None)
    return render_template("auth/profile.html", user=user, details=details, blood_groups=BLOOD_GROUPS)
