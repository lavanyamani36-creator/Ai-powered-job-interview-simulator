"""
routes/report_routes.py — Reports & progress tracking
  GET /api/reports/<report_id>
  GET /api/reports/user/<user_id>
  GET /api/reports/user/<user_id>/progress    — score trend data
  GET /api/reports/user/<user_id>/skills      — avg skill breakdown
"""

from flask import Blueprint, request, jsonify
from database import get_db
from datetime import datetime

report_bp = Blueprint("reports", __name__)


def _iso(val):
    return val.isoformat() if isinstance(val, datetime) else val


# ── GET /<report_id> ──────────────────────────────────────────
@report_bp.route("/<report_id>", methods=["GET"])
def get_report(report_id):
    db     = get_db()
    report = db.reports.find_one({"_id": report_id})
    if not report:
        return jsonify({"error": "Report not found"}), 404

    report["generated_at"] = _iso(report.get("generated_at"))
    return jsonify({"report": report}), 200


# ── GET /user/<user_id> ───────────────────────────────────────
@report_bp.route("/user/<user_id>", methods=["GET"])
def get_user_reports(user_id):
    limit = min(int(request.args.get("limit", 20)), 50)
    db    = get_db()

    reports = list(
        db.reports.find({"user_id": user_id})
        .sort("generated_at", -1)
        .limit(limit)
    )
    for r in reports:
        r["generated_at"] = _iso(r.get("generated_at"))

    return jsonify({"reports": reports}), 200


# ── GET /user/<user_id>/progress ──────────────────────────────
@report_bp.route("/user/<user_id>/progress", methods=["GET"])
def get_progress(user_id):
    """
    Returns a time-series of scores suitable for the progress chart.
    Each entry: { session_number, date, score, job_role }
    Also returns trend (recent avg minus early avg).
    """
    db = get_db()

    sessions = list(
        db.interview_sessions.find(
            {"user_id": user_id, "status": "completed"},
            {"overall_score": 1, "created_at": 1, "job_role": 1,
             "responses": 1},  # need responses for skill breakdown
        )
        .sort("created_at", 1)
    )

    progress = []
    for i, s in enumerate(sessions):
        ts = s.get("created_at")
        progress.append({
            "session_number": i + 1,
            "date":           ts.strftime("%b %d") if isinstance(ts, datetime) else "—",
            "score":          s.get("overall_score") or 0,
            "job_role":       s.get("job_role", "Interview"),
        })

    # Trend: last-3 avg vs first-3 avg
    scores = [p["score"] for p in progress]
    trend  = 0.0
    if len(scores) >= 2:
        recent = sum(scores[-3:]) / min(3, len(scores))
        early  = sum(scores[:3])  / min(3, len(scores))
        trend  = round(recent - early, 1)

    return jsonify({
        "progress":       progress,
        "trend":          trend,
        "total_sessions": len(progress),
    }), 200


# ── GET /user/<user_id>/skills ────────────────────────────────
@report_bp.route("/user/<user_id>/skills", methods=["GET"])
def get_skill_breakdown(user_id):
    """
    Aggregates speech/body metrics across all sessions for a user.
    Returns avg score per skill.
    """
    db = get_db()

    sessions = list(
        db.interview_sessions.find(
            {"user_id": user_id, "status": "completed"},
            {"responses": 1},
        )
    )

    # Collect all individual response scores
    buckets: dict = {
        "Clarity":          [],
        "Relevance":        [],
        "Confidence":       [],
        "Structure":        [],
        "Conciseness":      [],
        "Eye Contact":      [],
        "Posture":          [],
        "Facial Expression": [],
    }

    key_map = {
        "clarity":           "Clarity",
        "relevance":         "Relevance",
        "confidence":        "Confidence",
        "structure":         "Structure",
        "conciseness":       "Conciseness",
        "eye_contact":       "Eye Contact",
        "posture":           "Posture",
        "facial_expression": "Facial Expression",
    }

    for s in sessions:
        for r in s.get("responses", []):
            sa_scores = (r.get("speech_analysis") or {}).get("scores", {})
            ba_scores = (r.get("body_analysis") or {}).get("scores", {})
            for raw_key, label in key_map.items():
                val = sa_scores.get(raw_key) or ba_scores.get(raw_key)
                if val is not None:
                    buckets[label].append(val)

    averages = {}
    for label, vals in buckets.items():
        averages[label] = round(sum(vals) / len(vals)) if vals else 0

    return jsonify({
        "skills":          averages,
        "sessions_counted": len(sessions),
    }), 200
