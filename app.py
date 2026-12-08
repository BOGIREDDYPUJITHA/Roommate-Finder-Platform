
import os
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import click
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "roommate-match-local-development-key")
app.config["DATABASE"] = os.path.join(app.root_path, "database.db")
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
app.permanent_session_lifetime = timedelta(days=30)
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

AVATARS = [
    "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=320&q=80",
    "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=320&q=80",
    "https://images.unsplash.com/photo-1531123897727-8f129e1688ce?auto=format&fit=crop&w=320&q=80",
    "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=320&q=80",
    "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=320&q=80",
    "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=320&q=80",
]
AVATARS_BY_GENDER = {
    "Male": [AVATARS[1], AVATARS[3], AVATARS[5]],
    "Female": [AVATARS[0], AVATARS[2], AVATARS[4]],
}

DEMO_GENDERS = [
    "Male", "Female", "Male", "Female", "Male", "Female", "Male", "Female", "Male", "Female",
    "Male", "Female", "Male", "Female", "Male", "Female", "Male", "Female", "Male", "Female",
    "Male", "Female", "Male", "Female", "Male", "Female", "Male", "Female", "Male", "Female",
]

DEMO_MEMBERS = [
    ("Aarav Mehta", "Bengaluru", "Product designer", 18000, "Vegetarian", "Early bird", "Non-smoker", "Tidy"),
    ("Maya Iyer", "Hyderabad", "Graduate student", 12000, "Vegetarian", "Night owl", "Non-smoker", "Very tidy"),
    ("Kabir Shah", "Pune", "Software engineer", 22000, "Anything", "Early bird", "Non-smoker", "Tidy"),
    ("Anika Rao", "Chennai", "Architect", 16000, "Vegetarian", "Early bird", "Non-smoker", "Tidy"),
    ("Ishaan Kapoor", "Mumbai", "Finance analyst", 25000, "Anything", "Night owl", "Non-smoker", "Relaxed"),
    ("Riya Nair", "Kochi", "UX researcher", 14000, "Vegetarian", "Early bird", "Non-smoker", "Very tidy"),
    ("Dev Patel", "Ahmedabad", "Doctor", 15000, "Anything", "Early bird", "Non-smoker", "Tidy"),
    ("Sana Khan", "Delhi", "Journalist", 20000, "Vegetarian", "Night owl", "Non-smoker", "Tidy"),
    ("Arjun Das", "Kolkata", "Postgraduate student", 10000, "Anything", "Night owl", "Non-smoker", "Relaxed"),
    ("Nisha Reddy", "Hyderabad", "Data analyst", 17000, "Vegetarian", "Early bird", "Non-smoker", "Very tidy"),
    ("Vihaan Joshi", "Jaipur", "Photographer", 13000, "Anything", "Night owl", "Social smoker", "Relaxed"),
    ("Tara Menon", "Bengaluru", "Marketing manager", 24000, "Vegetarian", "Early bird", "Non-smoker", "Tidy"),
    ("Neil Fernandes", "Goa", "Chef", 18000, "Anything", "Night owl", "Non-smoker", "Tidy"),
    ("Meera Kulkarni", "Pune", "Research fellow", 14000, "Vegetarian", "Early bird", "Non-smoker", "Very tidy"),
    ("Rehan Siddiqui", "Lucknow", "Civil engineer", 16000, "Anything", "Early bird", "Non-smoker", "Relaxed"),
    ("Ira Bose", "Kolkata", "Illustrator", 11000, "Vegetarian", "Night owl", "Non-smoker", "Tidy"),
    ("Aditya Sen", "Delhi", "Consultant", 26000, "Anything", "Early bird", "Non-smoker", "Tidy"),
    ("Zoya Mirza", "Mumbai", "Film student", 19000, "Vegetarian", "Night owl", "Non-smoker", "Very tidy"),
    ("Karan Bhat", "Mysuru", "Teacher", 10000, "Anything", "Early bird", "Non-smoker", "Tidy"),
    ("Diya George", "Kochi", "Nurse", 12000, "Vegetarian", "Early bird", "Non-smoker", "Tidy"),
    ("Rohan Sethi", "Chandigarh", "Product manager", 21000, "Anything", "Night owl", "Non-smoker", "Relaxed"),
    ("Aisha Thomas", "Chennai", "Law student", 13000, "Vegetarian", "Night owl", "Non-smoker", "Very tidy"),
    ("Siddharth Rao", "Visakhapatnam", "Marine biologist", 15000, "Anything", "Early bird", "Non-smoker", "Tidy"),
    ("Leela Krishnan", "Bengaluru", "Entrepreneur", 28000, "Vegetarian", "Early bird", "Non-smoker", "Tidy"),
    ("Omar Ali", "Hyderabad", "Cloud engineer", 20000, "Anything", "Night owl", "Non-smoker", "Relaxed"),
    ("Pia D'Souza", "Pune", "Content strategist", 17000, "Vegetarian", "Night owl", "Non-smoker", "Tidy"),
    ("Manav Arora", "Delhi", "Medical resident", 18000, "Anything", "Early bird", "Non-smoker", "Very tidy"),
    ("Sia Chatterjee", "Kolkata", "Economics student", 9000, "Vegetarian", "Early bird", "Non-smoker", "Tidy"),
    ("Yash Verma", "Jaipur", "Game developer", 14000, "Anything", "Night owl", "Non-smoker", "Relaxed"),
    ("Esha Pillai", "Thiruvananthapuram", "Civil servant", 13000, "Vegetarian", "Early bird", "Non-smoker", "Tidy"),
]

