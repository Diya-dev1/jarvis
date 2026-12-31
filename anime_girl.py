"""An original calm anime girl in a flat, muted style."""
import math, random, time

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainterPath, QPen

from anime import Anime, shape, gradient
from robot import colour

INK, SKIN, SHADE = QColor("#2a1f24"), QColor("#f6ded2"), QColor("#d9b3a8")
HAIR, HAIR_DARK, HAIR_LIGHT = QColor("#6b4a42"), QColor("#4a312f"), QColor("#8d685a")

class AnimeGirl(Anime):
    def flat(self, p, path, fill, width=1.6):
        p.setPen(QPen(INK, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(fill)
        p.drawPath(path)

    def robot(self, p, main, state, now):  # replaces the robot's body
        since = now - self.called_at()
        breathe = math.sin(now * 1.6) * 1.4
        tilt = {"listening": 4, "thinking": -4}.get(state, math.sin(now * .6))

        # hair behind the head, falling to one side
        p.save()
        p.translate(0, breathe * .6)
        self.flat(p, shape((-52, -50), (-70, 10, -56, 52), (-20, 44), (26, 40),
                           (52, 20, 52, -50), (42, -102, 0, -102), (-42, -102, -52, -50)),
                  HAIR_DARK)
        # hoodie
        self.flat(p, shape((-96, 128), (-92, 68, -40, 48), (40, 48), (92, 68, 96, 128),
                           (0, 142, -96, 128)), gradient(44, 132, "#3d6a70", "#244248"))
        self.flat(p, shape((-13, 18), (13, 18), (15, 48), (0, 60, -15, 48)), SKIN)
        self.flat(p, shape((-38, 44), (-30, 74, 0, 74), (30, 74, 38, 44), (20, 40),
                           (0, 66, -20, 40)), QColor("#2f555b"))
        for side in (-1, 1):  # drawstrings
            self.line(p, QColor("#e9e2da"), 3, (side * 16, 66), (side * 20, 84), (side * 17, 104))
        p.restore()

        p.save()
        p.translate(0, 32)
        p.rotate(tilt)
        p.translate(0, -32 + breathe)
        self.flat(p, shape((44, -26), (58, -30, 54, -10), (50, 0, 42, -3)), SKIN)
        face = shape((-45, -48), (-47, -6, -29, 14), (-12, 31, 0, 34), (12, 31, 29, 14),
                     (47, -6, 45, -48), (36, -80, 0, -80), (-36, -80, -45, -48))
        self.flat(p, face, SKIN)
        self.features(p, main, state, now, since)
        # side-swept fringe
        self.flat(p, shape((-50, -18), (-62, -92, -6, -99), (38, -104, 52, -66),
                           (60, -44, 50, -16), (44, -40), (36, -62), (30, -46, 40, -30),
                           (14, -44, 6, -68), (-4, -40, -30, -28), (-22, -46, -24, -58),
                           (-34, -40, -44, -30), (-42, -18, -50, -18)), HAIR)
        self.line(p, HAIR_LIGHT, 3, (-34, -82), (-6, -94), (24, -86))
        self.line(p, HAIR_DARK, 1.6, (12, -92), (-2, -62), (-30, -40))
        # long ponytail over the left shoulder
        self.flat(p, shape((-40, -36), (-66, -6, -58, 30), (-82, 66, -62, 108),
                           (-58, 92, -48, 88), (-44, 100, -38, 104), (-30, 62, -42, 30),
                           (-36, 2, -40, -36)), HAIR)
        self.line(p, HAIR_LIGHT, 2.5, (-49, -6), (-52, 40), (-60, 82))
        self.line(p, colour(main), 6, (-57, 29), (-49, 34), (-41, 28))  # hair tie
        # headset
        self.line(p, QColor("#1c252c"), 6, (-48, -40), (-52, -116), (6, -106))
        self.line(p, QColor("#1c252c"), 6, (6, -106), (56, -100), (52, -30))
        cup = QRectF(42, -34, 19, 34)
        p.setPen(QPen(INK, 1.6))
        p.setBrush(QColor("#26333b"))
        p.drawRoundedRect(cup, 8, 8)
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main, 170 + 85 * self.energy))
        p.drawEllipse(cup.center(), 3.5 + 3 * self.energy, 8 + 3 * self.energy)
        self.line(p, QColor("#1c252c"), 3, (51, -2), (46, 28), (17, 24))
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main))
        p.drawEllipse(QPointF(16, 24), 4.5, 3.5)
        p.restore()

        if since < 1.8:  # a small wave
            p.save()
            p.translate(78, 98)
            p.rotate(math.sin(since * 11) * 14)
            self.flat(p, shape((-12, 24), (-9, -14), (9, -14), (12, 24)), QColor("#3d6a70"))
            p.setPen(QPen(INK, 1.4))
            p.setBrush(SKIN)
            for i, high in enumerate((17, 23, 22, 16)):
                p.drawRoundedRect(QRectF(-13 + i * 6.5, -22 - high, 6.5, high + 6), 3.2, 3.2)
            p.drawRoundedRect(QRectF(-13, -32, 26, 21), 9, 9)
            p.restore()

    def features(self, p, main, state, now, since):
        if now > self.blink_at + .13:
            self.blink_at = now + random.uniform(2.5, 6)
        closed = state == "muted" or now > self.blink_at
        dx, dy = self.eye_x * .5, 0
        if state == "thinking":
            dx, dy = 4, -3
        lift = {"listening": -4, "thinking": -2}.get(state, 0)
        happy = since < 1.8
        for side in (-1, 1):
            x, y = side * 21, -15
            self.line(p, HAIR_DARK, 2.2, (x - side * 12, -34 + lift), (x, -37 + lift),
                      (x + side * 13, -34 + lift))
            if happy:
                self.line(p, INK, 3, (x - 11, y + 2), (x, y - 9), (x + 11, y + 2))
            elif closed:
                self.line(p, INK, 2.8, (x - 12, y), (x, y + 4), (x + 12, y))
            else:  # calm, half-lidded eyes
                top = -13 if state == "listening" else -8
                white = QPainterPath(QPointF(x - 13, y - 3))
                white.quadTo(x, y + top, x + 13, y - 3)
                white.quadTo(x + 9, y + 10, x, y + 10)
                white.quadTo(x - 10, y + 10, x - 13, y - 3)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#f8f4f2"))
                p.drawPath(white)
                p.save()
                p.setClipPath(white)
                iris = QPointF(x + dx, y + 1 + dy)
                p.setBrush(gradient(y - 9, y + 11, "#3a2410", "#c9893a"))
                p.drawEllipse(iris, 7.5, 9.5)
                p.setBrush(INK)
                p.drawEllipse(iris, 3, 4)
                p.setBrush(QColor("#ffffff"))
                p.drawEllipse(iris + QPointF(-3, -2.5), 2.2, 2.2)
                p.restore()
                self.line(p, INK, 3.4, (x - 14, y - 3), (x, y + top - 1), (x + 14, y - 4))
                self.line(p, INK, 1.8, (x + side * 13, y - 3), (x + side * 16, y - 4),
                          (x + side * 18, y - 7))
                self.line(p, SHADE, 1.4, (x - 8, y + 11), (x, y + 13), (x + 8, y + 11))
        self.line(p, SHADE, 1.8, (1, -3), (3, 3), (0, 4))
        if happy:
            p.setPen(Qt.NoPen)
            p.setBrush(colour("#e98b8b", 80))
            for side in (-1, 1):
                p.drawEllipse(QPointF(side * 29, 2), 7, 3.5)
        if state == "speaking" and self.energy > .08:
            high = 3 + 10 * min(1, self.energy)
            self.flat(p, shape((-7, 14), (0, 12, 7, 14), (5, 14 + high, 0, 14 + high),
                               (-5, 14 + high, -7, 14)), QColor("#7d3b42"), 1.4)
        elif happy:
            self.line(p, INK, 2.2, (-9, 14), (0, 21), (9, 14))
        else:
            self.line(p, INK, 2, (-7, 16), (0, 14), (7, 16))
