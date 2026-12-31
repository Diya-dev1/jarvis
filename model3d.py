"""3D anime characters, shown as pictures of each face and pose.
The models are CC0 (free to use): VRoid sample models and
Polygonal Mind's 100Avatars (github.com/PolygonalMind/100Avatars)."""
import math, os, random, time

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap

from robot import Robot

HERE = os.path.dirname(os.path.abspath(__file__))
FACES = ("calm", "open", "blink", "talk1", "talk2", "talk3", "happy", "think",
         "wave1", "wave2", "cheer")

def faded(path, soften):
    """Soft bottom edge, so the character sits inside the rings."""
    picture = QPixmap(path)
    if not soften:
        return picture
    fade = QLinearGradient(0, picture.height() * .78, 0, picture.height())
    fade.setColorAt(0, QColor(0, 0, 0, 255))
    fade.setColorAt(1, QColor(0, 0, 0, 0))
    p = QPainter(picture)
    p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    p.fillRect(picture.rect(), fade)
    p.end()
    return picture

class Model3D(Robot):
    def __init__(self, look, called_at, key):
        super().__init__(look, called_at)
        bust = key[0] in "fm" and key[1:].isdigit()  # others show the whole body
        self.faces = {n: faded(os.path.join(HERE, f"char_{key}_{n}.png"), bust) for n in FACES}
        self.mouth, self.mouth_at = "calm", 0.0

    def face_now(self, state, now):
        if now > self.blink_at + .12:
            self.blink_at = now + random.uniform(2.5, 5)
        move, since_move = self.moving(now)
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
        if move == "wave" or now - self.called_at() < 1.8:
            return "wave1" if int(now * 5) % 2 else "wave2"
        if move == "cheer":
            return "cheer"
        if move == "dance":
            return ("cheer", "wave1", "happy", "wave2")[int(since_move * 3) % 4]
        if move == "nod":
            return "happy"
        if state == "muted" or now > self.blink_at:
            return "blink"
        return {"listening": "open", "thinking": "think"}.get(state, "calm")

    def robot(self, p, main, state, now):  # replaces the robot's body
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.save()
        p.translate(0, 110)
        p.rotate({"listening": 2.5, "thinking": -3}.get(state, math.sin(now * .6) * .8))
        p.scale(1, 1 + math.sin(now * 1.8) * .006)
        picture = self.faces[self.face_now(state, now)]
        p.drawPixmap(QRectF(-215, -263, 430, 362.1), picture, QRectF(picture.rect()))
        p.restore()
