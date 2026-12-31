"""A 3D anime character, shown as pictures of each face.
The model is VRoid's sample "Sendagaya Shibu", released as CC0 (free to use)."""
import math, os, random, time

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap

from robot import Robot

HERE = os.path.dirname(os.path.abspath(__file__))
FACES = ("calm", "open", "blink", "talk1", "talk2", "talk3", "happy", "think")

def faded(path):
    """Soft bottom edge, so she sits inside the rings."""
    picture = QPixmap(path)
    fade = QLinearGradient(0, picture.height() * .78, 0, picture.height())
    fade.setColorAt(0, QColor(0, 0, 0, 255))
    fade.setColorAt(1, QColor(0, 0, 0, 0))
    p = QPainter(picture)
    p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    p.fillRect(picture.rect(), fade)
    p.end()
    return picture

class Girl3D(Robot):
    def __init__(self, look, called_at):
        super().__init__(look, called_at)
        self.faces = {n: faded(os.path.join(HERE, f"girl_{n}.png")) for n in FACES}
        self.mouth, self.mouth_at = "calm", 0.0

    def face_now(self, state, now):
        if now > self.blink_at + .12:
            self.blink_at = now + random.uniform(2.5, 5)
        if state == "speaking":
            if now - self.mouth_at > .09:  # change the mouth with the voice
                self.mouth_at = now
                if self.energy < .1:
                    self.mouth = "calm"
                elif self.energy < .35:
                    self.mouth = "talk1"
                else:
                    self.mouth = random.choice(("talk2", "talk2", "talk3", "talk1"))
            return self.mouth
        if now - self.called_at() < 1.8:
            return "happy"
        if state == "muted" or now > self.blink_at:
            return "blink"
        return {"listening": "open", "thinking": "think"}.get(state, "calm")

    def robot(self, p, main, state, now):  # replaces the robot's body
        since = now - self.called_at()
        hop = math.sin(since * math.pi / .5) * 8 if since < .5 else 0
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.save()
        p.translate(0, 110)
        p.rotate({"listening": 2.5, "thinking": -3}.get(state, math.sin(now * .6) * .8))
        breathe = 1 + math.sin(now * 1.8) * .006
        p.scale(1, breathe)
        picture = self.faces[self.face_now(state, now)]
        p.drawPixmap(QRectF(-170, -263 - hop, 340, 362.7), picture,
                     QRectF(picture.rect()))
        p.restore()
