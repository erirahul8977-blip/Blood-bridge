"""Recipient dashboard and blood request submission."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database import get_db
from models.security import BLOOD_GROUPS, clean_text, role_required

bp = Blueprint("recipient", __name__, url_prefix="/recipient")


@bp.get("/dashboard")
@role_required("recipient")
def dashboard():
    connection = get_db()
    recipient = connection.execute("SELECT * FROM Recipients WHERE user_id = ?", (session["user_id"],)).fetchone()
    requests = connection.execute(
        "SELECT * FROM BloodRequests WHERE recipient_id = ? ORDER BY created_at DESC, id DESC",
        (recipient["id"],),
    ).fetchall()
    return render_template("recipient/dashboard.html", requests=requests)


@bp.route("/request", methods=("GET", "POST"))
@role_required("recipient")
def request_blood():
    if request.method == "POST":
        blood_group = request.form.get("blood_group", "")
        hospital = clean_text(request.form.get("hospital"), maximum=160)
        city = clean_text(request.form.get("city"), maximum=100)
        details = clean_text(request.form.get("details"), maximum=1000)
        try:
            units = int(request.form.get("units", ""))
        except ValueError:
            units = 0
        if blood_group not in BLOOD_GROUPS or not 1 <= units <= 10 or not hospital or not city:
            flash("Enter a valid blood group, hospital, city, and quantity from 1 to 10 units.", "error")
        else:
            recipient = get_db().execute("SELECT id FROM Recipients WHERE user_id = ?", (session["user_id"],)).fetchone()
            get_db().execute(
                """INSERT INTO BloodRequests
                   (recipient_id, blood_group, units, hospital, city, details)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (recipient["id"], blood_group, units, hospital, city, details),
            )
            get_db().commit()
            flash("Blood request submitted. An administrator will review it.", "success")
            return redirect(url_for("recipient.dashboard"))
    return render_template("recipient/request.html", blood_groups=BLOOD_GROUPS)
