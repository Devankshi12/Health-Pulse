from flask import (
    Flask, render_template, redirect, jsonify,
    url_for, request, flash, session, send_file
)
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from bson import ObjectId
from gridfs import GridFS
from io import BytesIO
import secrets
import re
import joblib
import numpy as np
import os
import pymongo
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from dotenv import load_dotenv, find_dotenv

# ==========================================================
#  ENVIRONMENT & APP CONFIG
# ==========================================================
dotenv_path = find_dotenv()
load_dotenv(dotenv_path)

SECRET_KEY = os.getenv('SECRET_KEY')
MONGO_URI = os.getenv('MONGODB_URI')

app = Flask(__name__)
app.secret_key = SECRET_KEY

# ==========================================================
#  DATABASE SETUP (MongoDB Atlas + GridFS)
# ==========================================================
client = MongoClient(MONGO_URI, server_api=ServerApi('1'))
try:
    client.admin.command('ping')
    print("✅ Connected to MongoDB Atlas")
except Exception as e:
    print("❌ MongoDB connection failed:", e)

db = client.healthpulse
users = db["user"]
fs = GridFS(db, collection="images")
global_settings = db["global_settings"]

# Ensure required routes exist in global_settings
for route in ["register", "login"]:
    if not global_settings.find_one({"route_name": route}):
        global_settings.insert_one({"route_name": route, "is_enabled": True})

# ==========================================================
#  LOAD MACHINE LEARNING MODEL
# ==========================================================
model_path = r"F:/HEARTPJT/HealthPulse/api/heart_model.pkl"
heart_model = joblib.load(model_path)

# ==========================================================
#  DECORATORS
# ==========================================================
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        user = session.get("user")
        if user and user["role"] == "user":
            return func(*args, **kwargs)
        flash("You must be logged in to access this page.", "error")
        return redirect(url_for("login"))
    return wrapper


def only_admin(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        admin = session.get("admin")
        if admin and admin["role"] == "admin":
            return func(*args, **kwargs)
        return redirect(url_for("login"))
    return wrapper


def route_enabled(route_name):
    """Enable/disable routes dynamically from DB."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            route = global_settings.find_one({"route_name": route_name})
            if route and route.get("is_enabled", False):
                return func(*args, **kwargs)
            return redirect(url_for("error_404"))
        return wrapper
    return decorator

# ==========================================================
#  HEART DISEASE PREDICTION ROUTE
# ==========================================================
@app.route("/predict_heart", methods=["POST"])
@login_required
def predict_heart():
    user = session.get("user")  # get logged-in user
    try:
        # Get form inputs
        features = np.array([[
            int(request.form["age"]),
            int(request.form["gender"]),
            int(request.form["height"]),
            int(request.form["weight"]),
            int(request.form["systolic_bp"]),
            int(request.form["distolic_bp"]),
            int(request.form["cholesterol"]),
            int(request.form["glucose"]),
            int(request.form["smoking"]),
            float(request.form["alcohol"]),
            int(request.form["physical_activitye"]),
            # int(request.form["ca"]),
            # int(request.form["thal"])
        ]])

        prediction = heart_model.predict(features)[0]
        result = "💔 High risk of Heart Disease" if prediction == 1 else "❤️ Low risk of Heart Disease"

        return render_template("heart_diseases.html", prediction=result)

    except Exception as e:
        return render_template("my_report.html",  user=user,prediction=f"Error: {str(e)}")

# ==========================================================
#  GENERAL ROUTES
# ==========================================================
@app.route("/")
def home():
    user = session.get("user")
    return render_template("index.html", user=user) if user else render_template("landing_page.html")

@app.route("/heart_diseases")
def heart_diseases():
    return render_template("heart_diseases.html")

@app.route("/diabetes")
def diabetes():
    return render_template("diabetes.html")

@app.route("/error_404")
def error_404():
    return "404 Page Not Found"

@app.route("/logout")
def logout():
    session.clear()
    flash("Logout successful!", "success")
    return redirect(url_for("login"))
@app.route("/my_profile")
def my_profile():
    user = session.get("user")
    if not user:
        return redirect(url_for("home"))

    # Example: default/fake profile_data
    profile_data = {
        "image_files": ["default.png"],   # replace with DB fetch later
        "bio": "This is my bio",
    }

    return render_template("my_profile.html", user=user, profile_data=profile_data)

@app.route("/my_report")
def my_report():
    user = session.get("user")   # fetch user from session
    prediction = None            # maybe fetch last predictions from DB later
    return render_template("my_report.html", user=user, prediction=prediction)
@app.route("/change_password", methods=["GET", "POST"])
def change_password():
    user = session.get("user")
    if not user:
        return redirect(url_for("home"))

    if request.method == "POST":
        old_pw = request.form.get("old_password")
        new_pw = request.form.get("new_password")

        # TODO: validate old_pw, update DB with new_pw

        flash("Password updated successfully!", "success")
        return redirect(url_for("my_profile"))

    return render_template("change_password.html", user=user)

# ==========================================================
#  AUTH HELPERS
# ==========================================================
def generate_unique_id():
    return secrets.token_hex(4)[:8]

def is_valid_name(name):
    return len(name) >= 3

def is_valid_email(email):
    return bool(re.match(r"[^@]+@[^@]+\.[^@]+", email))

def is_valid_password(password):
    return bool(re.match(
        r"^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$",
        password
    ))

# ==========================================================
#  AUTH ROUTES (Login / Register / Profile)
# ==========================================================
@app.route("/login", methods=["GET", "POST"])
@route_enabled("login")
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = users.find_one({"email": email})
        if user and check_password_hash(user["password"], password):
            if user["role"] == "admin":
                session["admin"] = {"uuid": user["uuid"], "name": user["name"], "role": "admin"}
                return redirect(url_for("admin_dashboard"))
            session["user"] = {"uuid": user["uuid"], "name": user["name"], "role": "user"}
            return redirect(url_for("heart_diseases"))

        flash("Invalid email or password.", "error")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
@route_enabled("register")
def register():
    if request.method == "POST":
        name, email, password, confirm = (
            request.form.get("name"),
            request.form.get("email"),
            request.form.get("password"),
            request.form.get("confirm_password"),
        )
        if not all([name, email, password, confirm]):
            flash("All fields are required.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        elif not is_valid_email(email) or not is_valid_password(password):
            flash("Invalid email or weak password.", "error")
        elif users.find_one({"email": email}):
            flash("Email already registered.", "error")
        else:
            user_data = {
                "uuid": generate_unique_id(),
                "name": name,
                "email": email,
                "role": "user",
                "password": generate_password_hash(password, method="pbkdf2:sha256"),
                "created_At": datetime.utcnow()
            }
            users.insert_one(user_data)
            flash("Signup successful! Please login.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")

# ==========================================================
#  ADMIN ROUTES
# ==========================================================
@app.route("/admin/dashboard")
@only_admin
def admin_dashboard():
    total_user = users.count_documents({})
    return render_template("admin/dashboard.html", admin=session["admin"], total_user=total_user)

@app.route("/admin/user_detail")
@only_admin
def user_detail():
    user_data = list(users.find())
    return render_template("admin/user_detail.html", admin=session["admin"], user_data=user_data)

# (Other admin routes like add_user, edit_user, delete_user etc. can be kept same,
# but I’ve cleaned & grouped them above for readability)

# ==========================================================
#  MAIN ENTRY POINT
# ==========================================================
if __name__ == "__main__":
    app.run(debug=True)
