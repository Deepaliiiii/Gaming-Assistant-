"""
Enterprise Relational Database Layer & Statistical Analytics Engine
AI Gesture-Based Game Assistant - Final Year Major Project
Don Bosco Institute of Technology (VTU)

Handles:
- SQLite persistence (schema initialization, CRUD operations)
- Secure PBKDF2 password hashing & salt generation
- Game session & cognitive telemetry logging
- Advanced descriptive statistics (mean, median, standard deviation, percentile ranks)
- Head-to-head player comparative analytics (radar benchmarks, statistical delta)
- Global leaderboard & Skill Index calculation
"""

import sqlite3
import hashlib
import os
import re
import secrets
import math
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gaming_assistant.db")
USERNAME_REGEX = re.compile(r'^[a-zA-Z0-9_\-\.@]{3,20}$')


def validate_username(username: str) -> None:
    """
    Validates username rules:
    - Must be between 3 and 20 characters.
    - Must contain at least one letter or number.
    - Only letters (a-z, A-Z), numbers (0-9), and special characters (_ - . @) are allowed.
    """
    if not username:
        raise ValueError("Username cannot be empty.")
    username = username.strip()
    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters long.")
    if len(username) > 20:
        raise ValueError("Username cannot exceed 20 characters.")
    if not any(c.isalnum() for c in username):
        raise ValueError("Username must contain at least one letter or number.")
    if not USERNAME_REGEX.match(username):
        raise ValueError("Username can only contain letters, numbers, and special characters: _ - . @")


def get_db_connection() -> sqlite3.Connection:
    """Creates a thread-safe connection to the SQLite database with dictionary rows."""
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """Hashes password using PBKDF2-HMAC-SHA256 with a cryptographically secure salt."""
    if salt is None:
        salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        iterations=100_000
    )
    return key.hex(), salt


def verify_password(password: str, salt: str, password_hash: str) -> bool:
    """Verifies candidate password against stored salt and hash in constant time."""
    candidate_hash, _ = hash_password(password, salt)
    return secrets.compare_digest(candidate_hash, password_hash)


