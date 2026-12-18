"""
run.py
------
Flask Application Entry Point
Implements Authentication Routes (Login, Register, Logout) and Protected Predict Route.
"""

import os
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "bca_football_match_prediction_secret_key_2026"

# In-memory user store for UI prototyping (will be backed by MySQL in Phase 10)
PROTOTYPE_USERS = {
    "admin": {"fullname": "System Admin", "password": "password123", "email": "admin@example.com"},
    "ronish": {"fullname": "Ronish Shrestha", "password": "password123", "email": "ronish@example.com"},
}


def get_laliga_teams():
    """Extracts unique list of La Liga teams from cleaned dataset."""
    dataset_path = os.path.join(os.path.dirname(__file__), "dataset", "cleaned_matches.csv")
    if os.path.exists(dataset_path):
        df = pd.read_csv(dataset_path)
        return sorted(df["HomeTeam"].dropna().unique().tolist())
    return [
        "Alaves", "Almeria", "Ath Bilbao", "Ath Madrid", "Barcelona", "Betis",
        "Cadiz", "Celta", "Getafe", "Girona", "Mallorca", "Osasuna",
        "Rayo Vallecano", "Real Madrid", "Sevilla", "Sociedad", "Valencia", "Villarreal"
    ]


@app.route("/")
def home():
    """Public Landing Page introducing the project, stats, and architecture."""
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """User Login Page."""
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        user = PROTOTYPE_USERS.get(username)
        if user and user["password"] == password:
            session["user_id"] = username
            session["username"] = user["fullname"]
            # After logging in, redirect to prediction interface
            return redirect(url_for("predict"))
        else:
            error = "Invalid username or password. (Hint: Try 'admin' or 'ronish' with password 'password123')"

    return render_template("login.html", error=error)


@app.route("/register", methods=["GET", "POST"])
def register():
    """User Registration Page."""
    error = None
    if request.method == "POST":
        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip().lower()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if password != confirm_password:
            error = "Passwords do not match. Please verify and try again."
        elif username in PROTOTYPE_USERS:
            error = f"Username '{username}' is already taken. Please choose another."
        else:
            # Register new user into prototype dictionary
            PROTOTYPE_USERS[username] = {
                "fullname": fullname,
                "password": password,
                "email": email
            }
            # Automatically sign in and redirect
            session["user_id"] = username
            session["username"] = fullname
            return redirect(url_for("predict"))

    return render_template("register.html", error=error)


@app.route("/logout")
def logout():
    """Clears user session and logs out."""
    session.clear()
    return redirect(url_for("home"))


@app.route("/predict", methods=["GET", "POST"])
def predict():
    """
    Match Prediction Interface.
    RESTRICTED: User must be signed in to access this page!
    """
    if "user_id" not in session:
        return redirect(url_for("login"))

    teams = get_laliga_teams()
    prediction = None
    selected_home = None
    selected_away = None

    if request.method == "POST":
        selected_home = request.form.get("home_team")
        selected_away = request.form.get("away_team")

        # Prototype prediction result (will be connected to trained ML model in Phase 9)
        prediction = {
            "outcome_label": "Home Win",
            "banner_class": "home-win",
            "highest_prob": 52.8,
            "home_win_pct": 52.8,
            "draw_pct": 26.4,
            "away_win_pct": 20.8,
        }

    return render_template(
        "predict.html",
        teams=teams,
        prediction=prediction,
        selected_home=selected_home,
        selected_away=selected_away
    )


if __name__ == "__main__":
    print("=" * 60)
    print("Football Prediction System Web Server running...")
    print("Landing page: http://127.0.0.1:5000")
    print("Login page:   http://127.0.0.1:5000/login")
    print("=" * 60)
    app.run(debug=True, port=5000)
