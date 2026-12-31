"""The robot inside the hologram: blinks, looks around, talks and waves."""
import math, random, time

from PySide6.QtCore import Qt, QPointF, QRectF, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

COLOURS = {"idle": "#2bc4ee", "listening": "#4dffd2", "thinking": "#ffb14a",
           "speaking": "#8fe8ff", "muted": "#5b6a74"}

RINGS = {"Cyan": ("#2bc4ee", "#8fe8ff"), "Pink": ("#ff6fb5", "#ffb3d8"),
         "Green": ("#3ddc84", "#a5f7c4"), "Gold": ("#e8b23a", "#ffdd8a"),
         "Purple": ("#9b7bff", "#cbbbff")}
MOVES = {"wave": 2.2, "dance": 4.0, "cheer": 2.5, "nod": 1.5}  # seconds

def ring_colour(name):
    COLOURS["idle"], COLOURS["speaking"] = RINGS.get(name, RINGS["Cyan"])

def colour(name, alpha=255):
    c = QColor(name)
    c.setAlpha(max(0, min(255, int(alpha))))
    return c

class Robot(QWidget):
    clicked = Signal()

    def __init__(self, look, called_at):
        super().__init__()
        self.look, self.called_at = look, called_at
        self.action = lambda: ("", 0.0)  # (movement, when it started)
        self.feeling = lambda: ("neutral", 0.0)  # (emotion, when it was felt)
        self.energy, self.turn = 0.0, 0.0
        self.eye_x, self.eye_goal = 0.0, 0.0
        self.blink_at, self.glance_at = time.time() + 2, time.time() + 3
        self.last = time.time()
        self.setMinimumSize(360, 360)
        self.setCursor(Qt.PointingHandCursor)
        timer = QTimer(self)
        timer.timeout.connect(self.update)
        timer.start(16)

    def mousePressEvent(self, event):
        self.clicked.emit()

    def paintEvent(self, event):
        state, level = self.look()
        now = time.time()
        step = min(now - self.last, 0.1) * 60
        self.last = now
        self.energy += (level - self.energy) * min(1, (0.45 if level > self.energy else 0.15) * step)
        self.turn += {"idle": .35, "listening": 1.1, "thinking": 2.4,
                      "speaking": .9, "muted": .1}[state] * step
        if now > self.glance_at:
            self.eye_goal = random.choice((-1, 0, 0, 1)) * 7
            self.glance_at = now + random.uniform(1.5, 4)
        self.eye_x += (self.eye_goal - self.eye_x) * min(1, .12 * step)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        scale = min(self.width(), self.height()) / 400
        p.translate(self.width() / 2, self.height() / 2)
        p.scale(scale, scale)
        main = COLOURS[state]
        self.rings(p, main, now)
        move, since = self.moving(now)
        if move == "dance":
            p.translate(math.sin(since * 6) * 26, -abs(math.sin(since * 6)) * 16)
            p.rotate(math.sin(since * 6) * 6)
        elif move == "cheer":
            p.translate(0, -abs(math.sin(since * 8)) * 18)
        elif move == "nod":
            p.translate(0, abs(math.sin(since * 9)) * 10)
        self.robot(p, main, state, now)
        p.end()

    def moving(self, now):
        move, started = self.action()
        since = now - started
        return (move, since) if since < MOVES.get(move, 0) else ("", 0.0)

    def rings(self, p, main, now):
        glow = QRadialGradient(QPointF(0, 0), 190)
        glow.setColorAt(0, colour(main, 55 + 90 * self.energy))
        glow.setColorAt(1, colour(main, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(0, 0), 190, 190)
        for radius, width, parts, span, speed, alpha in (
                (188, 2, 3, 70, 1.0, 200), (172, 7, 2, 28, -1.6, 130),
                (150, 3, 9, 22, -0.7, 120)):
            p.setPen(QPen(colour(main, alpha), width, Qt.SolidLine, Qt.FlatCap))
            box = QRectF(-radius, -radius, radius * 2, radius * 2)
            for i in range(parts):
                start = self.turn * speed + i * 360 / parts
                p.drawArc(box, int(start * 16), span * 16)
        for i in range(72):  # sound bars around the robot
            wave = abs(math.sin(i * .55 + now * 9) * math.sin(i * .21 - now * 4))
            length = 3 + self.energy * 30 * (.3 + wave)
            a = math.radians(i * 5)
            p.setPen(QPen(colour(main, 80 + 170 * min(1, self.energy * 1.5)), 3))
            p.drawLine(QPointF(math.cos(a) * 128, math.sin(a) * 128),
                       QPointF(math.cos(a) * (128 + length), math.sin(a) * (128 + length)))

    def shell(self, p, rect, radius, main):
        fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
        fill.setColorAt(0, QColor("#f4fdff"))
        fill.setColorAt(1, QColor("#8fb9cc"))
        p.setBrush(QBrush(fill))
        p.setPen(QPen(colour(main), 2))
        p.drawRoundedRect(rect, radius, radius)

    def robot(self, p, main, state, now):
        bob = math.sin(now * 2) * 5
        since = now - self.called_at()
        # floor light
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main, 60))
        p.drawEllipse(QPointF(0, 108), 58 - bob, 9)
        p.translate(0, bob - 6)
        # hands: the right one waves when you call
        self.shell(p, QRectF(-76, 48, 22, 34), 11, main)
        p.save()
        if since < 1.6:
            p.translate(66, 48)
            p.rotate(-130 + math.sin(since * 14) * 22)
            self.shell(p, QRectF(-11, 0, 22, 38), 11, main)
        else:
            self.shell(p, QRectF(54, 48, 22, 34), 11, main)
        p.restore()
        self.shell(p, QRectF(-45, 38, 90, 62), 28, main)  # body
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main, 120 + 135 * self.energy))
        p.drawEllipse(QPointF(0, 66), 11 + 5 * self.energy, 11 + 5 * self.energy)
        # antenna and ears
        p.setPen(QPen(QColor("#b9dbe8"), 4))
        p.drawLine(0, -80, 0, -102)
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main))
        p.drawEllipse(QPointF(0, -106), 7 + 4 * self.energy, 7 + 4 * self.energy)
        self.shell(p, QRectF(-92, -46, 20, 44), 9, main)
        self.shell(p, QRectF(72, -46, 20, 44), 9, main)
        self.shell(p, QRectF(-77, -84, 154, 118), 52, main)  # head
        p.setBrush(QColor("#071723"))
        p.setPen(QPen(colour(main, 180), 2))
        p.drawRoundedRect(QRectF(-61, -66, 122, 82), 36, 36)
        self.face(p, main, state, now, since)

    def face(self, p, main, state, now, since):
        if now > self.blink_at + .14:
            self.blink_at = now + random.uniform(2, 5)
        closed = state == "muted" or now > self.blink_at
        x, y = self.eye_x, -34
        if state == "thinking":
            x, y = math.sin(now * 3) * 8, -39
        p.setPen(QPen(colour(main), 5, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        for side in (-27, 27):
            if closed:
                p.drawLine(QPointF(side - 9 + x, y), QPointF(side + 9 + x, y))
            elif since < 1.6:  # happy eyes
                p.drawArc(QRectF(side - 11 + x, y - 7, 22, 22), 30 * 16, 120 * 16)
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(colour(main))
                tall = 14 if state == "listening" else 11
                p.drawEllipse(QPointF(side + x, y), 9, tall)
                p.setBrush(QColor("#ffffff"))
                p.drawEllipse(QPointF(side + x + 3, y - 4), 2.5, 2.5)
                p.setPen(QPen(colour(main), 5, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        if state == "speaking":
            p.setPen(Qt.NoPen)
            p.setBrush(colour(main))
            p.drawRoundedRect(QRectF(-14, -10, 28, 4 + 18 * min(1, self.energy)), 8, 8)
        elif state == "thinking":
            p.setPen(Qt.NoPen)
            for i in range(3):
                p.setBrush(colour(main, 80 + 175 * max(0, math.sin(now * 6 - i))))
                p.drawEllipse(QPointF(-14 + i * 14, -4), 4, 4)
        else:
            p.drawArc(QRectF(-17, -20, 34, 20), 200 * 16, 140 * 16)
