"""
routes/session_routes.py — Interview session lifecycle
  POST /api/sessions/start
  POST /api/sessions/<id>/submit-answer
  POST /api/sessions/<id>/complete
  GET  /api/sessions/<id>
  GET  /api/sessions/user/<user_id>
  DELETE /api/sessions/<id>
"""

from flask import Blueprint, request, jsonify
from database import get_db
from utils.analysis_engine import analyse_response
from routes.question_routes import QUESTION_BANK
from datetime import datetime
import uuid, random

session_bp = Blueprint("sessions", __name__)


# ── Helper: serialise datetimes ───────────────────────────────
def _ser(doc: dict) -> dict:
    """Recursively convert datetime objects to ISO strings."""
    if not isinstance(doc, dict):
        return doc
    out = {}
    for k, v in doc.items():
        if isinstance(v, datetime):
            out[k] = v.isoformat()
        elif isinstance(v, dict):
            out[k] = _ser(v)
        elif isinstance(v, list):
            out[k] = [_ser(i) if isinstance(i, dict) else i for i in v]
        else:
            out[k] = v
    return out


# ── Question selection ────────────────────────────────────────
def _select_questions(categories: list, difficulty: str, count: int, role_track: str = "") -> list:
    from routes.question_routes import ROLE_QUESTIONS

    # Role-specific questions (70%) + general (30%)
    if role_track and role_track in ROLE_QUESTIONS:
        role_pool = list(ROLE_QUESTIONS[role_track])
        gen_pool  = []
        for cat in categories:
            gen_pool.extend(QUESTION_BANK.get(cat, []))
        if not gen_pool:
            for qs in QUESTION_BANK.values():
                gen_pool.extend(qs)

        # Filter by difficulty
        if difficulty != "mixed":
            role_pool = [q for q in role_pool if q["difficulty"] == difficulty] or role_pool
            gen_pool  = [q for q in gen_pool  if q["difficulty"] == difficulty] or gen_pool

        random.shuffle(role_pool)
        random.shuffle(gen_pool)

        # 70% role, 30% general
        role_count = min(round(count * 0.7), len(role_pool))
        gen_count  = min(count - role_count, len(gen_pool))
        pool = role_pool[:role_count] + gen_pool[:gen_count]
        random.shuffle(pool)
        return pool[:count]

    # General pool
    pool = []
    for cat in categories:
        pool.extend(QUESTION_BANK.get(cat, []))
    if not pool:
        pool = QUESTION_BANK["behavioral"]

    if difficulty != "mixed":
        filtered = [q for q in pool if q["difficulty"] == difficulty]
        pool = filtered if filtered else pool

    random.shuffle(pool)
    return pool[:count]


# ── POST /start ───────────────────────────────────────────────
@session_bp.route("/start", methods=["POST"])
def start_session():
    data = request.get_json(silent=True) or {}

    user_id    = data.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400

    job_role   = (data.get("job_role")   or "Software Engineer").strip()
    company    = (data.get("company")    or "").strip()
    difficulty = (data.get("difficulty") or "mixed").strip()
    count      = min(int(data.get("num_questions", 5)), 10)
    raw_cats   = data.get("categories", ["behavioral"])
    categories = [c for c in raw_cats if c in QUESTION_BANK] or ["behavioral"]
    role_track = (data.get("role_track") or "").strip().lower().replace(" ", "_")

    questions = _select_questions(categories, difficulty, count, role_track)

    session_doc = {
        "_id":         str(uuid.uuid4()),
        "user_id":     user_id,
        "job_role":    job_role,
        "company":     company,
        "difficulty":  difficulty,
        "categories":  categories,
        "role_track":  role_track,
        "questions":   questions,
        "responses":   [],
        "status":      "in_progress",
        "overall_score": None,
        "created_at":  datetime.utcnow(),
        "completed_at": None,
        "report_id":   None,
    }

    db = get_db()
    db.interview_sessions.insert_one(session_doc)

    return jsonify({
        "session_id": session_doc["_id"],
        "questions":  questions,
        "job_role":   job_role,
        "company":    company,
        "total_questions": len(questions),
    }), 201


