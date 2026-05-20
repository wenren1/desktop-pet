import json
import os
import time

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "pet_status.json")

DECAY = {"hunger": 10, "thirst": 8, "mood": 30}  # seconds per -1
RECOVER = {"hunger": 30, "thirst": 30}            # +N per feed/drink


class PetStatus:
    def __init__(self):
        self.hunger = 100
        self.thirst = 100
        self.mood = 100
        self.last_tick = time.time()
        self.load()

    def tick(self):
        now = time.time()
        elapsed = now - self.last_tick
        self.last_tick = now

        self.hunger = max(0, self.hunger - elapsed / DECAY["hunger"])
        self.thirst = max(0, self.thirst - elapsed / DECAY["thirst"])
        self.mood = max(0, min(100, (self.hunger + self.thirst) / 2))
        self.save()

    def feed(self):
        self.hunger = min(100, self.hunger + RECOVER["hunger"])
        self.save()

    def drink(self):
        self.thirst = min(100, self.thirst + RECOVER["thirst"])
        self.save()

    def save(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({"hunger": round(self.hunger, 2), "thirst": round(self.thirst, 2),
                       "mood": round(self.mood, 2)}, f)

    def load(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                self.hunger = d.get("hunger", 100)
                self.thirst = d.get("thirst", 100)
                self.mood = d.get("mood", 100)
            except (json.JSONDecodeError, KeyError):
                pass
