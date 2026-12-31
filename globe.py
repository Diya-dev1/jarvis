"""The hologram: a spinning globe of light on a glowing platform.

It reacts like the characters do: brighter while listening, faster while
thinking, pulsing with the voice while speaking, and it has its own moves."""
import math, random, time

from PySide6.QtCore import Qt, QPointF, QRectF, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

import robot

def colour(name, alpha=255):
    c = QColor(name)
    c.setAlpha(max(0, min(255, int(alpha))))
    return c

def sphere(count):
    """Points spread evenly over a ball (golden spiral)."""
    points, gold = [], math.pi * (3 - math.sqrt(5))
    for i in range(count):
        y = 1 - 2 * (i + 0.5) / count
        r = math.sqrt(1 - y * y)
        points.append((math.cos(gold * i) * r, y, math.sin(gold * i) * r))
    return points

POINTS = sphere(170)
LINKS = [(a, b) for a in range(len(POINTS)) for b in range(a + 1, len(POINTS))
         if sum((POINTS[a][k] - POINTS[b][k]) ** 2 for k in range(3)) < 0.075]
random.seed(7)
LINKS = random.sample(LINKS, len(LINKS) // 3)
# ring radius, arc pieces (start, length in degrees), speed, width
ARCS = [(118, [(0, 70), (100, 40), (170, 80), (280, 50)], 9, 3),
        (140, [(20, 110), (160, 30), (215, 95)], -6, 2),
        (164, [(0, 25), (40, 25), (80, 25), (120, 25), (180, 60), (270, 50)], 4, 4),
        (188, [(10, 140), (190, 120)], -3, 2)]
SPARKS = [(random.uniform(0, 360), random.uniform(120, 215), random.uniform(0.6, 2.2))
          for _ in range(70)]

class Globe(QWidget):
    clicked = Signal()

    def __init__(self, look, called_at):
        super().__init__()
        self.look, self.called_at = look, called_at
        self.action = lambda: ("", 0.0)
        self.energy, self.turn, self.last = 0.0, 0.0, time.time()
        self.setMinimumSize(380, 380)
        self.setCursor(Qt.PointingHandCursor)
        timer = QTimer(self)
        timer.timeout.connect(self.update)
        timer.start(16)

    def mousePressEvent(self, event):
        self.clicked.emit()

    def moving(self, now):
        move, started = self.action()
        since = now - started
        return (move, since) if since < robot.MOVES.get(move, 0) else ("", 0.0)

    def paintEvent(self, event):
        state, level = self.look()
        now = time.time()
        step = min(now - self.last, 0.1) * 60
        self.last = now
        self.energy += (level - self.energy) * min(1, (0.45 if level > self.energy else 0.12) * step)
        speed = {"idle": .25, "listening": .6, "thinking": 1.8, "speaking": .5, "muted": .08}[state]
        move, since = self.moving(now)
        if move == "dance":
            speed *= 8
        self.turn += speed * step
        main = robot.COLOURS[state]
        light = "#d9f8ff"
        dim = 0.45 if state == "muted" else 1.0

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        scale = min(self.width() / 440, self.height() / 470)
        p.translate(self.width() / 2, self.height() / 2 - 20 * scale)
        p.scale(scale, scale)
        bob = 0.0
        if move == "nod":
            bob = math.sin(since * 9) * 10
        elif move == "cheer":
            bob = -abs(math.sin(since * 7)) * 22
        self.platform(p, main, dim, now)
        p.translate(0, bob)
        pulse = 1 + 0.06 * math.sin(now * 2) + 0.25 * self.energy
        if move == "cheer":
            pulse += 0.15 * abs(math.sin(since * 7))
        self.halo(p, main, dim, pulse)
        self.arcs(p, main, dim)
        self.sparks(p, light, dim, now)
        self.ball(p, main, light, dim, pulse, now)
        if move == "wave":
            for k in range(3):
                t = (since * 0.9 + k / 3) % 1
                p.setPen(QPen(colour(main, 200 * (1 - t) * dim), 3))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(0, 0), 90 + t * 140, 90 + t * 140)
        if now - self.called_at() < 1.2:
            t = (now - self.called_at()) / 1.2
            p.setPen(QPen(colour(light, 230 * (1 - t)), 4))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(0, 0), 100 + t * 120, 100 + t * 120)
        p.end()

    def halo(self, p, main, dim, pulse):
        glow = QRadialGradient(QPointF(0, 0), 230)
        glow.setColorAt(0, colour(main, 120 * dim))
        glow.setColorAt(0.35, colour(main, 45 * dim * pulse))
        glow.setColorAt(1, colour(main, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(0, 0), 230, 230)

    def arcs(self, p, main, dim):
        p.setBrush(Qt.NoBrush)
        for i, (radius, pieces, speed, width) in enumerate(ARCS):
            p.setPen(QPen(colour(main, (210 - i * 30) * dim), width, Qt.SolidLine, Qt.FlatCap))
            box = QRectF(-radius, -radius, radius * 2, radius * 2)
            for start, length in pieces:
                p.drawArc(box, int((start + self.turn * speed) * 16), int(length * 16))
        p.setPen(QPen(colour(main, 70 * dim), 1, Qt.DotLine))
        p.drawEllipse(QPointF(0, 0), 205, 205)

    def sparks(self, p, light, dim, now):
        p.setPen(Qt.NoPen)
        for angle, radius, size in SPARKS:
            a = math.radians(angle + self.turn * 2)
            twinkle = 0.5 + 0.5 * math.sin(now * 2 + angle)
            p.setBrush(colour(light, 200 * twinkle * dim))
            p.drawEllipse(QPointF(math.cos(a) * radius, math.sin(a) * radius), size, size)

    def ball(self, p, main, light, dim, pulse, now):
        r = 82 * pulse
        core = QRadialGradient(QPointF(-18, -22), r * 1.2)
        core.setColorAt(0, colour(light, 190 * dim))
        core.setColorAt(0.4, colour(main, 120 * dim))
        core.setColorAt(1, colour(main, 10))
        p.setPen(Qt.NoPen)
        p.setBrush(core)
        p.drawEllipse(QPointF(0, 0), r, r)
        a = math.radians(self.turn * 1.5)
        tilt = math.radians(18)
        shown = []
        for x, y, z in POINTS:
            x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
            y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
            shown.append((x * r * 1.05, y * r * 1.05, z))
        for i, j in LINKS:
            depth = (shown[i][2] + shown[j][2]) / 2
            if depth > -0.2:
                p.setPen(QPen(colour(light, (60 + 140 * depth) * dim), 1.2))
                p.drawLine(QPointF(*shown[i][:2]), QPointF(*shown[j][:2]))
        p.setPen(Qt.NoPen)
        for x, y, z in shown:
            if z > -0.35:
                p.setBrush(colour(light, (90 + 165 * max(0, z)) * dim))
                size = 1.4 + 2.2 * max(0, z)
                p.drawEllipse(QPointF(x, y), size, size)

    def platform(self, p, main, dim, now):
        base = 222
        beam = QPainterPath()
        beam.moveTo(-70, 0)
        beam.lineTo(70, 0)
        beam.lineTo(175, base)
        beam.lineTo(-175, base)
        beam.closeSubpath()
        fade = QLinearGradient(0, 0, 0, base)
        fade.setColorAt(0, colour(main, 0))
        fade.setColorAt(1, colour(main, 55 * dim))
        p.setPen(Qt.NoPen)
        p.setBrush(fade)
        p.drawPath(beam)
        for k, (w, h, alpha) in enumerate(((210, 34, 70), (165, 25, 140), (120, 17, 200))):
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(colour(main, alpha * dim), 3 - k * 0.6))
            p.drawEllipse(QPointF(0, base), w, h)
        glow = QRadialGradient(QPointF(0, base), 150)
        glow.setColorAt(0, colour("#ffffff", 170 * dim))
        glow.setColorAt(0.25, colour(main, 120 * dim))
        glow.setColorAt(1, colour(main, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(0, base), 150, 26)
        t = (now * 0.5) % 1
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(colour(main, 160 * (1 - t) * dim), 2))
        p.drawEllipse(QPointF(0, base), 120 + t * 110, 17 + t * 16)
