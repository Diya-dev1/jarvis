"""An original anime-style companion, drawn in code. Moves like the robot did."""
import math, random, time

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

from robot import Robot, colour

INK, SKIN, SHADE = QColor("#14182b"), QColor("#ffe0c7"), QColor("#eab79d")

def shape(start, *curves):
    """A closed path: each curve is (cx, cy, x, y) or (x, y)."""
    path = QPainterPath(QPointF(*start))
    for c in curves:
        if len(c) == 4:
            path.quadTo(*c)
        else:
            path.lineTo(*c)
    path.closeSubpath()
    return path

def gradient(y1, y2, top, bottom):
    g = QLinearGradient(0, y1, 0, y2)
    g.setColorAt(0, QColor(top))
    g.setColorAt(1, QColor(bottom))
    return g

class Anime(Robot):
    def paint(self, p, path, fill, width=2.2):
        p.setPen(QPen(INK, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(fill)
        p.drawPath(path)

    def line(self, p, ink, width, start, control, end):
        path = QPainterPath(QPointF(*start))
        path.quadTo(*control, *end)
        p.setPen(QPen(ink, width, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

    def robot(self, p, main, state, now):  # replaces the robot's body
        since = now - self.called_at()
        breathe = math.sin(now * 1.8) * 1.6
        tilt = {"listening": 4, "thinking": -5}.get(state, math.sin(now * .7) * 1.2)
        hair = gradient(-112, 40, "#39477c", "#151a33")

        # jacket with a high collar
        p.save()
        p.translate(0, breathe * .5)
        body = shape((-104, 128), (-100, 66, -46, 54), (-20, 46), (20, 46), (46, 54),
                     (100, 66, 104, 128), (0, 142, -104, 128))
        self.paint(p, body, gradient(46, 132, "#26345c", "#0e1428"))
        self.paint(p, shape((-13, 20), (13, 20), (14, 50), (0, 64, -14, 50)), SHADE)
        for side in (-1, 1):
            self.paint(p, shape((side * 14, 40), (side * 36, 46), (side * 24, 82),
                                (0, 70)), QColor("#182342"))
            self.line(p, colour(main), 3, (side * 40, 64), (side * 72, 74), (side * 80, 122))
        self.line(p, colour(main, 200), 2.5, (0, 72), (0, 100), (0, 132))
        p.restore()

        # head
        p.save()
        p.translate(0, 34)
        p.rotate(tilt)
        p.translate(0, -34 + breathe)
        back = shape((-56, -44), (-76, 2, -60, 40), (-44, 24), (-40, 44), (-22, 22),
                     (22, 22), (40, 44), (44, 24), (60, 40), (76, 2, 56, -44),
                     (40, -98, 0, -98), (-40, -98, -56, -44))
        self.paint(p, back, hair)
        for side in (-1, 1):  # ears
            self.paint(p, shape((side * 47, -26), (side * 63, -32, side * 58, -10),
                                (side * 54, 4, side * 44, -2)), SKIN)
        face = shape((-49, -46), (-52, -4, -34, 17), (-16, 35, 0, 39),
                     (16, 35, 34, 17), (52, -4, 49, -46), (40, -80, 0, -80),
                     (-40, -80, -49, -46))
        self.paint(p, face, SKIN)
        self.features(p, main, state, now, since)
        fringe = shape((-53, -28), (-62, -96, -8, -100), (6, -118), (16, -101),
                       (38, -108), (38, -94), (68, -82, 56, -24), (46, -50),
                       (43, -36), (30, -56), (20, -34, 19, -30), (12, -62),
                       (0, -38, -14, -31), (-10, -60), (-26, -40, -37, -33),
                       (-34, -58), (-44, -46, -53, -28))
        self.paint(p, fringe, hair)
        self.line(p, colour(main), 5, (10, -92), (32, -82), (38, -58))  # streaks
        self.line(p, colour(main, 200), 3, (-2, -92), (12, -76), (13, -60))
        self.line(p, colour("#8ea0e8", 130), 4, (-40, -70), (-26, -90), (-4, -93))
        # headset with a glowing light and mic
        self.line(p, QColor("#c9e6f2"), 6, (-60, -20), (-72, -128), (2, -113))
        self.line(p, QColor("#c9e6f2"), 6, (2, -113), (72, -110), (60, -20))
        for side in (-1, 1):
            cup = QRectF(side * 59 - 10, -36, 20, 38)
            p.setPen(QPen(INK, 2.2))
            p.setBrush(QColor("#e8f6fc"))
            p.drawRoundedRect(cup, 9, 9)
            p.setPen(Qt.NoPen)
            p.setBrush(colour(main, 160 + 95 * self.energy))
            p.drawEllipse(cup.center(), 4 + 3 * self.energy, 9 + 3 * self.energy)
        self.line(p, QColor("#c9e6f2"), 3.5, (-59, 0), (-54, 30), (-24, 27))
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main))
        p.drawEllipse(QPointF(-22, 27), 5, 4)
        p.restore()

        if since < 1.8:  # wave hello
            p.save()
            p.translate(84, 96)
            p.rotate(math.sin(since * 13) * 18)
            self.paint(p, shape((-12, 22), (-10, -20), (10, -20), (12, 22)),
                       QColor("#1d2949"))
            p.setPen(QPen(INK, 2))
            p.setBrush(SKIN)
            for i, high in enumerate((20, 26, 25, 19)):
                p.drawRoundedRect(QRectF(-15 + i * 7.5, -30 - high, 7.5, high + 6), 3.7, 3.7)
            p.drawRoundedRect(QRectF(-15, -40, 30, 24), 10, 10)
            p.restore()

    def features(self, p, main, state, now, since):
        if now > self.blink_at + .13:
            self.blink_at = now + random.uniform(2, 5)
        closed = state == "muted" or now > self.blink_at
        look_x, look_y = self.eye_x * .55, 0
        if state == "thinking":
            look_x, look_y = 4, -4
        raise_ = {"listening": -4, "thinking": -2}.get(state, 0)
        for side in (-1, 1):
            x, y = side * 23, -16
            lift = raise_ - (3 if state == "thinking" and side > 0 else 0)
            self.line(p, INK, 3.2, (x - side * 13, -39 + lift), (x, -44 + lift),
                      (x + side * 14, -37 + lift))
            if since < 1.8:  # smiling eyes
                self.line(p, INK, 4, (x - 12, y + 3), (x, y - 12), (x + 12, y + 3))
            elif closed:
                self.line(p, INK, 3.5, (x - 12, y), (x, y + 6), (x + 12, y))
            else:
                white = shape((x - 13, y - 4), (x, y - 17, x + 13, y - 4),
                              (x + 10, y + 13), (x, y + 15, x - 10, y + 13))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#ffffff"))
                p.drawPath(white)
                p.save()
                p.setClipPath(white)
                iris = QPointF(x + look_x, y + 2 + look_y)
                p.setBrush(gradient(y - 10, y + 14, "#14234a", main))
                p.drawEllipse(iris, 9, 12.5)
                p.setBrush(INK)
                p.drawEllipse(iris, 3.8, 5.5)
                p.setBrush(QColor("#ffffff"))
                p.drawEllipse(iris + QPointF(-3.5, -5), 3.2, 3.6)
                p.drawEllipse(iris + QPointF(3.5, 5), 1.6, 1.6)
                p.restore()
                self.line(p, INK, 4.2, (x - 14, y - 3), (x, y - 19), (x + 14, y - 4))
                self.line(p, INK, 1.5, (x - 7, y + 14), (x, y + 16), (x + 7, y + 14))
        self.line(p, SHADE, 2.2, (2, -4), (5, 4), (0, 6))  # nose
        p.setPen(Qt.NoPen)
        p.setBrush(colour("#ff8f8f", 90 if since < 1.8 else 45))
        for side in (-1, 1):
            p.drawEllipse(QPointF(side * 32, 4), 8, 4)
        if state == "speaking" and self.energy > .08:
            high = 4 + 14 * min(1, self.energy)
            mouth = shape((-11, 15), (0, 13, 11, 15), (8, 15 + high, 0, 15 + high),
                          (-8, 15 + high, -11, 15))
            self.paint(p, mouth, QColor("#7a2b3c"), 2)
        elif since < 1.8:
            self.paint(p, shape((-10, 15), (10, 15), (0, 30, -10, 15)), QColor("#7a2b3c"), 2)
        elif state == "thinking":
            self.line(p, INK, 2.5, (-5, 19), (1, 16), (7, 18))
        else:
            self.line(p, INK, 2.5, (-9, 16), (0, 23), (9, 16))
