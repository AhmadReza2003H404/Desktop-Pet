"""Shared expressions and frame transforms for the winged pets and sea star."""

import math
from abc import abstractmethod

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPolygonF

from core.pet import Pet, PetView, State
from render import rig


def polygon(*points: tuple[float, float]) -> QPainterPath:
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
    path.closeSubpath()
    return path


def ellipse(p: QPainter, x: float, y: float, rx: float, ry: float, color: QColor):
    rig.fill_part(p, rig.ellipse_path(QPointF(x, y), rx, ry), color)


class CartoonPet(Pet):
    def draw(self, p: QPainter, v: PetView):
        scale = self.width / 120
        outer = p.transform()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width / 2, self.height - 4 * scale)
        p.scale(scale * v.facing * (1 + v.squash), scale * (1 - v.squash))
        if v.state == State.WALK or v.special == "walk":
            p.translate(0, -abs(math.sin(v.walk_phase)) * 3)
        if v.state == State.HAPPY or v.special in ("dance", "beg"):
            p.translate(0, -abs(math.sin(v.t * 8)) * 5)
            p.rotate(math.sin(v.t * 8) * 5)
        elif v.state == State.SLEEP:
            p.scale(1.02, 0.76 + math.sin(v.t * 2) * 0.025)
        elif v.special == "slide":
            p.scale(1.03, 0.75)
        elif v.state == State.DRAGGED:
            p.rotate(math.sin(v.walk_phase) * 10)
        head_top = self.draw_shape(p, v)
        anchor = outer.inverted()[0].map(p.transform().map(head_top))
        p.restore()
        if v.state == State.SLEEP:
            rig.zzz(p, anchor, v.t, scale)
        elif v.state == State.DRAGGED:
            rig.sweat_drop(p, anchor + QPointF(16 * scale, 0), 5 * scale)

    @abstractmethod
    def draw_shape(self, p: QPainter, v: PetView) -> QPointF:
        """Draw in 120-unit coordinates, centered just above the ground."""

    @staticmethod
    def draw_eyes(p: QPainter, v: PetView, eyes: list[rig.Eye], coat: QColor):
        if v.state == State.SLEEP:
            rig.closed_eyes(p, eyes)
        elif v.state == State.HAPPY or v.state == State.EAT:
            rig.closed_eyes(p, eyes, "happy")
        elif v.blink:
            rig.closed_eyes(p, eyes, "blink")
        else:
            rig.googly_eyes(p, eyes, (v.look[0] * v.facing, v.look[1]), wide=v.special == "beg")
            if v.mood == "tired":
                rig.droopy_lids(p, eyes, coat)
            elif v.mood in ("sad", "hungry"):
                rig.worried_brows(p, eyes)