# ── POST /<id>/submit-answer ──────────────────────────────────
@session_bp.route("/<session_id>/submit-answer", methods=["POST"])
def submit_answer(session_id):
    db  = get_db()
    doc = db.interview_sessions.find_one({"_id": session_id})
    if not doc:
        return jsonify({"error": "Session not found"}), 404
    if doc.get("status") != "in_progress":
        return jsonify({"error": "Session is not active"}), 400

    data = request.get_json(silent=True) or {}
    question_id    = data.get("question_id")
    answer_text    = (data.get("answer_text") or "").strip()
    duration_secs  = float(data.get("duration_seconds", 60))
    face_data      = data.get("face_data") or {}

    # Find matching question
    question = next((q for q in doc["questions"] if q["id"] == question_id), None)
    if not question:
        return jsonify({"error": f"Question '{question_id}' not in this session"}), 404

    # Empty answer or skipped = 0% score
    skipped = data.get("skipped", False) or len(answer_text.split()) < 3

    if skipped:
        analysis = {
            "speech": {
                "scores": {"clarity":0,"relevance":0,"confidence":0,"structure":0,"conciseness":0},
                "overall_score": 0,
                "feedback": ["Question was skipped — 0% awarded."],
                "metrics": {"word_count":0,"words_per_minute":0,"filler_word_count":0}
            },
            "body_language": {
                "scores": {"eye_contact":0,"posture":0,"facial_expression":0,"confidence":0},
                "overall_score": 0,
                "tips": ["No data — question was skipped."]
            },
            "combined_score": 0
        }
    else:
        # Run real analysis only for answered questions
        analysis = analyse_response(
            answer_text=answer_text,
            question=question,
            duration_seconds=duration_secs,
            face_data=face_data,
        )

    response_record = {
        "question_id":    question_id,
        "question_text":  question["text"],
        "category":       question["category"],
        "difficulty":     question["difficulty"],
        "answer_text":    answer_text,
        "duration_seconds": duration_secs,
        "skipped":          skipped,
        "speech_analysis":  analysis["speech"],
        "body_analysis":    analysis["body_language"],
        "combined_score":   analysis["combined_score"],
        "submitted_at":     datetime.utcnow().isoformat(),
    }

    db.interview_sessions.update_one(
        {"_id": session_id},
        {"$push": {"responses": response_record}},
    )

    return jsonify({"analysis": analysis}), 200


