"""A little dragon with folding wings, horns and a swishy tail."""

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath

from core.pet import PetView, State
from render import rig
from render.cartoon import CartoonPet, ellipse, polygon
from render.hats import draw_hat


class Dragon(CartoonPet):
    species = "dragon"
    name = "Dragon"
    variants = ["jade", "ember", "amethyst", "midnight"]
    coats = {
        "jade": ("#69bc8c", "#e7d884", "#aadbc0"),
        "ember": ("#e47455", "#ffd983", "#efaa85"),
        "amethyst": ("#a587d6", "#f0bed0", "#c5aee9"),
        "midnight": ("#333645", "#687086", "#555575"),
    }
    default_names = ["Ember", "Basil", "Draco", "Scorch"]
    favorite_food = "bone"
    specials = ["wing_flight", "zoomies"]

    def draw_shape(self, p: QPainter, v: PetView) -> QPointF:
        coat, belly, membrane = map(QColor, self.coats[self.variant])
        midnight = self.variant == "midnight"
        flapping = v.special == "flight" or v.state == State.FALLING
        wing_tip = -60 + (math.sin(v.state_time * 24) * 23 if flapping else math.sin(v.t * 3) * 4)
        step = math.sin(v.walk_phase) * 5 if v.state == State.WALK or v.special == "walk" else 0
        tail_tip = -26 + math.sin(v.t * 4) * 5

        tail = QPainterPath(QPointF(-15, -28))
        tail.cubicTo(-27, -16, -46, -12, -54, tail_tip)
        tail.cubicTo(-57, tail_tip + 14, -43, -1, -24, -10)
        tail.quadTo(-10, -12, -15, -28)
        rig.fill_part(p, tail, coat.darker(110))
        if midnight:
            fin = QPainterPath(QPointF(-46, tail_tip + 7))
            fin.quadTo(-59, tail_tip + 4, -54, tail_tip - 12)
            fin.quadTo(-52, tail_tip - 5, -46, tail_tip + 7)
            rig.fill_part(p, fin, membrane)
            rig.fill_part(p, polygon((-22, -35), (-20, -47), (-13, -38)), membrane)

        wing = QPainterPath(QPointF(-8, -27))
        wing.cubicTo(-20, -43, -22, wing_tip, -45, wing_tip - 5)
        wing.quadTo(-50, wing_tip + 11, -47, -38)
        wing.quadTo(-35, -46, -30, -30)
        wing.quadTo(-20, -38, -8, -27)
        rig.fill_part(p, wing, membrane)
        p.setPen(rig.outline_pen(1.6, coat.darker(140)))
        p.drawLine(QPointF(-42, wing_tip + 2), QPointF(-30, -31))

        ellipse(p, 14 - step, -7, 9, 6, coat.darker(112))
        ellipse(p, -5, -25, 30 * v.condition_scale(0.42, 0.21),
                21 * v.condition_scale(0.25, 0.15), coat)
        ellipse(p, 9, -23, 16 * v.condition_scale(0.45, 0.22), 15, belly)
        ellipse(p, -18 + step, -7, 12, 6, coat)

        head = QPointF(13, -60)
        if v.state == State.EAT:
            head += QPointF(7, 17 + math.sin(v.t * 12) * 3)
        p.save()
        p.translate(head)
        horns = ((-14, -28), (11, -34)) if midnight else ((-13, -33), (9, -31))
        for x, height in horns:
            horn = QPainterPath(QPointF(x - 6, -13))
            horn.quadTo(x - 7, height + 6, x - 1, height)
            horn.quadTo(x + 1, height + 10, x + 7, -15)
            horn.closeSubpath()
            rig.fill_part(p, horn, belly)
        ellipse(p, 0, 0, 25, 21, coat)
        ellipse(p, 15, 11, 19, 11, coat.lighter(113))
        eyes = [(QPointF(-6, -4), 7), (QPointF(13, -5), 7)]
        self.draw_eyes(p, v, eyes, coat)
        if midnight:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#9ae1da"))
            for x, y in ((-19, 3), (-16, 8), (31, 13)):
                p.drawEllipse(QPointF(x, y), 1.5, 1.5)
        p.setPen(Qt.NoPen)
        p.setBrush(coat.darker(165))
        for x in (20, 28):
            p.drawEllipse(QPointF(x, 7), 1.7, 1.6)
        if v.state == State.EAT and math.sin(v.t * 12) > 0:
            rig.open_mouth(p, QPointF(16, 15), 6)
        else:
            rig.w_mouth(p, QPointF(16, 15), 8)
        draw_hat(p, self.hat, QPointF(), 24, eyes, v.t)
        p.restore()
        return head + QPointF(10, -28)
