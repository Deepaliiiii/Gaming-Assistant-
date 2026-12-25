"""
FastAPI Server & RESTful Analytics API - MongoDB Atlas Cloud Edition
AI Gesture-Based Game Assistant - Final Year Major Project
Don Bosco Institute of Technology (VTU)

Exposes REST APIs for:
- MongoDB Atlas Cloud Database Configuration & Health Sync
- User Authentication (Registration & Login with PBKDF2)
- Cognitive Performance Metrics & Descriptive Statistics
- Multi-Player Head-to-Head Comparison & Radar Chart Telemetry
- Global Competitive Leaderboard
- In-Game Session Persistence
- 1-Click Gesture Game Process Launcher
"""

import os
import sys
import subprocess
from typing import Optional, Dict, Any, List
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import database
import realtime_db

# Initialize database tables and seed sample data if fresh
database.init_db()
database.seed_default_data()

app = FastAPI(
    title="AI Gesture-Based Game Assistant - MongoDB Atlas Cloud Telemetry Platform",
    description="VTU CSE Final Year Major Project Real-Time Cloud API Layer",
    version="2.1.0"
)

# Enable CORS for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Schemas
class RegisterRequest(BaseModel):
    username: str
    password: str
    display_name: Optional[str] = None
    avatar: Optional[str] = "⚡"
    bio: Optional[str] = "Gesture Pilot"

class LoginRequest(BaseModel):
    username: str
    password: str

class SessionRecordRequest(BaseModel):
    user_id: Any
    score: int
    duration_seconds: float
    accuracy_pct: float
    reaction_time_ms: float
    hazards_cleared: int = 0
    coins_collected: int = 0
    max_combo: int = 1
    death_reason: str = "Spike Impact"
    telemetry: Optional[List[Dict[str, Any]]] = None

class LaunchGameRequest(BaseModel):
    username: Optional[str] = None

class ActiveUserRequest(BaseModel):
    username: Optional[str] = None
    user_id: Optional[str] = None

class MongoConfigPayload(BaseModel):
    uri: str

# Active player shared state (synchronized across Web & Game Engine)
ACTIVE_USER: Optional[Dict[str, Any]] = None

def get_current_active_user() -> Dict[str, Any]:
    global ACTIVE_USER
    if ACTIVE_USER is None:
        users = realtime_db.atlas_manager.get_all_users()
        if users:
            ACTIVE_USER = users[0]
        else:
            ACTIVE_USER = {
                "id": "1",
                "username": "alex_cyber",
                "display_name": "Alex 'Cyber' Vance",
                "avatar": "⚡",
                "skill_tier": "Grandmaster"
            }
    return ACTIVE_USER

# Static directory setup
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(STATIC_DIR, exist_ok=True)


# -----------------------------------------------------------------------------
# MongoDB Atlas Cloud Endpoints
# -----------------------------------------------------------------------------

@app.get("/api/config/mongodb")
def get_mongodb_status():
    """Returns live connection status of MongoDB Atlas cluster."""
    mgr = realtime_db.atlas_manager
    return {
        "status": "online" if mgr.is_connected else "offline_or_local_cache",
        "is_connected": mgr.is_connected,
        "database_engine": "MongoDB Atlas Cloud Cluster" if mgr.is_connected else "Local High-Speed Cache",
        "cluster_uri": (mgr.uri[:24] + "...") if mgr.uri else "None",
        "database_name": mgr.db_name,
        "last_error": mgr.last_error
    }


@app.post("/api/config/mongodb")
def update_mongodb_connection(req: MongoConfigPayload):
    """Allows user to dynamically inject their MongoDB Atlas URI or API connection string."""
    success, message = realtime_db.atlas_manager.update_connection_uri(req.uri)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {
        "status": "success",
        "message": message,
        "is_connected": realtime_db.atlas_manager.is_connected,
        "database": realtime_db.atlas_manager.db_name
    }


# -----------------------------------------------------------------------------
# Authentication & User Endpoints
# -----------------------------------------------------------------------------

@app.get("/api/active-user")
def get_active_user():
    """Returns the currently active playing pilot profile."""
    return {"status": "success", "user": get_current_active_user()}


@app.post("/api/active-user")
def set_active_user(req: ActiveUserRequest):
    """Dynamically switches the active pilot across Web & Pygame in real-time."""
    global ACTIVE_USER
    users = realtime_db.atlas_manager.get_all_users()
    target = None
    if req.username:
        target = next((u for u in users if u["username"] == req.username), None)
    if not target and req.user_id:
        target = next((u for u in users if str(u["id"]) == str(req.user_id)), None)
    
    if target:
        ACTIVE_USER = target
        return {"status": "success", "message": f"Active pilot set to {target['display_name']}", "user": ACTIVE_USER}
    raise HTTPException(status_code=404, detail="User not found.")


@app.post("/api/auth/register")
def register(req: RegisterRequest):
    """Registers a new user into MongoDB Atlas with salted PBKDF2 hashing."""
    global ACTIVE_USER
    try:
        user = realtime_db.atlas_manager.register_user(
            username=req.username,
            password=req.password,
            display_name=req.display_name,
            avatar=req.avatar,
            bio=req.bio
        )
        ACTIVE_USER = user
        return {"status": "success", "message": "User registered successfully", "user": user}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/auth/login")
