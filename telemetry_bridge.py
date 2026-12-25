"""
External Real-Time Telemetry Adapter & MongoDB Atlas Sync Service
Department of Computer Science & Engineering - DBIT / VTU (Major Project)

Operates completely decoupled from main.py:
- Connects to MongoDB Atlas Cloud Cluster
- Listens to real-time change streams or pushes session telemetry
- Emits live cognitive reflex scores & radar metrics
- Allows manual or automated session pushes without modifying main.py
"""

import sys
import time
import argparse
import realtime_db

def print_banner():
    print("=" * 68)
    print("  AEROVISION AI: REAL-TIME CLOUD TELEMETRY ADAPTER (MONGODB ATLAS)")
    print("  VTU Final Year Major Project - Department of CSE (DBIT)")
    print("=" * 68)

def show_status():
    mgr = realtime_db.atlas_manager
    print(f"\n[STATUS] Cloud Connection: {'🟢 CONNECTED' if mgr.is_connected else '🟡 LOCAL CACHE / AWAITING ATLAS URI'}")
    print(f"[STATUS] Active Database:  {mgr.db_name}")
    print(f"[STATUS] Backend URI:      {mgr.uri[:30]}...")
    if mgr.last_error:
        print(f"[STATUS] Notice:          {mgr.last_error}")
    print(f"[STATUS] Registered Pilots: {len(mgr.get_all_users())}\n")

def push_sample_session(username: str = "alex_cyber", score: int = 1500, reaction_ms: float = 230.5):
    mgr = realtime_db.atlas_manager
    users = mgr.get_all_users()
    target = next((u for u in users if u["username"] == username), None)
    if not target:
        print(f"[ERROR] Pilot '{username}' not found.")
        return

    print(f"[SENDING] Pushing real-time session for {target['display_name']} to MongoDB Atlas...")
    sess_id = mgr.record_session(
        user_id=target["id"],
        score=score,
        duration_seconds=65.4,
        accuracy_pct=96.5,
        reaction_time_ms=reaction_ms,
        hazards_cleared=22,
        coins_collected=15,
        max_combo=11,
        death_reason="Laser Barrier",
        telemetry=[
            {"gesture_name": "Thumb Up", "confidence": 0.96, "latency_ms": 28.0},
            {"gesture_name": "Index Point", "confidence": 0.94, "latency_ms": 31.0}
        ]
    )
    print(f"[SUCCESS] Real-Time Session committed with ID: {sess_id}!")
    print(f" View updated live charts at: http://localhost:8000\n")

def interactive_mode():
    print_banner()
    show_status()
    print("Commands:")
    print("  1. status           -> Check MongoDB Atlas cloud status")
    print("  2. set-uri <URI>    -> Connect your MongoDB Atlas Connection String")
    print("  3. push <score>     -> Push real-time game telemetry for active player")
    print("  4. leaderboard      -> View live real-time leaderboard")
    print("  5. exit             -> Exit adapter\n")

    while True:
        try:
            cmd = input("Atlas-Telemetry> ").strip()
            if not cmd:
                continue
            parts = cmd.split(" ", 1)
            action = parts[0].lower()

            if action in ["exit", "quit", "q"]:
                break
            elif action == "status":
                show_status()
            elif action == "set-uri":
                if len(parts) < 2:
                    print("Usage: set-uri <mongodb+srv://...>")
                else:
                    success, msg = realtime_db.atlas_manager.update_connection_uri(parts[1])
                    print(f"[{'SUCCESS' if success else 'ERROR'}] {msg}")
            elif action == "push":
                score = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1450
                push_sample_session("alex_cyber", score=score, reaction_ms=232.0)
            elif action == "leaderboard":
                board = realtime_db.atlas_manager.get_all_users()
                print("\nLIVE REAL-TIME LEADERBOARD:")
                for idx, u in enumerate(board[:5], 1):
                    print(f" #{idx} {u['display_name']} ({u['username']}) - High: {u['high_score']} pts | Games: {u['total_games']}")
                print()
            else:
                print(f"Unknown command: {action}")
        except (KeyboardInterrupt, EOFError):
            break

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AeroVision Real-Time Telemetry Adapter")
    parser.add_argument("--push", action="store_true", help="Push a test session and exit")
    parser.add_argument("--score", type=int, default=1450, help="Score for sample push")
    parser.add_argument("--uri", type=str, default=None, help="Set MongoDB Atlas URI")
    args = parser.parse_args()

    if args.uri:
        realtime_db.atlas_manager.update_connection_uri(args.uri)
    
    if args.push:
        push_sample_session(score=args.score)
    else:
        interactive_mode()
