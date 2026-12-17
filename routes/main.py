"""Public pages and role-specific dashboards."""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from models.security import BLOOD_GROUPS, clean_text, role_required, valid_email
from database import get_db

bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    counts = get_db().execute(
        """SELECT (SELECT COUNT(*) FROM Donors WHERE available = 1) AS donors,
                  (SELECT COUNT(*) FROM BloodRequests WHERE status = 'pending') AS requests"""
    ).fetchone()
    return render_template("home.html", counts=counts)


@bp.get("/about")
def about():
    return render_template("about.html")


@bp.route("/contact", methods=("GET", "POST"))
def contact():
    if request.method == "POST":
        name = clean_text(request.form.get("name"), maximum=100)
        email = (request.form.get("email") or "").strip().lower()
        message = clean_text(request.form.get("message"), maximum=2000)
        if not name or not valid_email(email) or len(message) < 10:
            flash("Please provide your name, a valid email, and a message of at least 10 characters.", "error")
        else:
            get_db().execute(
                "INSERT INTO ContactMessages (name, email, message) VALUES (?, ?, ?)",
                (name, email, message),
            )
            get_db().commit()
            flash("Thank you. Your message has been recorded for the project demonstration.", "success")
            return redirect(url_for("main.contact"))
    return render_template("contact.html")


@bp.get("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    endpoints = {"donor": "donor.dashboard", "recipient": "recipient.dashboard", "admin": "admin.dashboard"}
    endpoint = endpoints.get(session.get("role"))
    if endpoint is None:
        abort(403)
    return redirect(url_for(endpoint))


@bp.get("/inventory")
def inventory():
    rows = get_db().execute("SELECT blood_group, units, updated_at FROM BloodInventory ORDER BY blood_group").fetchall()
    return render_template("inventory.html", inventory=rows)


@bp.get("/donors")
@role_required("recipient", "admin")
def donors():
    blood_group = request.args.get("blood_group", "")
    city = clean_text(request.args.get("city"), maximum=100)
    query = """SELECT D.blood_group, D.city, D.available, U.name
               FROM Donors D JOIN Users U ON U.id = D.user_id
               WHERE D.available = 1 AND U.is_active = 1"""
    params = []
    if blood_group in BLOOD_GROUPS:
        query += " AND D.blood_group = ?"
        params.append(blood_group)
    if city:
        query += " AND D.city LIKE ?"
        params.append("%" + city + "%")
    query += " ORDER BY D.city, D.blood_group"
    matches = get_db().execute(query, params).fetchall()
    return render_template("donors.html", donors=matches, blood_groups=BLOOD_GROUPS,
                           selected_group=blood_group, city=city)
