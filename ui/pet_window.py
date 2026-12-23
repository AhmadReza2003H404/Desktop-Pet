"""A small transparent, frameless, always-on-top window that hosts one pet."""

from __future__ import annotations

import datetime
import math
import random
import time
from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QCursor, QGuiApplication, QPainter
from PySide6.QtWidgets import QMenu, QWidget

from core.behavior import Brain, Mode, is_night
from core.needs import Needs
from core import progress
from core.pet import Pet, PetView, State
from core.physics import Body
from ui.effects import Effects
from ui.food import Food
from ui.menu import SIZES, fill_menu

if TYPE_CHECKING:
    from ui.app import PetApp

FRAME_MS = 32
THROW_SAMPLE_SECONDS = 0.08  # how much recent drag movement counts towards a throw
DRAG_THRESHOLD = 6           # px the mouse must move before a click becomes a drag
STROKE_PER_HEART = 350       # px of rubbing the mouse over the pet per heart
BIG_THROW = 1400             # px/s
PLAY_MARKS = {"play_pounce": "✦", "play_swat": "✧", "play_nibble": "·", "play_scratch": "╱"}


def _ordinal(n: int) -> str:
    return "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


class PetWindow(QWidget):
    def __init__(self, app: PetApp, pet: Pet, name: str, size: str, needs: Needs,
                 mode: Mode = Mode.WANDER, x: float | None = None, love: float = 0.0, hat: str = "none",
                 adopted: datetime.date | None = None, celebrated: list[str] | None = None, hidden: bool = False):
        super().__init__(
            None,
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool  # no taskbar / alt-tab entry
            | Qt.X11BypassWindowManagerHint,  # GNOME won't reposition or stack it
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)  # hover events, for stroking

        self.app = app
        self.hidden = hidden
        self.pet_name = name
        self.size_name = size
        self.needs = needs
        self.love = love
        self.adopted = adopted or datetime.date.today()
        self.celebrated = set(celebrated or [])  # occasions already partied for
        self.hat = hat if progress.hat_allowed(hat, love) else "none"
        self.effects = Effects()
        self.food: Food | None = None
        self.menu: QMenu | None = None

        area = self._area()
        start_x = x if x is not None else area.center().x() - pet.width / 2
        self.body = Body(x=start_x, y=area.top(), w=pet.width, h=pet.height)
        self.pet = pet
        pet.hat = self.hat
        self.brain = Brain(pet, needs)
        self.brain.mode = mode
        self.setFixedSize(pet.width, pet.height)
        self._sync_position()

        self.start = time.monotonic()
        self.last_tick = self.start
        self.press_pos: QPointF | None = None
        self.dragging = False
        self.grab_offset = QPointF()
        self.drag_trail: list[tuple[float, QPointF]] = []
        self.last_hover: QPointF | None = None
        self.stroke = 0.0
        self.chat_in = random.uniform(20, 60)
        self.power_left = 0.0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    # --- setup ---------------------------------------------------------------

    def change_look(self, cls: type[Pet], variant: str, size: str):
        if (type(self.pet), self.pet.variant, self.size_name) == (cls, variant, size):
            return
        self.size_name = size
        self.set_pet(cls(variant, SIZES[size]))

    def set_pet(self, pet: Pet):
        """Change the sprite while keeping its current position and activity."""
        area = self._area()
        dx = (self.body.w - pet.width) / 2
        dy = self.body.h - pet.height
        resized = bool(dx or dy)
        species_changed = type(self.pet) is not type(pet)
        self.pet = pet
        if not pet.leaves_droppings:
            self.needs.digestion.clear()
            self.needs.digestion_meals = 0
        pet.hat = self.hat
        self.brain.pet = pet
        if resized:
            self.body.w, self.body.h = pet.width, pet.height
            self.body.x = self.body.clamp_x(area, self.body.x + dx)
            self.body.y = max(area.top(), min(self.body.floor(area), self.body.y + dy))
            self.brain.target_x = self.body.clamp_x(area, self.brain.target_x + dx)
            if self.dragging:
                self.grab_offset -= QPointF(dx, dy)
            self.setFixedSize(pet.width, pet.height)
            self._sync_position()
        if (species_changed or resized) and self.brain.special:
            if self.body.on_ground(area):
                self.brain.set_state(State.IDLE, 2.0)
            else:
                self.brain.release()
        self.update()
        self.app.pet_changed(self)

    def show_all(self):
        if self.hidden or self.app.pets_hidden:
            return
        self.show()
        self._sync_effects()
        if self.food:
            self.food.show()
        if not self.timer.isActive():
            self.last_tick = time.monotonic()
            self.timer.start(FRAME_MS)

    def hide_all(self):
        self.timer.stop()
        self._cancel_drag()
        if self.menu is not None:
            self.menu.close()
        self.hide()
        self.effects.hide()
        if self.food:
            self.food.hide()

    def close_all(self):
        self.hide_all()
        for w in (self.effects, self.food):
            if w:
                w.close()
        self.close()

    def _area(self):
        screen = QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def _sync_position(self):
        x, y = round(self.body.x), round(self.body.y)
        if (self.x(), self.y()) != (x, y):
            self.move(x, y)

    def _sync_effects(self):
        if self.effects.busy:
            self.effects.place(self.geometry())
            if not self.effects.isVisible():
                self.effects.show()
            self.effects.update()
        elif self.effects.isVisible():
            self.effects.hide()

    def _cancel_drag(self):
        if self.dragging:
            self.body.vx = self.body.vy = 0
            self.brain.release()
            self.unsetCursor()
        self.dragging = False
        self.press_pos = None
        self.drag_trail.clear()

    # --- actions (menu, tray) -----------------------------------------------

    def say(self, kind: str):
        options = self.pet.lines.get(kind) or Pet.lines.get(kind)
        if options:
            self.effects.say(random.choice(options))
            if random.random() < 0.6:
                self.app.sounds.play(self.pet.voice)

    @property
    def level(self) -> int:
        return progress.level_for(self.love)

    def add_love(self, kind: str):
        before = self.level
        self.love += progress.LOVE.get(kind, 0.0)
        if self.level > before:
            unlocked = progress.unlocked_at(self.level)
            self.effects.celebrate()
            self.app.best("best_level", self.level)
            self.effects.say(f"Level {self.level}! ♥" + (f" New hat: {unlocked[0]}" if unlocked else ""), 4.5,
                             important=True)
            self.app.sounds.play("boing")
            self.app.pet_changed(self)

    def set_hat(self, hat: str):
        if progress.hat_allowed(hat, self.love):
            self.hat = self.pet.hat = hat
            self.effects.heart(1)
            self.app.pet_changed(self)

    def come_here(self):
        """Drop in from the top of the screen above the mouse."""
        if self.hidden or self.app.pets_hidden:
            return
        cursor = QCursor.pos()
        screen = QGuiApplication.screenAt(cursor) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        self.brain.grab()
        self.body.x = max(area.left(), min(area.right() + 1 - self.body.w, cursor.x() - self.body.w / 2))
        self.body.y = area.top()
        self.body.vx = self.body.vy = 0
        self.brain.release()
        self._sync_position()

    def remind(self, text: str):
        """Break reminder: a long bubble, a little noise, and a trick to catch your eye."""
        self.effects.say(text, 9.0, important=True)
        self.effects.heart(2)
        self.app.sounds.play(self.pet.voice)
        if self.brain.grounded and self.brain.state != State.SLEEP:
            self.trick()

    def days_together(self, today: datetime.date | None = None) -> int:
        return ((today or datetime.date.today()) - self.adopted).days

    def occasion(self, today: datetime.date | None = None) -> tuple[str, str] | None:
        """Today's reason to party, as (unique key, message), if any."""
        today = today or datetime.date.today()
        days = self.days_together(today)
        years = today.year - self.adopted.year
        if days > 0 and years > 0 and (today.month, today.day) == (self.adopted.month, self.adopted.day):
            return f"birthday-{today.year}", f"It's my {years}{_ordinal(years)} birthday! 🎂"
        milestones = {7: "one week", 30: "one month", 100: "100 days", 200: "200 days", 500: "500 days"}
        if days in milestones:
            return f"days-{days}", f"We've been friends for {milestones[days]}! 🎉"
        return None

    def celebrate_today(self) -> bool:
        found = self.occasion()
        if not found or found[0] in self.celebrated:
            return False
        key, message = found
        self.celebrated.add(key)
        self.pet.hat = "party"  # party hat for the rest of this session; your chosen hat comes back later
        self.effects.celebrate(60)
        self.effects.heart(4)
        self.effects.say(message, 8.0, important=True)
        self.app.sounds.play(self.pet.voice)
        self.love += 5
        return True

    def welcome_back(self, away_seconds: float):
        """You came back to the computer."""
        if not self.isVisible():
            return
        self.brain.petted()  # wakes up and wiggles
        hours = away_seconds / 3600
        if hours >= 1:
            text = f"you were gone {hours:.0f} hour{'s' if hours >= 1.5 else ''}! I missed you ♥"
        else:
            text = random.choice(self.pet.lines.get("welcome") or Pet.lines["welcome"])
        self.effects.say(text, 5.0, important=True)
        self.effects.heart(3)
        self.app.sounds.play(self.pet.voice)

    def take_photo(self):
        from ui import photo
        path = photo.save([self])
        self.app.sounds.play("shutter")
        self.app.record("photos")
        self.effects.say(f"📸 saved to Pictures/{path.parent.name}", 4.0, important=True)
        self.effects.heart(2)
        return path

    def mood(self) -> str:
        if self.needs.hungry:
            return "hungry"
        if self.needs.tired:
            return "tired"
        if self.needs.sad:
            return "sad"
        return ""

    def trick(self):
        """Menu: do one of this animal's tricks (or zoomies if none fit right now)."""
        area = self._area()
        for name in random.sample(self.pet.specials, len(self.pet.specials)) + ["zoomies"]:
            if self.brain.start_special(name, self.body, area):
                return

    def do_trick(self, name: str):
        """Menu: a particular trick."""
        self.brain.start_special(name, self.body, self._area())

    def play_ball(self):
        self.app.throw_ball(self)

    def pet_it(self):
        was_asleep = self.brain.state == State.SLEEP
        self.brain.petted()
        if self.brain.state != State.HAPPY:
            return
        self.needs.cheer(6)
        self.effects.cheer_up()  # a pat chases the rain cloud away
        self.effects.heart(3)
        self.app.sounds.play("pop", 0.6)
        self.add_love("pet")
        self.app.record("pets")
        if not was_asleep and random.random() < 0.4:
            self.say("pet")

    def feed(self):
        if self.food:
            return
        area = self._area()
        x = self.body.x + self.body.w / 2 + random.uniform(-260, 260) - Food.W / 2
        x = max(area.left(), min(area.right() + 1 - Food.W, x))
        self.food = Food(self.pet.favorite_food, x, area)
        if self.isVisible():
            self.food.show()

    def command(self, state: State):
        self.brain.command(state, self.body, self._area())

    def sleep_in_corner(self, side: int):
        self.brain.sleep_in_corner(side, self.body, self._area())

    def set_mode(self, mode: Mode):
        self.brain.mode = mode
        if mode == Mode.STAY and self.brain.state == State.WALK and self.brain.goal is None:
            self.command(State.IDLE)

    # --- frame ---------------------------------------------------------------

    def _tick(self):
        now = time.monotonic()
        dt = min(now - self.last_tick, 0.05)  # don't explode after a stall
        self.last_tick = now
        if not self.isVisible() or (self.menu is not None and self.menu.isVisible()):
            return

        area = self._area()
        self.brain.update(dt, self.body, area, QCursor.pos().x())
        for event in self.brain.pop_events():  # before food, so a finished bowl is gone
            self._on_event(event)
        self._tend_food(dt, area)
        self._tend_digestion(area)
        self._tend_ball(area)
        self._tend_laser(area)
        self._tend_arcade(dt, area)
        self._chatter(dt)
        self.stroke = max(0.0, self.stroke - 120 * dt)
        if self.brain.doing("dance") and random.random() < dt * 2.5:
            self.effects.music(1)

        if self.brain.state != State.DRAGGED:
            self._sync_position()
        if self.effects.busy:
            self.effects.step(dt)
        self._sync_effects()
        self.update()

    def _tend_food(self, dt: float, area):
        food = self.food
        if not food:
            return
        food.step(dt, area)
        if self.brain.state == State.EAT:
            self.brain.facing = 1 if food.center_x >= self.body.x + self.body.w / 2 else -1
            food.set_bites(min(3, int(self.brain.state_time / 0.9)))
        elif (food.landed and self.brain.grounded and self.body.on_ground(area)
              and self.brain.state != State.POOP and not self.brain.heading_to(State.EAT)):
            # stand beside the bowl, facing it, mouth over it
            side = 1 if food.center_x >= self.body.x + self.body.w / 2 else -1
            target = food.center_x - self.body.w / 2 - side * self.body.w * 0.3
            self.brain.walk_to(target, State.EAT, 3.0, self.body, area)

    def _tend_digestion(self, area):
        if (self.pet.leaves_droppings and self.food is None and self.brain.goal is None
                and self.brain.state in (State.IDLE, State.WALK, State.SIT, State.HAPPY)
                and self.body.on_ground(area) and self.needs.finish_digestion()):
            self.brain.set_state(State.POOP, 0.75)
            self.brain.squash = 0.28
            self.app.add_droppings(self)
            self.say("pooped")
            self.app.sounds.play("pop", 0.35)

    def _tend_laser(self, area):
        laser = self.app.laser
        if (laser is None or self.food or self.brain.doing("laser") or self.brain.mode == Mode.STAY
                or self.brain.state not in (State.IDLE, State.SIT, State.WALK, State.HAPPY)):
            return
        if self.brain.start_special("laser", self.body, area, target=lambda: laser.x,
                                    active=lambda: self.app.laser is laser):
            if random.random() < 0.15:
                self.say("laser")

    def _tend_arcade(self, dt: float, area):
        game = self.app.arcade
        if game is None:
            self.brain.boost = 1.0
            return
        if self.brain.boost > 1.0:
            self.power_left -= dt
            if self.power_left <= 0:
                self.brain.boost = 1.0
        centre = self.body.x + self.body.w / 2
        if self.brain.doing("dots") or self.brain.state == State.FALLING:
            reach = self.body.w * 0.32
            for kind in game.eat(id(self), self.pet_name, centre - reach, centre + reach):
                self._ate_dot(kind)
            return
        if (game.running and self.brain.mode != Mode.STAY and not self.food
                and self.brain.state in (State.IDLE, State.SIT, State.WALK, State.HAPPY)):
            if self.brain.start_special("dots", self.body, area, target=game.nearest,
                                        active=lambda: self.app.arcade is game and game.running):
                if random.random() < 0.2:
                    self.say("arcade")

    def _ate_dot(self, kind: str):
        self.needs.fullness = min(100.0, self.needs.fullness + 0.6)
        self.needs.cheer(0.8)
        self.app.record("dots")
        if kind == "dot":
            self.app.sounds.play("coin", 0.35)
            return
        self.app.sounds.play("powerup", 0.7)
        self.effects.music(3, "✦✧★")
        if kind == "power":
            self.brain.boost, self.power_left = 1.8, 5.0
            self.app.record("powerups")
            self.say("power")
        else:
            self.effects.heart(2)
            self.add_love("trick")

    def _tend_ball(self, area):
        ball = self.app.ball
        if (ball is None or not ball.isVisible() or not ball.alive or self.food or self.brain.mode != Mode.WANDER
                or self.needs.tired or self.brain.state not in (State.IDLE, State.SIT, State.WALK)
                or self.brain.goal is not None):
            return
        if self.brain.start_special("fetch", self.body, area, ball=ball):
            self.needs.cheer(4)

    def _on_event(self, event: str):
        sounds = self.app.sounds
        if event == "ate" and self.food:
            sounds.play("munch")
            self.needs.fed(self.pet.leaves_droppings)
            self.effects.cheer_up()
            self.add_love("fed")
            self.app.record("meals")
            self.effects.heart(2)
            self.say("fed")
            self.food.close()
            self.food = None
        elif event in ("woke", "ouch", "dizzy", "wheee"):
            self.say(event)
        elif event == "bonk":
            sounds.play("bonk")
            self.say("bonk")
        elif event == "pounce":
            sounds.play("boing", 0.7)
        elif event == "kick":
            sounds.play("pop", 0.8)
            self.needs.cheer(3)
            self.add_love("kick")
            self.app.record("kicks")
        elif event == "trick":
            self.add_love("trick")
            self.app.record("tricks")
        elif event == "beg":
            self.effects.think_of(self.pet.favorite_food, 5.5)
            self.say("hungry")
        elif event == "rumble":
            sounds.play("rumble", 0.8)
            self.brain.squash = 0.08  # the whole tummy wobbles
        elif event == "sulk":
            self.effects.rain_cloud(8.0)
            self.say("sad")
        elif event == "sigh":
            sounds.play("sigh", 0.6)
        elif event == "dance":
            sounds.play("tune", 0.6)
            self.effects.music(5)
            self.say("dance")
            self.app.record("dances")
        elif event == "boo":
            sounds.play(self.pet.voice)
            self.say("boo")
        elif event == "rocket":
            sounds.play("whoosh")
            self.effects.music(2, "✦★")
            self.app.record("rockets")
        elif event == "flight":
            sounds.play("whoosh", 0.6)
            self.app.record("flights")
        elif event == "stomp":
            sounds.play("bonk", 0.55)
        elif event in PLAY_MARKS:
            self.needs.cheer(2)
            self.effects.music(3 if event == "play_scratch" else 2, PLAY_MARKS[event])
            sounds.play("munch" if event == "play_nibble" else "pop", 0.35)
        elif event == "play_recoil":
            self.needs.cheer(2)

    def _chatter(self, dt: float):
        self.chat_in -= dt
        if self.chat_in > 0:
            return
        self.chat_in = random.uniform(40, 120)
        if self.brain.state in (State.SLEEP, State.DRAGGED, State.FALLING) or self.effects.bubble:
            return
        if self.needs.hungry:
            self.say("hungry")
        elif is_night() and random.random() < 0.5:
            self.say("night")
        elif self.needs.tired:
            self.say("tired")
        elif self.needs.sad:
            self.say("sad")
        elif random.random() < 0.5:
            self.say("idle")

    def _look(self) -> tuple[float, float]:
        centre = self.geometry().center()
        cursor = QCursor.pos()
        dx, dy = cursor.x() - centre.x(), cursor.y() - (centre.y() - 10)
        dist = math.hypot(dx, dy)
        if dist < 1:
            return 0.0, 0.0
        strength = min(1.0, dist / 150)
        return dx / dist * strength, dy / dist * strength

    def view(self) -> PetView:
        return PetView(
            state=self.brain.state,
            t=time.monotonic() - self.start,
            state_time=self.brain.state_time,
            facing=self.brain.facing,
            squash=self.brain.squash,
            look=self._look(),
            walk_phase=self.brain.walk_phase,
            blink=self.brain.blinking,
            special=self.brain.special.pose if self.brain.special else "",
            special_value=self.brain.special.value if self.brain.special else 0.0,
            mood=self.mood(),
            body_condition=self.needs.body_condition,
        )

    def paintEvent(self, _):
        p = QPainter(self)
        self.pet.draw(p, self.view())
        p.end()

    # --- mouse: click = pet, drag = carry/throw, rub = stroke, double = jump --

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.press_pos = e.globalPosition()
            self.grab_offset = e.position()
            self.drag_trail = [(time.monotonic(), e.globalPosition())]
        elif e.button() == Qt.RightButton:
            self._cancel_drag()
            if self.menu is not None:
                return
            menu = self.menu = QMenu(self)
            fill_menu(menu, self, self.app)
            menu.addSeparator()
            self.app.fill_app_menu(menu)
            menu.aboutToHide.connect(self._close_menu)
            menu.popup(e.globalPosition().toPoint())

    def _close_menu(self):
        menu, self.menu = self.menu, None
        if menu is not None:
            menu.deleteLater()

    def mouseMoveEvent(self, e):
        pos = e.globalPosition()
        if self.press_pos is not None and e.buttons() & Qt.LeftButton:
            if not self.dragging:
                if (pos - self.press_pos).manhattanLength() < DRAG_THRESHOLD:
                    return
                self.dragging = True
                self.brain.grab()
                self.setCursor(Qt.ClosedHandCursor)
            now = time.monotonic()
            self.drag_trail.append((now, pos))
            self.drag_trail = [(t, p) for t, p in self.drag_trail if now - t <= THROW_SAMPLE_SECONDS]
            self.body.x = pos.x() - self.grab_offset.x()
            self.body.y = pos.y() - self.grab_offset.y()
            self._sync_position()
            return
        if self.press_pos is not None:
            self._cancel_drag()

        # hovering with no button held: rubbing the pet
        if self.last_hover is not None:
            self.stroke += (pos - self.last_hover).manhattanLength()
        self.last_hover = pos
        if self.stroke >= STROKE_PER_HEART:
            self.stroke = 0
            reacted = self.brain.stroked()
            self.needs.cheer(2)
            self.effects.heart(1)
            self.add_love("stroke")
            if reacted and random.random() < 0.25:
                self.say("pet")

    def leaveEvent(self, _):
        self.last_hover = None

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if self.dragging:
            (t0, p0), (t1, p1) = self.drag_trail[0], self.drag_trail[-1]
            span = max(t1 - t0, 1e-3)
            if time.monotonic() - t1 <= THROW_SAMPLE_SECONDS:
                self.body.vx = (p1.x() - p0.x()) / span
                self.body.vy = (p1.y() - p0.y()) / span
            else:
                self.body.vx = self.body.vy = 0
            self.brain.release()
            self.unsetCursor()
            if math.hypot(self.body.vx, self.body.vy) > BIG_THROW:
                self.app.sounds.play("whoosh", 0.8)
                self.say("thrown")
                self.app.record("throws")
        elif self.press_pos is not None:
            self.pet_it()
        self.dragging = False
        self.press_pos = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.brain.grounded:
            self.brain.jump(self.body)
            self.app.sounds.play("boing", 0.7)
