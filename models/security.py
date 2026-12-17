"""Shared validation and role-based access helpers."""

import re
from functools import wraps

from flask import flash, redirect, session, url_for


BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_text(value, *, maximum=160):
    return " ".join((value or "").strip().split())[:maximum]


def valid_email(value):
    return bool(EMAIL_PATTERN.fullmatch((value or "").strip()))


def valid_phone(value):
    return bool(re.fullmatch(r"[0-9+() .-]{7,20}", (value or "").strip()))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "error")
                return redirect(url_for("auth.login"))
            if session.get("role") not in roles:
                flash("You do not have permission to access that page.", "error")
                return redirect(url_for("main.home"))
            return view(*args, **kwargs)

        return wrapped

    return decorator
