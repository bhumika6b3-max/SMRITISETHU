"""
Module: Secure Authentication & Role-Based Access Control (Admin & Curator)
"""

from functools import wraps
from datetime import datetime, timezone
import bcrypt
from flask import session, redirect, url_for, request, jsonify, flash


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def authenticate_user(db, username_or_email: str, password: str):
    identifier = (username_or_email or "").strip().lower()
    if not identifier or not password:
        return None
    user = db.users.find_one(
        {
            "$or": [
                {"username": identifier},
                {"email": identifier},
            ],
            "active": True,
        }
    )
    if not user:
        return None
    if not verify_password(password, user.get("password_hash", "")):
        return None
    return {
        "username": user["username"],
        "email": user["email"],
        "full_name": user.get("full_name", user["username"]),
        "role": user.get("role", "curator"),
    }


def login_user_session(user_info: dict):
    session.clear()
    session["user"] = user_info
    session["logged_in_at"] = datetime.now(timezone.utc).isoformat()
    session.permanent = True


def logout_user_session():
    session.clear()


def get_current_user():
    return session.get("user")


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not get_current_user():
            if request.path.startswith("/api/") or request.is_json:
                return jsonify({"error": "Authentication required."}), 401
            flash("Please sign in with an authorized museum account to continue.", "warning")
            return redirect(url_for("login_page", next=request.path))
        return fn(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                if request.path.startswith("/api/") or request.is_json:
                    return jsonify({"error": "Authentication required."}), 401
                flash("Please sign in to access this museum management area.", "warning")
                return redirect(url_for("login_page", next=request.path))
            if user.get("role") not in allowed_roles:
                if request.path.startswith("/api/") or request.is_json:
                    return jsonify({"error": "Insufficient role permissions."}), 403
                flash("Your account does not have permission for that action.", "danger")
                return redirect(url_for("admin_dashboard"))
            return fn(*args, **kwargs)

        return wrapper

    return decorator
