# InterviewAI Pro — Backend

Flask + MongoDB backend for the AI-Powered Interview Simulator.

---

## 📁 Folder Structure

```
backend/
├── app.py                  ← Entry point (Flask app factory)
├── database.py             ← MongoDB connection + in-memory fallback
├── requirements.txt
├── .env.example            ← Copy to .env
│
├── routes/
│   ├── auth_routes.py      ← Register / Login / Profile
│   ├── session_routes.py   ← Interview session lifecycle
│   ├── report_routes.py    ← Reports & progress tracking
│   ├── question_routes.py  ← Question bank (28 questions)
│   └── ai_routes.py        ← Hints, evaluation, improvement plan
│
└── utils/
    └── analysis_engine.py  ← Speech + Body Language AI engine
```

---

## 🚀 Setup & Run

### 1. Install dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env as needed
```

### 3. Start MongoDB (optional — app works without it in demo mode)
```bash
mongod --dbpath ./data/db
```

### 4. Run the server
```bash
python app.py
# → http://localhost:5000
```

---

## 🌐 API Reference

### Health
```
GET  /api/health
```

### Auth
```
POST /api/users/register       { name, email, password, target_role }
POST /api/users/login          { email, password }
POST /api/users/logout
GET  /api/users/:id/profile
PUT  /api/users/:id/profile    { name, target_role }
```

### Questions
```
GET  /api/questions            ?category=behavioral&difficulty=medium&count=5
GET  /api/questions/:id
GET  /api/questions/categories
```

### Sessions
```
POST /api/sessions/start             { user_id, job_role, company, num_questions, difficulty, categories[] }
POST /api/sessions/:id/submit-answer { question_id, answer_text, duration_seconds, face_data }
POST /api/sessions/:id/complete
GET  /api/sessions/:id
GET  /api/sessions/user/:user_id     ?limit=20
DELETE /api/sessions/:id
```

### Reports
```
GET  /api/reports/:id
GET  /api/reports/user/:id            ?limit=20
GET  /api/reports/user/:id/progress   → score trend
GET  /api/reports/user/:id/skills     → avg skill breakdown
```

### AI
```
POST /api/ai/hints             { question, partial_answer, category }
POST /api/ai/evaluate          { answer_text, question, duration_seconds, face_data }
POST /api/ai/generate-question { previous_question, answer_text, category }
GET  /api/ai/improvement-plan/:user_id
```

---

## 🤖 Analysis Engine

`utils/analysis_engine.py` scores responses on 9 metrics:

| Metric | How it's scored |
|--------|----------------|
| Clarity | Sentence length balance + filler word penalty |
| Relevance | Keyword overlap between Q & A + positive language |
| Confidence | Speaking pace (WPM) near ideal 130–160 |
| Structure | STAR method detection (Situation/Task/Action/Result) |
| Conciseness | Optimal answer length: 80–220 words |
| Eye Contact | Webcam data or simulated value |
| Posture | Webcam data or simulated value |
| Facial Expression | Webcam data or simulated value |
| Head Movement | Stability indicator |

**Combined Score** = Speech × 0.65 + Body Language × 0.35

---

## 🗄 MongoDB Collections

```
users              — account info, aggregate stats
interview_sessions — full session with embedded responses
reports            — per-session summary reports
```

---

## ⚡ Demo Mode

If MongoDB is unavailable, the app runs with a fully-featured
**in-memory store** that resets on restart — perfect for demos
and development without installing MongoDB.
