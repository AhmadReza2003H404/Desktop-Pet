"""Little T. rex, triceratops and stegosaurus pets."""

import math
from abc import abstractmethod

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPainter, QPainterPath

from core.pet import PetView, State
from render import rig
from render.cartoon import CartoonPet, ellipse, polygon
from render.hats import draw_hat


class Dinosaur(CartoonPet):
    favorite_food = "eucalyptus"
    specials = ["dino_stomp"]
    coats: dict[str, tuple[str, str, str]] = {}
    leg_positions = (-20, 15)
    leg_radius = 8
    tail_height = -33

    def draw_shape(self, p: QPainter, v: PetView) -> QPointF:
        coat, accent, belly = map(QColor, self.coats[self.variant])
        walking = v.state == State.WALK or v.special in ("walk", "stomp")
        stride = math.sin(v.walk_phase) * 5 if walking else 0
        tip = self.tail_height + math.sin(v.t * 3) * 4
        tail = QPainterPath(QPointF(-20, -44))
        tail.cubicTo(-38, -40, -44, tip + 4, -56, tip)
        tail.cubicTo(-50, tip + 16, -32, -15, -16, -20)
        tail.closeSubpath()
        rig.fill_part(p, tail, coat.darker(114))

        self.back(p, v, accent, tip)
        for depth in (-1, 1):
            for i, x in enumerate(self.leg_positions):
                step = stride * (-1 if i % 2 else 1) * depth
                foot_x = x * v.condition_scale(0.25, 0) + step + depth * 4
                color = coat if depth == 1 else coat.darker(120)
                ellipse(p, foot_x, -9 - max(0, step) * 0.6 - (1 if depth == -1 else 0),
                        self.leg_radius, 8, color)
            if depth == -1:
                width = 32 * v.condition_scale(0.42, 0.21)
                height = 22 * v.condition_scale(0.29, 0.15)
                ellipse(p, -5, -31, width, height, coat)
                belly_path = rig.ellipse_path(QPointF(-1, -24), width * 0.66, height * 0.57)
                rig.fill_part(p, belly_path, belly)
        return self.head(p, v, coat, accent)

    def back(self, p: QPainter, v: PetView, accent: QColor, tip: float):
        """Draw any plates and spikes that overlap the tail and torso."""

    @abstractmethod
    def head(self, p: QPainter, v: PetView, coat: QColor, accent: QColor) -> QPointF:
        """Draw facial features and return the overlay anchor."""

    @staticmethod
    def mouth(p: QPainter, v: PetView, at: QPointF, size: float):
        if v.state == State.EAT and math.sin(v.t * 12) > 0:
            rig.open_mouth(p, at, size)
        else:
            rig.w_mouth(p, at, size)


class TRex(Dinosaur):
    species = "t_rex"
    name = "T. rex"
    variants = ["fern", "rust", "blue"]
    coats = {
        "fern": ("#78b074", "#456b57", "#dce49b"),
        "rust": ("#d48058", "#974f4a", "#f7bf87"),
        "blue": ("#77abbf", "#54758b", "#bbdede"),
    }
    default_names = ["Rex", "Chomp", "Fern", "Tiny"]
    favorite_food = "bone"
    specials = ["dino_stomp", "zoomies"]
    leg_positions = (-7,)
    leg_radius = 11
    tail_height = -42

    def head(self, p: QPainter, v: PetView, coat: QColor, accent: QColor) -> QPointF:
        ellipse(p, 14, -25, 5, 6, coat.darker(115))
        ellipse(p, 19, -31, 7, 4, coat)
        if v.state == State.EAT:
            p.translate(4, 17 + math.sin(v.t * 12) * 3)
        skull = QPainterPath(QPointF(-13, -52))
        skull.cubicTo(-20, -72, -3, -95, 19, -88)
        skull.cubicTo(36, -86, 46, -82, 49, -74)
        skull.quadTo(54, -66, 47, -58)
        skull.quadTo(25, -53, 17, -48)
        skull.cubicTo(4, -41, -10, -44, -13, -52)
        rig.fill_part(p, skull, coat)

        eyes = [(QPointF(9, -72), 8), (QPointF(29, -75), 6.5)]
        self.draw_eyes(p, v, eyes, coat)
        p.setPen(rig.outline_pen(2.4, accent))
        p.drawPoint(QPointF(43, -73))
        self.mouth(p, v, QPointF(34, -61), 15)
        if v.state not in (State.SLEEP, State.EAT):
            rig.fill_part(p, polygon((38, -61), (44, -62), (42, -55)), QColor("#fff2db"))
        draw_hat(p, self.hat, QPointF(14, -70), 22, eyes, v.t)
        return QPointF(29, -91)


