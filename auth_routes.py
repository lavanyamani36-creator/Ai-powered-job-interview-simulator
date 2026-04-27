"""
routes/auth_routes.py — User authentication
  POST /api/users/register
  POST /api/users/login
  POST /api/users/logout
  GET  /api/users/<user_id>/profile
  PUT  /api/users/<user_id>/profile
"""

from flask import Blueprint, request, jsonify, session as flask_session
from database import get_db
from datetime import datetime
import uuid, hashlib, os

auth_bp = Blueprint("auth", __name__)


# ── helpers ──────────────────────────────────────────────────
def _hash_password(pw: str) -> str:
    salt = os.environ.get("PW_SALT", "interviewai_salt_2024")
    return hashlib.sha256(f"{salt}{pw}".encode()).hexdigest()


def _sanitise_user(user: dict) -> dict:
    """Remove sensitive fields and serialise dates."""
    safe = dict(user)
    safe.pop("password_hash", None)
    for k in ("created_at", "last_session"):
        if isinstance(safe.get(k), datetime):
            safe[k] = safe[k].isoformat()
    return safe


# ── Register ─────────────────────────────────────────────────
@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name  = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    pw    = data.get("password", "")

    if not name or not email:
        return jsonify({"error": "Name and email are required"}), 400
    if len(pw) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    db = get_db()

    # Check duplicate email
    if db.users.find_one({"email": email}):
        return jsonify({"error": "Email already registered"}), 409

    user = {
        "_id":           str(uuid.uuid4()),
        "name":          name,
        "email":         email,
        "password_hash": _hash_password(pw),
        "target_role":   data.get("target_role", "").strip(),
        "created_at":    datetime.utcnow(),
        "total_sessions": 0,
        "average_score":  0,
        "best_score":     0,
        "last_session":   None,
    }

    db.users.insert_one(user)
    flask_session["user_id"] = user["_id"]

    return jsonify({
        "message": "Account created successfully",
        "user":    _sanitise_user(user),
    }), 201


# ── Login ─────────────────────────────────────────────────────
@auth_bp.route("/login", methods=["POST"])
def login():
    data  = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    pw    = data.get("password", "")

    if not email:
        return jsonify({"error": "Email is required"}), 400

    db   = get_db()
    user = db.users.find_one({"email": email})

    if not user:
        return jsonify({"error": "No account found with that email"}), 404

    if user.get("password_hash") and user["password_hash"] != _hash_password(pw):
        return jsonify({"error": "Incorrect password"}), 401

    flask_session["user_id"] = user["_id"]

    return jsonify({
        "message": "Login successful",
        "user":    _sanitise_user(user),
    }), 200


# ── Logout ────────────────────────────────────────────────────
@auth_bp.route("/logout", methods=["POST"])
def logout():
    flask_session.clear()
    return jsonify({"message": "Logged out successfully"}), 200


# ── Get profile ───────────────────────────────────────────────
@auth_bp.route("/<user_id>/profile", methods=["GET"])
def get_profile(user_id):
    db   = get_db()
    user = db.users.find_one({"_id": user_id})
    if not user:
        return jsonify({"error": "User not found"}), 404

    # Pull recent sessions (lightweight)
    recent = list(
        db.interview_sessions.find(
            {"user_id": user_id, "status": "completed"},
            {"_id": 1, "overall_score": 1, "created_at": 1, "job_role": 1},
        )
        .sort("created_at", -1)
        .limit(10)
    )
    for s in recent:
        if isinstance(s.get("created_at"), datetime):
            s["created_at"] = s["created_at"].isoformat()

    return jsonify({
        "user":            _sanitise_user(user),
        "recent_sessions": recent,
    }), 200


# ── Update profile ────────────────────────────────────────────
@auth_bp.route("/<user_id>/profile", methods=["PUT"])
def update_profile(user_id):
    data = request.get_json(silent=True) or {}
    allowed = {"name", "target_role"}
    update  = {k: v for k, v in data.items() if k in allowed and v}

    if not update:
        return jsonify({"error": "Nothing to update"}), 400

    db = get_db()
    db.users.update_one({"_id": user_id}, {"$set": update})
    user = db.users.find_one({"_id": user_id})

    return jsonify({
        "message": "Profile updated",
        "user":    _sanitise_user(user),
    }), 200
