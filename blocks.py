"""An original block-style game buddy, and the empty choice (rings only)."""
import math, random, time

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPen, QPolygonF

from robot import Robot, colour

class Blocks(Robot):
    def box(self, p, x, y, w, h, depth, front):
        base = QColor(front)
        p.setPen(QPen(QColor("#0b1d26"), 2))
        for points, shade in (
                (((x, y), (x + depth, y - depth), (x + w + depth, y - depth), (x + w, y)),
                 base.lighter(130)),
                (((x + w, y), (x + w + depth, y - depth), (x + w + depth, y + h - depth),
                  (x + w, y + h)), base.darker(140))):
            p.setBrush(shade)
            p.drawPolygon(QPolygonF([QPointF(*q) for q in points]))
        p.setBrush(base)
        p.drawRect(QRectF(x, y, w, h))

    def robot(self, p, main, state, now):
        move, _ = self.moving(now)
        since = now - self.called_at()
        waving = move in ("wave", "dance") or since < 1.8
        bob = math.sin(now * 2) * 3
        p.save()
        p.translate(-8, bob)
        self.box(p, -40, 40, 80, 58, 14, "#2f7f8f")  # body
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main))
        p.drawRect(QRectF(-12, 56, 24, 24))
        for side in (-1, 1):
            up = move == "cheer" or (waving and side > 0)
            y = (-2 + math.sin(now * 12) * 9) if up else 48
            self.box(p, side * 66 - 11, y, 22, 36, 8, "#e9c9a0")
        self.box(p, -62, -78, 124, 106, 22, "#49b6a8")  # head
        self.box(p, -62, -92, 124, 24, 22, "#31536b")  # cap of hair
        closed = state == "muted" or now > self.blink_at
        if now > self.blink_at + .14:
            self.blink_at = now + random.uniform(2, 5)
        p.setPen(Qt.NoPen)
        for side in (-30, 14):
            p.setBrush(QColor("#ffffff"))
            tall = 4 if closed or move == "nod" else 22
            p.drawRect(QRectF(side, -40 + (22 - tall), 18, tall))
            if tall > 4:
                p.setBrush(QColor("#0b1d26"))
                p.drawRect(QRectF(side + 5 + self.eye_x * .6, -34, 9, 14))
        p.setBrush(QColor("#0b1d26"))
        high = 6 + (20 * min(1, self.energy) if state == "speaking" else 0)
        p.drawRect(QRectF(-16, -2, 30, high))
        for x in (-78, 66):  # headset
            self.box(p, x, -44, 16, 38, 8, "#dcecf2")
            p.setPen(Qt.NoPen)
            p.setBrush(colour(main))
            p.drawRect(QRectF(x + 5, -35, 6, 20))
        p.restore()

class Empty(Robot):
    """No character: just the rings and a glowing core."""
    def robot(self, p, main, state, now):
        p.setPen(Qt.NoPen)
        for k in range(6, 0, -1):
            p.setBrush(colour(main, 18 + 8 * (6 - k)))
            size = 16 + k * 10 + self.energy * 30
            p.drawEllipse(QPointF(0, 0), size, size)
