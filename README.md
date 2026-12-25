
---

## 📌 Major Project Overview

**Gaming Asst** is a full-stack, enterprise-grade Human-Computer Interaction (HCI) and Cognitive Telemetry Platform. It transforms commercial webcam video into a touchless, zero-latency gaming interface while autonomously recording cognitive performance metrics, reaction latencies, and gesture accuracy into a **MongoDB Atlas Cloud Real-Time Database**.

Unlike basic toy scripts, this project is engineered using a **Decoupled Multi-Tier Architecture** where the core computer vision loop in [`main.py`](main.py) remains 100% clean and lightweight, while real-time cloud synchronization, player authentication, head-to-head statistical comparisons, and interactive 5-axis radar visualizations are handled asynchronously via dedicated telemetry adapters and a RESTful web portal.

---

## 🎯 The Five Major Project Objectives

| Objective | Title | Technical Description | Implementation Module |
| :--- | :--- | :--- | :--- |
| **Objective 1** | **Real-Time 3D Hand Landmark Tracking** | MediaPipe Tasks Vision API extracting 21 3D coordinates $(x, y, z)$ at 30+ FPS with Exponential Moving Average (EMA) temporal smoothing ($\alpha=0.65$) to eliminate sensor tremor. | [`hand_tracker.py`](hand_tracker.py) |
| **Objective 2** | **Geometric Gesture Classification & Input Virtualization** | Deterministic vector geometry and knuckle Euclidean distance heuristics mapped to sub-50ms non-blocking synthetic OS keystrokes via PyAutoGUI with adaptive debouncing. | [`gesture_classifier.py`](gesture_classifier.py)<br>[`input_mapper.py`](input_mapper.py) |
| **Objective 3** | **Cyber Arcade Simulator & Heuristic AI Coach** | 2D Pygame simulator featuring procedural obstacles, particle physics, and real-time Time-To-Impact (TTI) tactical advice. | [`game_engine.py`](game_engine.py)<br>[`ai_coach.py`](ai_coach.py) |
| **Objective 4** | **Real-Time Cloud Database & Cryptographic Security** | **MongoDB Atlas Cloud Database** with salted **PBKDF2-HMAC-SHA256 (100,000 iterations)** password hashing, change stream listeners, and immutable session telemetry logging. | [`realtime_db.py`](realtime_db.py)<br>[`database.py`](database.py) |
| **Objective 5** | **Cognitive Telemetry & Comparative Analytics Hub** | FastAPI backend with Chart.js dashboards computing **Cognitive Reaction Latency (ms)**, Student's t-test variance, 5-Axis Radar profiles, and global leaderboards. | [`server.py`](server.py)<br>[`telemetry_bridge.py`](telemetry_bridge.py)<br>`static/` |

---

## 🏛️ System Architecture

```mermaid
graph TD
    A[Webcam Feed 640x480 @ 30 FPS] --> B[MediaPipe 21 3D Hand Landmarker]
    B --> C[EMA Temporal Smoothing Filter]
    C --> D[Geometric Gesture Classifier]
    D --> E[Sub-50ms Input Mapper]
    E --> F[Pygame Cyber Simulator]
    F --> G[Heuristic AI Coach]
    F --> H[Cognitive Telemetry Engine]
    H --> I[MongoDB Atlas Real-Time Cloud DB]
    I --> J[FastAPI REST API Server]
    J --> K[Interactive Web Analytics Dashboard]
    K --> L[5-Axis Radar Comparison & Leaderboards]
```

---

## ✋ Gesture Control Cheat Sheet

| Hand Gesture | Visual Action | Game Command | Default Key | Detection Logic |
| :--- | :--- | :--- | :--- | :--- |
| **Open Palm** ✋ | Extended hand facing camera | **Start / Resume** | `Enter` | All 5 fingertips extended upward |
| **Fist** ✊ | Clenched hand | **Stop / Pause** | `S` | All fingertips folded below knuckles |
| **Thumb Up** 👍 | Thumb pointing up, fingers folded | **Jump** | `Space` | Thumb extended upward, 4 fingers folded |
| **Index Point** 👉 | Pointing index finger | **Shoot Plasma** | `F` | Index extended, 3 fingers folded |
| **Two Fingers / Down** ✌️ | Index + Middle extended | **Slide / Duck** | `Down Arrow` | Index & Middle up, slide under drones |
| **Hand Left / Right** ↔️ | Hand tilted or moved sideways | **Move Left / Right** | `←` / `→` | Wrist spatial offset / swipe velocity |

---

## 🍃 MongoDB Atlas Cloud Integration

The platform connects to **MongoDB Atlas Cloud Clusters** for real-time data persistence:
- **`users` Collection**: User credentials (PBKDF2 hash + unique 16-byte salt), display name, avatar emoji, and dynamic Skill Tier (*Grandmaster, Diamond, Gold, Silver, Bronze*).
- **`game_sessions` Collection**: Score, playtime duration, accuracy percentage, cognitive reaction latency in ms, obstacles dodged, and termination reason.
- **`live_telemetry` Collection**: Real-time confidence scores and per-gesture execution latencies.