DEMO_PROPERTIES = [
    ("Sunlit two-bedroom near Indiranagar", "Bengaluru", "Karnataka", 18000, 2, 1, "photo-1600210492486-724fe5c67fb0"),
    ("Quiet room in a leafy shared home", "Hyderabad", "Telangana", 11500, 3, 1, "photo-1600607687939-ce8a6c25118c"),
    ("Design-led flat by Koregaon Park", "Pune", "Maharashtra", 16500, 2, 1, "photo-1600566753086-00f18fb6b3ea"),
    ("Bright room close to the metro", "Chennai", "Tamil Nadu", 10000, 3, 2, "photo-1600607687920-4e2a09cf159d"),
    ("Calm apartment with a balcony", "Mumbai", "Maharashtra", 26000, 2, 1, "photo-1600210491369-e753d80a41f3"),
    ("Furnished room in a creative house", "Kochi", "Kerala", 9500, 3, 1, "photo-1600607687939-ce8a6c25118c"),
    ("Modern share near the university", "Delhi", "Delhi", 14500, 4, 2, "photo-1600566753190-17f0baa2a6c3"),
    ("Relaxed home in a walkable district", "Kolkata", "West Bengal", 9000, 3, 1, "photo-1600607687920-4e2a09cf159d"),
    ("Minimal studio with shared lounge", "Ahmedabad", "Gujarat", 12000, 2, 1, "photo-1600210492486-724fe5c67fb0"),
    ("Sunny flat near the old city", "Jaipur", "Rajasthan", 10500, 3, 1, "photo-1600566753086-00f18fb6b3ea"),
    ("Garden-side room in a quiet home", "Mysuru", "Karnataka", 8000, 3, 1, "photo-1600607687939-ce8a6c25118c"),
    ("Shared apartment near the coast", "Goa", "Goa", 17000, 2, 1, "photo-1600210491369-e753d80a41f3"),
    ("Comfortable room by the tech park", "Visakhapatnam", "Andhra Pradesh", 11000, 3, 1, "photo-1600566753190-17f0baa2a6c3"),
    ("Newly renovated flat near campus", "Chandigarh", "Chandigarh", 13500, 3, 2, "photo-1600607687920-4e2a09cf159d"),
    ("Warm shared home near the station", "Lucknow", "Uttar Pradesh", 8500, 4, 2, "photo-1600210492486-724fe5c67fb0"),
]


