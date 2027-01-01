"""The agent face: glowing eyes and a mouth that moves with the voice.

No body, no character: just a calm holographic face like a real AI agent.
Eyes blink, look around, follow what is happening (listening, thinking,
speaking) and show feelings; the mouth opens with the loudness of the voice."""
import math, random, time

from PySide6.QtCore import Qt, QPointF, QRectF, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient, QBrush
from PySide6.QtWidgets import QWidget

import robot

def colour(name, alpha=255):
    c = QColor(name)
    c.setAlpha(max(0, min(255, int(alpha))))
    return c

def ease(now, target, speed, step):
    return now + (target - now) * min(1.0, speed * step)

class Face(QWidget):
    clicked = Signal()

    def __init__(self, look, called_at):
        super().__init__()
        self.look, self.called_at = look, called_at
        self.action = lambda: ("", 0.0)
        self.feeling = lambda: ("neutral", 0.0)
        self.last = time.time()
        self.mouth = 0.0        # 0 closed .. 1 wide open
        self.shape = 0.0        # vowel shape: wide (0) or round (1)
        self.eye_x = self.eye_y = 0.0
        self.aim = (0.0, 0.0)
        self.next_look = time.time() + 1
        self.blink_at = time.time() + 2
        self.open_eyes = 1.0
        self.brow = 0.0         # -1 sad/worried .. +1 angry
        self.smile = 0.15
        self.wide = 0.0         # surprised / listening eyes
        self.tilt = 0.0
        self.glow = 0.0
        self.setMinimumSize(380, 380)
        self.setCursor(Qt.PointingHandCursor)
        timer = QTimer(self)
        timer.timeout.connect(self.update)
        timer.start(16)

    def mousePressEvent(self, event):
        self.clicked.emit()

    def mood(self, now):
        name, since = self.feeling()
        if isinstance(since, (int, float)) and since and now - since > 6:
            return "neutral"
        return name or "neutral"

    def paintEvent(self, event):
        state, level = self.look()
        now = time.time()
        step = min(now - self.last, 0.1) * 60
        self.last = now
        mood = self.mood(now)
        move, started = self.action()
        moving = move if now - started < robot.MOVES.get(move, 0) else ""

        # mouth follows the voice, with small natural wobble between syllables
        if state == "speaking":
            talk = min(1.0, level * 1.6) * (0.75 + 0.25 * math.sin(now * 17))
            self.shape = ease(self.shape, 0.5 + 0.5 * math.sin(now * 5.3), 0.15, step)
        else:
            talk = 0.0
        self.mouth = ease(self.mouth, talk, 0.55 if talk > self.mouth else 0.25, step)

        # where the eyes look
        if now > self.next_look:
            if state == "thinking":
                self.aim = (random.choice((-0.6, 0.6)), -0.55)
            elif state in ("listening", "speaking"):
                self.aim = (random.uniform(-0.15, 0.15), random.uniform(-0.1, 0.1))
            else:
                self.aim = (random.uniform(-0.6, 0.6), random.uniform(-0.35, 0.3))
            self.next_look = now + random.uniform(0.8, 3.5)
        self.eye_x = ease(self.eye_x, self.aim[0], 0.12, step)
        self.eye_y = ease(self.eye_y, self.aim[1], 0.12, step)

        # blinking (and a wink when playful)
        if now > self.blink_at:
            self.blink_at = now + random.uniform(2.5, 6.0)
            self.blink_start = now
        blink = getattr(self, "blink_start", 0)
        b = (now - blink) / 0.16
        closing = 1 - math.sin(math.pi * b) if 0 <= b <= 1 else 1.0
        if state == "muted":
            closing = 0.08
        self.open_eyes = closing

        # feelings
        smile = {"happy": .8, "excited": 1, "playful": .6, "shy": .35, "sad": -.55,
                 "angry": -.35, "surprised": 0, "thinking": 0}.get(mood, .15)
        brow = {"angry": 1, "sad": -1, "thinking": -.3, "surprised": -.6, "shy": -.4}.get(mood, 0)
        wide = {"surprised": 1, "excited": .5}.get(mood, 0) + (0.35 if state == "listening" else 0)
        if moving in ("cheer", "dance"):
            smile, wide = 1, .4
        self.smile = ease(self.smile, smile, 0.08, step)
        self.brow = ease(self.brow, brow, 0.08, step)
        self.wide = ease(self.wide, wide, 0.1, step)
        tilt = {"thinking": 6, "shy": -5, "playful": 4}.get(mood, 0)
        if moving == "nod":
            tilt = 0
        if moving == "dance":
            tilt = 8 * math.sin(now * 6)
        self.tilt = ease(self.tilt, tilt, 0.08, step)
        called = now - self.called_at()
        self.glow = ease(self.glow, 1.0 if called < 1.2 or state != "idle" else 0.45, 0.06, step)

        self.draw(state, mood, moving, now, called)

    def draw(self, state, mood, moving, now, called):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        size = min(w, h)
        main = colour(robot.COLOURS.get(state, robot.COLOURS["idle"]))
        p.translate(w / 2, h / 2 + size * 0.02 * math.sin(now * 1.3))  # slow floating
        if moving == "nod":
            p.translate(0, size * 0.03 * math.sin((now % 10) * 9))
        if called < 0.5:
            p.scale(1 + 0.05 * math.sin(called / 0.5 * math.pi), 1 + 0.05 * math.sin(called / 0.5 * math.pi))
        p.rotate(self.tilt)
        s = size / 400.0  # everything is drawn on a 400 box

        # soft halo behind the face
        halo = QRadialGradient(QPointF(0, 0), 200 * s)
        halo.setColorAt(0, colour(main.name(), 55 * self.glow))
        halo.setColorAt(0.6, colour(main.name(), 18 * self.glow))
        halo.setColorAt(1, colour(main.name(), 0))
        p.setPen(Qt.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QPointF(0, 0), 200 * s, 200 * s)

        # faint head outline and scan line
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(colour(main.name(), 60), 2 * s))
        p.drawRoundedRect(QRectF(-125 * s, -140 * s, 250 * s, 280 * s), 110 * s, 120 * s)
        scan = ((now * 0.35) % 1) * 280 - 140
        p.setPen(QPen(colour(main.name(), 35), 1.5 * s))
        half = 125 * math.sqrt(max(0, 1 - (scan / 140) ** 2))
        p.drawLine(QPointF(-half * s, scan * s), QPointF(half * s, scan * s))

        # eyes
        for side in (-1, 1):
            self.eye(p, side, main, s, state, mood)

        # mouth
        self.draw_mouth(p, main, s, state)

        # thinking dots
        if state == "thinking":
            for i in range(3):
                a = 0.3 + 0.7 * max(0, math.sin(now * 5 - i * 0.7))
                p.setPen(Qt.NoPen)
                p.setBrush(colour(main.name(), 255 * a))
                p.drawEllipse(QPointF((-16 + i * 16) * s, 112 * s), 4 * s, 4 * s)
        p.end()

    def eye(self, p, side, main, s, state, mood):
        cx, cy = side * 58 * s, -28 * s
        ew, eh = 46 * s, (30 + 10 * self.wide) * s
        openness = self.open_eyes
        if mood == "playful" and side == 1:
            openness = min(openness, 0.12)  # wink
        happy = max(0.0, self.smile - 0.55) / 0.45  # eyes curve up when very happy
        glow = colour(main.name(), 230)
        # eyebrow
        lift = -12 * self.wide
        inner = cy - eh - 12 * s + lift * s + self.brow * 10 * s
        outer = cy - eh - 12 * s + lift * s - self.brow * 6 * s
        p.setPen(QPen(colour(main.name(), 200), 5 * s, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx - side * 20 * s, inner), QPointF(cx + side * 24 * s, outer))
        if openness < 0.18 or happy > 0.6:
            # closed or smiling eye: a soft arc
            path = QPainterPath()
            curve = -14 * s if happy > 0.6 else 4 * s
            path.moveTo(cx - ew / 2, cy)
            path.quadTo(cx, cy + curve, cx + ew / 2, cy)
            p.setPen(QPen(glow, 6 * s, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            return
        rect = QRectF(cx - ew / 2, cy - eh / 2 * openness, ew, eh * openness)
        grad = QRadialGradient(QPointF(cx, cy), ew)
        grad.setColorAt(0, colour("#ffffff", 235))
        grad.setColorAt(0.45, colour(main.name(), 235))
        grad.setColorAt(1, colour(main.name(), 120))
        p.setPen(QPen(colour(main.name(), 255), 2 * s))
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(rect, ew / 2.2, eh / 2.2 * openness)
        # pupil
        px = cx + self.eye_x * ew * 0.22
        py = cy + self.eye_y * eh * 0.22 * openness
        p.setPen(Qt.NoPen)
        p.setBrush(colour("#04121c", 220))
        r = (9 + 2 * self.wide) * s
        p.drawEllipse(QPointF(px, py), r, r * min(1, openness * 1.2))
        p.setBrush(colour("#ffffff", 230))
        p.drawEllipse(QPointF(px - 3 * s, py - 3 * s), 2.6 * s, 2.6 * s)

    def draw_mouth(self, p, main, s, state):
        y = 62 * s
        width = (62 - 14 * self.shape * self.mouth) * s
        opened = self.mouth * 42 * s
        curve = self.smile * 14 * s
        path = QPainterPath()
        if opened < 2 * s:
            path.moveTo(-width / 2, y - curve * 0.3)
            path.quadTo(0, y + curve, width / 2, y - curve * 0.3)
            p.setPen(QPen(colour(main.name(), 230), 5 * s, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            return
        top = y - curve * 0.3 - opened * 0.25
        path.moveTo(-width / 2, y - curve * 0.3)
        path.quadTo(0, top + curve * 0.5, width / 2, y - curve * 0.3)
        path.quadTo(0, y + curve + opened * 1.1, -width / 2, y - curve * 0.3)
        grad = QRadialGradient(QPointF(0, y), width)
        grad.setColorAt(0, colour("#02080d", 235))
        grad.setColorAt(1, colour(main.name(), 90))
        p.setPen(QPen(colour(main.name(), 240), 3.5 * s, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(QBrush(grad))
        p.drawPath(path)
        # sound bars inside the mouth, like an AI voice
        p.setPen(Qt.NoPen)
        p.setBrush(colour(main.name(), 200))
        now = time.time()
        for i in range(-3, 4):
            bar = opened * 0.55 * (0.4 + 0.6 * abs(math.sin(now * 11 + i * 1.3)))
            p.drawRoundedRect(QRectF(i * 6 * s - 1.5 * s, y + opened * 0.35 - bar / 2, 3 * s, bar),
                              1.5 * s, 1.5 * s)