class Triceratops(Dinosaur):
    species = "triceratops"
    name = "Triceratops"
    variants = ["orchid", "moss", "apricot"]
    coats = {
        "orchid": ("#b58dcd", "#d7a5cd", "#eccee4"),
        "moss": ("#8daf77", "#b4cc85", "#d9e7ad"),
        "apricot": ("#db9a79", "#e7b891", "#f3d9ac"),
    }
    default_names = ["Trixie", "Clover", "Dottie", "Trio"]
    walk_speed = 55

    def head(self, p: QPainter, v: PetView, coat: QColor, accent: QColor) -> QPointF:
        if v.state == State.EAT:
            p.translate(3, 10 + math.sin(v.t * 12) * 3)
        frill = QPainterPath(QPointF(-8, -39))
        frill.cubicTo(-25, -54, -20, -70, -9, -73)
        frill.quadTo(-10, -87, 4, -84)
        frill.quadTo(17, -96, 27, -81)
        frill.quadTo(44, -83, 44, -69)
        frill.quadTo(57, -61, 43, -43)
        frill.closeSubpath()
        rig.fill_part(p, frill, accent)
        horn = QColor("#f6e5bb")
        rig.fill_part(p, polygon((4, -57), (0, -76), (17, -60)), horn)
        rig.fill_part(p, polygon((26, -57), (29, -78), (40, -57)), horn)
        ellipse(p, 21, -48, 23, 18, coat)
        rig.fill_part(p, polygon((38, -45), (46, -54), (49, -41), (42, -39)), horn)
        eyes = [(QPointF(10, -49), 6), (QPointF(29, -50), 6)]
        self.draw_eyes(p, v, eyes, coat)
        self.mouth(p, v, QPointF(29, -36), 9)
        draw_hat(p, self.hat, QPointF(18, -57), 20, eyes, v.t)
        return QPointF(34, -84)


class Stegosaurus(Dinosaur):
    species = "stegosaurus"
    name = "Stegosaurus"
    variants = ["jade", "sunset", "berry"]
    coats = {
        "jade": ("#68b2a1", "#ebba6f", "#bde2a5"),
        "sunset": ("#e19772", "#d77174", "#ffd9a1"),
        "berry": ("#9889c9", "#d98aaf", "#d8bee4"),
    }
    default_names = ["Steggy", "Pebble", "Spike", "Fig"]
    walk_speed = 52
    tail_height = -36

    def back(self, p: QPainter, v: PetView, accent: QColor, tip: float):
        spikes = accent.lighter(127)
        rig.fill_part(p, polygon((-52, tip + 4), (-58, tip - 7), (-46, tip + 1)), spikes)
        rig.fill_part(p, polygon((-45, tip + 6), (-44, tip - 10), (-37, tip + 2)), spikes)
        p.save()
        p.translate(0, 7 * max(0, -v.body_condition))
        p.scale(v.condition_scale(0.22, 0), 1)
        for x, y, height in ((-34, -42, 17), (-19, -47, 24), (-2, -51, 27), (15, -47, 22)):
            rig.fill_part(p, polygon((x - 8, y + 8), (x - 8, y - height * 0.48),
                                     (x + 1, y - height), (x + 9, y - 3), (x + 9, y + 9)), accent)
        p.restore()

    def head(self, p: QPainter, v: PetView, coat: QColor, accent: QColor) -> QPointF:
        if v.state == State.EAT:
            p.translate(2, 8 + math.sin(v.t * 12) * 3)
        ellipse(p, 31, -42, 20, 15, coat)
        eyes = [(QPointF(24, -45), 5.8), (QPointF(39, -46), 5)]
        self.draw_eyes(p, v, eyes, coat)
        self.mouth(p, v, QPointF(37, -35), 9)
        draw_hat(p, self.hat, QPointF(31, -43), 18, eyes, v.t)
        return QPointF(42, -61)
