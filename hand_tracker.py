"""
Objective 1: Real-Time Hand Landmark Detection using MediaPipe Tasks
Detects 21 precise 3D hand landmarks with landmark smoothing and visual skeleton rendering.
"""

import os
import urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
from collections import deque
import config

MODEL_PATH = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

# Standard 21 Hand Landmark Bones/Connections
HAND_CONNECTIONS = [
    # Thumb
    (0, 1), (1, 2), (2, 3), (3, 4),
    # Index finger
    (0, 5), (5, 6), (6, 7), (7, 8),
    # Middle finger
    (9, 10), (10, 11), (11, 12),
    # Ring finger
    (13, 14), (14, 15), (15, 16),
    # Pinky finger
    (0, 17), (17, 18), (18, 19), (19, 20),
    # Palm knuckles connections
    (5, 9), (9, 13), (13, 17)
]


class HandTracker:
    def __init__(
        self,
        max_num_hands=config.MAX_NUM_HANDS,
        min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
        smoothing_window=config.SMOOTHING_WINDOW_SIZE
    ):
        self.max_num_hands = max_num_hands
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        self.smoothing_window = smoothing_window

        # Ensure model exists
        self._ensure_model_exists()

        # Initialize MediaPipe HandLandmarker Task
        base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=self.max_num_hands,
            min_hand_detection_confidence=self.min_detection_confidence,
            min_hand_presence_confidence=self.min_detection_confidence,
            min_tracking_confidence=self.min_tracking_confidence
        )
        self.detector = vision.HandLandmarker.create_from_options(options)

        # Landmark history for deque smoothing (moving average filter)
        self.landmark_history = deque(maxlen=self.smoothing_window)
        self.wrist_x_history = deque(maxlen=10)

    def _ensure_model_exists(self):
        if not os.path.exists(MODEL_PATH):
            print(f"[INFO] Downloading MediaPipe hand landmarker model...")
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
            print("[INFO] Model downloaded successfully.")

    def process_frame(self, frame):
        """
        Processes a BGR video frame, extracts 21 3D hand landmarks,
        applies temporal moving-average smoothing, and renders neon skeleton overlay.
        
        Returns:
            annotated_frame: RGB/BGR frame with joints and skeleton drawn
            landmarks: list of 21 [x, y, z] normalized smoothed coordinates
            raw_landmarks: MediaPipe raw landmarks
            handedness: 'Left' or 'Right'
        """
        h, w, c = frame.shape
        # Convert OpenCV BGR frame to MediaPipe Image
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        # Detect hand landmarks
        detection_result = self.detector.detect(mp_image)

        annotated_frame = frame.copy()
        landmarks = None
        raw_landmarks = None
        handedness = "Right"

        if detection_result.hand_landmarks and len(detection_result.hand_landmarks) > 0:
            raw_landmarks = detection_result.hand_landmarks[0]
            if detection_result.handedness and len(detection_result.handedness) > 0:
                handedness = detection_result.handedness[0][0].category_name

            # Extract 21 coordinates (x, y, z)
            current_landmarks = np.array([
                [lm.x, lm.y, lm.z] for lm in raw_landmarks
            ], dtype=np.float32)

            # Temporal moving average smoothing to eliminate jitter & tremor
            self.landmark_history.append(current_landmarks)
            smoothed_landmarks = np.mean(self.landmark_history, axis=0)
            landmarks = smoothed_landmarks.tolist()

            # Track wrist x for swipe velocity calculation
            self.wrist_x_history.append(landmarks[0][0])

            # Draw visual skeleton on annotated frame
            self._draw_custom_landmarks(annotated_frame, landmarks, w, h)
        else:
            self.landmark_history.clear()
            self.wrist_x_history.clear()

        return annotated_frame, landmarks, raw_landmarks, handedness

    def _draw_custom_landmarks(self, frame, landmarks, w, h):
        """Draws neon cyber-styled joints and skeleton connections on the frame."""
        # Draw bones / connections
        for conn in HAND_CONNECTIONS:
            start_idx, end_idx = conn
            pt1 = (int(landmarks[start_idx][0] * w), int(landmarks[start_idx][1] * h))
            pt2 = (int(landmarks[end_idx][0] * w), int(landmarks[end_idx][1] * h))
            cv2.line(frame, pt1, pt2, (0, 240, 160), 2, cv2.LINE_AA)

        # Draw joints
        for i, lm in enumerate(landmarks):
            cx, cy = int(lm[0] * w), int(lm[1] * h)
            if i in [4, 8, 12, 16, 20]:  # Fingertips
                cv2.circle(frame, (cx, cy), 6, (0, 210, 255), -1, cv2.LINE_AA)
                cv2.circle(frame, (cx, cy), 8, (255, 255, 255), 1, cv2.LINE_AA)
            elif i == 0:  # Wrist
                cv2.circle(frame, (cx, cy), 7, (255, 75, 92), -1, cv2.LINE_AA)
            else:  # Knuckles
                cv2.circle(frame, (cx, cy), 4, (0, 255, 200), -1, cv2.LINE_AA)

    def get_wrist_velocity(self):
        """Calculates horizontal wrist velocity over the recent frame history."""
        if len(self.wrist_x_history) < 4:
            return 0.0
        return self.wrist_x_history[-1] - self.wrist_x_history[0]

    def close(self):
        self.detector.close()
