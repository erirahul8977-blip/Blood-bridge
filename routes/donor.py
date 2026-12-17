"""Donor dashboard and availability management."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from database import get_db
from models.security import role_required

bp = Blueprint("donor", __name__, url_prefix="/donor")


@bp.get("/dashboard")
@role_required("donor")
def dashboard():
    connection = get_db()
    donor = connection.execute(
        """SELECT D.*, U.email, U.name FROM Donors D JOIN Users U ON U.id = D.user_id
           WHERE D.user_id = ?""", (session["user_id"],)
    ).fetchone()
    donations = connection.execute(
        "SELECT * FROM Donations WHERE donor_id = ? ORDER BY donated_on DESC, id DESC",
        (donor["id"],),
    ).fetchall()
    return render_template("donor/dashboard.html", donor=donor, donations=donations)


@bp.post("/availability")
@role_required("donor")
def availability():
    available = request.form.get("available")
    if available not in ("0", "1"):
        flash("Choose a valid availability setting.", "error")
    else:
        get_db().execute("UPDATE Donors SET available = ? WHERE user_id = ?", (int(available), session["user_id"]))
        get_db().commit()
        flash("Your availability has been updated.", "success")
    return redirect(url_for("donor.dashboard"))
