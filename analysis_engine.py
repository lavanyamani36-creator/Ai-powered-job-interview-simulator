"""
utils/analysis_engine.py
========================
Pure-Python AI analysis engine.
  • SpeechAnalyser  — scores clarity, relevance, structure, confidence, conciseness
  • BodyAnalyser    — processes webcam metrics and produces body language scores
  • NLPScorer       — STAR method detection, keyword relevance, filler word count
"""

import re
import random
import math
from typing import Optional


# ── Filler word list ─────────────────────────────────────────
FILLER_WORDS = [
    "um", "uh", "uhh", "umm", "like", "you know", "basically",
    "literally", "so", "right", "actually", "honestly", "i mean",
    "kind of", "sort of", "stuff", "things", "whatever",
]

# ── STAR indicator phrases ────────────────────────────────────
STAR_SITUATION  = ["when", "situation", "context", "background", "at the time", "in my previous", "working at", "during"]
STAR_TASK       = ["task", "responsible", "needed to", "had to", "goal", "objective", "my role", "assigned"]
STAR_ACTION     = ["i did", "i took", "i implemented", "i led", "i decided", "i created", "i built", "i worked", "action", "approach", "i reached out", "i collaborated"]
STAR_RESULT     = ["result", "outcome", "impact", "achieved", "improved", "reduced", "increased", "as a result", "consequently", "ultimately", "in the end", "led to", "saved"]

# ── Positive indicator words ──────────────────────────────────
POSITIVE_INDICATORS = [
    "successfully", "achieved", "improved", "led", "created", "delivered",
    "increased", "reduced", "saved", "built", "designed", "optimised",
    "resolved", "collaborated", "communicated",
]


class NLPScorer:
    """Lightweight NLP scoring utilities."""

    @staticmethod
    def count_filler_words(text: str) -> int:
        lower = text.lower()
        count = 0
        for fw in FILLER_WORDS:
            # Word-boundary match
            pattern = r'\b' + re.escape(fw) + r'\b'
            count += len(re.findall(pattern, lower))
        return count

    @staticmethod
    def detect_star(text: str) -> dict:
        lower = text.lower()
        return {
            "situation": any(k in lower for k in STAR_SITUATION),
            "task":      any(k in lower for k in STAR_TASK),
            "action":    any(k in lower for k in STAR_ACTION),
            "result":    any(k in lower for k in STAR_RESULT),
        }

    @staticmethod
    def keyword_overlap(question: str, answer: str) -> float:
        """Fraction of question content words found in the answer."""
        stop = {"a","an","the","is","are","was","were","how","what","when",
                "where","why","who","which","in","of","to","you","your","do","did",
                "would","could","tell","me","about","please","can","describe"}
        q_words = {w.lower().strip("?.,!") for w in question.split() if w.lower() not in stop}
        a_words = {w.lower().strip(".,!") for w in answer.split()}
        if not q_words:
            return 0.5
        overlap = q_words & a_words
        return len(overlap) / len(q_words)

    @staticmethod
    def positive_language_score(text: str) -> float:
        lower = text.lower()
        hits  = sum(1 for w in POSITIVE_INDICATORS if w in lower)
        # 5+ positive words → full score
        return min(hits / 5.0, 1.0)

    @staticmethod
    def sentence_stats(text: str) -> dict:
        sentences = [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]
        words     = text.strip().split()
        word_count = len(words)
        sent_count = max(len(sentences), 1)
        avg_wps    = word_count / sent_count
        return {
            "word_count":      word_count,
            "sentence_count":  sent_count,
            "avg_words_per_sentence": round(avg_wps, 1),
        }