# ── POST /<id>/complete ───────────────────────────────────────
@session_bp.route("/<session_id>/complete", methods=["POST"])
def complete_session(session_id):
    db  = get_db()
    doc = db.interview_sessions.find_one({"_id": session_id})
    if not doc:
        return jsonify({"error": "Session not found"}), 404

    responses = doc.get("responses", [])
    if not responses:
        return jsonify({"error": "No responses submitted yet"}), 400

    # ── Aggregate scores — ALL responses included (skipped = 0) ──
    # Total questions in session (including skipped)
    total_q = len(doc.get("questions", [])) or len(responses)
    n       = total_q  # divide by ALL questions, not just answered

    # Sum scores (skipped already stored as 0)
    overall     = round(sum(r["combined_score"] for r in responses) / n) if n else 0
    avg_speech  = round(sum(r["speech_analysis"]["overall_score"] for r in responses) / n) if n else 0
    avg_body    = round(sum(r["body_analysis"]["overall_score"] for r in responses) / n) if n else 0
    avg_content = round(sum(r["speech_analysis"]["scores"].get("relevance", 0) for r in responses) / n) if n else 0
    avg_conf    = round(sum(r["speech_analysis"]["scores"].get("confidence", 0) for r in responses) / n) if n else 0

    # Category breakdown — only answered questions
    answered = [r for r in responses if not r.get("skipped")]
    cat_map: dict = {}
    for r in answered:
        cat = r.get("category", "behavioral")
        cat_map.setdefault(cat, []).append(r["combined_score"])
    category_scores = {k: round(sum(v)/len(v)) for k, v in cat_map.items()}

    # Improvement tips — only from answered questions
    from collections import Counter
    fb_counter: Counter = Counter()
    for r in answered:
        for fb in r["speech_analysis"].get("feedback", []):
            if "skipped" not in fb.lower():
                fb_counter[fb] += 1
        for tip in r["body_analysis"].get("tips", []):
            if "skipped" not in tip.lower():
                fb_counter[tip] += 1

    improvements = [item for item, _ in fb_counter.most_common(5)]

    # Add skip warning if any skipped
    skipped_count = len(responses) - len(answered)
    if skipped_count > 0:
        improvements.insert(0, f"You skipped {skipped_count} question(s) — each counts as 0% and lowers your overall score.")

    if not improvements:
        improvements = ["Keep practising to generate personalised improvement tips."]

    # ── Build report ──────────────────────────────────────────
    report = {
        "_id":                str(uuid.uuid4()),
        "session_id":         session_id,
        "user_id":            doc["user_id"],
        "job_role":           doc["job_role"],
        "overall_score":      overall,
        "speech_score":       avg_speech,
        "body_language_score": avg_body,
        "content_score":      avg_content,
        "confidence_score":   avg_conf,
        "category_scores":    category_scores,
        "improvements":       improvements,
        "responses_count":    n,
        "generated_at":       datetime.utcnow(),
    }

    db.reports.insert_one(report)

    # ── Update session ────────────────────────────────────────
    db.interview_sessions.update_one(
        {"_id": session_id},
        {"$set": {
            "status":       "completed",
            "completed_at": datetime.utcnow(),
            "overall_score": overall,
            "report_id":    report["_id"],
        }},
    )

    # ── Update user stats ─────────────────────────────────────
    user = db.users.find_one({"_id": doc["user_id"]})
    if user:
        prev_total = user.get("total_sessions", 0)
        prev_avg   = user.get("average_score",  0)
        new_total  = prev_total + 1
        new_avg    = round((prev_avg * prev_total + overall) / new_total)
        new_best   = max(user.get("best_score", 0), overall)
        db.users.update_one(
            {"_id": doc["user_id"]},
            {"$set": {
                "total_sessions": new_total,
                "average_score":  new_avg,
                "best_score":     new_best,
                "last_session":   datetime.utcnow(),
            }},
        )

    report["generated_at"] = report["generated_at"].isoformat()
    return jsonify({
        "message":       "Session completed successfully",
        "report":        report,
        "overall_score": overall,
    }), 200


# ── GET /<id> ─────────────────────────────────────────────────
@session_bp.route("/<session_id>", methods=["GET"])
def get_session(session_id):
    db  = get_db()
    doc = db.interview_sessions.find_one({"_id": session_id})
    if not doc:
        return jsonify({"error": "Session not found"}), 404
    return jsonify({"session": _ser(doc)}), 200


# ── GET /user/<user_id> ───────────────────────────────────────
@session_bp.route("/user/<user_id>", methods=["GET"])
def get_user_sessions(user_id):
    limit = min(int(request.args.get("limit", 20)), 50)
    db    = get_db()

    docs = list(
        db.interview_sessions.find(
            {"user_id": user_id},
            {"responses": 0},   # exclude heavy responses array
        )
        .sort("created_at", -1)
        .limit(limit)
    )

    return jsonify({"sessions": [_ser(d) for d in docs]}), 200


# ── DELETE /<id> ──────────────────────────────────────────────
@session_bp.route("/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    db = get_db()
    db.interview_sessions.delete_one({"_id": session_id})
    return jsonify({"message": "Session deleted"}), 200
