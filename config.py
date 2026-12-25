"""
Configuration settings for AI Gesture-Based Game Assistant
Don Bosco Institute of Technology - VTU Final Year Project
"""

# Video & Webcam Settings
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
TARGET_FPS = 30

# MediaPipe Hand Tracking Configuration
MAX_NUM_HANDS = 1
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.7
SMOOTHING_WINDOW_SIZE = 5  # Moving average window to eliminate tremor/jitter

# Gesture Debounce & Cooldown Settings
GESTURE_COOLDOWN_FRAMES = 12  # Cooldown between discrete triggered actions (e.g. shoot/jump)
VELOCITY_THRESHOLD = 0.035    # Normalized screen-width velocity for swipe detection

# Key Bindings (Simulated Keyboard Inputs)
KEY_START = 'return'    # Open Palm -> Start / Resume
KEY_STOP = 's'          # Fist -> Stop / Pause
KEY_JUMP = 'space'      # Thumb Up -> Jump
KEY_SHOOT = 'f'         # Index Point -> Shoot projectile
KEY_MOVE_LEFT = 'left'  # Swipe Left / Hand tilted left
KEY_MOVE_RIGHT = 'right'# Swipe Right / Hand tilted right
KEY_SLIDE = 'down'      # Slide / Duck gesture

# Game Window Dimensions (Comfortable Desktop Window with room for Taskbar & Title bar)
GAME_WIDTH = 1360
GAME_HEIGHT = 760

# Color Palette (Futuristic Dark / Cyber Aesthetic)
COLOR_BG = (18, 22, 32)
COLOR_FLOOR = (45, 55, 72)
COLOR_PLAYER = (0, 210, 255)
COLOR_OBSTACLE = (255, 75, 92)
COLOR_DRONE = (255, 170, 0)
COLOR_BULLET = (255, 230, 0)
COLOR_COIN = (255, 215, 0)
COLOR_HUD_BG = (10, 15, 25, 200)
COLOR_TEXT = (240, 245, 255)
COLOR_ACCENT = (0, 240, 160)
COLOR_WARNING = (255, 70, 70)
COLOR_COACH_BOX = (20, 30, 48)
COLOR_COACH_BORDER = (0, 180, 255)