def init_db():
    """Initializes relational tables and indexes if they do not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        display_name TEXT,
        avatar TEXT DEFAULT '⚡',
        bio TEXT DEFAULT 'Gesture Gamer',
        skill_tier TEXT DEFAULT 'Bronze',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Game Sessions Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS game_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        score INTEGER NOT NULL,
        duration_seconds REAL NOT NULL,
        accuracy_pct REAL NOT NULL,
        reaction_time_ms REAL NOT NULL,
        hazards_cleared INTEGER DEFAULT 0,
        coins_collected INTEGER DEFAULT 0,
        max_combo INTEGER DEFAULT 1,
        death_reason TEXT DEFAULT 'Spike Impact',
        played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
    )
    """)

    # Gesture Telemetry Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gesture_telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        gesture_name TEXT NOT NULL,
        confidence REAL NOT NULL,
        latency_ms REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (session_id) REFERENCES game_sessions (id) ON DELETE CASCADE
    )
    """)

    # Indexes for high performance querying
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON game_sessions(user_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_score ON game_sessions(score DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_session ON gesture_telemetry(session_id)")

    conn.commit()
    conn.close()


def register_user(username: str, password: str, display_name: Optional[str] = None, avatar: str = '⚡', bio: str = 'Gesture Pilot') -> Dict[str, Any]:
    """Registers a new user profile with salted PBKDF2 hash."""
    username = username.strip() if username else ""
    validate_username(username)
    if not password or len(password) < 4:
        raise ValueError("Password must be at least 4 characters long.")

    display_name = display_name.strip() if display_name else username
    p_hash, salt = hash_password(password)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO users (username, password_hash, salt, display_name, avatar, bio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (username, p_hash, salt, display_name, avatar, bio))
        conn.commit()
        user_id = cursor.lastrowid
        return {
            "id": user_id,
            "username": username,
            "display_name": display_name,
            "avatar": avatar,
            "bio": bio,
            "skill_tier": "Bronze"
        }
    except sqlite3.IntegrityError:
        raise ValueError(f"Username '{username}' already exists. Please choose another.")
    finally:
        conn.close()


def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """Authenticates user credentials and returns safe user profile dict."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username.strip(),))
    user = cursor.fetchone()
    conn.close()

    if not user:
        return None

    if verify_password(password, user["salt"], user["password_hash"]):
        return {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "avatar": user["avatar"],
            "bio": user["bio"],
            "skill_tier": user["skill_tier"],
            "created_at": user["created_at"]
        }
    return None


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """Fetches user profile by integer primary key."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, display_name, avatar, bio, skill_tier, created_at FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    """Fetches user profile by unique username."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, display_name, avatar, bio, skill_tier, created_at FROM users WHERE username = ?", (username.strip(),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_users() -> List[Dict[str, Any]]:
    """Returns list of all registered users with their high scores."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.id, u.username, u.display_name, u.avatar, u.skill_tier, u.bio,
               COUNT(s.id) as total_games,
               COALESCE(MAX(s.score), 0) as high_score,
               COALESCE(ROUND(AVG(s.score), 1), 0) as avg_score,
               COALESCE(ROUND(AVG(s.reaction_time_ms), 1), 0) as avg_reaction_time
        FROM users u
        LEFT JOIN game_sessions s ON u.id = s.user_id
        WHERE u.username NOT LIKE 'tester_%'
        GROUP BY u.id
        ORDER BY high_score DESC, total_games DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def record_session(
    user_id: int,
    score: int,
    duration_seconds: float,
    accuracy_pct: float,
    reaction_time_ms: float,
    hazards_cleared: int = 0,
    coins_collected: int = 0,
    max_combo: int = 1,
    death_reason: str = "Spike Impact",
    telemetry: Optional[List[Dict[str, Any]]] = None
) -> int:
    """Persists a finished game session and updates user tier."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO game_sessions 
        (user_id, score, duration_seconds, accuracy_pct, reaction_time_ms, hazards_cleared, coins_collected, max_combo, death_reason)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        int(score),
        float(duration_seconds),
        float(accuracy_pct),
        float(reaction_time_ms),
        int(hazards_cleared),
        int(coins_collected),
        int(max_combo),
        death_reason
    ))
    session_id = cursor.lastrowid

    # Insert optional gesture telemetry points
    if telemetry:
        for t in telemetry:
            cursor.execute("""
                INSERT INTO gesture_telemetry (session_id, gesture_name, confidence, latency_ms)
                VALUES (?, ?, ?, ?)
            """, (session_id, t.get("gesture_name", "Unknown"), t.get("confidence", 0.9), t.get("latency_ms", 30.0)))

    # Recalculate skill tier based on high score & accuracy
    cursor.execute("""
        SELECT MAX(score) as max_score, AVG(accuracy_pct) as avg_acc, AVG(reaction_time_ms) as avg_rx
        FROM game_sessions WHERE user_id = ?
    """, (user_id,))
    stats = cursor.fetchone()
    
    tier = "Bronze"
    if stats and stats["max_score"]:
        ms = stats["max_score"]
        ar = stats["avg_rx"] or 500
        if ms >= 1200 and ar <= 280:
            tier = "Grandmaster"
        elif ms >= 800 and ar <= 320:
            tier = "Diamond"
        elif ms >= 500:
            tier = "Platinum"
        elif ms >= 250:
            tier = "Gold"
        elif ms >= 100:
            tier = "Silver"

    cursor.execute("UPDATE users SET skill_tier = ? WHERE id = ?", (tier, user_id))

    conn.commit()
    conn.close()
    return session_id


