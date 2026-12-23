"""Care stats, gradual body condition, and digestion."""

from dataclasses import dataclass, field
from math import isfinite

from core.pet import State

FULLNESS_DECAY = 100 / (3 * 3600)   # empty after ~3 hours
ENERGY_DECAY = 100 / (5 * 3600)     # tired after ~5 hours awake
SLEEP_REGEN = 100 / (8 * 60)        # a full recharge takes an 8 minute nap
HAPPINESS_DECAY = 100 / (4 * 3600)
AWAY_FLOOR = 15.0  # being away for days never drops a need below this
HUNGRY_AT = 30.0
FULL_AT = 90.0
LEAN_TIME = 90 * 60
RECOVERY_TIME = 55 * 60
DIGESTION_TIME = 30.0
MEALS_PER_DROPPING = 3
MAX_PENDING = 8


def _clamp(value: float, floor: float = 0.0) -> float:
    return max(floor, min(100.0, value))


@dataclass
class Needs:
    fullness: float = 80.0
    energy: float = 90.0
    happiness: float = 80.0
    body_condition: float = 0.0  # -1 lean, 0 usual, +1 round
    digestion: list[float] = field(default_factory=list)
    digestion_meals: int = 0

    @property
    def body_label(self) -> str:
        if self.body_condition <= -0.3:
            return "Skinny"
        if self.body_condition >= 0.3:
            return "Round"
        return "Average"

    @property
    def hungry(self) -> bool:
        return self.fullness < HUNGRY_AT

    @property
    def tired(self) -> bool:
        return self.energy < 25

    @property
    def sad(self) -> bool:
        return self.happiness < 30

    def tick(self, dt: float, state: State):
        self._use_food(dt)
        for i, remaining in enumerate(self.digestion):
            self.digestion[i] = max(0.0, remaining - dt)
        if state == State.SLEEP:
            self.energy = _clamp(self.energy + SLEEP_REGEN * dt)
        else:
            self.energy = _clamp(self.energy - ENERGY_DECAY * dt)
        self.happiness = _clamp(self.happiness - HAPPINESS_DECAY * dt)

    def catch_up(self, seconds: float):
        """Apply time spent while the app was closed (the pet was awake and alone)."""
        seconds = max(0.0, seconds)
        self._use_food(seconds, min(self.fullness, AWAY_FLOOR))
        self.energy = _clamp(self.energy - ENERGY_DECAY * seconds, min(self.energy, AWAY_FLOOR))
        self.happiness = _clamp(self.happiness - HAPPINESS_DECAY * seconds, min(self.happiness, AWAY_FLOOR))

    def _use_food(self, seconds: float, floor: float = 0.0):
        # Split the interval at fullness thresholds so long absences and short
        # frame updates give the same result.
        until_normal = max(0.0, (self.fullness - FULL_AT) / FULLNESS_DECAY)
        until_hungry = max(0.0, (self.fullness - HUNGRY_AT) / FULLNESS_DECAY)
        normal_time = max(0.0, min(seconds, until_hungry) - until_normal)
        if self.body_condition >= 0:
            self.body_condition = max(0.0, self.body_condition - normal_time / RECOVERY_TIME)
        else:
            self.body_condition = min(0.0, self.body_condition + normal_time / RECOVERY_TIME)
        hungry_time = max(0.0, seconds - until_hungry)
        self.body_condition = max(-1.0, self.body_condition - hungry_time / LEAN_TIME)
        self.fullness = _clamp(self.fullness - FULLNESS_DECAY * seconds, floor)

    def fed(self, digests: bool = True):
        meal = self.fullness + 35
        surplus = max(0.0, meal - 100)
        self.body_condition = min(1.0, self.body_condition + surplus / 100)
        if self.body_condition < 0 and self.fullness < FULL_AT:
            self.body_condition = min(0.0, self.body_condition + 0.22)
        self.fullness = _clamp(meal)
        self.happiness = _clamp(self.happiness + 8)
        if digests:
            self.digestion_meals += 1
            if self.digestion_meals == MEALS_PER_DROPPING:
                self.digestion_meals = 0
                if len(self.digestion) < MAX_PENDING:
                    self.digestion.append(DIGESTION_TIME)

    def finish_digestion(self) -> bool:
        if self.digestion and self.digestion[0] <= 0:
            self.digestion.pop(0)
            return True
        return False

    def cheer(self, amount: float):
        self.happiness = _clamp(self.happiness + amount)

    def to_dict(self) -> dict:
        return {
            "fullness": round(self.fullness, 2),
            "energy": round(self.energy, 2),
            "happiness": round(self.happiness, 2),
            "body_condition": round(self.body_condition, 4),
            "digestion": [round(seconds, 2) for seconds in self.digestion],
            "digestion_meals": self.digestion_meals,
        }

    @classmethod
    def from_dict(cls, data: dict | None) -> "Needs":
        if not isinstance(data, dict):
            return cls()
        needs = cls()
        for key in ("fullness", "energy", "happiness", "body_condition"):
            value = data.get(key)
            if isinstance(value, (int, float)) and isfinite(value):
                if key == "body_condition":
                    needs.body_condition = max(-1.0, min(1.0, value))
                else:
                    setattr(needs, key, _clamp(value))
        digestion = data.get("digestion")
        if isinstance(digestion, list):
            needs.digestion = sorted(max(0.0, min(DIGESTION_TIME, v)) for v in digestion[:MAX_PENDING]
                                     if isinstance(v, (int, float)) and isfinite(v))
        meals = data.get("digestion_meals")
        if type(meals) is int:
            needs.digestion_meals = max(0, min(MEALS_PER_DROPPING - 1, meals))
        elif "digestion_meals" not in data:
            # Older saves queued a timer for every meal. Keep the third
            # timer of each group and credit the leftover meals.
            needs.digestion_meals = len(needs.digestion) % MEALS_PER_DROPPING
            needs.digestion = needs.digestion[MEALS_PER_DROPPING - 1::MEALS_PER_DROPPING]
        return needs
