"""3D anime characters, shown as pictures of each face and pose.
The models are VRoid sample models released as CC0 (free to use)."""
import math, os, random, time

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap

from robot import Robot

HERE = os.path.dirname(os.path.abspath(__file__))
FACES = ("calm", "open", "blink", "talk1", "talk2", "talk3", "happy", "think",
         "wave1", "wave2", "cheer")

def faded(path):
    """Soft bottom edge, so the character sits inside the rings."""
    picture = QPixmap(path)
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
        self.faces = {n: faded(os.path.join(HERE, f"char_{key}_{n}.png")) for n in FACES}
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
        feeling, felt = self.feeling()
        if now - felt < 7:
            if feeling in ("happy", "excited", "playful", "shy"):
                return "happy"
            if feeling == "thinking":
                return "think"
            if feeling == "surprised":
                return "open"
        if state == "muted" or now > self.blink_at:
            return "blink"
        return {"listening": "open", "thinking": "think"}.get(state, "calm")

    def robot(self, p, main, state, now):  # replaces the robot's body
        """Alive: breathes, sways, leans in to listen, bobs while talking,
        tilts while thinking, hops when called and fidgets when bored."""
        if not hasattr(self, "pose"):
            self.pose = {"rot": 0.0, "x": 0.0, "y": 0.0, "grow": 1.0}
            self.fidget, self.fidget_at, self.shown, self.shown_at = "", now + 4, None, 0.0
            self.prev = None
        if now > self.fidget_at:  # a small move of its own now and then
            self.fidget = random.choice(("tilt", "tilt", "look", "hop", "stretch"))
            self.fidget_start, self.fidget_at = now, now + random.uniform(5, 11)
        f = now - getattr(self, "fidget_start", 0)
        breath = math.sin(now * 1.7)
        goal = {"rot": math.sin(now * .55) * 1.6 + math.sin(now * 1.3) * .5 + self.eye_x * .25,
                "x": math.sin(now * .4) * 7 + self.eye_x * 1.2,
                "y": breath * 2.5, "grow": 1 + breath * .008}
        if state == "listening":
            goal["rot"] += 3
            goal["grow"] += .035 + self.energy * .03
            goal["y"] += 6 - self.energy * 10
        elif state == "thinking":
            goal["rot"] = -5 + math.sin(now * 1.4) * 2
            goal["x"] += math.sin(now * .9) * 10
        elif state == "speaking":
            goal["y"] += -self.energy * 9 + math.sin(now * 9) * self.energy * 4
            goal["rot"] += math.sin(now * 3.1) * (1 + self.energy * 3)
            goal["grow"] += self.energy * .025
        elif state == "idle" and f < 1.6 and self.fidget:
            k = math.sin(f / 1.6 * math.pi)
            if self.fidget == "tilt":
                goal["rot"] += k * random.Random(int(self.fidget_start)).choice((-6, 6))
            elif self.fidget == "look":
                goal["x"] += k * random.Random(int(self.fidget_start)).choice((-22, 22))
            elif self.fidget == "hop":
                goal["y"] -= abs(math.sin(f * 7)) * 14 * k
            else:
                goal["grow"] += k * .04
                goal["y"] -= k * 8
        feeling, felt = self.feeling()
        k = max(0.0, min(1.0, (7.5 - (now - felt)) / 1.5)) if state != "speaking" else 1.0
        if k > 0 and feeling == "sad":
            goal["y"] += 10 * k
            goal["rot"] -= 3 * k
        elif k > 0 and feeling == "angry":
            goal["x"] += math.sin(now * 18) * 2.5 * k
            goal["grow"] += 0.02 * k
        elif k > 0 and feeling == "excited":
            goal["y"] -= abs(math.sin(now * 6)) * 10 * k
        elif k > 0 and feeling == "surprised" and now - felt < 0.8:
            goal["y"] -= math.sin((now - felt) / 0.8 * math.pi) * 14
        since_call = now - self.called_at()
        if since_call < .6:  # happy hop when you say its name
            goal["y"] -= math.sin(since_call / .6 * math.pi) * 20
        speed = min(1, .14 * 60 * min(now - getattr(self, "posed_at", now), .1))
        self.posed_at = now
        for key in goal:
            self.pose[key] += (goal[key] - self.pose[key]) * speed
        face = self.face_now(state, now)
        if face != self.shown:
            self.prev, self.shown, self.shown_at = self.shown, face, now
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        shadow = 1 - (self.pose["y"] < 0) * min(.5, -self.pose["y"] / 40)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, int(70 * shadow)))
        p.drawEllipse(QRectF(-120 * shadow + self.pose["x"] * .5, 196, 240 * shadow, 22))
        p.save()
        p.translate(self.pose["x"], 110 + self.pose["y"])
        p.rotate(self.pose["rot"])
        p.translate(0, 99)  # grow from the bottom, like a breath
        p.scale(self.pose["grow"], self.pose["grow"])
        p.translate(0, -99)
        box = QRectF(-215, -263, 430, 362.1)
        blend = min(1, (now - self.shown_at) / .09)  # soft change of face
        if self.prev and blend < 1:
            p.setOpacity(1 - blend)
            p.drawPixmap(box, self.faces[self.prev], QRectF(self.faces[self.prev].rect()))
        p.setOpacity(blend if self.prev else 1)
        picture = self.faces[face]
        p.drawPixmap(box, picture, QRectF(picture.rect()))
        p.restore()
