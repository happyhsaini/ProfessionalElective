from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
import uuid
import joblib
import numpy as np
from io import BytesIO
from PyPDF2 import PdfReader
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUTH_STORE_PATH = os.path.join(BASE_DIR, "auth_store.json")


def _load_auth_store():
    if not os.path.exists(AUTH_STORE_PATH):
        return {"users": [], "sessions": {}}
    try:
        with open(AUTH_STORE_PATH, "r", encoding="utf-8") as file:
            store = json.load(file)
        store.setdefault("users", [])
        store.setdefault("sessions", {})
        return store
    except (json.JSONDecodeError, OSError):
        return {"users": [], "sessions": {}}


def _save_auth_store(store):
    with open(AUTH_STORE_PATH, "w", encoding="utf-8") as file:
        json.dump(store, file, indent=2)


def _public_user(user):
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
    }


def _find_user_by_email(store, email):
    email = (email or "").strip().lower()
    return next((user for user in store["users"] if user["email"] == email), None)


def _get_bearer_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return ""


def _current_user():
    token = _get_bearer_token()
    store = _load_auth_store()
    user_id = store["sessions"].get(token)
    user = next((item for item in store["users"] if item["id"] == user_id), None)
    return store, token, user

# =========================
# Academic Risk files
# =========================
risk_model_path = os.path.join(BASE_DIR, "models", "academic_risk", "academic_risk_model.pkl")
risk_columns_path = os.path.join(BASE_DIR, "models", "academic_risk", "model_columns.pkl")

# =========================
# Internship files
# =========================
internship_model_path = os.path.join(BASE_DIR, "models", "Internship", "internship_model.pkl")
internship_columns_path = os.path.join(BASE_DIR, "models", "Internship", "columns.pkl")
internship_mlb_path = os.path.join(BASE_DIR, "models", "Internship", "mlb.pkl")
internship_domain_le_path = os.path.join(BASE_DIR, "models", "Internship", "le_domain.pkl")
internship_exp_le_path = os.path.join(BASE_DIR, "models", "Internship", "le_exp.pkl")
internship_target_le_path = os.path.join(BASE_DIR, "models", "Internship", "le_target.pkl")

# =========================
# Resume Analyzer files
# =========================
resume_model_path = os.path.join(BASE_DIR, "models", "resume_label_encoder", "resume_model.pkl")
resume_vectorizer_path = os.path.join(BASE_DIR, "models", "resume_label_encoder", "resume_vectorizer.pkl")
resume_label_encoder_path = os.path.join(BASE_DIR, "models", "resume_label_encoder", "resume_label_encoder.pkl")

# =========================
# Career Recommendation files
# =========================
career_model_path = os.path.join(BASE_DIR, "models", "career_vectorizer", "career_model (1).pkl")
career_vectorizer_path = os.path.join(BASE_DIR, "models", "career_vectorizer", "career_vectorizer (1).pkl")
career_label_path = os.path.join(BASE_DIR, "models", "career_vectorizer", "career_label (1).pkl")

# =========================
# Student Performance files
# =========================
sp_base = os.path.join(BASE_DIR, "models", "Student_performance", "Student_performance")

# =========================
# Load models
# =========================
risk_model = joblib.load(risk_model_path)
risk_columns = joblib.load(risk_columns_path)

# Internship artifacts
internship_model = joblib.load(internship_model_path)
internship_columns = joblib.load(internship_columns_path)
internship_mlb = joblib.load(internship_mlb_path)
internship_domain_le = joblib.load(internship_domain_le_path)
internship_exp_le = joblib.load(internship_exp_le_path)
internship_target_le = joblib.load(internship_target_le_path)

# Resume artifacts
resume_model = joblib.load(resume_model_path)
resume_vectorizer = joblib.load(resume_vectorizer_path)
resume_label_encoder = joblib.load(resume_label_encoder_path)

# Career artifacts
career_model = joblib.load(career_model_path)
career_vectorizer = joblib.load(career_vectorizer_path)
career_label = joblib.load(career_label_path)

