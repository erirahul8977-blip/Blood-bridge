"""Administrator-only management pages and actions."""

from datetime import date
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, url_for
from database import get_db
from models.security import BLOOD_GROUPS, clean_text, role_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("/dashboard")
@role_required("admin")
def dashboard():
    connection = get_db()
    stats = connection.execute(
        """SELECT (SELECT COUNT(*) FROM Donors) AS donors,
                  (SELECT COUNT(*) FROM Recipients) AS recipients,
                  (SELECT COUNT(*) FROM BloodRequests WHERE status = 'pending') AS pending,
                  (SELECT COALESCE(SUM(units), 0) FROM BloodInventory) AS stock"""
    ).fetchone()
    inventory = connection.execute("SELECT * FROM BloodInventory ORDER BY blood_group").fetchall()
    return render_template("admin/dashboard.html", stats=stats, inventory=inventory)


@bp.get("/donors")
@role_required("admin")
def donors():
    records = get_db().execute(
        """SELECT D.*, U.name, U.email, U.is_active FROM Donors D
           JOIN Users U ON U.id = D.user_id ORDER BY U.name"""
    ).fetchall()
    return render_template("admin/donors.html", donors=records)


@bp.post("/donors/<int:donor_id>/toggle")
@role_required("admin")
def toggle_donor(donor_id):
    connection = get_db()
    donor = connection.execute("SELECT user_id FROM Donors WHERE id = ?", (donor_id,)).fetchone()
    if donor is None:
        flash("Donor record was not found.", "error")
    else:
        connection.execute("UPDATE Users SET is_active = 1 - is_active WHERE id = ?", (donor["user_id"],))
        connection.commit()
        flash("Donor account status updated.", "success")
    return redirect(url_for("admin.donors"))


@bp.post("/donors/<int:donor_id>/donations")
@role_required("admin")
def record_donation(donor_id):
    connection = get_db()
    donor = connection.execute("SELECT id, blood_group FROM Donors WHERE id = ?", (donor_id,)).fetchone()
    try:
        units = int(request.form.get("units", ""))
        donated_on = date.fromisoformat(request.form.get("donated_on", ""))
    except (ValueError, TypeError):
        units, donated_on = 0, None
    notes = clean_text(request.form.get("notes"), maximum=300)
    if donor is None:
        flash("Donor record was not found.", "error")
    elif not 1 <= units <= 5 or donated_on is None:
        flash("Enter a donation date and quantity from 1 to 5 units.", "error")
    else:
        try:
            connection.execute(
                "INSERT INTO Donations (donor_id, units, donated_on, notes) VALUES (?, ?, ?, ?)",
                (donor_id, units, donated_on.isoformat(), notes),
            )
            connection.execute(
                """UPDATE BloodInventory SET units = units + ?, updated_at = CURRENT_TIMESTAMP
                   WHERE blood_group = ?""",
                (units, donor["blood_group"]),
            )
            connection.commit()
        except sqlite3.Error:
            connection.rollback()
            raise
        flash("Donation record saved and stock updated. Record only verified collections.", "success")
    return redirect(url_for("admin.donors"))


@bp.get("/recipients")
@role_required("admin")
def recipients():
    records = get_db().execute(
        """SELECT R.*, U.name, U.email, U.is_active FROM Recipients R
           JOIN Users U ON U.id = R.user_id ORDER BY U.name"""
    ).fetchall()
    return render_template("admin/recipients.html", recipients=records)


@bp.get("/requests")
@role_required("admin")
def requests():
    records = get_db().execute(
        """SELECT BR.*, U.name AS recipient_name, R.phone AS recipient_phone
           FROM BloodRequests BR JOIN Recipients R ON R.id = BR.recipient_id
           JOIN Users U ON U.id = R.user_id ORDER BY
           CASE BR.status WHEN 'pending' THEN 0 ELSE 1 END, BR.created_at DESC"""
    ).fetchall()
    return render_template("admin/requests.html", requests=records)


@bp.post("/requests/<int:request_id>/<action>")
@role_required("admin")
def review_request(request_id, action):
    if action not in ("approve", "reject"):
        flash("Invalid request action.", "error")
        return redirect(url_for("admin.requests"))
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        blood_request = connection.execute(
            "SELECT * FROM BloodRequests WHERE id = ?", (request_id,)
        ).fetchone()
        if blood_request is None:
            connection.rollback()
            flash("Request was not found.", "error")
        elif blood_request["status"] != "pending":
            connection.rollback()
            flash("This request has already been reviewed.", "error")
        elif action == "approve":
            stock = connection.execute(
                "SELECT units FROM BloodInventory WHERE blood_group = ?",
                (blood_request["blood_group"],),
            ).fetchone()
            if stock is None or stock["units"] < blood_request["units"]:
                connection.rollback()
                flash("Not enough recorded stock to approve this request. Update inventory first.", "error")
            else:
                connection.execute(
                    "UPDATE BloodInventory SET units = units - ?, updated_at = CURRENT_TIMESTAMP WHERE blood_group = ?",
                    (blood_request["units"], blood_request["blood_group"]),
                )
                connection.execute(
                    "UPDATE BloodRequests SET status = 'approved', reviewed_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (request_id,),
                )
                connection.commit()
                flash("Request approved and inventory adjusted. Fulfillment still requires authorized professionals.", "success")
        else:
            connection.execute(
                "UPDATE BloodRequests SET status = 'rejected', reviewed_at = CURRENT_TIMESTAMP WHERE id = ?",
                (request_id,),
            )
            connection.commit()
            flash("Request rejected.", "success")
    except sqlite3.Error:
        connection.rollback()
        raise
    return redirect(url_for("admin.requests"))


@bp.route("/inventory", methods=("GET", "POST"))
@role_required("admin")
def inventory():
    connection = get_db()
    if request.method == "POST":
        blood_group = request.form.get("blood_group", "")
        try:
            units = int(request.form.get("units", ""))
        except ValueError:
            units = -1
        if blood_group not in BLOOD_GROUPS or not 0 <= units <= 100000:
            flash("Choose a valid blood group and a quantity from 0 to 100,000 units.", "error")
        else:
            connection.execute(
                """UPDATE BloodInventory SET units = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE blood_group = ?""", (units, blood_group)
            )
            connection.commit()
            flash("Inventory quantity updated.", "success")
            return redirect(url_for("admin.inventory"))
    rows = connection.execute("SELECT * FROM BloodInventory ORDER BY blood_group").fetchall()
    return render_template("admin/inventory.html", inventory=rows, blood_groups=BLOOD_GROUPS)
