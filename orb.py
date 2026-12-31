"""The animated circle: it breathes, follows your voice, thinks and talks."""
import math
import tkinter as tk

BG = "#070912"
# state: (colours, motion speed, resting energy)
LOOKS = {
    "idle":      (("#2a6fdb", "#35c8ff", "#6a4df4", "#2fd9b0"), 0.6, 0.10),
    "listening": (("#35e0ff", "#7cffb2", "#2a8cff", "#b6fff0"), 2.2, 0.18),
    "thinking":  (("#8b5cf6", "#35c8ff", "#c084fc", "#5b6cff"), 3.2, 0.30),
    "speaking":  (("#ff4fa3", "#8b5cf6", "#35e0ff", "#ffb45c"), 2.8, 0.35),
    "muted":     (("#3a4258", "#4a5470", "#333a4e", "#566080"), 0.25, 0.04),
}

def mix(colour, amount):
    """Fade a colour into the background (Tk has no transparency)."""
    a = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(BG[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(y + (x - y) * amount) for x, y in zip(a, b))

class Orb(tk.Canvas):
    def __init__(self, parent, size=340):
        super().__init__(parent, width=size, height=size, bg=BG,
                         highlightthickness=0)
        self.size, self.time, self.energy = size, 0.0, 0.1

    def shape(self, radius, wobble, phase, lobes):
        c, points = self.size / 2, []
        for i in range(72):
            a = i * math.tau / 72
            r = radius * (1 + wobble * math.sin(lobes * a + phase)
                          + wobble * 0.6 * math.sin((lobes + 2) * a - phase * 1.7))
            points += [c + r * math.cos(a), c + r * math.sin(a)]
        return points

    def draw(self, state, level=0.0):
        colours, speed, rest = LOOKS[state]
        target = min(1.0, rest + level)
        self.energy += (target - self.energy) * (0.5 if target > self.energy else 0.15)
        self.time += 0.033 * speed
        e, t, c = self.energy, self.time, self.size / 2
        base = self.size * 0.27 * (1 + 0.03 * math.sin(t * 2) + 0.12 * e)
        self.delete("all")
        for k in range(8, 0, -1):  # soft glow
            r = base * (1 + k * (0.045 + 0.02 * e))
            self.create_oval(c - r, c - r, c + r, c + r, outline="",
                             fill=mix(colours[0], 0.02 + 0.022 * (8 - k)))
        self.create_oval(c - base, c - base, c + base, c + base, outline="",
                         fill=mix(colours[2], 0.28))
        for i, colour in enumerate(colours):  # the moving ribbons
            phase = t * (1.3 + 0.35 * i) * (-1 if i % 2 else 1) + i * 1.9
            points = self.shape(base * (0.98 - 0.05 * i), 0.02 + 0.13 * e,
                                phase, 2 + i % 3)
            for width, strength in ((11, 0.22), (5, 0.55), (2, 1.0)):
                self.create_polygon(points, smooth=True, fill="", width=width,
                                    outline=mix(colour, strength))
        core = base * (0.22 + 0.35 * e)
        for k in range(5):
            r = core * (1 - k * 0.17)
            self.create_polygon(self.shape(r, 0.06 * e, -t * 3, 3), smooth=True,
                                fill=mix(colours[1] if k < 3 else "#e9f7ff", 0.35 + 0.16 * k), outline="")
        if state == "thinking":
            r = base * 1.22
            for i in range(3):
                self.create_arc(c - r, c - r, c + r, c + r, start=-t * 90 + i * 120,
                                extent=45, style="arc", width=3, outline=colours[i])
