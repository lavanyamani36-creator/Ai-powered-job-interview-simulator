"""
routes/ai_routes.py — AI-powered coaching endpoints
  POST /api/ai/hints                     — context-aware coaching tips
  POST /api/ai/evaluate                  — quick single-answer evaluation
  POST /api/ai/generate-question         — Claude API dynamic follow-up question
  POST /api/ai/next-question             — Claude API generates next question based on answer
  GET  /api/ai/improvement-plan/<user_id> — personalised study plan
"""

from flask import Blueprint, request, jsonify
from database import get_db
import random, os, json

ai_bp = Blueprint("ai", __name__)


# ══════════════════════════════════════════════════════════════
# CLAUDE API HELPER
# ══════════════════════════════════════════════════════════════
def call_claude(prompt: str, system: str = "", max_tokens: int = 500) -> str:
    """Call Claude API and return text response."""
    import urllib.request

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        return ""

    payload = json.dumps({
        "model": "claude-sonnet-4-20250514",
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": prompt}]
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type":      "application/json",
            "x-api-key":         api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["content"][0]["text"].strip()
    except Exception as e:
        print(f"Claude API error: {e}")
        return ""


# ══════════════════════════════════════════════════════════════
# POST /api/ai/next-question  ← MAIN NEW ENDPOINT
# Generates the next interview question based on the candidate's answer
# ══════════════════════════════════════════════════════════════
@ai_bp.route("/next-question", methods=["POST"])
def next_question():
    """
    Real-time dynamic question generation.
    Reads the candidate's answer and generates a relevant follow-up.
    """
    data            = request.get_json(silent=True) or {}
    job_role        = (data.get("job_role")         or "Software Engineer").strip()
    role_track      = (data.get("role_track")        or "").strip()
    prev_question   = (data.get("previous_question") or "").strip()
    answer_text     = (data.get("answer_text")       or "").strip()
    question_number = int(data.get("question_number", 1))
    total_questions = int(data.get("total_questions", 5))
    history         = data.get("history", [])   # list of {question, answer}

    # ── Build conversation history string ─────────────────────
    history_str = ""
    for i, h in enumerate(history[-3:]):  # last 3 for context
        history_str += f"Q{i+1}: {h.get('question','')}\nAnswer: {h.get('answer','')}\n\n"

    # ── Claude prompt ─────────────────────────────────────────
    system = f"""You are an experienced professional interviewer conducting a job interview for a {job_role} position.
Your job is to generate the next interview question based on what the candidate just said.

Rules:
- Generate ONLY the question text, nothing else
- No preamble like "Great answer!" or "I see..."
- Question must be relevant to their answer and role
- Mix behavioral (STAR), technical, and situational questions
- Make it progressively deeper as interview goes on
- Keep it concise (1-2 sentences max)
- Question {question_number} of {total_questions} total"""

    prompt = f"""Job Role: {job_role}

Previous conversation:
{history_str}
Last Question: {prev_question}
Candidate's Answer: {answer_text}

Generate the next interview question (Question {question_number} of {total_questions}):"""

    # ── Call Claude API ───────────────────────────────────────
    ai_question = call_claude(prompt, system, max_tokens=150)

    # ── Fallback if Claude unavailable ───────────────────────
    if not ai_question:
        ai_question = _fallback_question(
            prev_question, answer_text, job_role, question_number
        )

    return jsonify({
        "question":        ai_question,
        "question_number": question_number,
        "ai_generated":    bool(os.environ.get("ANTHROPIC_API_KEY")),
    }), 200


# ══════════════════════════════════════════════════════════════
# POST /api/ai/generate-question  (existing endpoint, now Claude-powered)
# ══════════════════════════════════════════════════════════════
@ai_bp.route("/generate-question", methods=["POST"])
def generate_question():
    data         = request.get_json(silent=True) or {}
    prev_q       = (data.get("previous_question") or "").strip()
    answer       = (data.get("answer_text")       or "").strip()
    category     = (data.get("category")          or "behavioral")
    job_role     = (data.get("job_role")           or "Software Engineer")

    system = f"You are an interviewer for a {job_role} role. Generate ONE follow-up question only. No preamble."
    prompt = f"Previous question: {prev_q}\nCandidate answered: {answer}\nGenerate a follow-up question:"

    ai_q = call_claude(prompt, system, max_tokens=100)

    if not ai_q:
        ai_q = _fallback_question(prev_q, answer, job_role, 2)

    return jsonify({"follow_up_question": ai_q}), 200


# ══════════════════════════════════════════════════════════════
# POST /api/ai/hints
# ══════════════════════════════════════════════════════════════
_HINTS = {
    "behavioral": [
        "Use the STAR method: Situation → Task → Action → Result.",
        "Start by briefly setting the context (1–2 sentences max).",
        "Quantify your impact with numbers: %, $, time saved, team size.",
        "Focus on your personal actions, not just the team's actions.",
        "End with the positive result and what you learned.",
    ],
    "technical": [
        "Think out loud — interviewers value your reasoning process.",
        "Start with the simplest solution, then discuss optimisations.",
        "Mention trade-offs between your approaches.",
        "Consider edge cases and error handling.",
        "Use concrete examples or analogies to clarify complex ideas.",
    ],
    "situational": [
        "Describe what you would do first, second, and why.",
        "Show empathy for all stakeholders involved.",
        "Highlight communication and transparency as key actions.",
        "Connect your approach to a real past experience if possible.",
    ],
    "general": [
        "Take a 2–3 second pause before answering — it shows composure.",
        "Avoid starting every sentence with 'I' — vary your phrasing.",
        "Summarise your answer in 1 sentence at the end for clarity.",
        "If unsure, say 'That's a great question — let me think…'",
    ],
}

_KEYWORD_HINTS = {
    "leadership":  ["Describe influencing others without formal authority.", "Focus on team outcomes, not personal glory."],
    "failure":     ["Be honest — interviewers respect self-awareness.", "Pivot quickly to what you learned and changed."],
    "conflict":    ["Stay professional — never blame the other person.", "Show how you focused on the shared goal."],
    "design":      ["Clarify requirements before jumping to a solution.", "Draw or describe the system in layers."],
    "algorithm":   ["State the brute-force approach first, then optimise.", "Analyse time and space complexity."],
}


@ai_bp.route("/hints", methods=["POST"])
def get_hints():
    data     = request.get_json(silent=True) or {}
    question = (data.get("question")       or "").lower()
    partial  = (data.get("partial_answer") or "").strip()
    category = (data.get("category")       or "behavioral").lower()
    job_role = (data.get("job_role")       or "").strip()

    # Try Claude for smart hints
    if os.environ.get("ANTHROPIC_API_KEY") and partial and len(partial.split()) > 5:
        system = "You are an interview coach. Give 2 short, specific, actionable tips to improve the answer. Return as JSON array of strings only."
        prompt = f"Job: {job_role}\nQuestion: {question}\nPartial answer so far: {partial}\nGive 2 improvement tips:"
        ai_resp = call_claude(prompt, system, max_tokens=200)
        try:
            clean = ai_resp.replace("```json","").replace("```","").strip()
            ai_hints = json.loads(clean)
            if isinstance(ai_hints, list) and len(ai_hints) >= 1:
                # Add 1-2 rule-based hints too
                base = random.sample(_HINTS.get(category, _HINTS["general"]), 1)
                return jsonify({"hints": ai_hints[:2] + base}), 200
        except Exception:
            pass

    # Fallback rule-based hints
    hints = []
    base = _HINTS.get(category, _HINTS["general"])
    hints.extend(random.sample(base, min(2, len(base))))
    for kw, kw_hints in _KEYWORD_HINTS.items():
        if kw in question:
            hints.append(random.choice(kw_hints))
            break
    word_count = len(partial.split()) if partial else 0
    if word_count < 30 and partial:
        hints.append("Your answer is quite short — expand with a specific example.")
    elif word_count > 250:
        hints.append("Your answer is getting long — start wrapping up with the result.")
    hints.append(random.choice(_HINTS["general"]))

    seen, final = set(), []
    for h in hints:
        if h not in seen:
            seen.add(h); final.append(h)
        if len(final) == 4:
            break

    return jsonify({"hints": final}), 200


# ══════════════════════════════════════════════════════════════
# POST /api/ai/evaluate
# ══════════════════════════════════════════════════════════════
@ai_bp.route("/evaluate", methods=["POST"])
def quick_evaluate():
    from utils.analysis_engine import SpeechAnalyser, BodyAnalyser

    data     = request.get_json(silent=True) or {}
    answer   = (data.get("answer_text") or "").strip()
    question = data.get("question") or {"text": "", "category": "behavioral"}
    duration = float(data.get("duration_seconds", 60))

    if not answer:
        return jsonify({"error": "answer_text is required"}), 400

    speech = SpeechAnalyser().analyse(
        answer_text=answer,
        question_text=question.get("text", ""),
        duration_seconds=duration,
        category=question.get("category", "behavioral"),
    )
    body     = BodyAnalyser().analyse(data.get("face_data"))
    combined = round(speech["overall_score"] * 0.65 + body["overall_score"] * 0.35)

    # Claude-powered feedback
    if os.environ.get("ANTHROPIC_API_KEY") and answer:
        system = "You are an expert interview coach. Give 2 specific, actionable improvement tips. Return JSON array of strings only."
        prompt = f"Question: {question.get('text','')}\nAnswer: {answer}\nScore: {combined}%\nGive 2 improvement tips:"
        ai_resp = call_claude(prompt, system, max_tokens=200)
        try:
            clean = ai_resp.replace("```json","").replace("```","").strip()
            ai_tips = json.loads(clean)
            if isinstance(ai_tips, list):
                speech["feedback"] = ai_tips[:3]
        except Exception:
            pass

    return jsonify({
        "speech": speech, "body_language": body, "combined_score": combined
    }), 200


# ══════════════════════════════════════════════════════════════
# GET /api/ai/improvement-plan/<user_id>
# ══════════════════════════════════════════════════════════════
@ai_bp.route("/improvement-plan/<user_id>", methods=["GET"])
def improvement_plan(user_id):
    db = get_db()
    sessions = list(
        db.interview_sessions.find(
            {"user_id": user_id, "status": "completed"},
            {"responses": 1},
        ).sort("created_at", -1).limit(10)
    )

    skill_scores: dict = {}
    for s in sessions:
        for r in s.get("responses", []):
            if r.get("skipped"):
                continue
            sa = (r.get("speech_analysis") or {}).get("scores", {})
            ba = (r.get("body_analysis")   or {}).get("scores", {})
            for k, v in {**sa, **ba}.items():
                skill_scores.setdefault(k, []).append(v)

    avg_skills = {k: round(sum(v)/len(v)) for k, v in skill_scores.items()}
    sorted_skills = sorted(avg_skills.items(), key=lambda x: x[1])

    resources = {
        "clarity":           {"title": "Clear Communication",        "action": "Practice speaking for 3 min daily. Review speech for complex sentences."},
        "relevance":         {"title": "Staying On Topic",           "action": "Before answering, note the 3 key points the interviewer wants to hear."},
        "confidence":        {"title": "Building Vocal Confidence",  "action": "Record yourself and critique tone and pace. Power pose before interviews."},
        "structure":         {"title": "Mastering STAR Method",      "action": "Write 5 STAR stories: Situation, Task, Action, Result."},
        "conciseness":       {"title": "Answering Concisely",        "action": "Practice the 30-second version of every story before giving the full answer."},
        "eye_contact":       {"title": "Improving Eye Contact",      "action": "Place a sticker on your webcam lens. Look at it when speaking."},
        "posture":           {"title": "Confident Body Posture",     "action": "Sit with feet flat on the floor. Roll shoulders back before the call."},
        "facial_expression": {"title": "Natural Expressions",        "action": "Practice in a mirror. Add deliberate pauses for natural expressions."},
    }

    plan = []
    for skill, score in sorted_skills[:4]:
        res = resources.get(skill)
        if res:
            plan.append({
                "skill": skill.replace("_"," ").title(),
                "current_score": score,
                "title":    res["title"],
                "action":   res["action"],
                "priority": "high" if score < 60 else "medium",
            })

    if not plan:
        plan = [{"skill":"General Practice","current_score":0,
                 "title":"Start Practising",
                 "action":"Complete your first mock interview to get personalised tips.",
                 "priority":"high"}]

    return jsonify({"improvement_plan": plan}), 200


# ══════════════════════════════════════════════════════════════
# FALLBACK QUESTION GENERATOR (no API key needed)
# ══════════════════════════════════════════════════════════════
def _fallback_question(prev_q: str, answer: str, job_role: str, q_num: int) -> str:
    lower  = answer.lower()
    prev_l = prev_q.lower()

    # Context-aware fallbacks based on keywords in answer
    if any(w in lower for w in ["team", "colleague", "worked with", "collaborate"]):
        return "Can you tell me more about how you handled communication challenges within that team?"
    if any(w in lower for w in ["project", "built", "developed", "created", "launched"]):
        return "What was the most technically challenging aspect of that project and how did you overcome it?"
    if any(w in lower for w in ["problem", "issue", "bug", "error", "failed"]):
        return "What steps did you take to prevent similar issues from happening again?"
    if any(w in lower for w in ["learn", "new", "training", "course", "studied"]):
        return "How have you applied what you learned in a real work situation?"
    if any(w in lower for w in ["lead", "manage", "responsible", "owned"]):
        return "How did you measure the success of your work in that role?"
    if any(w in lower for w in ["result", "outcome", "achieved", "improved", "increased"]):
        return "If you could go back, what would you do differently to achieve an even better outcome?"

    # Generic follow-ups by question number
    generic = [
        f"Can you give me a specific example of that in your {job_role} experience?",
        "What was the biggest challenge you faced and how did you handle it?",
        "How did that experience shape your approach to similar situations today?",
        "What was the measurable impact of your actions?",
        "Looking back, what would you do differently?",
    ]
    return generic[min(q_num - 1, len(generic) - 1)]