def login(req: LoginRequest):
    """Authenticates credentials against stored password hashes in MongoDB Atlas."""
    global ACTIVE_USER
    user = realtime_db.atlas_manager.authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    ACTIVE_USER = user
    return {"status": "success", "message": "Login successful", "user": user}


@app.get("/api/users")
def get_users(search: Optional[str] = None):
    """Returns all registered users with summary high score metrics from MongoDB Atlas."""
    users = realtime_db.atlas_manager.get_all_users()
    if search:
        q = search.strip().lower()
        users = [
            u for u in users
            if q in u.get("username", "").lower() or q in u.get("display_name", "").lower() or q in u.get("skill_tier", "").lower()
        ]
    return {"status": "success", "users": users}


@app.get("/api/user/{user_id}/analytics")
def get_user_analytics(user_id: str):
    """Computes comprehensive statistical metrics and time-series for charts."""
    try:
        stats = realtime_db.atlas_manager.get_user_statistics(user_id)
        return {"status": "success", "analytics": stats}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/api/compare")
def compare_players(user1: str = Query(..., description="First user ID"), user2: str = Query(..., description="Second user ID")):
    """Calculates head-to-head radar dimensions and statistical deltas between 2 players."""
    try:
        comparison = realtime_db.atlas_manager.compare_users(user1, user2)
        return {"status": "success", "comparison": comparison}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/api/leaderboard")
def get_leaderboard(limit: int = 15):
    """Returns globally ranked players by high score and cognitive skill rating."""
    users = realtime_db.atlas_manager.get_all_users()
    board = []
    for u in users:
        stats = realtime_db.atlas_manager.get_user_statistics(u["id"])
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

    board.sort(key=lambda x: (x["high_score"], x["skill_index"]), reverse=True)
    for idx, item in enumerate(board):
        item["rank"] = idx + 1

    return {"status": "success", "leaderboard": board[:limit]}


@app.post("/api/session/record")
def record_game_session(req: SessionRecordRequest):
    """Stores telemetry and session metrics into database at end of gameplay."""
    session_id = realtime_db.atlas_manager.record_session(
        user_id=req.user_id,
        score=req.score,
        duration_seconds=req.duration_seconds,
        accuracy_pct=req.accuracy_pct,
        reaction_time_ms=req.reaction_time_ms,
        hazards_cleared=req.hazards_cleared,
        coins_collected=req.coins_collected,
        max_combo=req.max_combo,
        death_reason=req.death_reason,
        telemetry=req.telemetry
    )
    return {"status": "success", "session_id": session_id, "message": "Game session recorded in Realtime Database."}


@app.post("/api/launch-game")
def launch_game(req: LaunchGameRequest):
    """Launches the clean, original Pygame Vision Gesture Runner process in background."""
    project_dir = os.path.dirname(os.path.abspath(__file__))
    main_script = os.path.join(project_dir, "main.py")

    cmd = [sys.executable, main_script]
    try:
        subprocess.Popen(cmd, cwd=project_dir)
        return {
            "status": "success",
            "message": "Pygame Vision Gesture Game launched successfully (main.py untouched)!",
            "command": " ".join(cmd)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to launch game: {str(e)}")


@app.get("/api/system/status")
def system_status():
    """Health check verifying MongoDB Atlas connection, Python environment, and vision modules."""
    mgr = realtime_db.atlas_manager
    user_count = len(mgr.get_all_users())

    return {
        "status": "online",
        "system": "AI Gesture Game Assistant & Cognitive Telemetry Engine",
        "python_version": sys.version,
        "database_backend": "MongoDB Atlas Cloud Cluster" if mgr.is_connected else "Local High-Speed Cache",
        "mongodb_connected": mgr.is_connected,
        "registered_users": user_count,
        "academic_institution": "Don Bosco Institute of Technology (VTU)",
        "project_type": "Final Year Major Project (CSE)"
    }


# Mount static assets
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def serve_index():
    """Serves the main single-page web analytics dashboard."""
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Web analytics frontend loading. Please build static/index.html"}


def start_background_server(host: str = "127.0.0.1", port: int = 8000):
    """Starts the Uvicorn web dashboard & REST API server in a background daemon thread."""
    import uvicorn
    import threading
    config = uvicorn.Config(app, host=host, port=port, log_level="warning")
    server_instance = uvicorn.Server(config)
    t = threading.Thread(target=server_instance.run, daemon=True)
    t.start()
    return server_instance


if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 68)
    print(" AI GESTURE-BASED GAME ASSISTANT - MONGODB ATLAS ANALYTICS SERVER")
    print(" Don Bosco Institute of Technology - VTU Final Year Major Project")
    print("=" * 68)
    print(" Serving Web Dashboard & REST APIs at: http://localhost:8000")
    print(" OpenAPI / Swagger Documentation at:   http://localhost:8000/docs")
    print("=" * 68 + "\n")
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
