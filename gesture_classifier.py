"""
Objective 2: Gesture Classification Engine
Analyzes 21 3D hand landmarks to recognize discrete and continuous gameplay gestures:
- Fist (Stop)
- Open Palm (Start / Boost)
- Thumb Up (Jump)
- Index Point (Shoot)
- Swipe / Tilt (Move Left / Right)
- Duck / Slide
"""

import math
import numpy as np
import config


class GestureClassifier:
    def __init__(self, velocity_threshold=config.VELOCITY_THRESHOLD):
        self.velocity_threshold = velocity_threshold

    def classify(self, landmarks, wrist_velocity=0.0, handedness="Right"):
        """
        Classifies the hand pose from 21 3D landmarks.
        
        Landmark indices:
            0: Wrist
            Thumb:  1 (CMC), 2 (MCP), 3 (IP), 4 (Tip)
            Index:  5 (MCP), 6 (PIP), 7 (DIP), 8 (Tip)
            Middle: 9 (MCP), 10 (PIP), 11 (DIP), 12 (Tip)
            Ring:   13 (MCP), 14 (PIP), 15 (DIP), 16 (Tip)
            Pinky:  17 (MCP), 18 (PIP), 19 (DIP), 20 (Tip)
            
        Returns:
            gesture_name (str): The recognized gesture label
            confidence (float): Confidence score [0.0 - 1.0]
            details (dict): Finger extension states and metrics
        """
        if landmarks is None or len(landmarks) < 21:
            return "None", 0.0, {}

        # Check finger extensions
        # For standard fingers (Index, Middle, Ring, Pinky), extended means Tip is higher (smaller y) than PIP
        index_extended = landmarks[8][1] < landmarks[6][1]
        middle_extended = landmarks[12][1] < landmarks[10][1]
        ring_extended = landmarks[16][1] < landmarks[14][1]
        pinky_extended = landmarks[20][1] < landmarks[18][1]

        # For Thumb, check distance from palm / CMC joint
        # Thumb is extended if distance between tip (4) and index MCP (5) or wrist (0) is high
        thumb_tip = np.array(landmarks[4])
        thumb_mcp = np.array(landmarks[2])
        wrist = np.array(landmarks[0])
        index_mcp = np.array(landmarks[5])

        thumb_extension_dist = np.linalg.norm(thumb_tip[:2] - index_mcp[:2])
        thumb_upward = (landmarks[4][1] < landmarks[3][1]) and (landmarks[4][1] < landmarks[2][1])
        
        # Check lateral thumb extension based on handedness
        if handedness == "Right":
            thumb_extended = (landmarks[4][0] < landmarks[3][0]) or (thumb_extension_dist > 0.12)
        else:
            thumb_extended = (landmarks[4][0] > landmarks[3][0]) or (thumb_extension_dist > 0.12)

        extended_count = sum([index_extended, middle_extended, ring_extended, pinky_extended])

        details = {
            "thumb": thumb_extended,
            "thumb_up": thumb_upward,
            "index": index_extended,
            "middle": middle_extended,
            "ring": ring_extended,
            "pinky": pinky_extended,
            "extended_count": extended_count,
            "wrist_velocity": wrist_velocity,
            "wrist_x": landmarks[0][0]
        }

        # 1. Check dynamic swipe velocity first
        if abs(wrist_velocity) > self.velocity_threshold:
            if wrist_velocity < -self.velocity_threshold:
                return "Swipe Left", 0.90, details
            elif wrist_velocity > self.velocity_threshold:
                return "Swipe Right", 0.90, details

        # 2. Check Static Gesture Rules

        # Fist (Stop / Brake): All four fingers folded down + thumb folded/tucked
        if extended_count == 0 and not thumb_upward:
            return "Fist", 0.95, details

        # Open Palm (Start / Boost): All fingers extended upward
        if extended_count == 4 and (thumb_extended or thumb_upward):
            return "Open Palm", 0.96, details

        # Thumb Up (Jump): Thumb pointed up, other four fingers closed
        if extended_count == 0 and (thumb_upward or thumb_extended):
            return "Thumb Up", 0.92, details

        # Index Point / Finger Gun (Shoot): Index extended, Middle/Ring/Pinky folded
        if index_extended and not middle_extended and not ring_extended and not pinky_extended:
            return "Index Point", 0.93, details

        # Peace / Two Fingers (Slide / Duck): Index & Middle extended, Ring & Pinky folded
        if index_extended and middle_extended and not ring_extended and not pinky_extended:
            # Check if pointing downward or held
            return "Slide / Duck", 0.91, details

        # Hand spatial tilt / offset for movement (if hand held to far left or right of camera)
        wrist_x = landmarks[0][0]
        if wrist_x < 0.35:
            return "Move Left", 0.88, details
        elif wrist_x > 0.65:
            return "Move Right", 0.88, details

        # General open hand (3 or 4 fingers up)
        if extended_count >= 3:
            return "Open Palm", 0.87, details

        return "Unknown", 0.50, details