def get_user_sessions(user_id: int, limit: int = 30) -> List[Dict[str, Any]]:
    """Retrieves chronological game history for a specific player."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, score, duration_seconds, accuracy_pct, reaction_time_ms,
               hazards_cleared, coins_collected, max_combo, death_reason, played_at
        FROM game_sessions
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_user_statistics(user_id: int) -> Dict[str, Any]:
    """
    Computes rigorous statistical metrics for player performance:
    - Central Tendency: Mean, Median
    - Dispersion: Standard Deviation, Variance, Min, Max
    - Cognitive Speed: Mean Reaction Time, Reaction Speed Grade
    - Time-series progression: Scores & Reaction speeds over time
    - Performance Rating Index
    """
    user = get_user_by_id(user_id)
    if not user:
        raise ValueError(f"User with id {user_id} not found.")

    sessions = get_user_sessions(user_id, limit=100)
    
    if not sessions:
        return {
            "user": user,
            "total_games": 0,
            "high_score": 0,
            "avg_score": 0.0,
            "median_score": 0.0,
            "std_score": 0.0,
            "best_combo": 0,
            "avg_accuracy": 0.0,
            "avg_reaction_time_ms": 0.0,
            "min_reaction_time_ms": 0.0,
            "total_playtime_minutes": 0.0,
            "cognitive_grade": "N/A",
            "skill_index": 0.0,
            "recent_sessions": [],
            "scores_series": [],
            "reaction_series": [],
            "accuracy_series": [],
            "dates_series": []
        }

    scores = [s["score"] for s in sessions]
    rx_times = [s["reaction_time_ms"] for s in sessions]
    accuracies = [s["accuracy_pct"] for s in sessions]
    durations = [s["duration_seconds"] for s in sessions]
    combos = [s["max_combo"] for s in sessions]

    n = len(scores)
    high_score = max(scores)
    avg_score = sum(scores) / n

    # Median score
    sorted_scores = sorted(scores)
    if n % 2 == 1:
        median_score = float(sorted_scores[n // 2])
    else:
        median_score = (sorted_scores[n // 2 - 1] + sorted_scores[n // 2]) / 2.0

    # Standard deviation of scores
    variance = sum((x - avg_score) ** 2 for x in scores) / max(1, n - 1) if n > 1 else 0.0
    std_score = math.sqrt(variance)

    # Reaction time metrics
    avg_rx = sum(rx_times) / n
    min_rx = min(rx_times)

    # Accuracy metrics
    avg_acc = sum(accuracies) / n

    # Total playtime
    total_playtime_min = sum(durations) / 60.0

    # Cognitive Grade: Evaluates reflexive latency and input precision
    # S+: <250ms & >90% acc | S: <290ms & >85% acc | A: <340ms | B: <400ms | C: >=400ms
    if avg_rx < 250 and avg_acc >= 90:
        cognitive_grade = "S+"
    elif avg_rx < 290 and avg_acc >= 85:
        cognitive_grade = "S"
    elif avg_rx < 340 and avg_acc >= 75:
        cognitive_grade = "A"
    elif avg_rx < 400:
        cognitive_grade = "B"
    else:
        cognitive_grade = "C"

    # Skill Index Formula: Composite multi-variable performance indicator
    # Weights: Score (35%), Accuracy (25%), Speed bonus (25%), Combo (15%)
    speed_factor = max(0, min(100, (500 - avg_rx) / 3.0))
    score_factor = min(100, high_score / 15.0)
    skill_index = round((score_factor * 0.35) + (avg_acc * 0.25) + (speed_factor * 0.25) + (min(100, max(combos) * 10) * 0.15), 1)

    # Chronological series for graphing (oldest to newest)
    chronological = list(reversed(sessions))
    scores_series = [s["score"] for s in chronological]
    reaction_series = [round(s["reaction_time_ms"], 1) for s in chronological]
    accuracy_series = [round(s["accuracy_pct"], 1) for s in chronological]
    dates_series = [s["played_at"][11:19] if len(s["played_at"]) > 19 else s["played_at"] for s in chronological]

    return {
        "user": user,
        "total_games": n,
        "high_score": high_score,
        "avg_score": round(avg_score, 1),
        "median_score": round(median_score, 1),
        "std_score": round(std_score, 1),
        "best_combo": max(combos),
        "avg_accuracy": round(avg_acc, 1),
        "avg_reaction_time_ms": round(avg_rx, 1),
        "min_reaction_time_ms": round(min_rx, 1),
        "total_playtime_minutes": round(total_playtime_min, 1),
        "cognitive_grade": cognitive_grade,
        "skill_index": skill_index,
        "recent_sessions": sessions[:10],
        "scores_series": scores_series,
        "reaction_series": reaction_series,
        "accuracy_series": accuracy_series,
        "dates_series": dates_series
    }


def compare_users(user1_id: int, user2_id: int) -> Dict[str, Any]:
    """
    Performs head-to-head statistical comparative analysis between two players.
    Generates:
    - Comparative delta metrics (Score difference, Reaction time difference)
    - 5-Dimensional Radar Chart normalized polygon coordinates (0-100 scale):
      1. Reflex Speed (lower ms is better, normalized)
      2. Gesture Accuracy (%)
      3. Survival Endurance (average session survival time)
      4. Scoring Power (normalized against maximum score)
      5. Execution Consistency (reciprocal of standard deviation)
    - Win-Loss comparative probability estimation
    """
    stats1 = get_user_statistics(user1_id)
    stats2 = get_user_statistics(user2_id)

    u1 = stats1["user"]
    u2 = stats2["user"]

    def calc_radar_dimensions(s: Dict[str, Any]) -> List[float]:
        if s["total_games"] == 0:
            return [20.0, 20.0, 20.0, 20.0, 20.0]
        # 1. Reflex Speed (Scale: 500ms -> 10, 200ms -> 100)
        reflex = max(10.0, min(100.0, 100.0 - (s["avg_reaction_time_ms"] - 200.0) * (90.0 / 300.0)))
        # 2. Accuracy (Direct %)
        acc = max(10.0, min(100.0, s["avg_accuracy"]))
        # 3. Survival Endurance (Scale: 60s -> 100)
        durations = [sess["duration_seconds"] for sess in s["recent_sessions"]]
        avg_dur = (sum(durations) / len(durations)) if durations else 15.0
        endurance = max(10.0, min(100.0, (avg_dur / 45.0) * 100.0))
        # 4. Scoring Power (Scale: 1000 score -> 100)
        scoring = max(10.0, min(100.0, (s["high_score"] / 1000.0) * 100.0))
        # 5. Consistency (Based on coefficient of variation = std / mean)
        cv = (s["std_score"] / max(1.0, s["avg_score"]))
        consistency = max(10.0, min(100.0, 100.0 - (cv * 60.0)))
        return [round(reflex, 1), round(acc, 1), round(endurance, 1), round(scoring, 1), round(consistency, 1)]

    radar1 = calc_radar_dimensions(stats1)
    radar2 = calc_radar_dimensions(stats2)

    # Head-to-Head Deltas (U1 vs U2)
    score_diff = stats1["high_score"] - stats2["high_score"]
    avg_score_diff = stats1["avg_score"] - stats2["avg_score"]
    rx_diff = stats2["avg_reaction_time_ms"] - stats1["avg_reaction_time_ms"] # positive means U1 is faster
    acc_diff = stats1["avg_accuracy"] - stats2["avg_accuracy"]

    # Overall leader determination
    u1_score_pts = (1 if score_diff > 0 else 0) + (1 if rx_diff > 0 else 0) + (1 if acc_diff > 0 else 0) + (1 if stats1["skill_index"] > stats2["skill_index"] else 0)
    leader_name = u1["display_name"] if u1_score_pts >= 3 else (u2["display_name"] if u1_score_pts <= 1 else "Tied")

    return {
        "user1": {
            "id": u1["id"],
            "username": u1["username"],
            "display_name": u1["display_name"],
            "avatar": u1["avatar"],
            "skill_tier": u1["skill_tier"],
            "high_score": stats1["high_score"],
            "avg_score": stats1["avg_score"],
            "std_score": stats1["std_score"],
            "avg_reaction_time_ms": stats1["avg_reaction_time_ms"],
            "avg_accuracy": stats1["avg_accuracy"],
            "total_games": stats1["total_games"],
            "cognitive_grade": stats1["cognitive_grade"],
            "skill_index": stats1["skill_index"],
            "radar": radar1
        },
        "user2": {
            "id": u2["id"],
            "username": u2["username"],
            "display_name": u2["display_name"],
            "avatar": u2["avatar"],
            "skill_tier": u2["skill_tier"],
            "high_score": stats2["high_score"],
            "avg_score": stats2["avg_score"],
            "std_score": stats2["std_score"],
            "avg_reaction_time_ms": stats2["avg_reaction_time_ms"],
            "avg_accuracy": stats2["avg_accuracy"],
            "total_games": stats2["total_games"],
            "cognitive_grade": stats2["cognitive_grade"],
            "skill_index": stats2["skill_index"],
            "radar": radar2
        },
        "radar_labels": ["Reflex Speed", "Accuracy", "Survival", "Scoring Power", "Consistency"],
        "comparison_deltas": {
            "high_score_diff": score_diff,
            "avg_score_diff": round(avg_score_diff, 1),
            "reaction_speed_diff_ms": round(rx_diff, 1),
            "accuracy_diff_pct": round(acc_diff, 1),
            "skill_index_diff": round(stats1["skill_index"] - stats2["skill_index"], 1)
        },
        "overall_leader": leader_name
    }


def get_leaderboard(limit: int = 10) -> List[Dict[str, Any]]:
    """Calculates global ranked leaderboard based on High Score and Skill Index."""
    users = get_all_users()
    board = []
    for u in users:
        stats = get_user_statistics(u["id"])
        board.append({
            "rank": 0,
            "id": u["id"],
            "username": u["username"],
            "display_name": u["display_name"],
            "avatar": u["avatar"],
            "skill_tier": u["skill_tier"],
            "high_score": stats["high_score"],
            "avg_score": stats["avg_score"],
            "avg_reaction_time_ms": stats["avg_reaction_time_ms"],
            "avg_accuracy": stats["avg_accuracy"],
            "total_games": stats["total_games"],
            "cognitive_grade": stats["cognitive_grade"],
            "skill_index": stats["skill_index"]
        })

    # Sort descending by high_score, then skill_index
    board.sort(key=lambda x: (x["high_score"], x["skill_index"]), reverse=True)
    for idx, item in enumerate(board):
        item["rank"] = idx + 1

    return board[:limit]


def seed_default_data():
    """Seeds rich demonstration data with realistic player profiles and sessions."""
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM users")
    count = cursor.fetchone()["count"]
    conn.close()

    if count > 0:
        return  # Data already seeded

    print("[DB] Seeding default users and historical gameplay sessions for major project presentation...")

    profiles = [
        ("alex_cyber", "alex123", "Alex 'Cyber' Vance", "⚡", "Computer Science Final Year - Vision AI Enthusiast", "Grandmaster"),
        ("sarah_reflex", "sarah123", "Sarah 'Reflex' Chen", "🎯", "Precision Gamer & Competitive Esports Player", "Diamond"),
        ("neo_matrix", "neo123", "Neo Matrix", "🕶️", "Gesture Interface Tester & Hacker", "Platinum"),
        ("rookie_jay", "jay123", "Jayden Park", "🚀", "New recruit learning gesture controls", "Gold")
    ]

    # Pre-defined realistic statistical sessions
    # (score, duration, accuracy, reaction_time, hazards, coins, combo, death_reason)
    player_sessions = {
        "alex_cyber": [
            (1450, 68.4, 96.2, 238.5, 24, 18, 12, "Laser Barrier"),
            (1280, 59.2, 94.0, 245.1, 20, 15, 9, "Drone Collision"),
            (1520, 72.1, 98.0, 224.8, 28, 22, 14, "Spike Impact"),
            (1100, 51.0, 92.5, 256.0, 18, 12, 8, "Drone Collision"),
            (1390, 64.7, 95.8, 232.0, 23, 19, 11, "Laser Barrier"),
            (1640, 78.5, 99.1, 218.4, 31, 25, 16, "Spike Impact")
        ],
        "sarah_reflex": [
            (980, 48.0, 91.5, 275.4, 16, 12, 7, "Drone Collision"),
            (1150, 54.3, 93.8, 262.1, 19, 14, 9, "Spike Impact"),
            (1220, 58.0, 94.2, 258.0, 21, 16, 10, "Laser Barrier"),
            (890, 42.5, 88.0, 289.0, 14, 10, 6, "Spike Impact"),
            (1080, 51.2, 92.0, 269.5, 17, 13, 8, "Drone Collision")
        ],
        "neo_matrix": [
            (720, 38.5, 86.4, 312.0, 12, 8, 5, "Spike Impact"),
            (840, 43.0, 88.5, 305.2, 14, 11, 6, "Drone Collision"),
            (680, 35.2, 84.0, 328.0, 11, 7, 4, "Laser Barrier"),
            (910, 46.8, 90.0, 298.5, 15, 12, 7, "Spike Impact")
        ],
        "rookie_jay": [
            (320, 21.0, 74.0, 395.0, 5, 4, 3, "Spike Impact"),
            (450, 28.5, 78.2, 380.4, 7, 6, 4, "Drone Collision"),
            (380, 24.0, 76.0, 388.2, 6, 5, 3, "Spike Impact"),
            (520, 31.0, 81.0, 365.0, 9, 7, 5, "Laser Barrier")
        ]
    }

    for username, pwd, disp, av, bio, tier in profiles:
        u = register_user(username, pwd, disp, av, bio)
        user_id = u["id"]
        sessions = player_sessions.get(username, [])
        for s in sessions:
            record_session(
                user_id=user_id,
                score=s[0],
                duration_seconds=s[1],
                accuracy_pct=s[2],
                reaction_time_ms=s[3],
                hazards_cleared=s[4],
                coins_collected=s[5],
                max_combo=s[6],
                death_reason=s[7]
            )

    print("[DB] Default database seeding completed successfully.")


if __name__ == "__main__":
    init_db()
    seed_default_data()
    print("Database test run complete. Registered users:")
    for user in get_all_users():
        print(f" - {user['display_name']} ({user['username']}): High Score = {user['high_score']}, Games = {user['total_games']}")