def get_db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            phone TEXT,
            last_seen TEXT
        );
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            age INTEGER,
            gender TEXT,
            occupation TEXT,
            city TEXT,
            monthly_budget INTEGER,
            food_preference TEXT,
            sleeping_schedule TEXT,
            smoking_preference TEXT,
            cleanliness_preference TEXT,
            work_from_home INTEGER DEFAULT 0,
            preferred_location TEXT,
            bio TEXT,
            health_notes TEXT,
            religion TEXT,
            preferred_gender TEXT DEFAULT 'Any',
            move_in_date TEXT,
            avatar_url TEXT,
            is_demo INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            monthly_rent INTEGER NOT NULL,
            bedrooms INTEGER NOT NULL,
            available_rooms INTEGER NOT NULL,
            image_url TEXT NOT NULL,
            description TEXT,
            locality TEXT NOT NULL DEFAULT '',
            deposit INTEGER NOT NULL DEFAULT 0,
            amenities TEXT NOT NULL DEFAULT '',
            furnished TEXT NOT NULL DEFAULT 'Furnished',
            gender_preference TEXT NOT NULL DEFAULT 'Any',
            food_preference TEXT NOT NULL DEFAULT 'Any',
            room_type TEXT NOT NULL DEFAULT 'Private',
            available_from TEXT,
            status TEXT NOT NULL DEFAULT 'available',
            approval_status TEXT NOT NULL DEFAULT 'approved',
            owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            is_demo INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS property_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER NOT NULL,
            image_url TEXT NOT NULL,
            FOREIGN KEY (property_id) REFERENCES properties(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_type TEXT NOT NULL,
            item_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (user_id, item_type, item_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            matched_user_id INTEGER NOT NULL,
            compatibility_score REAL NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (user_id, matched_user_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (matched_user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            recipient_id INTEGER NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            read_at TEXT,
            FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            author_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
            body TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (subject_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporter_id INTEGER NOT NULL,
            reported_user_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            details TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (reported_user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)

    schema_updates = {
        "users": {"phone": "TEXT", "last_seen": "TEXT"},
        "profiles": {
            "health_notes": "TEXT", "religion": "TEXT",
            "preferred_gender": "TEXT DEFAULT 'Any'", "move_in_date": "TEXT",
        },
        "properties": {
            "locality": "TEXT NOT NULL DEFAULT ''", "deposit": "INTEGER NOT NULL DEFAULT 0",
            "amenities": "TEXT NOT NULL DEFAULT ''", "furnished": "TEXT NOT NULL DEFAULT 'Furnished'",
            "gender_preference": "TEXT NOT NULL DEFAULT 'Any'",
            "food_preference": "TEXT NOT NULL DEFAULT 'Any'", "room_type": "TEXT NOT NULL DEFAULT 'Private'",
            "available_from": "TEXT", "status": "TEXT NOT NULL DEFAULT 'available'",
            "approval_status": "TEXT NOT NULL DEFAULT 'approved'", "owner_id": "INTEGER REFERENCES users(id) ON DELETE SET NULL",
        },
        "messages": {"read_at": "TEXT"},
    }
    for table, columns in schema_updates.items():
        existing_columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        for column, definition in columns.items():
            if column not in existing_columns:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    conn.execute("""
        INSERT OR IGNORE INTO profiles (user_id, city, preferred_location, is_demo)
        SELECT id, '', '', 0 FROM users
        WHERE role IN ('student', 'professional', 'owner')
    """)

    for index, member in enumerate(DEMO_MEMBERS):
        name, city, occupation, budget, food, sleep, smoking, cleanliness = member
        email = f"member{index + 1:02d}@roommate-match.demo"
        user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if user is None:
            cursor = conn.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, generate_password_hash(secrets.token_urlsafe(32)), "member"),
            )
            user_id = cursor.lastrowid
        else:
            user_id = user["id"]
        conn.execute("""
            INSERT OR IGNORE INTO profiles (
                user_id, age, gender, occupation, city, monthly_budget,
                food_preference, sleeping_schedule, smoking_preference,
                cleanliness_preference, work_from_home, preferred_location,
                bio, avatar_url, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            user_id, 22 + index % 12, DEMO_GENDERS[index], occupation, city, budget,
            food, sleep, smoking, cleanliness, index % 2, city,
            f"{occupation} in {city}. Looking for a considerate, easy-going flatmate.",
            AVATARS_BY_GENDER[DEMO_GENDERS[index]][index // 2 % 3],
        ))
        conn.execute(
            "UPDATE profiles SET gender = ?, avatar_url = ? WHERE user_id = ? AND is_demo = 1",
            (DEMO_GENDERS[index], AVATARS_BY_GENDER[DEMO_GENDERS[index]][index // 2 % 3], user_id),
        )

    property_count = conn.execute(
        "SELECT COUNT(*) FROM properties WHERE is_demo = 1"
    ).fetchone()[0]
    if property_count < len(DEMO_PROPERTIES):
        conn.execute("DELETE FROM properties WHERE is_demo = 1")
        for title, city, state, rent, bedrooms, available, image_id in DEMO_PROPERTIES:
            image_url = f"https://images.unsplash.com/{image_id}?auto=format&fit=crop&w=900&q=82"
            conn.execute("""
                INSERT INTO properties (
                    title, city, state, monthly_rent, bedrooms,
                    available_rooms, image_url, description, is_demo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                title, city, state, rent, bedrooms, available, image_url,
                "A furnished shared home with a welcoming common area and practical access to local transit.",
            ))

    conn.execute("""
        UPDATE properties SET
            locality = CASE WHEN locality = '' THEN city ELSE locality END,
            deposit = CASE WHEN deposit = 0 THEN monthly_rent ELSE deposit END,
            amenities = CASE WHEN amenities = '' THEN 'Wi-Fi, Kitchen, Laundry' ELSE amenities END,
            furnished = 'Furnished',
            gender_preference = 'Any',
            food_preference = 'Any',
            room_type = 'Private',
            available_from = COALESCE(available_from, date('now')),
            status = 'available',
            approval_status = 'approved'
        WHERE is_demo = 1
    """)

    conn.commit()
    conn.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped_view


def role_required(*roles):
    def decorate(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login", next=request.path))
            conn = get_db()
            user = conn.execute("SELECT role FROM users WHERE id = ?", (session["user_id"],)).fetchone()
            conn.close()
            if not user or user["role"] not in roles:
                flash("You do not have permission to access that page.", "error")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return wrapped_view
    return decorate


def get_profile(user_id):
    conn = get_db()
    profile = conn.execute(
        "SELECT * FROM profiles WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return profile


def profile_completion(profile):
    if not profile:
        return 0
    fields = (
        "age", "gender", "occupation", "city", "monthly_budget", "preferred_location",
        "food_preference", "sleeping_schedule", "cleanliness_preference", "bio", "avatar_url",
    )
    completed = sum(bool(profile[field]) for field in fields)
    return round(completed / len(fields) * 100)


def save_uploaded_images(files, max_files=8):
    selected_files = [file for file in files if file and file.filename]
    if len(selected_files) > max_files:
        raise ValueError(f"Upload no more than {max_files} images.")
    saved = []
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    for uploaded_file in selected_files:
        safe_name = secure_filename(uploaded_file.filename)
        extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if extension not in ALLOWED_IMAGE_EXTENSIONS:
            raise ValueError("Use JPG, PNG, or WebP images.")
        filename = f"{uuid.uuid4().hex}.{extension}"
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        uploaded_file.save(file_path)
        saved.append((f"uploads/{filename}", file_path))
    return saved


def image_source(path="", gender=""):
    if path and path.startswith(("http://", "https://")):
        return path
    if path:
        return url_for("static", filename=path.lstrip("/"))
    return AVATARS_BY_GENDER.get(gender, AVATARS_BY_GENDER["Female"])[0]


@app.context_processor
def inject_unread_message_count():
    if "user_id" not in session:
        return {"unread_message_count": 0, "image_source": image_source}
    conn = get_db()
    unread_count = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE recipient_id = ? AND read_at IS NULL",
        (session["user_id"],),
    ).fetchone()[0]
    conn.close()
    return {"unread_message_count": unread_count, "image_source": image_source}


def compatibility_score(current, candidate):
    if not current or not current["monthly_budget"]:
        return None

    budget_ratio = min(current["monthly_budget"], candidate["monthly_budget"]) / max(
        current["monthly_budget"], candidate["monthly_budget"], 1
    )
    budget_score = budget_ratio * 100
    food_score = 100 if current["food_preference"] == candidate["food_preference"] else 50
    lifestyle_score = 100 if (
        current["smoking_preference"] == candidate["smoking_preference"]
        and current["work_from_home"] == candidate["work_from_home"]
    ) else 50
    sleep_score = 100 if current["sleeping_schedule"] == candidate["sleeping_schedule"] else 45
    cleanliness_score = 100 if (
        current["cleanliness_preference"] == candidate["cleanliness_preference"]
    ) else 55
    return round(
        budget_score * 0.30 + food_score * 0.20 + lifestyle_score * 0.20
        + sleep_score * 0.15 + cleanliness_score * 0.15
    )


def roommate_results(location="", budget="", user_id=None, limit=None, gender_preference="", food_preference=""):
    conn = get_db()
    query = """
        SELECT u.id, u.name, u.last_seen, p.* FROM profiles p
        JOIN users u ON u.id = p.user_id
        WHERE (p.is_demo = 1 OR p.monthly_budget IS NOT NULL)
    """
    params = []
    if user_id:
        query += " AND u.id != ?"
        params.append(user_id)
    if location:
        query += " AND (p.city LIKE ? OR p.preferred_location LIKE ?)"
        params.extend((f"%{location}%", f"%{location}%"))
    if budget:
        query += " AND p.monthly_budget <= ?"
        params.append(budget)
    if gender_preference and gender_preference != "Any":
        query += " AND p.gender = ?"
        params.append(gender_preference)
    if food_preference and food_preference != "Any":
        query += " AND p.food_preference = ?"
        params.append(food_preference)
    candidates = conn.execute(query, params).fetchall()
    conn.close()

    current = get_profile(user_id) if user_id else None
    results = []
    for candidate in candidates:
        item = dict(candidate)
        item["score"] = compatibility_score(current, candidate)
        results.append(item)
    results.sort(key=lambda item: (item["score"] is not None, item["score"] or 0), reverse=True)
    return results[:limit] if limit else results


create_tables()


@app.before_request
def update_presence():
    user_id = session.get("user_id")
    if user_id and request.endpoint != "static":
        conn = get_db()
        conn.execute(
            "UPDATE users SET last_seen = ? WHERE id = ?",
            (datetime.now(timezone.utc).isoformat(), user_id),
        )
        conn.commit()
        conn.close()


@app.route("/")
def home():
    conn = get_db()
    properties = conn.execute(
        "SELECT * FROM properties WHERE available_rooms > 0 AND approval_status = 'approved' ORDER BY id LIMIT 6"
    ).fetchall()
    stats = {
        "members": conn.execute("SELECT COUNT(*) FROM users WHERE role != 'member'").fetchone()[0] + len(DEMO_MEMBERS),
        "homes": conn.execute("SELECT COUNT(*) FROM properties WHERE available_rooms > 0 AND approval_status = 'approved'").fetchone()[0],
        "cities": conn.execute("SELECT COUNT(DISTINCT city) FROM properties WHERE available_rooms > 0 AND approval_status = 'approved'").fetchone()[0],
    }
    popular_locations = conn.execute("""
        SELECT city, COUNT(*) AS listing_count
        FROM properties
        WHERE available_rooms > 0 AND approval_status = 'approved'
        GROUP BY city ORDER BY listing_count DESC, city LIMIT 6
    """).fetchall()
    conn.close()
    return render_template(
        "index.html",
        roommates=roommate_results(limit=12),
        properties=properties,
        stats=stats,
        popular_locations=popular_locations,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        phone_digits = re.sub(r"\D", "", phone)
        city = request.form.get("city", "").strip()
        occupation = request.form.get("occupation", "").strip()
        health_notes = request.form.get("health_notes", "").strip()
        gender = request.form.get("gender", "")
        religion = request.form.get("religion", "")
        try:
            age = int(request.form.get("age", ""))
        except ValueError:
            age = 0
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "")
        if not name or "@" not in email:
            flash("Enter your name and a valid email address.", "error")
        elif not 18 <= age <= 100:
            flash("Enter an age from 18 to 100.", "error")
        elif not 10 <= len(phone_digits) <= 15:
            flash("Enter a valid mobile number with 10 to 15 digits.", "error")
        elif not city:
            flash("Enter the city where you are looking for a home.", "error")
        elif gender not in {"Male", "Female", "Non-binary", "Prefer not to say"}:
            flash("Choose a gender option or select prefer not to say.", "error")
        elif religion not in {"", "Hindu", "Muslim", "Christian", "Sikh", "Buddhist", "Jain", "Other", "Prefer not to say"}:
            flash("Choose a valid religion option or leave it blank.", "error")
        elif len(password) < 8:
            flash("Choose a password with at least 8 characters.", "error")
        elif password != confirm_password:
            flash("Your passwords do not match.", "error")
        elif role not in {"student", "professional", "owner"}:
            flash("Choose a role to continue.", "error")
        else:
            conn = get_db()
            try:
                cursor = conn.execute(
                    "INSERT INTO users (name, email, phone, password, role) VALUES (?, ?, ?, ?, ?)",
                    (name, email, phone, generate_password_hash(password), role),
                )
                conn.execute(
                    "INSERT INTO profiles (user_id, age, gender, occupation, city, preferred_location, health_notes, religion, avatar_url, is_demo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
                    (cursor.lastrowid, age, gender, occupation, city, city, health_notes, religion, image_source("", gender)),
                )
                conn.commit()
                session.clear()
                session["user_id"] = cursor.lastrowid
                session["user_name"] = name
                session["user_role"] = role
                flash("Your account is ready. You are now signed in.", "success")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("That email is already registered. Try signing in instead.", "error")
            finally:
                conn.close()
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session.permanent = request.form.get("remember_me") == "on"
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_role"] = user["role"]
            return redirect(url_for("dashboard"))
        flash("We couldn't match that email and password.", "error")
    return render_template("login.html")


@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    profile = get_profile(user_id)
    conn = get_db()
    user = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
    saved_count = conn.execute(
        "SELECT COUNT(*) FROM favorites WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    conn.close()
    recommendations = roommate_results(user_id=user_id, limit=4)
    profile_complete = bool(profile and profile["monthly_budget"] and profile["city"])
    return render_template(
        "dashboard.html",
        profile=profile,
        profile_completion=profile_completion(profile),
        role=user["role"] if user else "member",
        saved_count=saved_count,
        recommendations=recommendations,
        profile_complete=profile_complete,
    )


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        phone_digits = re.sub(r"\D", "", phone)
        gender = request.form.get("gender", "Prefer not to say")
        religion = request.form.get("religion", "")
        try:
            age = int(request.form.get("age", ""))
            budget = int(request.form.get("monthly_budget", ""))
            if (
                not 18 <= age <= 100
                or not 1 <= budget <= 1000000
                or not 10 <= len(phone_digits) <= 15
                or gender not in {"Male", "Female", "Non-binary", "Prefer not to say"}
                or religion not in {"", "Hindu", "Muslim", "Christian", "Sikh", "Buddhist", "Jain", "Other", "Prefer not to say"}
            ):
                raise ValueError
        except ValueError:
            flash("Check your age, mobile number, and monthly budget.", "error")
        else:
            try:
                uploaded_images = save_uploaded_images([request.files.get("avatar")], max_files=1)
            except ValueError as error:
                flash(str(error), "error")
                uploaded_images = None
            if uploaded_images is None:
                conn = get_db()
                user = conn.execute("SELECT phone FROM users WHERE id = ?", (session["user_id"],)).fetchone()
                conn.close()
                return render_template(
                    "profile.html", profile=get_profile(session["user_id"]),
                    phone=user["phone"] if user else "",
                    profile_completion=profile_completion(get_profile(session["user_id"])),
                )
            avatar_url = uploaded_images[0][0] if uploaded_images else None
            conn = get_db()
            conn.execute("UPDATE users SET phone = ? WHERE id = ?", (phone, session["user_id"]))
            conn.execute("""
                UPDATE profiles SET age = ?, gender = ?, occupation = ?, city = ?,
                    monthly_budget = ?, food_preference = ?, sleeping_schedule = ?,
                    smoking_preference = ?, cleanliness_preference = ?,
                    work_from_home = ?, preferred_location = ?, bio = ?, health_notes = ?, religion = ?,
                    preferred_gender = ?, move_in_date = ?, avatar_url = COALESCE(?, avatar_url)
                WHERE user_id = ? AND is_demo = 0
            """, (
                age,
                gender,
                request.form.get("occupation", "").strip(),
                request.form.get("city", "").strip(),
                budget,
                request.form.get("food_preference", "No preference"),
                request.form.get("sleeping_schedule", "Flexible"),
                request.form.get("smoking_preference", "Non-smoker"),
                request.form.get("cleanliness_preference", "Tidy"),
                1 if request.form.get("work_from_home") == "on" else 0,
                request.form.get("preferred_location", "").strip(),
                request.form.get("bio", "").strip(),
                request.form.get("health_notes", "").strip(),
                religion,
                request.form.get("preferred_gender", "Any"),
                request.form.get("move_in_date", "").strip() or None,
                avatar_url,
                session["user_id"],
            ))
            conn.commit()
            conn.close()
            flash("Your profile has been updated.", "success")
            return redirect(url_for("profile"))
    conn = get_db()
    user = conn.execute("SELECT phone FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    conn.close()
    return render_template(
        "profile.html",
        profile=get_profile(session["user_id"]),
        phone=user["phone"] if user else "",
        profile_completion=profile_completion(get_profile(session["user_id"])),
    )


@app.route("/find-roommates")
def find_roommates():
    location = request.args.get("location", "").strip()
    budget = request.args.get("budget", "").strip()
    budget = budget if budget.isdigit() else ""
    gender_preference = request.args.get("gender", "")
    food_preference = request.args.get("food", "")
    roommates = roommate_results(
        location, budget, session.get("user_id"),
        gender_preference=gender_preference,
        food_preference=food_preference,
    )
    return render_template(
        "find_roomates.html",
        roommates=roommates,
        location=location,
        budget=budget,
        gender_preference=gender_preference,
        food_preference=food_preference,
    )


@app.route("/properties")
def properties():
    location = request.args.get("location", "").strip()
    min_rent = request.args.get("min_rent", "").strip()
    max_rent = request.args.get("max_rent", request.args.get("budget", "")).strip()
    gender_preference = request.args.get("gender", "").strip()
    furnished = request.args.get("furnished", "").strip()
    food_preference = request.args.get("food", "").strip()
    available_from = request.args.get("available_from", "").strip()
    room_type = request.args.get("room_type", "").strip()
    conn = get_db()
    query = """
        SELECT p.*, u.name AS owner_name, u.email AS owner_email
        FROM properties p LEFT JOIN users u ON u.id = p.owner_id
        WHERE p.available_rooms > 0 AND p.status = 'available' AND p.approval_status = 'approved'
    """
    params = []
    if location:
        query += " AND (p.city LIKE ? OR p.locality LIKE ? OR p.state LIKE ?)"
        params.extend((f"%{location}%", f"%{location}%", f"%{location}%"))
    if min_rent.isdigit():
        query += " AND p.monthly_rent >= ?"
        params.append(int(min_rent))
    if max_rent.isdigit():
        query += " AND p.monthly_rent <= ?"
        params.append(int(max_rent))
    if gender_preference in {"Male", "Female", "Any"} and gender_preference != "Any":
        query += " AND p.gender_preference IN ('Any', ?)"
        params.append(gender_preference)
    if furnished in {"Furnished", "Unfurnished"}:
        query += " AND p.furnished = ?"
        params.append(furnished)
    if food_preference in {"Vegetarian", "Any", "Vegan"} and food_preference != "Any":
        query += " AND p.food_preference IN ('Any', ?)"
        params.append(food_preference)
    if available_from:
        query += " AND (p.available_from IS NULL OR p.available_from <= ?)"
        params.append(available_from)
    if room_type in {"Private", "Shared"}:
        query += " AND p.room_type = ?"
        params.append(room_type)
    listings = [dict(row) for row in conn.execute(query + " ORDER BY p.monthly_rent", params).fetchall()]
    for listing in listings:
        listing["images"] = [row["image_url"] for row in conn.execute(
            "SELECT image_url FROM property_images WHERE property_id = ? ORDER BY id",
            (listing["id"],),
        ).fetchall()] or [listing["image_url"]]
    conn.close()
    return render_template("properties.html", properties=listings, location=location,
        min_rent=min_rent, max_rent=max_rent, gender_preference=gender_preference,
        furnished=furnished, food_preference=food_preference,
        available_from=available_from, room_type=room_type)


@app.route("/properties/new", methods=["GET", "POST"])
@role_required("owner")
def create_property():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        city = request.form.get("city", "").strip()
        locality = request.form.get("locality", "").strip()
        description = request.form.get("description", "").strip()
        amenities = ", ".join(request.form.getlist("amenities"))
        try:
            monthly_rent = int(request.form.get("monthly_rent", ""))
            deposit = int(request.form.get("deposit", "0"))
            bedrooms = int(request.form.get("bedrooms", ""))
            available_rooms = int(request.form.get("available_rooms", ""))
            if monthly_rent < 1 or deposit < 0 or bedrooms < 1 or not 1 <= available_rooms <= bedrooms:
                raise ValueError
            available_date = datetime.strptime(request.form.get("available_from", ""), "%Y-%m-%d").date()
        except ValueError:
            flash("Enter valid rent, deposit, room counts, and availability date.", "error")
            return render_template("property_form.html")

        try:
            uploaded_images = save_uploaded_images(request.files.getlist("images"))
            if not uploaded_images:
                raise ValueError("Add at least one property photo.")
        except ValueError as error:
            flash(str(error), "error")
            return render_template("property_form.html")

        first_image = uploaded_images[0][0]
        conn = get_db()
        cursor = conn.execute("""
            INSERT INTO properties (
                title, city, state, monthly_rent, bedrooms, available_rooms,
                image_url, description, locality, deposit, amenities, furnished,
                gender_preference, food_preference, room_type, available_from,
                status, approval_status, owner_id, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'available', 'pending', ?, 0)
        """, (
            title, city, request.form.get("state", "").strip(), monthly_rent,
            bedrooms, available_rooms, first_image, description, locality, deposit,
            amenities, request.form.get("furnished", "Furnished"),
            request.form.get("gender_preference", "Any"),
            request.form.get("food_preference", "Any"),
            request.form.get("room_type", "Private"), available_date.isoformat(),
            session["user_id"],
        ))
        property_id = cursor.lastrowid
        conn.executemany(
            "INSERT INTO property_images (property_id, image_url) VALUES (?, ?)",
            [(property_id, image_url) for image_url, _ in uploaded_images],
        )
        conn.commit()
        conn.close()
        flash("Your property has been submitted for review.", "success")
        return redirect(url_for("property_detail", property_id=property_id))
    return render_template("property_form.html")


@app.route("/properties/<int:property_id>")
def property_detail(property_id):
    conn = get_db()
    listing = conn.execute("""
        SELECT p.*, u.name AS owner_name, u.email AS owner_email, u.phone AS owner_phone
        FROM properties p LEFT JOIN users u ON u.id = p.owner_id
        WHERE p.id = ? AND (p.approval_status = 'approved' OR p.owner_id = ?)
    """, (property_id, session.get("user_id", -1))).fetchone()
    if not listing:
        conn.close()
        return "Property not found", 404
    images = conn.execute(
        "SELECT image_url FROM property_images WHERE property_id = ? ORDER BY id",
        (property_id,),
    ).fetchall()
    is_favorite = False
    if session.get("user_id"):
        is_favorite = conn.execute(
            "SELECT 1 FROM favorites WHERE user_id = ? AND item_type = 'property' AND item_id = ?",
            (session["user_id"], property_id),
        ).fetchone() is not None
    conn.close()
    return render_template(
        "property_detail.html", property=listing,
        images=[image["image_url"] for image in images] or [listing["image_url"]],
        is_favorite=is_favorite,
    )


@app.route("/favorite/<item_type>/<int:item_id>", methods=["POST"])
@login_required
def toggle_favorite(item_type, item_id):
    if item_type not in {"roommate", "property"}:
        return redirect(url_for("home"))
    conn = get_db()
    favorite = conn.execute(
        "SELECT id FROM favorites WHERE user_id = ? AND item_type = ? AND item_id = ?",
        (session["user_id"], item_type, item_id),
    ).fetchone()
    if favorite:
        conn.execute("DELETE FROM favorites WHERE id = ?", (favorite["id"],))
        flash("Removed from your saved list.", "success")
    else:
        conn.execute(
            "INSERT OR IGNORE INTO favorites (user_id, item_type, item_id) VALUES (?, ?, ?)",
            (session["user_id"], item_type, item_id),
        )
        flash("Saved to your list.", "success")
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for("dashboard"))


def get_conversation_messages(user_id, other_user_id, after_id=0):
    conn = get_db()
    messages = conn.execute("""
        SELECT id, sender_id, recipient_id, body, created_at, read_at
        FROM messages
        WHERE ((sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?))
          AND id > ?
        ORDER BY id
    """, (user_id, other_user_id, other_user_id, user_id, after_id)).fetchall()
    conn.close()
    return [dict(message) for message in messages]


def send_message(sender_id, recipient_id, body):
    body = body.strip()
    if not body or len(body) > 2000:
        return None
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO messages (sender_id, recipient_id, body) VALUES (?, ?, ?)",
        (sender_id, recipient_id, body),
    )
    conn.execute(
        "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
        (recipient_id, "You have a new roommate message."),
    )
    message = conn.execute(
        "SELECT id, sender_id, recipient_id, body, created_at, read_at FROM messages WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    conn.commit()
    conn.close()
    return dict(message)


@app.route("/inbox")
@login_required
def inbox():
    user_id = session["user_id"]
    conn = get_db()
    conversations = conn.execute("""
        SELECT DISTINCT u.id, u.name, u.last_seen, p.avatar_url
        FROM users u
        LEFT JOIN profiles p ON p.user_id = u.id
        WHERE u.id IN (
            SELECT sender_id FROM messages WHERE recipient_id = ?
            UNION SELECT recipient_id FROM messages WHERE sender_id = ?
        )
        ORDER BY u.name COLLATE NOCASE
    """, (user_id, user_id)).fetchall()
    conversation_items = []
    for conversation in conversations:
        latest = conn.execute("""
            SELECT body, created_at FROM messages
            WHERE (sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?)
            ORDER BY id DESC LIMIT 1
        """, (user_id, conversation["id"], conversation["id"], user_id)).fetchone()
        unread = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE sender_id = ? AND recipient_id = ? AND read_at IS NULL",
            (conversation["id"], user_id),
        ).fetchone()[0]
        item = dict(conversation)
        item["latest_message"] = latest["body"] if latest else "Start a conversation"
        item["latest_at"] = latest["created_at"] if latest else ""
        item["unread_count"] = unread
        conversation_items.append(item)
    conn.close()
    return render_template("inbox.html", conversations=conversation_items)


@app.route("/chat/<int:user_id>", methods=["GET", "POST"])
@login_required
def chat(user_id):
    if user_id == session["user_id"]:
        return redirect(url_for("inbox"))
    conn = get_db()
    other_user = conn.execute("""
        SELECT u.id, u.name, u.last_seen, p.avatar_url
        FROM users u LEFT JOIN profiles p ON p.user_id = u.id WHERE u.id = ?
    """, (user_id,)).fetchone()
    conn.close()
    if not other_user:
        return "User not found", 404
    if request.method == "POST":
        if not send_message(session["user_id"], user_id, request.form.get("message", "")):
            flash("Messages must contain 1 to 2,000 characters.", "error")
        return redirect(url_for("chat", user_id=user_id))
    conn = get_db()
    conn.execute(
        "UPDATE messages SET read_at = CURRENT_TIMESTAMP WHERE sender_id = ? AND recipient_id = ? AND read_at IS NULL",
        (user_id, session["user_id"]),
    )
    conn.commit()
    conn.close()
    now = datetime.now(timezone.utc)
    try:
        last_seen = datetime.fromisoformat(other_user["last_seen"]) if other_user["last_seen"] else None
    except ValueError:
        last_seen = None
    online = bool(last_seen and (now - last_seen).total_seconds() < 120)
    return render_template(
        "chat.html", other_user=other_user,
        messages=get_conversation_messages(session["user_id"], user_id),
        online=online,
    )


@app.route("/api/chat/<int:user_id>/messages", methods=["GET", "POST"])
@login_required
def chat_messages_api(user_id):
    if user_id == session["user_id"]:
        return jsonify({"error": "Invalid conversation."}), 400
    conn = get_db()
    exists = conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if not exists:
        return jsonify({"error": "User not found."}), 404
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        message = send_message(session["user_id"], user_id, body.get("message", ""))
        if not message:
            return jsonify({"error": "Messages must contain 1 to 2,000 characters."}), 400
        return jsonify(message), 201
    try:
        after_id = max(int(request.args.get("after", 0)), 0)
    except ValueError:
        return jsonify({"error": "Invalid message cursor."}), 400
    conn = get_db()
    conn.execute(
        "UPDATE messages SET read_at = CURRENT_TIMESTAMP WHERE sender_id = ? AND recipient_id = ? AND read_at IS NULL",
        (user_id, session["user_id"]),
    )
    conn.commit()
    conn.close()
    return jsonify({"messages": get_conversation_messages(session["user_id"], user_id, after_id)})


@app.route("/api/users/<int:user_id>/presence")
@login_required
def user_presence_api(user_id):
    conn = get_db()
    user = conn.execute("SELECT last_seen FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if not user:
        return jsonify({"error": "User not found."}), 404
    try:
        last_seen = datetime.fromisoformat(user["last_seen"]) if user["last_seen"] else None
    except ValueError:
        last_seen = None
    online = bool(last_seen and (datetime.now(timezone.utc) - last_seen).total_seconds() < 120)
    return jsonify({"online": online, "last_seen": user["last_seen"]})


@app.cli.command("create-admin")
@click.option("--email", prompt=True)
@click.option("--name", prompt="Admin name")
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
def create_admin_command(email, name, password):
    """Create an administrator or promote an existing account."""
    email = email.strip().lower()
    if len(password) < 12:
        raise click.ClickException("Choose an administrator password with at least 12 characters.")
    conn = get_db()
    user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if user:
        conn.execute("UPDATE users SET role = 'admin' WHERE id = ?", (user["id"],))
        user_id = user["id"]
    else:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'admin')",
            (name.strip(), email, generate_password_hash(password)),
        )
        user_id = cursor.lastrowid
    conn.execute(
        "INSERT OR IGNORE INTO profiles (user_id, city, preferred_location, is_demo) VALUES (?, '', '', 0)",
        (user_id,),
    )
    if user:
        conn.execute("UPDATE users SET password = ? WHERE id = ?", (generate_password_hash(password), user_id))
    conn.commit()
    conn.close()
    click.echo(f"Administrator access enabled for {email}.")


@app.route("/admin")
@role_required("admin")
def admin_dashboard():
    conn = get_db()
    metrics = {
        "total_users": conn.execute("SELECT COUNT(*) FROM users WHERE role != 'member'").fetchone()[0],
        "total_roommates": conn.execute("SELECT COUNT(*) FROM profiles WHERE monthly_budget IS NOT NULL").fetchone()[0],
        "total_properties": conn.execute("SELECT COUNT(*) FROM properties").fetchone()[0],
        "pending_properties": conn.execute("SELECT COUNT(*) FROM properties WHERE approval_status = 'pending'").fetchone()[0],
        "reported_users": conn.execute("SELECT COUNT(DISTINCT reported_user_id) FROM reports WHERE status = 'open'").fetchone()[0],
        "pending_reports": conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'open'").fetchone()[0],
    }
    recent_users = conn.execute(
        "SELECT id, name, email, role FROM users WHERE role != 'member' ORDER BY id DESC LIMIT 8"
    ).fetchall()
    recent_properties = conn.execute("""
        SELECT p.id, p.title, p.city, p.monthly_rent, p.approval_status, u.name AS owner_name
        FROM properties p LEFT JOIN users u ON u.id = p.owner_id ORDER BY p.id DESC LIMIT 8
    """).fetchall()
    pending_listings = conn.execute("""
        SELECT p.id, p.title, p.city, p.monthly_rent, u.name AS owner_name
        FROM properties p LEFT JOIN users u ON u.id = p.owner_id
        WHERE p.approval_status = 'pending' ORDER BY p.id DESC LIMIT 8
    """).fetchall()
    reports = conn.execute("""
        SELECT r.*, reporter.name AS reporter_name, reported.name AS reported_name
        FROM reports r JOIN users reporter ON reporter.id = r.reporter_id
        JOIN users reported ON reported.id = r.reported_user_id
        WHERE r.status = 'open' ORDER BY r.created_at DESC LIMIT 8
    """).fetchall()
    city_data = conn.execute("""
        SELECT city, COUNT(*) AS count FROM profiles
        WHERE is_demo = 1 OR monthly_budget IS NOT NULL
        GROUP BY city HAVING city != '' ORDER BY count DESC LIMIT 6
    """).fetchall()
    conn.close()
    return render_template(
        "admin_dashboard.html", **metrics, recent_users=recent_users,
        recent_properties=recent_properties, pending_listings=pending_listings,
        reports=reports, city_data=city_data,
    )


@app.route("/admin/users")
@role_required("admin")
def admin_users():
    conn = get_db()
    users = conn.execute("""
        SELECT u.id, u.name, u.email, u.role, u.phone, p.city
        FROM users u LEFT JOIN profiles p ON p.user_id = u.id
        ORDER BY u.id DESC
    """).fetchall()
    conn.close()
    return render_template("admin_users.html", users=users)


@app.route("/admin/users/<int:user_id>/delete", methods=["POST"])
@role_required("admin")
def admin_delete_user(user_id):
    if user_id == session["user_id"]:
        flash("You cannot delete the account you are using.", "error")
    else:
        conn = get_db()
        conn.execute("DELETE FROM users WHERE id = ? AND role != 'member'", (user_id,))
        conn.commit()
        conn.close()
        flash("User account removed.", "success")
    return redirect(request.referrer or url_for("admin_users"))


@app.route("/admin/properties")
@role_required("admin")
def admin_properties():
    conn = get_db()
    listings = conn.execute("""
        SELECT p.*, u.name AS owner_name FROM properties p
        LEFT JOIN users u ON u.id = p.owner_id ORDER BY p.id DESC
    """).fetchall()
    conn.close()
    return render_template("admin_properties.html", properties=listings)


@app.route("/admin/properties/<int:property_id>/status", methods=["POST"])
@role_required("admin")
def admin_property_status(property_id):
    status = request.form.get("status", "")
    if status not in {"approved", "rejected"}:
        flash("Choose a valid property status.", "error")
    else:
        conn = get_db()
        conn.execute("UPDATE properties SET approval_status = ? WHERE id = ?", (status, property_id))
        conn.commit()
        conn.close()
        flash(f"Property {status}.", "success")
    return redirect(request.referrer or url_for("admin_properties"))


@app.route("/admin/reports")
@role_required("admin")
def admin_reports():
    conn = get_db()
    reports = conn.execute("""
        SELECT r.*, reporter.name AS reporter_name, reported.name AS reported_name
        FROM reports r JOIN users reporter ON reporter.id = r.reporter_id
        JOIN users reported ON reported.id = r.reported_user_id
        ORDER BY r.created_at DESC
    """).fetchall()
    conn.close()
    return render_template("admin_reports.html", reports=reports)


@app.route("/admin/reports/<int:report_id>/resolve", methods=["POST"])
@role_required("admin")
def admin_resolve_report(report_id):
    conn = get_db()
    conn.execute("UPDATE reports SET status = 'resolved' WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()
    flash("Report marked as resolved.", "success")
    return redirect(request.referrer or url_for("admin_reports"))


@app.route("/report/<int:user_id>", methods=["POST"])
@login_required
def report_user(user_id):
    reason = request.form.get("reason", "").strip()
    details = request.form.get("details", "").strip()
    if user_id == session["user_id"] or not reason:
        flash("Choose a report reason.", "error")
        return redirect(request.referrer or url_for("find_roommates"))
    conn = get_db()
    target = conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
    if target:
        conn.execute(
            "INSERT INTO reports (reporter_id, reported_user_id, reason, details) VALUES (?, ?, ?, ?)",
            (session["user_id"], user_id, reason, details[:2000]),
        )
        conn.commit()
        flash("Thanks. Your report was sent to our team.", "success")
    conn.close()
    return redirect(request.referrer or url_for("find_roommates"))


@app.route("/forgot-password")
def forgot_password():
    return render_template("forgot_password.html")


if __name__ == "__main__":
    app.run(debug=True)

