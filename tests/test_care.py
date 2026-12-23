import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu

from core import save
from core.behavior import Brain, Mode
from core.needs import AWAY_FLOOR, DIGESTION_TIME, Needs
from core.pet import PetView, State
from core.physics import Body
from core.registry import discover
from core.specials import PlayTussle
from ui.app import PetApp
from ui.menu import SIZES, fill_menu
from ui.tray import Tray


class NutritionTests(unittest.TestCase):
    def test_old_saves_and_prolonged_hunger(self):
        needs = Needs.from_dict({"fullness": 20, "energy": 80})
        self.assertEqual(needs.body_label, "Average")
        needs.catch_up(48 * 3600)
        self.assertEqual(needs.fullness, AWAY_FLOOR)
        self.assertEqual(needs.body_label, "Skinny")
        needs.fed()
        self.assertGreater(needs.body_condition, -1.0)
        self.assertEqual(Needs.from_dict(needs.to_dict()), needs)

    def test_overfeeding_and_return_to_average(self):
        needs = Needs()
        for _ in range(4):
            needs.fed()
        self.assertEqual(needs.body_condition, 1)
        self.assertEqual(needs.body_label, "Round")
        needs.tick(75 * 60, State.IDLE)
        self.assertEqual(needs.body_label, "Average")

    def test_simulation_and_catch_up_agree_while_above_away_floor(self):
        active, closed = Needs(fullness=95, body_condition=0.8), Needs(fullness=95, body_condition=0.8)
        for _ in range(120):
            active.tick(60, State.IDLE)
        closed.catch_up(120 * 60)
        self.assertAlmostEqual(active.fullness, closed.fullness)
        self.assertAlmostEqual(active.body_condition, closed.body_condition)

    def test_digestion_queues_one_pile_every_three_meals(self):
        needs = Needs()
        needs.fed()
        needs.fed()
        needs.fed(digests=False)
        needs.tick(DIGESTION_TIME, State.IDLE)
        self.assertFalse(needs.finish_digestion())
        needs = Needs.from_dict(needs.to_dict())
        needs.fed()
        needs.tick(DIGESTION_TIME / 2, State.IDLE)
        for _ in range(3):
            needs.fed()
        needs.catch_up(3600)
        needs = Needs.from_dict(needs.to_dict())
        self.assertFalse(needs.finish_digestion())
        for _ in range(2):
            needs.tick(DIGESTION_TIME / 2, State.IDLE)
            self.assertTrue(needs.finish_digestion())
            self.assertFalse(needs.finish_digestion())

    def test_older_digestion_queue_is_grouped_into_threes(self):
        needs = Needs.from_dict({"digestion": [0, 5, 10, 20, 25]})
        self.assertEqual(needs.digestion, [10])
        self.assertEqual(needs.digestion_meals, 2)
        needs.fed()
        self.assertEqual(needs.digestion, [10, DIGESTION_TIME])


class QtCareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])
        cls.qt.setQuitOnLastWindowClosed(False)
        cls.registry = discover()

    def test_every_variant_draws_at_each_condition_and_size(self):
        for species in ("dragon", "sea_star", "duck", "parrot", "owl", "t_rex", "triceratops", "stegosaurus"):
            self.assertIn(species, self.registry)
        self.assertIn("midnight", self.registry["dragon"].variants)
        for pet_type in self.registry.values():
            for variant in pet_type.variants:
                for scale in SIZES.values():
                    pet = pet_type(variant, scale)
                    pet.hat = "shades"
                    for body in (-1.0, 0.0, 1.0):
                        image = QImage(pet.width, pet.height, QImage.Format_ARGB32)
                        image.fill(Qt.transparent)
                        painter = QPainter(image)
                        try:
                            pet.draw(painter, PetView(State.SIT, 0, 0, 1, 0, (0, 0), 0, False,
                                                      body_condition=body))
                        finally:
                            painter.end()
                        self.assertTrue(any(image.pixelColor(x, y).alpha()
                                            for y in range(0, pet.height, 5)
                                            for x in range(0, pet.width, 5)), pet.species)

    def test_flight_spin_and_stomp_finish_on_ground(self):
        area = QRect(30, 50, 640, 480)
        for species, trick in (("dragon", "wing_flight"), ("parrot", "wing_flight"),
                               ("sea_star", "star_spin"), ("t_rex", "dino_stomp")):
            pet = self.registry[species]()
            brain = Brain(pet, Needs())
            body = Body(x=200, y=area.bottom() + 1 - pet.height, w=pet.width, h=pet.height)
            brain.set_state(State.IDLE, 30)
            self.assertTrue(brain.start_special(trick, body, area))
            if trick == "wing_flight":
                brain.update(0.5, body, area, 0)
                self.assertLess(body.y, body.floor(area))
            for _ in range(150):
                if not brain.doing(trick):
                    break
                brain.update(0.02, body, area, 0)
            self.assertFalse(brain.doing(trick))
            self.assertTrue(body.on_ground(area))
            self.assertEqual(body.x, body.clamp_x(area, body.x))
            if trick == "dino_stomp":
                self.assertEqual(brain.pop_events().count("stomp"), 3)

    def test_skinniest_body_draws_with_a_smaller_torso(self):
        pet = self.registry["cat"]()
        areas = []
        for condition in (0, -1):
            image = QImage(pet.width, pet.height, QImage.Format_ARGB32)
            image.fill(Qt.transparent)
            painter = QPainter(image)
            try:
                pet.draw(painter, PetView(State.IDLE, 0, 0, 1, 0, (0, 0), 0, False,
                                          body_condition=condition))
            finally:
                painter.end()
            areas.append(sum(image.pixelColor(x, y).alpha() > 127
                             for x in range(pet.width) for y in range(72, pet.height)))
        self.assertLess(areas[1], areas[0] * 0.85)

    def test_hide_one_pet_and_restore_visibility_after_restart(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp)
            with (patch.object(save, "CONFIG_DIR", config), patch.object(save, "STATE_FILE", config / "state.json"),
                  patch("ui.app.QSystemTrayIcon.isSystemTrayAvailable", return_value=False)):
                app = PetApp(self.registry, "dragon", "midnight")
                app.set_sounds(False)
                app.add_pet(self.registry["stegosaurus"])
                app.open_panel()
                dragon, dino = app.windows
                dragon.feed()
                app.add_droppings(dragon)
                app.add_droppings(dino)
                app.throw_ball(dragon)
                QTest.mouseClick(app.panel.cards[0].visibility, Qt.LeftButton)
                self.assertFalse(dragon.isVisible())
                self.assertFalse(dragon.effects.isVisible())
                self.assertFalse(dragon.food.isVisible())
                self.assertFalse(dragon.timer.isActive())
                self.assertIsNone(app.ball)
                self.assertFalse(app.droppings[0].isVisible())
                self.assertTrue(app.droppings[1].isVisible())
                dragon.come_here()
                self.assertTrue(dragon.hidden)
                self.assertTrue(dino.isVisible())
                self.assertEqual(app.panel.cards[0].visibility.text(), "Show pet")
                app.toggle_hidden()
                self.assertFalse(dino.isVisible())
                app.show_all()
                self.assertTrue(dino.isVisible())
                self.assertFalse(dragon.isVisible())
                self.assertFalse(app.droppings[0].isVisible())
                self.assertEqual(len(save.load()["pets"]), 2)
                self.assertTrue(save.load()["pets"][0]["hidden"])
                self.close_pet_app(app)

                restored = PetApp(self.registry)
                try:
                    dragon, dino = restored.windows
                    self.assertTrue(dragon.hidden)
                    self.assertEqual(dragon.pet.variant, "midnight")
                    self.assertTrue(dino.isVisible())
                    self.assertIs(restored.droppings[0].owner, dragon)
                    self.assertFalse(restored.droppings[0].isVisible())
                    restored.open_panel()
                    QTest.mouseClick(restored.panel.cards[0].visibility, Qt.LeftButton)
                    self.assertTrue(dragon.isVisible())
                    self.assertTrue(dragon.timer.isActive())
                    self.assertTrue(restored.droppings[0].isVisible())
                    self.assertFalse(save.load()["pets"][0]["hidden"])
                    menu = QMenu()
                    fill_menu(menu, dragon, restored)
                    next(action for action in menu.actions() if action.text() == "Hide this pet").trigger()
                    self.assertTrue(dragon.hidden)
                    restored.set_pet_hidden(dino, True)
                finally:
                    self.close_pet_app(restored)

                all_hidden = PetApp(self.registry)
                try:
                    self.assertTrue(all_hidden.panel.isVisible())
                    self.assertFalse(any(win.isVisible() for win in all_hidden.windows))
                    self.assertFalse(any(pile.isVisible() for pile in all_hidden.droppings))
                finally:
                    self.close_pet_app(all_hidden)

    def close_pet_app(self, app):
        app.autosave.stop()
        app.social.stop()
        self.qt.aboutToQuit.disconnect(app.save)
        for win in app.windows:
            win.close_all()
        for pile in app.droppings:
            pile.close()
        if app.panel:
            app.panel.close()

    def test_follow_stays_inside_screen(self):
        pet = self.registry["cat"]()
        brain = Brain(pet, Needs())
        brain.mode = Mode.FOLLOW
        area = QRect(30, 50, 640, 480)
        body = Body(x=200, y=area.bottom() + 1 - pet.height, w=pet.width, h=pet.height)
        brain.set_state(State.IDLE, 30)
        for _ in range(300):
            brain.update(0.02, body, area, 5000)
            self.assertEqual(body.x, body.clamp_x(area, body.x))
        self.assertEqual(body.x, area.right() + 1 - pet.width)
        self.assertNotEqual(brain.state, State.WALK)

    def test_feed_with_laser_and_restore_and_clean_pile(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp)
            with patch.object(save, "CONFIG_DIR", config), patch.object(save, "STATE_FILE", config / "state.json"):
                self.exercise_care()

    def test_change_pet_from_menu_and_panel_without_restarting_it(self):
        with patch.object(save, "load", return_value={"settings": {"sounds": False}}), patch.object(save, "save"):
            app = PetApp(self.registry, "cat")
            try:
                win = app.windows[0]
                area = win._area()
                win.body.y = win.body.floor(area)
                win._sync_position()
                QTest.mouseClick(win, Qt.RightButton)
                self.assertIsNotNone(win.menu)
                self.assertTrue(win.menu.isVisible())
                win.menu.close()
                self.assertIsNone(win.menu)
                brain = win.brain
                brain.set_state(State.SLEEP, 60)
                menu = QMenu()
                fill_menu(menu, win, app)
                change = next(a.menu() for a in menu.actions() if a.text() == "Change pet")
                self.assertFalse(change.actions())
                change.aboutToShow.emit()
                dragon = next(a.menu() for a in change.actions() if a.text() == "Dragon")
                self.assertFalse(dragon.actions())
                dragon.aboutToShow.emit()
                next(a for a in dragon.actions() if a.text() == "Midnight").trigger()
                self.assertEqual(win.pet.variant, "midnight")
                self.assertIs(win.brain, brain)
                self.assertEqual(brain.state, State.SLEEP)
                self.assertEqual(win.body.y, win.body.floor(area))

                app.open_panel()
                card = app.panel.cards[0]
                app.open_panel()
                self.assertIs(app.panel.cards[0], card)
                card.size.setCurrentText("Large")
                card.size.activated.emit(card.size.currentIndex())
                self.assertEqual(win.size_name, "Large")
                self.assertEqual(brain.state, State.SLEEP)
                self.assertEqual(win.body.y, win.body.floor(area))
                card.species.setCurrentIndex(card.species.findData("duck"))
                card.species.activated.emit(card.species.currentIndex())
                self.assertEqual(win.pet.species, "duck")
                self.assertEqual(card.variant.currentData(), win.pet.variant)
            finally:
                self.close_pet_app(app)

    def test_reopening_tray_menu_releases_old_submenus(self):
        with patch.object(save, "load", return_value={"settings": {"sounds": False}}), patch.object(save, "save"):
            app = PetApp(self.registry, "cat")
            tray = Tray(app)
            try:
                app.add_pet(self.registry["duck"])
                counts = []
                for _ in range(5):
                    tray._rebuild()
                    self.qt.sendPostedEvents(None, QEvent.DeferredDelete)
                    counts.append(len(tray.menu.findChildren(QMenu)))
                self.assertEqual(counts, [counts[0]] * len(counts))
            finally:
                tray.menu.close()
                self.close_pet_app(app)

    def test_play_tussles_make_brief_contact_and_end_on_the_ground(self):
        state = {"settings": {"sounds": False}, "pets": [{"species": "cat", "x": 120},
                                                         {"species": "dragon", "x": 250}]}
        with patch.object(save, "load", return_value=state), patch.object(save, "save"):
            app = PetApp(self.registry)
            try:
                cat, dragon = app.windows
                area = cat._area()
                for move in PlayTussle.moves:
                    for win, x in ((cat, 120), (dragon, 250)):
                        win.body.x = x
                        win.body.y = win.body.floor(area)
                        win.brain.set_state(State.IDLE, 30)
                        win.brain.pop_events()
                    self.assertTrue(app._play_tussle(cat, dragon, move))
                    cat_events, dragon_events = [], []
                    for _ in range(60):
                        cat.brain.update(0.02, cat.body, area, 0)
                        dragon.brain.update(0.02, dragon.body, area, 0)
                        cat_events.extend(cat.brain.pop_events())
                        dragon_events.extend(dragon.brain.pop_events())
                    self.assertEqual(cat_events, [f"play_{move}"])
                    self.assertEqual(dragon_events, ["play_recoil"])
                    self.assertGreater(dragon.body.x, 250)
                    for win in (cat, dragon):
                        self.assertFalse(win.brain.doing("play_tussle"))
                        self.assertTrue(win.body.on_ground(area))
            finally:
                self.close_pet_app(app)

    def test_nearby_pets_start_play_automatically_and_stop_when_hidden(self):
        state = {"settings": {"sounds": False}, "pets": [{"species": "cat", "x": 120},
                                                         {"species": "duck", "x": 220}]}
        with patch.object(save, "load", return_value=state), patch.object(save, "save"):
            app = PetApp(self.registry)
            try:
                for win in app.windows:
                    win.body.y = win.body.floor(win._area())
                    win.brain.set_state(State.IDLE, 30)
                app.last_tussle = time.monotonic() - 20
                with patch("ui.app.random.random", return_value=0):
                    app._socialise()
                cat, duck = app.windows
                self.assertTrue(all(win.brain.doing("play_tussle") for win in app.windows))
                app.set_pet_hidden(duck, True)
                cat.brain.update(0.02, cat.body, cat._area(), 0)
                self.assertFalse(cat.brain.doing("play_tussle"))
                self.assertFalse(cat.brain.pop_events())
            finally:
                self.close_pet_app(app)

    def exercise_care(self):
        app = PetApp(self.registry, "sea_star")
        app.set_sounds(False)
        win = app.windows[0]
        self.addCleanup(win.close_all)
        win.timer.stop()
        self.addCleanup(app.social.stop)
        self.addCleanup(app.autosave.stop)
        area = win._area()
        win.body.y = win.body.floor(area)
        win._sync_position()
        app.laser = object()  # any attempt to chase it would access an absent x
        for meal in range(1, 4):
            win.brain.set_state(State.IDLE, 30)
            win.feed()
            for _ in range(320):
                win.last_tick = time.monotonic() - 0.05
                win._tick()
                if win.food is None:
                    break
            self.assertIsNone(win.food)
            self.assertEqual(app.achievements.stats["meals"], meal)
            self.assertEqual(len(win.needs.digestion), meal // 3)
        app.laser = None
        win.needs.digestion[0] = 0
        win.brain.set_state(State.IDLE, 30)
        win._tend_digestion(area)
        self.assertEqual(win.brain.state, State.POOP)
        self.assertEqual(len(app.droppings), 1)
        app.save()
        positions = save.load()["droppings"]
        for pile in app.droppings:
            pile.close()
        app.droppings.clear()
        app._restore_droppings(positions)
        self.assertEqual(len(app.droppings), 1)
        app.toggle_hidden()
        self.assertFalse(app.droppings[0].isVisible())
        app.show_all()
        QTest.mouseClick(app.droppings[0], Qt.LeftButton)
        self.assertEqual(len(app.droppings), 0)
        self.assertEqual(app.achievements.stats["cleanups"], 1)
        self.assertEqual(save.load()["droppings"], [])

        app.add_pet(self.registry["duck"])
        self.addCleanup(app.windows[-1].close_all)
        app.open_panel()
        self.addCleanup(app.panel.close)
        QTest.mouseClick(app.panel.feed_all, Qt.LeftButton)
        self.assertTrue(all(pet.food is not None for pet in app.windows))
        app.add_droppings(win)
        app.add_droppings(app.windows[-1])
        app.panel.refresh()
        QTest.mouseClick(app.panel.clean, Qt.LeftButton)
        self.assertFalse(app.droppings)
        self.assertEqual(app.achievements.stats["cleanups"], 3)


if __name__ == "__main__":
    unittest.main()
