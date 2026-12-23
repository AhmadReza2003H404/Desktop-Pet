"""Parrots, ducks and owls with a shared wing and walking animation."""

import math

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPainter, QPainterPath

from core.pet import PetView, State
from render import rig
from render.cartoon import CartoonPet, ellipse, polygon
from render.hats import draw_hat


class Bird(CartoonPet):
    favorite_food = "seeds"
    specials = ["wing_flight", "dance"]
    head_size = (25, 22)
    step_width = 5
    beak_color = "#ffc264"
    coats: dict[str, tuple[str, str, str]] = {}

    def tail(self, p: QPainter, color: QColor):
        rig.fill_part(p, polygon((-16, -35), (-49, -32), (-35, -13), (-17, -19)), color)

    def crest(self, p: QPainter, coat: QColor, wing: QColor):
        """Draw any feathers that peek out from behind the head."""

    def cheeks(self, p: QPainter, breast: QColor):
        """Draw any face markings before adding the eyes."""

    def beak(self, p: QPainter, open_beak: bool):
        bill = QPainterPath(QPointF(11, 6))
        bill.quadTo(30, 2, 33, 12)
        bill.quadTo(32, 22 if open_beak else 17, 15, 16)
        bill.closeSubpath()
        rig.fill_part(p, bill, QColor(self.beak_color))

    def draw_shape(self, p: QPainter, v: PetView) -> QPointF:
        coat, breast, wing_color = map(QColor, self.coats[self.variant])
        flapping = v.special == "flight" or v.state in (State.FALLING, State.DRAGGED)
        step = math.sin(v.walk_phase) * self.step_width if v.state == State.WALK or v.special == "walk" else 0
        feet = QColor(self.beak_color)
        for x, lift in ((-8 - step, max(step, 0)), (12 + step, max(-step, 0))):
            ellipse(p, x, -7 - (8 if flapping else lift), 8, 4.5, feet)

        self.tail(p, wing_color)
        width = 32 * v.condition_scale(0.43, 0.22)
        ellipse(p, -5, -31, width, 24 * v.condition_scale(0.23, 0.125), coat)
        ellipse(p, 9, -27, 16 * v.condition_scale(0.46, 0.22), 15, breast)
        p.save()
        p.translate(-9, -37)
        p.scale(v.condition_scale(0.27, 0), 1)
        if flapping:
            p.rotate(32 + 47 * math.sin(v.state_time * 23))
        wing = QPainterPath(QPointF(6, -9))
        wing.cubicTo(-8, -15, -28, 1, -35, 7)
        wing.quadTo(-28, 16, -17, 14)
        wing.cubicTo(-4, 17, 17, 6, 6, -9)
        rig.fill_part(p, wing, wing_color)
        p.setPen(rig.outline_pen(1.7, wing_color.darker(145)))
        p.drawLine(QPointF(-26, 8), QPointF(-17, 3))
        p.drawLine(QPointF(-21, 12), QPointF(-10, 7))
        p.restore()

        head = QPointF(10, -63)
        if v.state == State.EAT:
            head += QPointF(8, 17 + math.sin(v.t * 12) * 4)
        p.translate(head)
        rx, ry = self.head_size
        self.crest(p, coat, wing_color)
        ellipse(p, 0, 0, rx, ry, coat)
        self.cheeks(p, breast)
        eyes = [(QPointF(-7, -3), 7), (QPointF(12, -4), 7)]
        self.draw_eyes(p, v, eyes, coat)
        self.beak(p, v.state == State.EAT and math.sin(v.t * 12) > 0)
        draw_hat(p, self.hat, QPointF(), rx, eyes, v.t)
        return QPointF(12, -ry - 8)


class Parrot(Bird):
    species = "parrot"
    name = "Parrot"
    variants = ["scarlet", "budgie", "blue_and_gold"]
    coats = {
        "scarlet": ("#ef6a62", "#ffd286", "#6db1dd"),
        "budgie": ("#a6d86e", "#f7e886", "#539c74"),
        "blue_and_gold": ("#67bce0", "#ffd078", "#507abf"),
    }
    default_names = ["Kiwi", "Rio", "Mango", "Pip"]
    walk_speed = 88

    def tail(self, p: QPainter, color: QColor):
        rig.fill_part(p, polygon((-18, -36), (-53, -18), (-43, -11), (-15, -24)), color)
        rig.fill_part(p, polygon((-23, -32), (-47, -12), (-35, -11), (-16, -23)), color.lighter(115))

    def crest(self, p: QPainter, coat: QColor, wing: QColor):
        tuft = QPainterPath(QPointF(-13, -16))
        tuft.quadTo(-25, -24, -23, -31)
        tuft.quadTo(-8, -31, -3, -21)
        tuft.quadTo(-7, -30, -1, -32)
        tuft.quadTo(11, -29, 8, -17)
        tuft.closeSubpath()
        rig.fill_part(p, tuft, wing)

    def cheeks(self, p: QPainter, breast: QColor):
        ellipse(p, 3, 0, 22, 14, QColor("#fff2de"))

    def beak(self, p: QPainter, open_beak: bool):
        hook = QPainterPath(QPointF(10, 7))
        hook.cubicTo(19, -1, 34, 2, 31, 12)
        hook.quadTo(29, 18, 23, 21 if open_beak else 18)
        hook.quadTo(23, 14, 14, 14)
        hook.closeSubpath()
        rig.fill_part(p, hook, QColor("#efab63"))


class Duck(Bird):
    species = "duck"
    name = "Duck"
    variants = ["duckling", "mallard", "snow"]
    coats = {
        "duckling": ("#ffe083", "#fff3c2", "#efb95b"),
        "mallard": ("#59aa88", "#c79c84", "#798dc0"),
        "snow": ("#edf4ef", "#fff9e6", "#b8d5db"),
    }
    head_size = (24, 21)
    default_names = ["Puddle", "Waddles", "Ducky", "Mochi"]
    specials = ["wing_flight", "belly_slide"]
    walk_speed = 58

    def tail(self, p: QPainter, color: QColor):
        tail = QPainterPath(QPointF(-23, -38))
        tail.quadTo(-45, -32, -50, -43)
        tail.quadTo(-51, -22, -29, -18)
        tail.closeSubpath()
        rig.fill_part(p, tail, color)


class Owl(Bird):
    species = "owl"
    name = "Owl"
    variants = ["barn", "snowy", "tawny"]
    coats = {
        "barn": ("#c99462", "#fff0d6", "#a77754"),
        "snowy": ("#e0e9ed", "#fcfaf0", "#acb9cc"),
        "tawny": ("#97755e", "#ebcea6", "#735d58"),
    }
    head_size = (28, 23)
    default_names = ["Hoot", "Clover", "Nimbus", "Hazel"]
    favorite_food = "fish"
    walk_speed = 62

    def crest(self, p: QPainter, coat: QColor, wing: QColor):
        rig.fill_part(p, polygon((-25, -10), (-26, -30), (-10, -20)), coat)
        rig.fill_part(p, polygon((12, -21), (25, -28), (25, -8)), coat)

    def cheeks(self, p: QPainter, breast: QColor):
        mask = rig.ellipse_path(QPointF(-7, -2), 14, 15)
        mask = mask.united(rig.ellipse_path(QPointF(12, -3), 14, 15))
        rig.fill_part(p, mask, breast)

    def beak(self, p: QPainter, open_beak: bool):
        rig.fill_part(p, polygon((-3, 7), (2, 16 if open_beak else 13), (8, 7), (2, 4)),
                      QColor(self.beak_color))
