"""Small clickable floor markers left after a pet digests a meal."""

from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from render import rig

if TYPE_CHECKING:
    from ui.pet_window import PetWindow


class Droppings(QWidget):
    WIDTH, HEIGHT = 38, 29

    def __init__(self, x: int, area: QRect, clean: Callable[["Droppings"], None],
                 owner: "PetWindow | None" = None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.Tool | Qt.X11BypassWindowManagerHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Click to clean up")
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.clean = clean
        self.owner = owner
        self.place(x, area)

    def place(self, x: int, area: QRect):
        x = max(area.left(), min(x - self.WIDTH // 2, area.right() + 1 - self.WIDTH))
        self.move(x, max(area.top(), area.bottom() + 1 - self.HEIGHT))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clean(self)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        pile = QPainterPath(QPointF(6, 25))
        pile.cubicTo(1, 21, 7, 15, 13, 16)
        pile.cubicTo(9, 12, 14, 8, 20, 10)
        pile.quadTo(24, 8, 21, 4)
        pile.quadTo(31, 7, 27, 15)
        pile.cubicTo(34, 15, 37, 22, 32, 25)
        pile.quadTo(19, 28, 6, 25)
        rig.fill_part(p, pile, QColor("#a0694f"))
        p.setPen(rig.outline_pen(2.2, QColor("#d69872")))
        p.drawLine(QPointF(10, 21), QPointF(16, 20))
        p.end()