### How to Connect Your MongoDB Atlas Keys:
1. Open the Web Dashboard at: **`http://localhost:8000`**
2. Click the **"🍃 MongoDB Atlas"** badge in the top navigation bar.
3. Paste your Atlas connection string:
   ```
   mongodb+srv://<username>:<password>@cluster0.mongodb.net/?retryWrites=true&w=majority
   ```
4. Click **"Connect & Sync to MongoDB Atlas"**. Local player sessions and leaderboards will automatically sync to your cloud cluster in real-time!
5. Or set the environment variable:
   ```bash
   set MONGODB_ATLAS_URI="mongodb+srv://<username>:<password>@cluster0.mongodb.net/?retryWrites=true&w=majority"
   ```

---

## 🚀 How to Run the System (All-In-One Unified Runner)

### 🌟 1-Click Launch Everything in One Command:
```bash
py -3.14 main.py
```
> **What this single command does:**
> 1. 🍃 **Connects to MongoDB Atlas Cloud Database** (credentials loaded automatically from `.env`).
> 2. 🌐 **Starts the FastAPI Web Analytics Dashboard** in the background on **`http://localhost:8000`** with real-time REST APIs & live charts.
> 3. 👤 **Synchronizes Real-Time User Login & Registration**: Switch pilots or register live in the browser dashboard or via CLI!
> 4. ✋ **Activates MediaPipe 21 3D Hand Landmark Tracking** with EMA temporal smoothing at 30+ FPS.
> 5. 🎮 **Launches the Cyber Arcade Simulator & Heuristic AI Coach**, autonomously persisting game sessions & gesture telemetry to MongoDB Atlas in real time!

#### Optional Command-Line Flags:
- Launch in true Fullscreen: `py -3.14 main.py --fullscreen`
- Launch with specific pilot: `py -3.14 main.py --user sarah_reflex`
- Custom screen size: `py -3.14 main.py --width 1600 --height 900`
- Auto-open dashboard in default browser: `py -3.14 main.py --open-browser`
- Run only the web dashboard & cloud APIs: `py -3.14 main.py --server-only`
- Run game only without web server: `py -3.14 main.py --no-server`

#### In-Game Window Controls:
- **`[F11]` / Maximize Button `[🗖]`**: Expand or toggle Fullscreen at any time.
- **Window Dragging**: The window uses `pygame.RESIZABLE`, so you can freely drag any edge or corner.
- **`[L]`**: Open the interactive In-Game Pilot Switch & Registration modal.
- **`[C]`**: Toggle between the 3-panel Summary and Head-to-Head Duel Comparison on Game Over.

---

### Automated Major Project Verification Suite (All 5 Objectives)
```bash
py -3.14 test_system.py
```

### Regenerate Academic Presentation Slides (16:9 Widescreen)
```bash
py -3.14 create_presentation.py
```

---

## 📂 Project Directory Structure

```
gaming asst/
├── config.py                 # System configurations, FPS, keybindings, theme colors
├── hand_tracker.py           # Objective 1: MediaPipe 21 3D landmark extractor & EMA filter
├── gesture_classifier.py     # Objective 2: Geometric & rule-based gesture recognizer
├── input_mapper.py           # Objective 2: PyAutoGUI sub-50ms keystroke dispatcher
├── ai_coach.py               # Objective 3: Real-time game state analyzer & tactical advisor
├── game_engine.py            # Objective 3: Pygame 2D demo runner, particles & camera PiP
├── main.py                   # Untouched, clean core vision game loop
├── realtime_db.py            # Objective 4: MongoDB Atlas Cloud real-time integration
├── database.py               # Objective 4: Local high-speed caching & PBKDF2 encryption
├── server.py                 # Objective 5: FastAPI REST & WebSocket analytics server
├── telemetry_bridge.py       # Objective 5: External decoupled cloud telemetry adapter
├── test_system.py            # Automated verification suite (All 5 objectives)
├── create_presentation.py    # Generates Project_Objectives.pptx presentation slides
├── Project_Objectives.pptx   # 16:9 Presentation ready for project guide & examiners
├── MAJOR_PROJECT_REPORT.md   # Complete Academic Project Report & Viva Defense Cheat Sheet
├── static/                   # Cyberpunk Web Analytics Frontend
│   ├── index.html            # Dashboard layout, modals, tabs, comparison studio
│   ├── style.css             # Glassmorphism cyber aesthetic styling
│   └── app.js                # Chart.js bindings, live telemetry & comparison logic
└── README.md                 # Project documentation
```

---

## 🎓 Why This Qualifies as a Final Year Major Project

1. **Multi-Disciplinary Synthesis**: Integrates Computer Vision (MediaPipe), Operating System Input Virtualization (PyAutoGUI), Artificial Intelligence (Spatial Heuristic TTI Engine), Cryptographic Security (PBKDF2-HMAC-SHA256), and Cloud NoSQL Engineering (MongoDB Atlas).
2. **Decoupled Architecture**: Strictly adheres to Software Engineering design patterns where the computer vision loop runs independently of cloud network latency.
3. **Cognitive Telemetry & HCI Metrics**: Formulates mathematical models for Human Reaction Latency (ms), Precision Accuracy (%), and 5-Axis Comparative Radar Profiling.
4. **Live Cloud Persistence**: Connects directly to real-time cloud databases with automated offline caching and change synchronization.
