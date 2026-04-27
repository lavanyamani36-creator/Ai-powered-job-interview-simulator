"""
InterviewAI Pro — Flask Backend
================================
Entry point. Creates the Flask app, registers all blueprints,
and initialises the MongoDB connection.
"""
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, jsonify
from flask_cors import CORS
import os

from routes.auth_routes     import auth_bp
from routes.session_routes  import session_bp
from routes.report_routes   import report_bp
from routes.question_routes import question_bp
from routes.ai_routes       import ai_bp

load_dotenv()

# ── App factory ──────────────────────────────────────────────
def create_app():
    app = Flask(__name__)

    # Secret key (override via .env in production)
    app.secret_key = os.environ.get("SECRET_KEY", "interviewai-secret-dev-2024")

    # CORS — allow the frontend origin
    CORS(app,
         resources={r"/api/*": {"origins": "*"}},
         supports_credentials=True)

    # Register blueprints
    app.register_blueprint(auth_bp,      url_prefix="/api/users")
    app.register_blueprint(session_bp,   url_prefix="/api/sessions")
    app.register_blueprint(report_bp,    url_prefix="/api/reports")
    app.register_blueprint(question_bp,  url_prefix="/api/questions")
    app.register_blueprint(ai_bp,        url_prefix="/api/ai")

    # Health check
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "InterviewAI Pro"}), 200
    
    @app.route("/")
    def home():
        return jsonify({"message": "InterviewAI Backend Running"})
 

    # 404 handler
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Route not found"}), 404

    # 500 handler
    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()

# Force DB connection on startup
from database import get_db
get_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    print(f"\n🚀  InterviewAI backend running on http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