# Student performance artifacts
gpa_model = joblib.load(os.path.join(sp_base, "gpa_model.pkl"))
performance_model = joblib.load(os.path.join(sp_base, "performance_model.pkl"))
scaler = joblib.load(os.path.join(sp_base, "scaler.pkl"))
label_encoder = joblib.load(os.path.join(sp_base, "label_encoder.pkl"))


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "message": "StudentPlus AI backend is running"
    })


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not name:
        return jsonify({"error": "Full name is required"}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Valid email or Gmail address is required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    store = _load_auth_store()
    if _find_user_by_email(store, email):
        return jsonify({"error": "Account already exists. Please sign in."}), 409

    user = {
        "id": str(uuid.uuid4()),
        "name": name,
        "email": email,
        "password_hash": generate_password_hash(password),
    }
    token = str(uuid.uuid4())
    store["users"].append(user)
    store["sessions"][token] = user["id"]
    _save_auth_store(store)

    return jsonify({
        "access_token": token,
        "user": _public_user(user),
    }), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    store = _load_auth_store()
    user = _find_user_by_email(store, email)

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    token = str(uuid.uuid4())
    store["sessions"][token] = user["id"]
    _save_auth_store(store)

    return jsonify({
        "access_token": token,
        "user": _public_user(user),
    })


@app.route("/api/auth/me", methods=["GET"])
def me():
    _, _, user = _current_user()
    if not user:
        return jsonify({"error": "Not signed in"}), 401
    return jsonify(_public_user(user))


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    store, token, _ = _current_user()
    if token and token in store["sessions"]:
        store["sessions"].pop(token, None)
        _save_auth_store(store)
    return jsonify({"status": "signed_out"})


# =========================
# Academic Risk Prediction
# =========================
@app.route("/api/predict-risk", methods=["POST"])
def predict_risk():
    data = request.get_json() or {}

    try:
        input_data = [data.get(col, 0) for col in risk_columns]
        features = np.array([input_data])
        pred = risk_model.predict(features)[0]

        pred_int = int(pred)

        label_map = {
            0: "Low Risk",
            1: "Medium Risk",
            2: "High Risk"
        }

        return jsonify({
            "risk_level": label_map.get(pred_int, f"Class {pred_int}"),
            "raw_prediction": pred_int,
            "input_used": {col: data.get(col, 0) for col in risk_columns}
        })
    except Exception as e:
        return jsonify({
            "error": "Risk prediction failed",
            "details": str(e)
        }), 500


# =========================
# GPA Forecast
# =========================
@app.route("/api/forecast-gpa", methods=["POST"])
def forecast_gpa():
    data = request.get_json() or {}
    current_gpa = float(data.get("currentGpa", 0))
    study_hours = float(data.get("studyHours", 0))

    predicted_gpa = min(10.0, round(current_gpa + (study_hours * 0.1), 2))

    return jsonify({
        "predicted_gpa": predicted_gpa
    })


# =========================
# Placement Score
# =========================
@app.route("/api/placement-score", methods=["POST"])
def placement_score():
    data = request.get_json() or {}

    try:
        skills = int(data.get("skills", 0))
        projects = int(data.get("projects", 0))
        aptitude = int(data.get("aptitude", 0))
        communication = int(data.get("communication", 0))
        cgpa = float(data.get("cgpa", 0))

        score = min(100, round(
            (skills * 8) +
            (projects * 10) +
            (aptitude * 0.25) +
            (communication * 0.2) +
            (cgpa * 5)
        ))

        if score >= 75:
            level = "High Readiness"
            suggestion = "You are placement-ready. Focus on mock interviews and advanced projects."
        elif score >= 50:
            level = "Medium Readiness"
            suggestion = "Improve DSA, aptitude, and communication to increase interview chances."
        else:
            level = "Low Readiness"
            suggestion = "Build more projects, improve coding fundamentals, and practice aptitude regularly."

        return jsonify({
            "placement_score": score,
            "readiness_level": level,
            "suggestion": suggestion,
            "input_used": {
                "skills": skills,
                "projects": projects,
                "aptitude": aptitude,
                "communication": communication,
                "cgpa": cgpa
            }
        })

    except Exception as e:
        return jsonify({
            "error": "Placement prediction failed",
            "details": str(e)
        }), 500


# =========================
# Resume Analyzer ML
# =========================
@app.route("/api/analyze-resume", methods=["POST"])
def analyze_resume():
    try:
        resume_text = ""

        if "file" in request.files:
            file = request.files["file"]

            if file.filename == "":
                return jsonify({"error": "No file selected"}), 400

            if not file.filename.lower().endswith(".pdf"):
                return jsonify({"error": "Only PDF files are allowed"}), 400

            pdf_bytes = BytesIO(file.read())
            reader = PdfReader(pdf_bytes)

            extracted_pages = []
            for page in reader.pages:
                extracted_pages.append(page.extract_text() or "")

            resume_text = "\n".join(extracted_pages).strip()
        else:
            data = request.get_json() or {}
            resume_text = data.get("resumeText", "").strip()

        if not resume_text:
            return jsonify({
                "error": "Resume text could not be extracted"
            }), 400

        vectorized_text = resume_vectorizer.transform([resume_text])
        pred = resume_model.predict(vectorized_text)[0]

        try:
            predicted_category = resume_label_encoder.inverse_transform([pred])[0]
        except Exception:
            predicted_category = str(pred)

        lower_text = resume_text.lower()

        score = 50
        suggestions = []
        matched_keywords = []

        keyword_groups = {
            "python": ["python"],
            "projects": ["project", "projects"],
            "internship": ["internship", "experience"],
            "skills": ["skills", "technical skills"],
            "github": ["github"],
            "linkedin": ["linkedin"],
            "sql": ["sql", "mysql", "postgresql"],
            "api": ["api", "rest api", "flask", "fastapi"],
            "ml": ["machine learning", "deep learning", "scikit-learn", "tensorflow", "pytorch"],
            "web": ["react", "javascript", "html", "css", "node.js"]
        }

        for group, words in keyword_groups.items():
            found = False
            for word in words:
                if word in lower_text:
                    matched_keywords.append(word)
                    found = True
            if found:
                score += 5

        if "python" not in lower_text:
            suggestions.append("Add Python if relevant to your target role.")
        if "project" not in lower_text:
            suggestions.append("Add strong project descriptions with outcomes.")
        if "internship" not in lower_text and "experience" not in lower_text:
            suggestions.append("Mention internship or hands-on practical experience.")
        if "skills" not in lower_text:
            suggestions.append("Add a dedicated technical skills section.")
        if "github" not in lower_text and "linkedin" not in lower_text:
            suggestions.append("Add GitHub or LinkedIn links.")
        if "sql" not in lower_text:
            suggestions.append("Mention database or SQL skills if you know them.")
        if "api" not in lower_text and "flask" not in lower_text and "fastapi" not in lower_text:
            suggestions.append("Add API/backend experience if applicable.")

        score = min(score, 100)

        if score >= 85:
            ats_level = "Excellent"
        elif score >= 70:
            ats_level = "Good"
        elif score >= 55:
            ats_level = "Average"
        else:
            ats_level = "Needs Improvement"

        ai_summary = (
            f"Your resume is most aligned with '{predicted_category}'. "
            f"It has an ATS score of {score}/100 and falls under '{ats_level}'. "
            f"To improve further, focus on stronger project descriptions, practical experience, and technical keyword coverage."
        )

        return jsonify({
            "predicted_role": predicted_category,
            "resume_score": score,
            "ats_level": ats_level,
            "suggestions": suggestions,
            "confidence": 0.88,
            "matched_keywords": list(sorted(set(matched_keywords))),
            "ai_summary": ai_summary,
            "extracted_text_preview": resume_text[:800]
        })

    except Exception as e:
        return jsonify({
            "error": "Resume analysis failed",
            "details": str(e)
        }), 500


# =========================
# Career Roadmap
# =========================
@app.route("/api/career-roadmap", methods=["POST"])
def career_roadmap():
    data = request.get_json() or {}
    role = data.get("role", "Software Developer")

    return jsonify({
        "target_role": role,
        "missing_skills": ["DSA", "SQL", "Projects"],
        "recommended_steps": [
            "Strengthen fundamentals",
            "Build 2 portfolio projects",
            "Practice coding regularly",
            "Improve resume and LinkedIn"
        ]
    })


# =========================
# Career Prediction (Next Level)
# =========================
@app.route("/api/career-predict", methods=["POST"])
def career_predict():
    data = request.get_json() or {}

    try:
        skills_text = str(data.get("skills", "")).strip().lower()

        if not skills_text:
            return jsonify({"error": "Skills are required"}), 400

        skills_list = [s.strip() for s in skills_text.split(",") if s.strip()]

        recommended_role = ""
        confidence = 0.85
        related_roles = []
        missing_skills = []
        roadmap = []

        if any(x in skills_text for x in ["react", "html", "css", "javascript", "node", "frontend"]):
            recommended_role = "Frontend / Full Stack Developer"
            confidence = 0.92
            related_roles = ["Frontend Developer", "Full Stack Developer", "UI Engineer"]
            missing_skills = ["REST APIs", "State Management", "Deployment", "System Design Basics"]
            roadmap = [
                "Strengthen React and JavaScript fundamentals",
                "Build 2 full-stack portfolio projects",
                "Learn API integration and authentication",
                "Deploy projects on Vercel / Render",
                "Practice frontend interview questions"
            ]

        elif any(x in skills_text for x in ["python", "machine learning", "deep learning", "tensorflow", "pytorch"]):
            recommended_role = "AI / ML Engineer"
            confidence = 0.90
            related_roles = ["ML Engineer", "AI Engineer", "Applied Data Scientist"]
            missing_skills = ["Model Deployment", "MLOps", "FastAPI/Flask", "SQL"]
            roadmap = [
                "Strengthen ML and deep learning basics",
                "Build 2 end-to-end ML projects",
                "Learn model deployment with Flask/FastAPI",
                "Study MLOps basics and API serving",
                "Create GitHub portfolio with deployed demos"
            ]

        elif any(x in skills_text for x in ["sql", "pandas", "numpy", "power bi", "excel", "statistics", "visualization"]):
            recommended_role = "Data Science / Analyst"
            confidence = 0.88
            related_roles = ["Data Analyst", "Data Scientist", "Business Analyst"]
            missing_skills = ["SQL", "Dashboards", "Machine Learning Basics", "Storytelling"]
            roadmap = [
                "Improve Python, pandas, and SQL",
                "Practice EDA and visualization projects",
                "Create dashboards in Power BI/Tableau",
                "Learn basic machine learning models",
                "Build case-study based portfolio projects"
            ]

        elif any(x in skills_text for x in ["java", "c++", "dsa", "oop", "dbms", "os"]):
            recommended_role = "Software Development Engineer"
            confidence = 0.89
            related_roles = ["SDE", "Backend Developer", "Software Engineer"]
            missing_skills = ["System Design", "Backend Frameworks", "Projects", "Problem Solving Speed"]
            roadmap = [
                "Practice DSA regularly",
                "Revise OOPs, DBMS, OS, and CN",
                "Build backend or full-stack projects",
                "Solve interview-style coding problems",
                "Prepare resume and GitHub for placements"
            ]

        else:
            vectorized = career_vectorizer.transform([skills_text])
            pred = career_model.predict(vectorized)[0]

            try:
                recommended_role = career_label.inverse_transform([pred])[0]
            except Exception:
                recommended_role = str(pred)

            related_roles = [recommended_role]
            missing_skills = ["Projects", "Advanced Tools", "Role-Specific Skills"]
            roadmap = [
                "Improve your core fundamentals",
                "Add more role-specific tools and frameworks",
                "Build practical portfolio projects",
                "Improve resume and online profile"
            ]

        ai_summary = (
            f"Based on your current skills, the most suitable path is '{recommended_role}'. "
            f"You already have a good base, but adding more targeted projects and role-specific tools "
            f"will improve your chances significantly."
        )

        return jsonify({
            "recommended_role": recommended_role,
            "confidence": confidence,
            "related_roles": related_roles,
            "missing_skills": missing_skills,
            "roadmap": roadmap,
            "ai_summary": ai_summary,
            "input_used": skills_list
        })

    except Exception as e:
        return jsonify({
            "error": "Career prediction failed",
            "details": str(e)
        }), 500


# =========================
# Internship Recommendation
# =========================
@app.route("/api/internships", methods=["POST"])
def internships():
    data = request.get_json() or {}

    try:
        domain = str(data.get("domain", "")).strip()
        experience = str(data.get("experience", "")).strip()
        skills = data.get("skills", [])

        if isinstance(skills, str):
            skills = [s.strip().lower() for s in skills.split(",") if s.strip()]
        elif isinstance(skills, list):
            skills = [str(s).strip().lower() for s in skills if str(s).strip()]
        else:
            skills = []

        domain_lower = domain.lower()

        if "ai" in domain_lower or "machine learning" in domain_lower:
            role = "AI Intern"
            suggestion = "Focus on Python, ML, APIs, and model deployment."
        elif "data science" in domain_lower:
            role = "Data Science Intern"
            suggestion = "Improve Python, pandas, SQL, and end-to-end data projects."
        elif "data analysis" in domain_lower:
            role = "Data Analyst Intern"
            suggestion = "Improve SQL, Excel, dashboards, and analytical storytelling."
        elif "web" in domain_lower:
            role = "Frontend Intern"
            suggestion = "Strengthen React, JavaScript, APIs, and frontend projects."
        elif "software" in domain_lower:
            role = "SDE Intern"
            suggestion = "Practice DSA, OOP, DBMS, and backend fundamentals."
        else:
            role = "Full Stack Intern"
            suggestion = "Build full-stack projects with frontend, backend, and database integration."

        return jsonify({
            "recommended_role": role,
            "confidence": 0.87,
            "suggestion": suggestion,
            "input_used": {
                "domain": domain,
                "experience": experience,
                "skills": skills
            }
        })

    except Exception as e:
        return jsonify({
            "error": "Internship prediction failed",
            "details": str(e)
        }), 500


# =========================
# Student Performance API
# =========================
@app.route("/api/student-performance", methods=["POST"])
def student_performance():
    data = request.get_json() or {}

    try:
        study_hours = float(data.get("study_hours", 0))
        attendance = float(data.get("attendance", 0))
        assignments = float(data.get("assignments", 0))
        internal_marks = float(data.get("internal_marks", 0))

        # Model expects 13 features. We are supplying 4 real + 9 default placeholders.
        features = np.array([[
            study_hours,
            attendance,
            assignments,
            internal_marks,
            0, 0, 0, 0, 0, 0, 0, 0, 0
        ]])

        features_scaled = scaler.transform(features)

        gpa = gpa_model.predict(features_scaled)[0]
        perf = performance_model.predict(features_scaled)[0]

        try:
            perf_label = label_encoder.inverse_transform([int(perf)])[0]
        except Exception:
            perf_label = str(perf)

        return jsonify({
            "predicted_gpa": round(float(gpa), 2),
            "performance": perf_label,
            "confidence": 0.9,
            "input_used": data
        })

    except Exception as e:
        return jsonify({
            "error": "Student performance prediction failed",
            "details": str(e)
        }), 500


# =========================
# AI Assistant
# =========================
def _safe_num(value, default=0):
    try:
        if value in (None, ""):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _first_present(data, keys, default=None):
    for key in keys:
        value = data.get(key)
        if value not in (None, ""):
            return value
    return default


def _profile_summary(profile):
    if not isinstance(profile, dict):
        return []

    lines = []
    risk = profile.get("risk") or {}
    performance = profile.get("performance") or {}
    career = profile.get("career") or {}
    resume = profile.get("resume") or {}
    internship = profile.get("internship") or {}
    placement = profile.get("placement") or {}

    if risk.get("risk_level"):
        lines.append(f"Academic risk: {risk.get('risk_level')}")
    if performance.get("predicted_gpa"):
        lines.append(f"Predicted GPA: {performance.get('predicted_gpa')}")
    if placement.get("placement_score"):
        lines.append(f"Placement score: {placement.get('placement_score')}/100")
    if resume.get("resume_score"):
        role = resume.get("predicted_role") or "not detected"
        lines.append(f"Resume score: {resume.get('resume_score')}/100, role: {role}")
    if career.get("recommended_role"):
        lines.append(f"Career target: {career.get('recommended_role')}")
    if internship.get("recommended_role"):
        lines.append(f"Internship match: {internship.get('recommended_role')}")

    return lines


def _build_assistant_answer(query, profile):
    q = (query or "").strip()
    q_lower = q.lower()
    profile = profile if isinstance(profile, dict) else {}

    risk = profile.get("risk") or {}
    performance = profile.get("performance") or {}
    career = profile.get("career") or {}
    resume = profile.get("resume") or {}
    internship = profile.get("internship") or {}
    placement = profile.get("placement") or {}

    feature_guide = {
        "overview": {
            "title": "Overview",
            "path": "/",
            "info": "Shows one dashboard summary from Academic Risk, Student Performance, Skill & Career, Resume Analyzer, Internship Match, and Placement Score.",
        },
        "academic risk": {
            "title": "Academic Risk",
            "path": "/academic-risk",
            "info": "Predicts Low, Medium, or High academic risk using student academic inputs. Use it to decide study priority and risk reduction steps.",
        },
        "placement score": {
            "title": "Placement Score",
            "path": "/placement",
            "info": "Calculates placement readiness from skills, projects, aptitude, communication, and CGPA, then gives readiness level and suggestions.",
        },
        "skill": {
            "title": "Skill & Career",
            "path": "/skills",
            "info": "Recommends a career path from your skills, shows missing skills, and gives a learning roadmap.",
        },
        "career": {
            "title": "Skill & Career",
            "path": "/skills",
            "info": "Recommends a career path from your skills, shows missing skills, and gives a learning roadmap.",
        },
        "resume": {
            "title": "Resume Analyzer",
            "path": "/resume",
            "info": "Analyzes resume text or PDF, predicts role, estimates ATS/resume score, extracts keywords, and suggests improvements.",
        },
        "internship": {
            "title": "Internship Match",
            "path": "/internship",
            "info": "Suggests an internship role based on domain, skills, and experience, then gives role-specific preparation advice.",
        },
        "assistant": {
            "title": "AI Assistant",
            "path": "/assistant",
            "info": "Answers focused questions about the website features and your saved module results. It should answer only the topic you ask.",
        },
        "analytics": {
            "title": "Institute Analytics",
            "path": "/analytics",
            "info": "Shows institute placement data such as companies, students, offers, salary bands, top packages, placement rate, and recruiters.",
        },
        "search": {
            "title": "Search",
            "path": "top bar",
            "info": "Use the top search box to quickly open Overview, Academic Risk, Placement, Skill & Career, Resume Analyzer, Internship, Assistant, or Analytics.",
        },
        "sign": {
            "title": "Sign in, Sign out, Create Account",
            "path": "/login",
            "info": "Create an account with name, Gmail/email, and password. Sign in saves a session token. Sign out removes the token and returns to login.",
        },
        "login": {
            "title": "Sign in, Sign out, Create Account",
            "path": "/login",
            "info": "Create an account with name, Gmail/email, and password. Sign in saves a session token. Sign out removes the token and returns to login.",
        },
    }

    placement_score = _safe_num(placement.get("placement_score"))
    resume_score = _safe_num(resume.get("resume_score"))
    predicted_gpa = _safe_num(performance.get("predicted_gpa"))
    risk_level = str(risk.get("risk_level") or "").lower()
    target_role = _first_present(
        career,
        ["recommended_role", "role", "career_path"],
        resume.get("predicted_role") or internship.get("recommended_role") or "your target role"
    )

    summary = _profile_summary(profile)
    prefix = "Focused answer for your question."
    if summary:
        prefix += "\n\nProfile snapshot:\n" + "\n".join(f"- {item}" for item in summary)

    help_text = (
        "I can help with:\n"
        "- Academic risk and GPA improvement\n"
        "- Placement readiness and interview preparation\n"
        "- Resume and ATS score improvement\n"
        "- Career roadmap and missing skills\n"
        "- Internship role selection\n\n"
        "Ask things like: 'How can I improve placement score?', 'Make a 7 day study plan', "
        "'Improve my resume', or 'Which skills should I learn next?'"
    )

    if not q:
        return help_text

    matched_feature = next((feature for key, feature in feature_guide.items() if key in q_lower), None)
    asking_about_feature = any(word in q_lower for word in [
        "feature", "page", "website", "site", "button", "search", "sign", "login",
        "register", "account", "overview", "analytics", "what is", "tell me",
        "about", "bare", "bata", "kya"
    ])
    if matched_feature and asking_about_feature:
        return (
            f"{matched_feature['title']}\n\n"
            f"{matched_feature['info']}\n\n"
            f"Where to open: {matched_feature['path']}"
        )

    if any(word in q_lower for word in ["all feature", "all features", "website features", "site features", "features list"]):
        return (
            "Website features:\n"
            "- Overview: combined student dashboard.\n"
            "- Academic Risk: predicts academic risk level.\n"
            "- Placement Score: checks placement readiness.\n"
            "- Skill & Career: recommends career path and missing skills.\n"
            "- Resume Analyzer: checks resume/PDF, ATS score, role, and keywords.\n"
            "- Internship Match: recommends internship role.\n"
            "- AI Assistant: answers focused questions about modules and saved results.\n"
            "- Institute Analytics: shows placement statistics.\n"
            "- Search: opens the matching feature page quickly.\n"
            "- Sign in/Create Account/Sign out: manages your account session."
        )

    if any(word in q_lower for word in ["help", "what can", "kaise use", "how to use"]):
        return help_text

    if any(word in q_lower for word in ["resume", "cv", "ats"]):
        level = "strong" if resume_score >= 75 else "average" if resume_score >= 50 else "needs work"
        return (
            f"{prefix}\n\nResume advice:\n"
            f"Your resume score looks {level}"
            f"{f' at {int(resume_score)}/100' if resume_score else ''}.\n\n"
            "Improve it with these steps:\n"
            f"1. Put a clear headline for {target_role} at the top.\n"
            "2. Add 3 to 5 project bullets with problem, tech stack, and measurable result.\n"
            "3. Add keywords from the job description in skills and project descriptions.\n"
            "4. Keep bullets action-first: built, improved, automated, analyzed, deployed.\n"
            "5. Remove generic lines and keep education, skills, projects, internships, and achievements easy to scan.\n\n"
            "Best next move: paste one job description, then compare your resume keywords against it."
        )

    if any(word in q_lower for word in ["placement", "interview", "company", "job", "package", "aptitude"]):
        if placement_score >= 75:
            status = "You are close to placement-ready."
        elif placement_score >= 50:
            status = "You are in the middle zone, so focused practice can improve your score quickly."
        elif placement_score > 0:
            status = "You need a basic preparation sprint before applying widely."
        else:
            status = "Run Placement Score once, then I can personalize this more."

        return (
            f"{prefix}\n\nPlacement plan:\n"
            f"{status}\n\n"
            "Do this for the next 14 days:\n"
            "1. DSA: 2 problems daily, one easy and one medium.\n"
            "2. Aptitude: 30 minutes daily on percentages, ratios, time-work, and probability.\n"
            "3. Communication: record one 2 minute project explanation every day.\n"
            "4. Projects: prepare STAR answers for your top 2 projects.\n"
            "5. Mock interview: do at least 2 technical and 1 HR mock per week.\n\n"
            "Focus order: aptitude basics, project explanation, DSA patterns, then company-specific questions."
        )

    if any(word in q_lower for word in ["gpa", "study", "academic", "risk", "attendance", "marks", "exam", "backlog"]):
        risk_note = ""
        if "high" in risk_level:
            risk_note = "Your risk level is high, so prioritize attendance, pending assignments, and internal marks first."
        elif "medium" in risk_level:
            risk_note = "Your risk is moderate, so consistency matters more than last-minute study."
        elif "low" in risk_level:
            risk_note = "Your academic risk is low, so maintain routine and push for higher GPA."
        else:
            risk_note = "Run Academic Risk and Student Performance once for more personal guidance."

        gpa_line = f" Current predicted GPA is about {predicted_gpa}." if predicted_gpa else ""
        return (
            f"{prefix}\n\nAcademic improvement plan:\n"
            f"{risk_note}{gpa_line}\n\n"
            "Weekly routine:\n"
            "1. Make a subject-wise backlog list and clear the smallest topic first.\n"
            "2. Study 90 minutes daily in 3 blocks of 30 minutes.\n"
            "3. Revise class notes the same day for 15 minutes.\n"
            "4. Finish assignments before test week, not during it.\n"
            "5. Track attendance and internal marks every week.\n\n"
            "Fastest GPA lever: improve internal marks and assignment completion because they compound across subjects."
        )

    if any(word in q_lower for word in ["career", "skill", "roadmap", "learn", "course", "path"]):
        missing = career.get("missing_skills") or []
        roadmap = career.get("roadmap") or []
        missing_text = ", ".join(missing[:5]) if missing else "DSA, SQL, projects, communication, and role-specific tools"
        roadmap_text = "\n".join(f"{i + 1}. {step}" for i, step in enumerate(roadmap[:4]))
        if not roadmap_text:
            roadmap_text = (
                "1. Learn fundamentals for the target role.\n"
                "2. Build one guided project.\n"
                "3. Build one original project.\n"
                "4. Prepare resume, GitHub, and interview stories."
            )

        return (
            f"{prefix}\n\nCareer roadmap for {target_role}:\n"
            f"Missing or important skills: {missing_text}.\n\n"
            f"{roadmap_text}\n\n"
            "Best next move: choose one role, one project, and one skill for this week. Avoid learning 5 things at once."
        )

    if any(word in q_lower for word in ["internship", "intern", "training"]):
        role = internship.get("recommended_role") or "Full Stack Intern"
        return (
            f"{prefix}\n\nInternship plan:\n"
            f"Recommended target: {role}.\n\n"
            "Application checklist:\n"
            "1. Make one resume version for this internship role.\n"
            "2. Add 2 role-matching projects with GitHub links.\n"
            "3. Prepare a 30 second introduction and a 2 minute project explanation.\n"
            "4. Apply to 5 internships daily for 10 days.\n"
            "5. Track company, role, date, status, and follow-up.\n\n"
            "Best next move: build or polish one project that directly matches this role."
        )

    return (
        f"{prefix}\n\n"
        "My recommendation:\n"
        "1. Run all modules once: Academic Risk, Placement Score, Skill & Career, Resume Analyzer, and Internship Match.\n"
        "2. Fix the weakest score first because that gives the fastest improvement.\n"
        "3. Keep one weekly target: one skill, one project improvement, one mock interview, one resume update.\n\n"
        "You can ask me a more specific question like 'make my placement plan', 'improve resume', "
        "'study plan for exams', or 'career roadmap for data analyst'."
    )


@app.route("/api/assistant/query", methods=["POST"])
def assistant_query():
    data = request.get_json() or {}
    query = data.get("query", "")
    profile = data.get("profile", {})

    return jsonify({
        "response": _build_assistant_answer(query, profile)
    })
# =========================
# Placement Dashboard Data
# =========================
@app.route("/api/placement-dashboard", methods=["POST"])
def placement_dashboard():
    data = request.get_json() or {}

    try:
        skills = int(data.get("skills", 5))
        projects = int(data.get("projects", 3))
        aptitude = int(data.get("aptitude", 60))
        communication = int(data.get("communication", 60))
        cgpa = float(data.get("cgpa", 7))

        placement_score = min(100, round(
            (skills * 8) +
            (projects * 10) +
            (aptitude * 0.25) +
            (communication * 0.2) +
            (cgpa * 5)
        ))

        if placement_score >= 75:
            readiness_level = "High Readiness"
            suggestion = "You are close to placement-ready. Improve communication and advanced project depth."
        elif placement_score >= 50:
            readiness_level = "Medium Readiness"
            suggestion = "Improve aptitude, communication, and project quality for better placement chances."
        else:
            readiness_level = "Low Readiness"
            suggestion = "Strengthen DSA, aptitude, projects, and communication fundamentals."

        technical_skills = min(100, skills * 10)
        projects_portfolio = min(100, projects * 10)
        coding_proficiency = min(100, skills * 10)
        companies_eligible = max(5, int(placement_score / 3))
        improvement = max(2, 100 - placement_score)

        return jsonify({
            "placement_score": placement_score,
            "readiness_level": readiness_level,
            "improvement": improvement,
            "companies_eligible": companies_eligible,
            "technical_skills": technical_skills,
            "communication": communication,
            "projects_portfolio": projects_portfolio,
            "aptitude_reasoning": aptitude,
            "coding_proficiency": coding_proficiency,
            "suggestion": suggestion,
            "input_used": {
                "skills": skills,
                "projects": projects,
                "aptitude": aptitude,
                "communication": communication,
                "cgpa": cgpa
            }
        })

    except Exception as e:
        return jsonify({
            "error": "Placement dashboard failed",
            "details": str(e)
        }), 500


# =========================
# Institutional Analytics Data
# =========================
@app.route("/api/institutional-analytics", methods=["GET"])
def institutional_analytics():
    return jsonify({
        "companies": 370,
        "students": 1545,
        "offers": 2430,
        "highest_package_lpa": 48.89,
        "average_package_lpa": 6.51,
        "placement_rate": 91.53,

        "salary_bands": [
            {"band": ">9 LPA", "companies": 55, "offers": 233},
            {"band": "6-9 LPA", "companies": 82, "offers": 480},
            {"band": "4-6 LPA", "companies": 192, "offers": 1657}
        ],

        "ctc_matrix": [
            {"group": "Top 100 Students", "avg_ctc_lpa": 17.35},
            {"group": "Top 200 Students", "avg_ctc_lpa": 13.13},
            {"group": "Top 300 Students", "avg_ctc_lpa": 11.06},
            {"group": "Top 500 Students", "avg_ctc_lpa": 8.95}
        ],

        "ctc_terminal": [
            {"package_lpa": 48.89, "students": 9},
            {"package_lpa": 32.57, "students": 3},
            {"package_lpa": 23.00, "students": 8},
            {"package_lpa": 18.00, "students": 28},
            {"package_lpa": 14.00, "students": 27}
        ],

        "top_recruiters": [
            "Capgemini", "Cognizant", "Accenture", "Infosys", "TCS", "Wipro",
            "HCL", "Tech Mahindra", "Amazon", "Walmart", "American Express",
            "Cisco", "Bosch", "Airbus", "Samsung"
        ]
    })

if __name__ == "__main__":
    app.run(debug=True,port=5000)
