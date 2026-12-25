"""
AeroVision AI: Unified All-in-One Real-Time Gesture Game & Cognitive Cloud Platform
Don Bosco Institute of Technology - VTU Final Year Major Project

Unified Execution Entrypoint:
1. Connects to MongoDB Atlas Cloud Database (configured in .env) with local SQLite fallback.
2. Launches FastAPI REST API & Interactive Web Dashboard in background thread on http://localhost:8000.
3. Automatically synchronizes real-time user login, registration, and active playing pilot.
4. Executes MediaPipe 3D Hand Landmark Tracking, geometric gesture classification & input mapping.
5. Runs 2D Pygame Cyber Simulator, AI Heuristic Coach, and logs telemetry directly to MongoDB Atlas.
"""

import os
import sys
import time
import socket
import threading
import argparse
import webbrowser
import cv2
import pygame
import numpy as np

# Ensure UTF-8 output encoding on Windows console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import config
import database
import realtime_db
import server
from hand_tracker import HandTracker
from gesture_classifier import GestureClassifier
from input_mapper import InputMapper
from ai_coach import AICoach
from game_engine import GameEngine


def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    """Checks whether a TCP port is currently open and bound."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def start_unified_web_server(port: int = 8000) -> bool:
    """
    Initializes FastAPI and Uvicorn server in a background daemon thread.
    Returns True if started or already running, False otherwise.
    """
    if is_port_in_use(port):
        print(f"[*] Port {port} is already active. Connected to existing dashboard service.")
        return True

    try:
        server.start_background_server(host="0.0.0.0", port=port)
        # Give thread 400ms to spin up
        time.sleep(0.4)
        return True
    except Exception as e:
        print(f"[SERVER NOTICE] Could not start background web server: {e}")
        return False


def print_banner(active_user, web_url: str):
    mgr = realtime_db.atlas_manager
    cloud_status = "🟢 ONLINE (Connected)" if mgr.is_connected else "🟡 LOCAL CACHE (Cloud Offline)"
    db_name = mgr.db_name if mgr.is_connected else "SQLite Local Fallback"

    print("\n" + "=" * 74)
    print("   AEROVISION AI: ALL-IN-ONE GESTURE GAMING & COGNITIVE TELEMETRY")
    print("   Department of Computer Science & Engineering - DBIT / VTU Major Project")
    print("=" * 74)
    print(f" [DATABASE] MongoDB Atlas Cloud: {cloud_status}")
    print(f"            Cluster DB:          {db_name}")
    print(f" [WEB HUB]  Live Analytics:      {web_url}")
    print(f"            API / Swagger Docs:  {web_url}/docs")
    print(f" [PILOT]    Active Player:       {active_user.get('display_name', active_user.get('username'))} (@{active_user.get('username')})")
    print(f"            Skill Tier:          {active_user.get('skill_tier', 'Bronze')}")
    print("-" * 74)
    print(" [*] TIP: Real-time in-game user login & score comparison are active!")
    print("     Press [L] in the game window to switch or register pilots anytime!")
    print("     Press [F11] or click Maximize [🗖] to EXPAND the screen to Fullscreen!")
    print(f"     Optional Web Dashboard also available at: {web_url}")
    print("-" * 74)
    print(" SCREEN & WINDOW CONTROLS:")
    print("   [F11] / Maximize   -> Toggle Fullscreen Mode (Expands to Entire Screen)")
    print("   [L]                -> In-Game Pilot Switch & Cloud Registration")
    print("   [C]                -> Toggle Head-to-Head Duel Comparison on Game Over")
    print("-" * 74)
    print(" GESTURE CONTROLS:")
    print("   [Open Palm]        -> Start / Resume Game")
    print("   [Fist]             -> Pause / Stop Game")
    print("   [Thumb Up]         -> Jump over Ground Obstacles")
    print("   [Index Point]      -> Plasma Blast against Flying Drones")
    print("   [Two Fingers/Down] -> Slide / Duck Under Aerial Threats")
    print("   [Hand Left/Right]  -> Horizontal Lane Maneuvering")
    print("   [ESC] / Close Window to Exit & Save Real-Time Telemetry\n" + "=" * 74 + "\n")


def main():
    parser = argparse.ArgumentParser(description="AeroVision AI All-In-One Launcher")
    parser.add_argument("--user", type=str, default=None, help="Pilot username (e.g., alex_cyber, sarah_reflex)")
    parser.add_argument("--port", type=int, default=8000, help="Web Dashboard server port (default: 8000)")
    parser.add_argument("--no-server", action="store_true", help="Run vision game only without background web server")
    parser.add_argument("--server-only", action="store_true", help="Run analytics web server only without Pygame")
    parser.add_argument("--open-browser", action="store_true", help="Automatically open web dashboard in default browser")
    parser.add_argument("--fullscreen", action="store_true", help="Launch in true Fullscreen mode (or press F11 anytime)")
    parser.add_argument("--width", type=int, default=None, help="Custom window width (default from config: 1440)")
    parser.add_argument("--height", type=int, default=None, help="Custom window height (default from config: 860)")
    args = parser.parse_args()

    port = args.port
    web_url = f"http://localhost:{port}"

    # 1. Initialize Relational & Cloud Database Layers
    database.init_db()
    database.seed_default_data()

    # 2. Server-Only Headless Mode
    if args.server_only:
        import uvicorn
        print("Starting AeroVision Web Analytics Server in foreground mode...")
        print(f"Live Dashboard: {web_url}")
        uvicorn.run("server:app", host="0.0.0.0", port=port, reload=True)
        return

    # 3. Start Unified Web Analytics Server in Background
    if not args.no_server:
        print("[1] Initializing Background Cloud Web Server...")
        start_unified_web_server(port=port)
        if getattr(args, "open_browser", False):
            webbrowser.open(web_url)

    # 4. Resolve Active User Profile from Cloud/Local DB
    all_users = realtime_db.atlas_manager.get_all_users()
    active_user = None

    if args.user:
        active_user = next((u for u in all_users if u["username"].lower() == args.user.lower()), None)
        if not active_user:
            print(f"[NOTICE] Pilot '{args.user}' not found. Defaulting to primary pilot.")

    if not active_user:
        active_user = server.get_current_active_user()

    server.ACTIVE_USER = active_user

    # 5. Display Unified System Banner
    print_banner(active_user, web_url)

    # 6. Initialize Computer Vision & Game Components
    print("[2] Initializing MediaPipe Hand Landmark Tracker...")
    tracker = HandTracker()

    print("[3] Initializing Gesture Classifier & Keystroke Input Mapper...")
    classifier = GestureClassifier()
    mapper = InputMapper(enable_pyautogui=True)

    print("[4] Initializing AI Coaching Assistant Layer...")
    coach = AICoach()

    print("[5] Initializing Pygame Cyber Arcade Engine (Linked with Cloud DB)...")
    game = GameEngine(
        width=args.width or config.GAME_WIDTH,
        height=args.height or config.GAME_HEIGHT,
        user=active_user,
        fullscreen=args.fullscreen
    )

    # 7. Open Webcam Video Stream
    print("[6] Opening Webcam Stream...")
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, config.TARGET_FPS)

    if not cap.isOpened():
        print("[WARNING] Could not open webcam. Game running in keyboard/simulated mode.")
        webcam_available = False
    else:
        print("[SUCCESS] Webcam initialized successfully at 30+ FPS!")
        webcam_available = True

    running = True
    fps_timer = time.time()
    frame_count = 0
    actual_fps = 30.0

    try:
        while running:
            # 1. Process Pygame Window Events (Keyboard, Mouse & In-Game Modals)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                else:
                    handled = game.handle_event(event)
                    if not handled and event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE and not game.in_login_modal:
                            running = False
                        elif event.key == pygame.K_RETURN:
                            game.handle_action("START")
                        elif event.key == pygame.K_s:
                            game.handle_action("STOP")
                        elif event.key == pygame.K_SPACE:
                            game.handle_action("JUMP")
                        elif event.key == pygame.K_f:
                            game.handle_action("SHOOT")
                        elif event.key == pygame.K_DOWN:
                            game.handle_action("SLIDE")
                        elif event.key == pygame.K_LEFT:
                            game.handle_action("MOVE_LEFT")
                        elif event.key == pygame.K_RIGHT:
                            game.handle_action("MOVE_RIGHT")

            # 2. Capture & Process Webcam Frame for Hand Landmarks
            if webcam_available:
                ret, frame = cap.read()
                if ret:
                    # Flip frame horizontally for natural mirror feel
                    frame = cv2.flip(frame, 1)

                    # MediaPipe tracking + temporal smoothing
                    annotated_frame, landmarks, raw_lm, handedness = tracker.process_frame(frame)
                    wrist_vel = tracker.get_wrist_velocity()

                    # Gesture Classification
                    gesture_name, conf, details = classifier.classify(landmarks, wrist_vel, handedness)

                    # Input Mapping & Keystroke Simulation
                    action, label = mapper.process_gesture(gesture_name)

                    if action:
                        game.handle_action(action)

                    # Update Game HUD with active gesture status
                    game.active_gesture_text = gesture_name
                    game.active_gesture_action = label
                    game.active_gesture_conf = conf

                    # Convert OpenCV BGR frame to Pygame Surface for in-game PiP
                    pip_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
                    pip_rgb = np.rot90(pip_rgb)
                    pip_surface = pygame.surfarray.make_surface(pip_rgb)
                    game.cam_surface = pip_surface

            # 3. Synchronize Active Pilot with Web Dashboard in Real-Time
            if frame_count % 30 == 0 and server.ACTIVE_USER:
                current_server_user = server.ACTIVE_USER
                if str(game.user.get("id")) != str(current_server_user.get("id")):
                    game.set_user(current_server_user)

            # 4. AI Coaching Analysis
            current_state = game.get_state()
            coach_tip = coach.analyze_game_state(current_state)
            game.ai_coach_tip = coach_tip

            # 5. Update Game Physics & Render Frame
            game.update()
            game.draw()

            # FPS calculation
            frame_count += 1
            if time.time() - fps_timer >= 1.0:
                actual_fps = frame_count / (time.time() - fps_timer)
                frame_count = 0
                fps_timer = time.time()

    except KeyboardInterrupt:
        print("\n[INTERRUPT] Shutting down application gracefully...")

    finally:
        print("Cleaning up resources...")
        if webcam_available:
            cap.release()
        tracker.close()
        mapper.reset()
        pygame.quit()
        cv2.destroyAllWindows()
        print("System shutdown complete.")


if __name__ == "__main__":
    main()
