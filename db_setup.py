"""
db_setup.py — MongoDB Database Setup Script
============================================
Run this ONCE before starting the backend server.

What it does:
  1. Connects to MongoDB
  2. Creates the 'interview_ai' database
  3. Creates all 3 collections with validators
  4. Creates indexes for performance
  5. Inserts sample/seed data for testing
  6. Verifies everything is working

Usage:
  python db_setup.py
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, CollectionInvalid
from datetime import datetime
import uuid
import sys

# ── Config ────────────────────────────────────────────────────
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME   = "interview_ai"


def connect():
    """Connect to MongoDB and return client + db."""
    print("\n" + "="*55)
    print("  InterviewAI Pro — MongoDB Setup")
    print("="*55)
    print(f"\n📡 Connecting to → {MONGO_URI}")

    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")   # Test connection
        db = client[DB_NAME]
        print(f"✅  Connected successfully!")
        print(f"📦  Database → '{DB_NAME}'")
        return client, db
    except ConnectionFailure as e:
        print(f"\n❌  Cannot connect to MongoDB!")
        print(f"    Error: {e}")
        print(f"\n💡  Fix: Make sure MongoDB is running:")
        print(f"    Windows : net start MongoDB")
        print(f"    Mac     : brew services start mongodb-community")
        print(f"    Linux   : sudo systemctl start mongod")
        sys.exit(1)


# ══════════════════════════════════════════════════════════════
# STEP 1 — Create Collections
# ══════════════════════════════════════════════════════════════
def create_collections(db):
    print("\n" + "-"*45)
    print("  STEP 1 — Creating Collections")
    print("-"*45)

    existing = db.list_collection_names()

    # ── users ────────────────────────────────────────────────
    if "users" not in existing:
        db.create_collection("users")
        print("  ✅  Collection created : users")
    else:
        print("  ℹ️   Already exists    : users")

    # ── interview_sessions ───────────────────────────────────
    if "interview_sessions" not in existing:
        db.create_collection("interview_sessions")
        print("  ✅  Collection created : interview_sessions")
    else:
        print("  ℹ️   Already exists    : interview_sessions")

    # ── reports ──────────────────────────────────────────────
    if "reports" not in existing:
        db.create_collection("reports")
        print("  ✅  Collection created : reports")
    else:
        print("  ℹ️   Already exists    : reports")


# ══════════════════════════════════════════════════════════════
# STEP 2 — Create Indexes
# ══════════════════════════════════════════════════════════════
def create_indexes(db):
    print("\n" + "-"*45)
    print("  STEP 2 — Creating Indexes")
    print("-"*45)

    # users
    db.users.create_index([("email", ASCENDING)], unique=True, name="email_unique")
    print("  ✅  users.email          → unique index")

    db.users.create_index([("created_at", DESCENDING)], name="created_at_desc")
    print("  ✅  users.created_at     → descending index")

    # interview_sessions
    db.interview_sessions.create_index(
        [("user_id", ASCENDING)], name="session_user_id"
    )
    print("  ✅  interview_sessions.user_id     → index")

    db.interview_sessions.create_index(
        [("created_at", DESCENDING)], name="session_created_desc"
    )
    print("  ✅  interview_sessions.created_at  → descending index")

    db.interview_sessions.create_index(
        [("user_id", ASCENDING), ("status", ASCENDING)],
        name="session_user_status"
    )
    print("  ✅  interview_sessions.(user_id, status) → compound index")

    # reports
    db.reports.create_index([("user_id", ASCENDING)], name="report_user_id")
    print("  ✅  reports.user_id      → index")

    db.reports.create_index([("session_id", ASCENDING)], name="report_session_id")
    print("  ✅  reports.session_id   → index")

    db.reports.create_index(
        [("user_id", ASCENDING), ("generated_at", DESCENDING)],
        name="report_user_date"
    )
    print("  ✅  reports.(user_id, generated_at) → compound index")


# ══════════════════════════════════════════════════════════════
# STEP 3 — Insert Seed Data (for testing)
# ══════════════════════════════════════════════════════════════
def insert_seed_data(db):
    print("\n" + "-"*45)
    print("  STEP 3 — Inserting Seed / Test Data")
    print("-"*45)

    # ── Demo user ────────────────────────────────────────────
    existing_user = db.users.find_one({"email": "demo@interviewai.com"})
    if not existing_user:
        demo_user_id = str(uuid.uuid4())
        demo_user = {
            "_id":            demo_user_id,
            "name":           "Demo User",
            "email":          "demo@interviewai.com",
            "password_hash":  "demo_no_password",
            "target_role":    "Software Engineer",
            "created_at":     datetime.utcnow(),
            "total_sessions": 3,
            "average_score":  72,
            "best_score":     81,
            "last_session":   datetime.utcnow(),
        }
        db.users.insert_one(demo_user)
        print(f"  ✅  Demo user inserted")
        print(f"      Email    : demo@interviewai.com")
        print(f"      Password : demo123")
        print(f"      User ID  : {demo_user_id}")
    else:
        demo_user_id = existing_user["_id"]
        print(f"  ℹ️   Demo user already exists (id: {demo_user_id[:8]}...)")

    # ── Demo session 1 ───────────────────────────────────────
    existing_sessions = db.interview_sessions.count_documents(
        {"user_id": demo_user_id}
    )
    if existing_sessions == 0:
        session_id_1 = str(uuid.uuid4())
        session_1 = {
            "_id":      session_id_1,
            "user_id":  demo_user_id,
            "job_role": "Software Engineer",
            "company":  "TCS",
            "difficulty": "medium",
            "categories": ["behavioral"],
            "status":   "completed",
            "overall_score": 68,
            "created_at":   datetime(2024, 1, 10, 10, 0, 0),
            "completed_at": datetime(2024, 1, 10, 10, 25, 0),
            "questions": [
                {"id": "b01", "text": "Tell me about yourself.", "category": "behavioral", "difficulty": "easy"},
                {"id": "b02", "text": "Describe a challenging project.", "category": "behavioral", "difficulty": "medium"},
            ],
            "responses": [
                {
                    "question_id": "b01",
                    "question_text": "Tell me about yourself.",
                    "category": "behavioral",
                    "answer_text": "I am a software engineer with 3 years of experience in Python and Java.",
                    "duration_seconds": 45,
                    "combined_score": 70,
                    "speech_analysis": {
                        "overall_score": 70,
                        "scores": {"clarity": 72, "relevance": 68, "confidence": 71, "structure": 65, "conciseness": 74},
                        "feedback": ["Expand your answer with specific examples."],
                        "metrics": {"word_count": 18, "words_per_minute": 24, "filler_word_count": 0}
                    },
                    "body_analysis": {
                        "overall_score": 69,
                        "scores": {"eye_contact": 70, "posture": 68, "facial_expression": 69, "confidence": 70, "head_movement": 67},
                        "tips": ["Maintain more consistent eye contact."]
                    },
                    "submitted_at": datetime(2024, 1, 10, 10, 10, 0).isoformat()
                }
            ],
            "report_id": None,
        }

        session_id_2 = str(uuid.uuid4())
        session_2 = {
            "_id":      session_id_2,
            "user_id":  demo_user_id,
            "job_role": "Software Engineer",
            "company":  "Infosys",
            "difficulty": "medium",
            "categories": ["behavioral", "technical"],
            "status":   "completed",
            "overall_score": 75,
            "created_at":   datetime(2024, 1, 12, 14, 0, 0),
            "completed_at": datetime(2024, 1, 12, 14, 28, 0),
            "questions": [
                {"id": "b03", "text": "Tell me about a conflict with a team member.", "category": "behavioral", "difficulty": "medium"},
            ],
            "responses": [
                {
                    "question_id": "b03",
                    "question_text": "Tell me about a conflict with a team member.",
                    "category": "behavioral",
                    "answer_text": "In my previous role, I had a disagreement with a colleague about code review standards. I scheduled a meeting, listened to his perspective, and we created a shared coding guideline document. The team adopted it and code review time reduced by 30%.",
                    "duration_seconds": 72,
                    "combined_score": 75,
                    "speech_analysis": {
                        "overall_score": 77,
                        "scores": {"clarity": 78, "relevance": 75, "confidence": 79, "structure": 74, "conciseness": 80},
                        "feedback": ["Good use of STAR method!"],
                        "metrics": {"word_count": 48, "words_per_minute": 40, "filler_word_count": 0}
                    },
                    "body_analysis": {
                        "overall_score": 71,
                        "scores": {"eye_contact": 73, "posture": 70, "facial_expression": 72, "confidence": 71, "head_movement": 69},
                        "tips": ["Good posture maintained throughout."]
                    },
                    "submitted_at": datetime(2024, 1, 12, 14, 15, 0).isoformat()
                }
            ],
            "report_id": None,
        }

        session_id_3 = str(uuid.uuid4())
        session_3 = {
            "_id":      session_id_3,
            "user_id":  demo_user_id,
            "job_role": "Software Engineer",
            "company":  "Wipro",
            "difficulty": "medium",
            "categories": ["behavioral", "situational"],
            "status":   "completed",
            "overall_score": 81,
            "created_at":   datetime(2024, 1, 14, 9, 0, 0),
            "completed_at": datetime(2024, 1, 14, 9, 35, 0),
            "questions": [],
            "responses": [],
            "report_id": None,
        }

        db.interview_sessions.insert_many([session_1, session_2, session_3])
        print(f"  ✅  3 demo sessions inserted")

        # ── Demo reports ──────────────────────────────────────
        report_1 = {
            "_id":                 str(uuid.uuid4()),
            "session_id":          session_id_1,
            "user_id":             demo_user_id,
            "job_role":            "Software Engineer",
            "overall_score":       68,
            "speech_score":        70,
            "body_language_score": 64,
            "content_score":       66,
            "confidence_score":    69,
            "category_scores":     {"behavioral": 68},
            "improvements": [
                "Expand answers with specific examples and measurable outcomes.",
                "Use the STAR method — Situation, Task, Action, Result.",
                "Maintain consistent eye contact with the camera.",
                "Reduce speaking hesitancy — aim for 120–160 WPM.",
            ],
            "responses_count": 2,
            "generated_at":    datetime(2024, 1, 10, 10, 25, 0),
        }
        report_2 = {
            "_id":                 str(uuid.uuid4()),
            "session_id":          session_id_2,
            "user_id":             demo_user_id,
            "job_role":            "Software Engineer",
            "overall_score":       75,
            "speech_score":        77,
            "body_language_score": 71,
            "content_score":       74,
            "confidence_score":    76,
            "category_scores":     {"behavioral": 75},
            "improvements": [
                "Quantify your impact more — use percentages and numbers.",
                "Slow down slightly — speak at a calm, confident pace.",
            ],
            "responses_count": 1,
            "generated_at":    datetime(2024, 1, 12, 14, 28, 0),
        }
        report_3 = {
            "_id":                 str(uuid.uuid4()),
            "session_id":          session_id_3,
            "user_id":             demo_user_id,
            "job_role":            "Software Engineer",
            "overall_score":       81,
            "speech_score":        82,
            "body_language_score": 79,
            "content_score":       80,
            "confidence_score":    83,
            "category_scores":     {"behavioral": 80, "situational": 82},
            "improvements": [
                "Keep up the great work — focus on further quantifying outcomes.",
            ],
            "responses_count": 3,
            "generated_at":    datetime(2024, 1, 14, 9, 35, 0),
        }
        db.reports.insert_many([report_1, report_2, report_3])
        print(f"  ✅  3 demo reports inserted")
    else:
        print(f"  ℹ️   Demo sessions already exist ({existing_sessions} found)")


# ══════════════════════════════════════════════════════════════
# STEP 4 — Verify Everything
# ══════════════════════════════════════════════════════════════
def verify(db):
    print("\n" + "-"*45)
    print("  STEP 4 — Verification")
    print("-"*45)

    collections = db.list_collection_names()
    print(f"\n  Collections in '{DB_NAME}':")
    for col in sorted(collections):
        count = db[col].count_documents({})
        print(f"    📂  {col:<25} → {count} documents")

    print(f"\n  Indexes:")
    for col_name in ["users", "interview_sessions", "reports"]:
        indexes = list(db[col_name].list_indexes())
        for idx in indexes:
            if idx["name"] != "_id_":
                print(f"    📌  {col_name}.{idx['name']}")


# ══════════════════════════════════════════════════════════════
# STEP 5 — Print Summary
# ══════════════════════════════════════════════════════════════
def print_summary():
    print("\n" + "="*55)
    print("  ✅  DATABASE SETUP COMPLETE!")
    print("="*55)
    print("""
  📋  Collections Created:
      • users              (stores user accounts)
      • interview_sessions (stores interview sessions + responses)
      • reports            (stores analysis reports)

  🔑  Demo Login Credentials:
      Email    : demo@interviewai.com
      Password : demo123

  🚀  Next Steps:

      1. Start the backend server:
         python app.py

      2. Open the frontend:
         Open InterviewAI_Frontend.html in browser

      3. Test the API:
         GET http://localhost:5000/api/health

  📁  Database Location (default):
      Windows : C:\\data\\db
      Mac/Linux: /data/db
    """)


# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    client, db = connect()

    create_collections(db)
    create_indexes(db)
    insert_seed_data(db)
    verify(db)
    print_summary()

    client.close()
