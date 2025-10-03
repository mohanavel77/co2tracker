
import os
import sqlite3
from datetime import datetime, date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, g, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

# --- App setup ---
def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    app.config["DATABASE"] = os.path.join(app.instance_path, "green_energy.db")

    # Ensure the instance folder exists
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    init_db(app)
    seed_data(app)

    # --- auth helpers ---
    def login_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if "user_id" not in session:
                return redirect(url_for("login", next=request.path))
            return view(**kwargs)
        return wrapped_view

    @app.before_request
    def load_logged_in_user():
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            con = get_db(app)
            g.user = con.execute("SELECT id, username, email, points FROM users WHERE id = ?", (user_id,)).fetchone()

    # --- Routes ---
    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/calculator")
    def calculator():
        return render_template("calculator.html")

    @app.route("/tips")
    def tips():
        return render_template("tips.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form["username"].strip()
            email = request.form["email"].strip().lower()
            password = request.form["password"]

            if not username or not email or not password:
                flash("All fields are required.", "error")
                return redirect(url_for("register"))

            con = get_db(app)
            exists = con.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if exists:
                flash("Email already registered. Please login.", "error")
                return redirect(url_for("login"))

            con.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password)),
            )
            con.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form["email"].strip().lower()
            password = request.form["password"]
            con = get_db(app)
            user = con.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                flash("Welcome back!", "success")
                next_url = request.args.get("next") or url_for("dashboard")
                return redirect(next_url)
            flash("Invalid email or password.", "error")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        con = get_db(app)
        # Recent footprint
        logs = con.execute(
            "SELECT * FROM footprint_logs WHERE user_id = ? ORDER BY date DESC LIMIT 7",
            (g.user["id"],)
        ).fetchall()
        # Summaries
        total_points = con.execute("SELECT points FROM users WHERE id = ?", (g.user["id"],)).fetchone()["points"]
        completed = con.execute(
            "SELECT COUNT(*) AS c FROM user_challenges WHERE user_id = ?",
            (g.user["id"],)
        ).fetchone()["c"]
        return render_template("dashboard.html", logs=logs, total_points=total_points, completed=completed)

    # ---- Footprint ----
    @app.route("/footprint", methods=["GET", "POST"])
    @login_required
    def footprint():
        con = get_db(app)
        if request.method == "POST":
            electricity_kwh = float(request.form.get("electricity_kwh", 0) or 0)
            travel_km = float(request.form.get("travel_km", 0) or 0)
            gas_kg = float(request.form.get("gas_kg", 0) or 0)
            water_l = float(request.form.get("water_l", 0) or 0)
            # Emission factors (rough, illustrative)
            co2_kg = electricity_kwh * 0.82 + travel_km * 0.12 + gas_kg * 2.75 + water_l * 0.0003

            con.execute(
                "INSERT INTO footprint_logs (user_id, date, electricity_kwh, travel_km, gas_kg, water_l, co2_kg) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (g.user["id"], date.today().isoformat(), electricity_kwh, travel_km, gas_kg, water_l, co2_kg),
            )
            con.commit()
            flash("Footprint entry saved.", "success")
            return redirect(url_for("footprint"))

        logs = con.execute(
            "SELECT * FROM footprint_logs WHERE user_id = ? ORDER BY date DESC LIMIT 30",
            (g.user["id"],)
        ).fetchall()
        return render_template("footprint.html", logs=logs)

    @app.route("/challenges")
    @login_required
    def challenges():
        con = get_db(app)
        all_challenges = con.execute(
            """
            SELECT c.id, c.title, c.description, c.points,
                   CASE WHEN uc.id IS NOT NULL THEN 1 ELSE 0 END AS completed
            FROM challenges c
            LEFT JOIN user_challenges uc
              ON uc.challenge_id = c.id AND uc.user_id = ?
            ORDER BY completed ASC, c.points DESC
            """,
            (g.user["id"],)
        ).fetchall()
        return render_template("challenges.html", challenges=all_challenges)

    @app.route("/complete_challenge/<int:challenge_id>", methods=["POST"])
    @login_required
    def complete_challenge(challenge_id):
        con = get_db(app)
        already = con.execute(
            "SELECT id FROM user_challenges WHERE user_id = ? AND challenge_id = ?",
            (g.user["id"], challenge_id),
        ).fetchone()
        if already:
            flash("Challenge already completed.", "info")
            return redirect(url_for("challenges"))
        con.execute(
            "INSERT INTO user_challenges (user_id, challenge_id, completed_at) VALUES (?, ?, ?)",
            (g.user["id"], challenge_id, datetime.utcnow().isoformat()),
        )
        points = con.execute("SELECT points FROM challenges WHERE id = ?", (challenge_id,)).fetchone()["points"]
        con.execute("UPDATE users SET points = points + ? WHERE id = ?", (points, g.user["id"]))
        con.commit()
        flash("Great job! Challenge completed and points awarded.", "success")
        return redirect(url_for("challenges"))

    @app.route("/leaderboard")
    def leaderboard():
        con = get_db(app)
        top = con.execute(
            "SELECT username, points FROM users ORDER BY points DESC, username ASC LIMIT 25"
        ).fetchall()
        return render_template("leaderboard.html", top=top)

    # --- API for charts ---
    @app.route("/api/footprint")
    @login_required
    def api_footprint():
        con = get_db(app)
        rows = con.execute(
            "SELECT date, co2_kg FROM footprint_logs WHERE user_id = ? ORDER BY date ASC",
            (g.user["id"],),
        ).fetchall()
        return jsonify([{"date": r["date"], "co2_kg": r["co2_kg"]} for r in rows])

    return app


# --- DB helpers ---
def get_db(app):
    if "db" not in g:
        g.db = sqlite3.connect(
            app.config["DATABASE"], detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db(app):
    with app.app_context():
        con = get_db(app)
        # Create tables
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                points INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS footprint_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                electricity_kwh REAL NOT NULL DEFAULT 0,
                travel_km REAL NOT NULL DEFAULT 0,
                gas_kg REAL NOT NULL DEFAULT 0,
                water_l REAL NOT NULL DEFAULT 0,
                co2_kg REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS challenges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                points INTEGER NOT NULL DEFAULT 10,
                category TEXT
            );

            CREATE TABLE IF NOT EXISTS user_challenges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                challenge_id INTEGER NOT NULL,
                completed_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (challenge_id) REFERENCES challenges(id),
                UNIQUE(user_id, challenge_id)
            );
            """
        )
        con.commit()

def seed_data(app):
    with app.app_context():
        con = get_db(app)
        existing = con.execute("SELECT COUNT(*) AS c FROM challenges").fetchone()["c"]
        if existing == 0:
            items = [
                ("Unplug idle chargers", "Reduce phantom load by unplugging chargers when not in use.", 10, "Home"),
                ("Use LED bulbs", "Replace 3 incandescent bulbs with LEDs.", 20, "Home"),
                ("Public transport day", "Avoid personal motorbike/car for one day.", 25, "Travel"),
                ("Cold-water laundry", "Wash clothes in cold water this week.", 15, "Home"),
                ("Meat-free Monday", "Try a vegetarian day.", 10, "Diet"),
                ("Plant a tree", "Plant or sponsor a sapling.", 30, "Community"),
                ("Carry a bottle", "Avoid buying plastic water for a week.", 10, "Waste"),
                ("Solar potential check", "Use an online tool to check your rooftop solar potential.", 15, "Learning"),
            ]
            con.executemany(
                "INSERT INTO challenges (title, description, points, category) VALUES (?, ?, ?, ?)",
                items
            )
            con.commit()

# Entry
if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
