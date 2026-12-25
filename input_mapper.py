"""
Objective 2: Gesture-to-Command Input Mapper
Maps recognized gestures to simulated OS keystrokes via PyAutoGUI and provides
direct event dispatching for the internal game loop.
Features zero-latency mode and cooldown debouncing.
"""

import time
import pyautogui
import config

# Configure PyAutoGUI for zero-latency gaming interaction
pyautogui.PAUSE = 0
pyautogui.FAILSAFE = False


class InputMapper:
    def __init__(self, cooldown_frames=config.GESTURE_COOLDOWN_FRAMES, enable_pyautogui=True):
        self.cooldown_frames = cooldown_frames
        self.enable_pyautogui = enable_pyautogui
        self.cooldown_counter = 0
        self.last_gesture = None
        self.last_action_time = 0
        self.current_continuous_key = None

        # Gesture to Keyboard Mapping Table (Matching Project Report Table 4.1)
        self.mapping_table = {
            "Fist": {"key": config.KEY_STOP, "action": "STOP", "discrete": True, "label": "Stop (S)"},
            "Open Palm": {"key": config.KEY_START, "action": "START", "discrete": True, "label": "Start (Enter)"},
            "Thumb Up": {"key": config.KEY_JUMP, "action": "JUMP", "discrete": True, "label": "Jump (Space)"},
            "Index Point": {"key": config.KEY_SHOOT, "action": "SHOOT", "discrete": True, "label": "Shoot (F)"},
            "Swipe Left": {"key": config.KEY_MOVE_LEFT, "action": "MOVE_LEFT", "discrete": True, "label": "Move Left (←)"},
            "Swipe Right": {"key": config.KEY_MOVE_RIGHT, "action": "MOVE_RIGHT", "discrete": True, "label": "Move Right (→)"},
            "Move Left": {"key": config.KEY_MOVE_LEFT, "action": "MOVE_LEFT", "discrete": False, "label": "Hold Left (←)"},
            "Move Right": {"key": config.KEY_MOVE_RIGHT, "action": "MOVE_RIGHT", "discrete": False, "label": "Hold Right (→)"},
            "Slide / Duck": {"key": config.KEY_SLIDE, "action": "SLIDE", "discrete": False, "label": "Slide (↓)"}
        }

    def process_gesture(self, gesture_name):
        """
        Receives recognized gesture name, checks cooldowns, and executes
        corresponding keystroke event.
        
        Returns:
            action_triggered (str or None): The gameplay action name if triggered
            action_label (str): User-friendly display string
        """
        if self.cooldown_counter > 0:
            self.cooldown_counter -= 1

        if gesture_name not in self.mapping_table:
            self._release_continuous_key()
            self.last_gesture = gesture_name
            return None, "Idle"

        mapping = self.mapping_table[gesture_name]
        action = mapping["action"]
        key = mapping["key"]
        is_discrete = mapping["discrete"]
        label = mapping["label"]

        if is_discrete:
            # Discrete actions (Jump, Shoot, Stop, Start) require cooldown
            if self.cooldown_counter == 0 and gesture_name != self.last_gesture:
                self._press_key(key)
                self.cooldown_counter = self.cooldown_frames
                self.last_gesture = gesture_name
                self.last_action_time = time.time()
                return action, label
            elif self.cooldown_counter == 0 and gesture_name == self.last_gesture:
                # If held continuously after cooldown resets, allow trigger
                self._press_key(key)
                self.cooldown_counter = self.cooldown_frames
                self.last_action_time = time.time()
                return action, label
        else:
            # Continuous actions (Hold Left, Hold Right, Slide)
            self._hold_key(key)
            self.last_gesture = gesture_name
            return action, label

        self.last_gesture = gesture_name
        return None, label

    def _press_key(self, key):
        """Simulate single key tap."""
        if not self.enable_pyautogui:
            return
        try:
            pyautogui.press(key)
        except Exception:
            pass

    def _hold_key(self, key):
        """Simulate holding a key."""
        if not self.enable_pyautogui:
            return
        try:
            if self.current_continuous_key and self.current_continuous_key != key:
                pyautogui.keyUp(self.current_continuous_key)
            pyautogui.keyDown(key)
            self.current_continuous_key = key
        except Exception:
            pass

    def _release_continuous_key(self):
        """Releases any currently held continuous key."""
        if not self.enable_pyautogui:
            return
        try:
            if self.current_continuous_key:
                pyautogui.keyUp(self.current_continuous_key)
                self.current_continuous_key = None
        except Exception:
            pass

    def reset(self):
        self._release_continuous_key()
        self.cooldown_counter = 0
        self.last_gesture = None
