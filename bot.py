"""The robot assistant: a white floating robot with a dark screen face.

Its cyan eyes and mouth live on the screen: the mouth moves with the voice,
the eyes blink, look around and show feelings, the arms move, and it hops
and lights up when you call its name. Drawn in code (original design)."""
import math, time

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath, QPen,
                           QRadialGradient, QBrush)

import face
import robot

def c(name, alpha=255):
    col = QColor(name)
    col.setAlpha(max(0, min(255, int(alpha))))
    return col

def shell(p, rect, radius_x, radius_y=None, dark=False):
    """Glossy white plastic."""
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    if dark:
        g.setColorAt(0, c("#c9d1dc"))
        g.setColorAt(1, c("#8e98a8"))
    else:
        g.setColorAt(0, c("#ffffff"))
        g.setColorAt(0.55, c("#e7ebf1"))
        g.setColorAt(1, c("#b9c1ce"))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawRoundedRect(rect, radius_x, radius_y if radius_y is not None else radius_x)

class Bot(face.Face):
    def draw(self, state, mood, moving, now, called):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        s = min(w, h) / 480.0
        glow = c(robot.COLOURS.get(state, robot.COLOURS["idle"]))
        # floating, plus a happy hop when called
        hop = -18 * math.sin(called / 0.45 * math.pi) if called < 0.45 else 0
        bob = 7 * math.sin(now * 1.6) + hop
        if moving == "dance":
            bob += 10 * abs(math.sin(now * 6))
        p.translate(w / 2, h / 2 + 16 * min(w, h) / 480.0)
        p.scale(s, s)

        # shadow on the floor
        shade = 1 - (bob + 10) / 60
        p.setPen(Qt.NoPen)
        p.setBrush(c("#000000", 45 * shade))
        p.drawEllipse(QPointF(0, 190), 58 * shade, 9 * shade)

        p.translate(0, bob - 20)
        if moving == "dance":
            p.rotate(6 * math.sin(now * 6))

        # glow when it is listening, speaking or was just called
        if state != "idle" or called < 1.5:
            strength = 1.0 if called < 1.5 else 0.6
            halo = QRadialGradient(QPointF(0, -60), 210)
            halo.setColorAt(0, c(glow.name(), 70 * strength))
            halo.setColorAt(1, c(glow.name(), 0))
            p.setBrush(halo)
            p.drawEllipse(QPointF(0, -40), 210, 210)

        self.arms(p, state, moving, now, called)

        # neck, tucked under the head and into the body
        shell(p, QRectF(-34, -26, 68, 60), 14, dark=True)
        # body: wide shoulders, soft egg-shaped bottom
        shape = QPainterPath()
        shape.moveTo(0, 8)
        shape.cubicTo(70, 8, 96, 40, 92, 92)
        shape.cubicTo(88, 146, 46, 186, 0, 186)
        shape.cubicTo(-46, 186, -88, 146, -92, 92)
        shape.cubicTo(-96, 40, -70, 8, 0, 8)
        g = QLinearGradient(-90, 10, 80, 186)
        g.setColorAt(0, c("#ffffff"))
        g.setColorAt(0.5, c("#e4e9f0"))
        g.setColorAt(1, c("#a9b3c2"))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawPath(shape)
        # chest light pulses with the voice
        pulse = 0.35 + 0.65 * (self.mouth if state == "speaking" else 0.3 + 0.2 * math.sin(now * 2))
        p.setBrush(c(glow.name(), 200 * pulse))
        p.drawEllipse(QPointF(0, 78), 7, 7)

        # head tilts with feelings
        p.save()
        p.translate(0, -70)
        p.rotate(self.tilt)
        self.head(p, glow, state, mood, now, called)
        p.restore()
        p.end()

    def arms(self, p, state, moving, now, called):
        for side in (-1, 1):
            p.save()
            p.translate(side * 90, 48)
            swing = 14 + 4 * math.sin(now * 1.6 + side)
            if moving == "wave" and side == 1:
                swing = -140 + 25 * math.sin(now * 12)
            elif moving == "cheer":
                swing = -150 + 10 * math.sin(now * 10)
            elif moving == "dance":
                swing = -40 * math.sin(now * 6 + side)
            elif called < 0.8:
                swing = -35
            elif state == "speaking":
                swing += 8 * math.sin(now * 3 + side) * min(1, self.mouth * 2)
            p.rotate(side * -swing if side == 1 else swing)
            shell(p, QRectF(-18, -12, 36, 104), 18)
            p.restore()

    def head(self, p, glow, state, mood, now, called):
        # antenna bump and ear pods
        shell(p, QRectF(-38, -132, 76, 26), 13)
        for side in (-1, 1):
            shell(p, QRectF(side * 122 - 14, -56, 28, 62), 12, dark=True)
        # helmet
        helmet = QRectF(-122, -120, 244, 180)
        shell(p, helmet, 70, 64)
        p.setPen(Qt.NoPen)
        p.setBrush(c("#ffffff", 170))
        p.drawRoundedRect(QRectF(-92, -112, 110, 16), 8, 8)
        # screen face
        screen = QRectF(-100, -92, 200, 124)
        sg = QLinearGradient(screen.topLeft(), screen.bottomLeft())
        sg.setColorAt(0, c("#1e3547"))
        sg.setColorAt(1, c("#0a1520"))
        p.setBrush(QBrush(sg))
        p.setPen(QPen(c("#9aa4b3"), 3))
        p.drawRoundedRect(screen, 46, 46)
        p.setClipRect(screen)
        # faint scan line on the screen
        y = screen.top() + ((now * 0.5) % 1) * screen.height()
        p.setPen(QPen(c(glow.name(), 28), 2))
        p.drawLine(QPointF(screen.left(), y), QPointF(screen.right(), y))
        p.setClipping(False)

        light = c(glow.name())
        for side in (-1, 1):
            self.screen_eye(p, side, light, state, mood)
        self.screen_mouth(p, light, state)
        if state == "thinking":
            for i in range(3):
                a = 0.3 + 0.7 * max(0, math.sin(now * 5 - i * 0.7))
                p.setPen(Qt.NoPen)
                p.setBrush(c(light.name(), 255 * a))
                p.drawEllipse(QPointF(-14 + i * 14, 14), 3.5, 3.5)
        if called < 1.2:  # "I heard you" sparkle
            a = 1 - called / 1.2
            p.setPen(QPen(c(light.name(), 255 * a), 3, Qt.SolidLine, Qt.RoundCap))
            for ang in range(0, 360, 45):
                r1, r2 = 130 + 30 * (1 - a), 145 + 40 * (1 - a)
                x, y2 = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                p.drawLine(QPointF(x * r1, -30 + y2 * r1 * 0.8), QPointF(x * r2, -30 + y2 * r2 * 0.8))

    def screen_eye(self, p, side, light, state, mood):
        cx, cy = side * 42 + self.eye_x * 8, -42 + self.eye_y * 6
        size = 20 + 6 * self.wide
        openness = self.open_eyes
        if mood == "playful" and side == 1:
            openness = 0.1
        p.setPen(Qt.NoPen)
        # soft glow under the eye
        g = QRadialGradient(QPointF(cx, cy), size * 1.8)
        g.setColorAt(0, c(light.name(), 90))
        g.setColorAt(1, c(light.name(), 0))
        p.setBrush(g)
        p.drawEllipse(QPointF(cx, cy), size * 1.8, size * 1.8)
        # eyebrow for angry / sad / surprised
        if abs(self.brow) > 0.2:
            p.setPen(QPen(c(light.name(), 220), 4, Qt.SolidLine, Qt.RoundCap))
            inner, outer = cy - size - 4 + self.brow * 7, cy - size - 4 - self.brow * 4
            p.drawLine(QPointF(cx - side * 14, inner), QPointF(cx + side * 16, outer))
            p.setPen(Qt.NoPen)
        p.setBrush(light)
        if openness < 0.18:
            p.setPen(QPen(light, 5, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx - size * 0.7, cy + 2), QPointF(cx + size * 0.7, cy + 2))
            return
        if self.smile > 0.5 and state != "listening":
            # happy eyes: the dome shape ( ◠ )
            path = QPainterPath()
            r = QRectF(cx - size, cy - size * 0.9 * openness, size * 2, size * 1.8 * openness)
            path.arcMoveTo(r, 180)
            path.arcTo(r, 180, -180)
            path.closeSubpath()
            p.drawPath(path)
            return
        p.drawRoundedRect(QRectF(cx - size * 0.75, cy - size * 0.85 * openness,
                                 size * 1.5, size * 1.7 * openness), size * 0.7, size * 0.7 * openness)
        p.setBrush(c("#ffffff", 200))
        p.drawEllipse(QPointF(cx - size * 0.25, cy - size * 0.35 * openness), 3, 3)

    def screen_mouth(self, p, light, state):
        y = -4
        opened = self.mouth * 20
        width = 30 - 8 * self.shape * self.mouth
        p.setPen(Qt.NoPen)
        p.setBrush(light)
        if self.smile < -0.2 and opened < 2:  # sad
            p.setPen(QPen(light, 4, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            path = QPainterPath()
            path.moveTo(-width / 2, y + 6)
            path.quadTo(0, y - 6, width / 2, y + 6)
            p.drawPath(path)
            return
        if opened < 2:  # little smile like the picture
            path = QPainterPath()
            r = QRectF(-width / 2, y - 8, width, 16 + 4 * max(0, self.smile))
            path.arcMoveTo(r, 180)
            path.arcTo(r, 180, 180)
            path.closeSubpath()
            p.drawPath(path)
            return
        # talking: an open mouth that follows the voice
        p.drawRoundedRect(QRectF(-width / 2, y - 4, width, 8 + opened), 10, 10)
        p.setBrush(c("#0a1520", 200))
        p.drawRoundedRect(QRectF(-width / 2 + 5, y, width - 10, max(2, opened - 2)), 6, 6)

class EyesMouth(Bot):
    """Only the robot's glowing eyes and mouth: no head, no body."""
    def draw(self, state, mood, moving, now, called):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        light = c(robot.COLOURS.get(state, robot.COLOURS["idle"]))
        y = 3 * math.sin(now * 1.6)
        if called < 0.45:  # hop when you call him
            y -= 12 * math.sin(called / 0.45 * math.pi)
        if moving == "nod":
            y += 8 * math.sin(now * 9)
        elif moving in ("dance", "cheer", "wave"):
            y -= 8 * abs(math.sin(now * 6))
        p.translate(w / 2, h / 2)
        scale = min(w, h) / 200.0
        if called < 1.2:  # a ring of light: "I heard you"
            a = 1 - called / 1.2
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(c(light.name(), 200 * a), 4 * scale * a + 1))
            r = (60 + 38 * (1 - a)) * scale
            p.drawEllipse(QPointF(0, 0), r, r)
        p.scale(scale, scale)
        p.translate(0, y)
        p.rotate(self.tilt)
        p.translate(0, 24)  # eyes and mouth are drawn a little above 0
        for side in (-1, 1):
            self.screen_eye(p, side, light, state, mood)
        p.translate(0, 8)
        p.scale(1.35, 1.35)
        self.screen_mouth(p, light, state)
        p.end()
