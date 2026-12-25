"""
Objective 3: AI Coaching Assistant Layer
Analyzes live game state (hazards, player state, velocity, timing) and generates
contextual real-time coaching tips and tactical feedback.
"""

import time


class AICoach:
    def __init__(self):
        self.current_tip = "Welcome! Show Open Palm to Start the Game."
        self.tip_category = "INFO"  # INFO, TIP, WARNING, URGENT, SUCCESS
        self.tip_timestamp = time.time()
        self.tip_duration = 3.5  # Seconds to hold a message before switching
        self.last_hazard_id = None
        self.consecutive_dodges = 0
        self.total_tips_issued = 0

    def analyze_game_state(self, game_state):
        """
        Evaluates the current game state and updates the active coaching tip.
        
        game_state dict includes:
            - state: "START", "PLAYING", "PAUSED", "GAMEOVER"
            - player_x, player_y: player coordinates
            - is_jumping, is_sliding: booleans
            - health: current health [0-100]
            - score: current score
            - obstacles: list of active obstacles (type, x, y, width, height, id)
            - nearest_obstacle: dict of closest upcoming obstacle
            - last_action: last gesture triggered
        """
        now = time.time()
        state = game_state.get("state", "START")
        
        # State: START Screen
        if state == "START":
            self.set_tip("Show Open Palm [Start] to Start the Game!", "INFO")
            return self.get_active_tip()

        # State: PAUSED
        if state == "PAUSED":
            self.set_tip("Game Paused. Show Open Palm to Resume.", "INFO")
            return self.get_active_tip()

        # State: GAMEOVER
        if state == "GAMEOVER":
            score = game_state.get("score", 0)
            if score > 500:
                self.set_tip(f"Awesome run ({score} pts)! Show Open Palm to play again.", "SUCCESS")
            else:
                self.set_tip("Game Over! Tip: React faster using Thumb Up to jump obstacles.", "WARNING")
            return self.get_active_tip()

        # State: PLAYING - Real-Time Hazard Analysis
        nearest = game_state.get("nearest_obstacle")
        player_x = game_state.get("player_x", 120)
        is_jumping = game_state.get("is_jumping", False)
        is_sliding = game_state.get("is_sliding", False)
        health = game_state.get("health", 100)

        if nearest:
            dist = nearest["x"] - player_x
            obs_type = nearest["type"]
            obs_id = nearest["id"]

            # Urgent Proximity (Distance < 220px)
            if 0 < dist < 220:
                if obs_type == "ground":
                    if not is_jumping:
                        self.set_tip(">> HAZARD CLOSE! Jump Now (Thumb Up)! <<", "URGENT", force=True)
                    else:
                        self.set_tip("[+] Great Jump Timing! Clear the hurdle!", "SUCCESS")
                elif obs_type == "drone":
                    if not is_sliding:
                        self.set_tip(">> DRONE INCOMING! Shoot (Index Point) or Slide! <<", "URGENT", force=True)
                    else:
                        self.set_tip("[+] Sliding underneath drone safely!", "SUCCESS")
                elif obs_type == "barrier":
                    self.set_tip(">> LASER BARRIER! Move Left / Right to dodge! <<", "URGENT", force=True)

            # Warning Proximity (Distance between 220px and 450px)
            elif 220 <= dist <= 450:
                if obs_type == "ground":
                    self.set_tip("[!] Ground Spike Ahead: Prepare to Jump (Thumb Up)", "WARNING")
                elif obs_type == "drone":
                    self.set_tip("[!] Aerial Drone Ahead: Prepare to Shoot or Slide", "WARNING")
                elif obs_type == "barrier":
                    self.set_tip("[!] Laser Ahead: Steer Left / Right to avoid", "WARNING")

        # General Health & Gameplay Advice (if no immediate hazard)
        elif now - self.tip_timestamp > self.tip_duration:
            if health < 40:
                self.set_tip("[!] Health Critical! Focus on precision dodges!", "URGENT")
            elif game_state.get("score", 0) > 300 and self.consecutive_dodges > 5:
                self.set_tip("[*] Combo Streak Active! Keep up the fast gestures!", "SUCCESS")
            else:
                # Cycle through tactical tips
                tips_pool = [
                    ("[TIP] Use Fist anytime to pause and reset your position.", "TIP"),
                    ("[TIP] Tilt hand left/right to adjust player lane position.", "TIP"),
                    ("[TIP] Quick Index Point fires plasma blasts at drones.", "TIP"),
                    ("[TIP] Thumb Up delivers an instant jump over ground spikes.", "TIP"),
                    ("[INFO] Keep hand centered in webcam frame for optimal tracking.", "INFO")
                ]
                tip_text, tip_cat = tips_pool[self.total_tips_issued % len(tips_pool)]
                self.set_tip(tip_text, tip_cat)

        return self.get_active_tip()

    def set_tip(self, text, category="INFO", force=False):
        """Updates the active tip if expired or forced by high-urgency events."""
        now = time.time()
        # High urgency alerts override lower priority tips immediately
        priority = {"URGENT": 4, "WARNING": 3, "SUCCESS": 2, "TIP": 1, "INFO": 0}
        curr_prio = priority.get(self.tip_category, 0)
        new_prio = priority.get(category, 0)

        if force or new_prio > curr_prio or (now - self.tip_timestamp > self.tip_duration):
            self.current_tip = text
            self.tip_category = category
            self.tip_timestamp = now
            self.total_tips_issued += 1

    def get_active_tip(self):
        return {
            "text": self.current_tip,
            "category": self.tip_category,
            "timestamp": self.tip_timestamp
        }