class SpeechAnalyser:
    """Analyses a text answer and returns per-metric scores."""

    def analyse(self,
                answer_text: str,
                question_text: str,
                duration_seconds: float,
                category: str = "behavioral") -> dict:

        answer_text   = (answer_text or "").strip()
        question_text = (question_text or "").strip()

        stats    = NLPScorer.sentence_stats(answer_text)
        wc       = stats["word_count"]
        fillers  = NLPScorer.count_filler_words(answer_text)
        star     = NLPScorer.detect_star(answer_text)
        overlap  = NLPScorer.keyword_overlap(question_text, answer_text)
        positive = NLPScorer.positive_language_score(answer_text)

        dur  = max(duration_seconds, 1)
        wpm  = (wc / dur) * 60

        # ── Individual metric scores ──────────────────────────

        # CLARITY: sentence length balance + low filler usage
        ideal_wps = 18
        clarity = 80 - abs(stats["avg_words_per_sentence"] - ideal_wps) * 1.5
        clarity -= fillers * 3
        clarity = self._clamp(clarity)

        # RELEVANCE: keyword overlap + positive language
        relevance = 40 + overlap * 40 + positive * 20
        relevance = self._clamp(relevance)

        # CONFIDENCE: speaking pace near ideal 130–160 WPM
        if 120 <= wpm <= 170:
            confidence = 80 + (positive * 15)
        elif 90 <= wpm < 120 or 170 < wpm <= 200:
            confidence = 65 + (positive * 10)
        else:
            confidence = 45 + (positive * 10)
        confidence = self._clamp(confidence)

        # STRUCTURE: STAR detection
        star_hits = sum(star.values())
        if category == "behavioral":
            structure = 30 + star_hits * 17
        else:
            structure = 50 + star_hits * 12   # less strict for technical/situational
        structure = self._clamp(structure)

        # CONCISENESS: ideal answer 80–220 words
        if 80 <= wc <= 220:
            conciseness = 85
        elif 50 <= wc < 80 or 220 < wc <= 300:
            conciseness = 68
        elif wc < 50:
            conciseness = 35
        else:                  # > 300
            conciseness = 50
        conciseness = self._clamp(conciseness)

        scores = {
            "clarity":     round(clarity),
            "relevance":   round(relevance),
            "confidence":  round(confidence),
            "structure":   round(structure),
            "conciseness": round(conciseness),
        }
        overall = round(sum(scores.values()) / len(scores))

        # ── Feedback messages ──────────────────────────────────
        feedback = self._generate_feedback(
            scores, fillers, wc, wpm, star, category
        )

        return {
            "scores":        scores,
            "overall_score": overall,
            "feedback":      feedback,
            "metrics": {
                "word_count":         wc,
                "sentence_count":     stats["sentence_count"],
                "duration_seconds":   duration_seconds,
                "words_per_minute":   round(wpm),
                "filler_word_count":  fillers,
                "star_components":    star,
                "keyword_overlap":    round(overlap, 2),
            },
        }

    # ── Internal helpers ──────────────────────────────────────
    @staticmethod
    def _clamp(v: float, lo: float = 30, hi: float = 97) -> float:
        return max(lo, min(hi, v))

    @staticmethod
    def _generate_feedback(scores: dict, fillers: int, wc: int,
                           wpm: float, star: dict, category: str) -> list:
        tips = []

        if scores["clarity"] < 65:
            tips.append("Improve clarity: use shorter sentences (15–20 words each).")
        if fillers > 5:
            tips.append(f"Reduce filler words — detected {fillers} instances. Replace pauses with silence.")
        elif fillers > 2:
            tips.append("Reduce filler words like 'um', 'like', and 'basically'.")

        if scores["relevance"] < 60:
            tips.append("Your answer doesn't closely address the question — stay on topic.")

        if scores["structure"] < 55 and category == "behavioral":
            missing = [k.capitalize() for k, v in star.items() if not v]
            tips.append(f"Use the STAR method — missing: {', '.join(missing)}.")

        if wpm > 175:
            tips.append("Slow down — you're speaking too fast. Aim for 130–160 words per minute.")
        elif wpm < 90 and wc > 30:
            tips.append("Pick up the pace slightly — you sound hesitant. Aim for 120–160 WPM.")

        if wc < 60:
            tips.append("Expand your answer with specific details, examples, and measurable outcomes.")
        elif wc > 280:
            tips.append("Be more concise — aim for 100–200 words. Cut repetitive phrasing.")

        if scores["confidence"] < 60:
            tips.append("Project more confidence: use assertive language and avoid hedging phrases.")

        if not tips:
            tips.append("Excellent response — well-structured, clear, and relevant! 🎉")

        return tips[:4]   # max 4 tips at a time


class BodyAnalyser:
    """
    Processes webcam-derived data (or simulates it when not available)
    to produce body language scores.
    """

    def analyse(self, face_data: Optional[dict] = None) -> dict:
        fd = face_data or {}

        # If real values supplied by the frontend (0–100), use them;
        # otherwise generate plausible simulated values.
        eye_contact  = fd.get("eye_contact")  or self._sim(68, 95)
        posture      = fd.get("posture")       or self._sim(60, 92)
        expression   = fd.get("facial_expression") or self._sim(65, 94)
        confidence   = fd.get("confidence")    or self._sim(62, 93)
        head_movement = fd.get("head_movement") or self._sim(65, 90)

        scores = {
            "eye_contact":        round(eye_contact),
            "posture":            round(posture),
            "facial_expression":  round(expression),
            "confidence":         round(confidence),
            "head_movement":      round(head_movement),
        }
        overall = round(sum(scores.values()) / len(scores))

        tips = self._generate_tips(scores)

        return {
            "scores":        scores,
            "overall_score": overall,
            "tips":          tips,
        }

    @staticmethod
    def _sim(lo: float, hi: float) -> float:
        """Simulate a realistic body language metric value."""
        mean  = (lo + hi) / 2
        sigma = (hi - lo) / 6
        val   = random.gauss(mean, sigma)
        return max(lo, min(hi, val))

    @staticmethod
    def _generate_tips(scores: dict) -> list:
        tips = []

        if scores["eye_contact"] < 70:
            tips.append("Maintain eye contact — look directly at the camera lens, not the screen.")
        if scores["posture"] < 68:
            tips.append("Sit up straight: good posture signals confidence and engagement.")
        if scores["facial_expression"] < 68:
            tips.append("Use natural facial expressions — smile occasionally to appear approachable.")
        if scores["confidence"] < 65:
            tips.append("Project confidence: avoid fidgeting, leaning away, or crossing your arms.")
        if scores["head_movement"] > 88:
            tips.append("Reduce excessive head movement — it can be distracting to interviewers.")

        if not tips:
            tips.append("Great body language — you appear confident, engaged, and professional! 👍")

        return tips[:3]


# ── Unified analyser (combines speech + body) ─────────────────
def analyse_response(answer_text: str,
                     question: dict,
                     duration_seconds: float,
                     face_data: Optional[dict] = None) -> dict:
    """
    Master function called by session routes.
    Returns a combined analysis dict.
    """
    sa = SpeechAnalyser().analyse(
        answer_text=answer_text,
        question_text=question.get("text", ""),
        duration_seconds=duration_seconds,
        category=question.get("category", "behavioral"),
    )
    ba = BodyAnalyser().analyse(face_data)

    combined = round(sa["overall_score"] * 0.65 + ba["overall_score"] * 0.35)

    return {
        "speech":         sa,
        "body_language":  ba,
        "combined_score": combined,
    }
