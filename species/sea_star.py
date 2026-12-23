"""A soft watercolor-colored sea star that scoots and spins."""

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath

from core.pet import PetView, State
from render import rig
from render.cartoon import CartoonPet
from render.hats import draw_hat


class SeaStar(CartoonPet):
    species = "sea_star"
    name = "Sea Star"
    variants = ["coral", "sunshine", "violet"]
    coats = {
        "coral": ("#f28a85", "#ffd9bc"),
        "sunshine": ("#f3bb64", "#fff1bd"),
        "violet": ("#b58cdc", "#eed4fe"),
    }
    walk_speed = 45
    favorite_food = "shrimp"
    default_names = ["Coral", "Tide", "Sunny", "Pebble"]
    specials = ["star_spin"]

    def draw_shape(self, p: QPainter, v: PetView) -> QPointF:
        coat, freckles = map(QColor, self.coats[self.variant])
        centre = QPointF(0, -41)
        p.translate(centre)
        if v.special == "star_spin":
            p.translate(0, -9 * abs(math.sin(math.radians(v.special_value))))
            p.rotate(v.special_value)
        elif v.state == State.WALK or v.special == "walk":
            p.rotate(math.sin(v.walk_phase) * 9)
        elif v.state == State.EAT:
            p.rotate(11 + math.sin(v.t * 12) * 4)
        p.scale(v.condition_scale(0.22, 0.12), 1)

        points = []
        for i in range(10):
            angle = math.tau * i / 10 - math.pi / 2
            radius = 44 if i % 2 == 0 else 23 * v.condition_scale(0.42, 6 / 23)
            points.append(QPointF(radius * math.cos(angle), radius * math.sin(angle)))
        start = (points[-1] + points[0]) / 2
        star = QPainterPath(start)
        for i, tip in enumerate(points):
            star.quadTo(tip, (tip + points[(i + 1) % 10]) / 2)
        star.closeSubpath()
        rig.fill_part(p, star, coat)
        p.setPen(Qt.NoPen)
        p.setBrush(freckles)
        for x, y, radius in ((0, -29, 3.5), (-4, -22, 1.7), (26, -6, 3), (-26, -7, 3),
                             (-17, 22, 3.4), (15, 24, 2.8), (9, 21, 1.6), (-11, 19, 1.4)):
            p.drawEllipse(QPointF(x, y), radius, radius)

        eyes = [(QPointF(-9, -6), 6.6), (QPointF(9, -6), 6.6)]
        self.draw_eyes(p, v, eyes, coat)
        rig.blush(p, [QPointF(-15, 7), QPointF(15, 7)], 4)
        mouth = QPointF(0, 8)
        if v.state == State.EAT and math.sin(v.t * 12) > 0:
            rig.open_mouth(p, mouth, 8)
        else:
            rig.w_mouth(p, mouth, 9)
        draw_hat(p, self.hat, QPointF(0, -21), 17, eyes, v.t)
        return QPointF(9, -36)
