"""Holographic HUD: rings turn, bars follow the voice, the core glows."""
import math, time
import tkinter as tk

BG = "#030a10"
# state: (main colour, accent colour, speed)
LOOKS = {
    "idle":      ("#2bb8d9", "#167a99", 0.5),
    "listening": ("#4dffd2", "#1fb58f", 1.6),
    "thinking":  ("#ffb14a", "#b9701a", 3.0),
    "speaking":  ("#7fe3ff", "#ffb14a", 1.4),
    "muted":     ("#56646e", "#333d45", 0.15),
}

def mix(colour, amount):
    a = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(BG[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(y + (x - y) * amount) for x, y in zip(a, b))

class Orb(tk.Canvas):
    BARS = 64

    def __init__(self, parent, size=360):
        super().__init__(parent, width=size, height=size, bg=BG,
                         highlightthickness=0)
        self.size, self.turn, self.energy = size, 0.0, 0.0
        self.bars = [0.0] * self.BARS

    def ring(self, r, **kw):
        c = self.size / 2
        self.create_oval(c - r, c - r, c + r, c + r, **kw)

    def arcs(self, r, count, extent, offset, colour, width):
        c = self.size / 2
        for i in range(count):
            self.create_arc(c - r, c - r, c + r, c + r, style="arc",
                            start=offset + i * 360 / count, extent=extent,
                            outline=colour, width=width)

    def point(self, r, degrees):
        a, c = math.radians(degrees), self.size / 2
        return c + r * math.cos(a), c + r * math.sin(a)

    def draw(self, state, level=0.0):
        main, accent, speed = LOOKS[state]
        self.energy += (level - self.energy) * (0.6 if level > self.energy else 0.2)
        self.turn += speed
        e, t, s = self.energy, self.turn, self.size
        self.delete("all")
        for i in range(120):  # tick scale
            long = i % 10 == 0
            self.create_line(*self.point(s * (0.455 if long else 0.47), i * 3),
                             *self.point(s * 0.485, i * 3),
                             fill=mix(main, 0.7 if long else 0.3))
        self.arcs(s * 0.437, 3, 70, t, mix(main, 0.9), 2)
        self.arcs(s * 0.42, 2, 25, -t * 1.6, accent, 6)
        now = time.time()
        for i in range(self.BARS):  # voice bars
            wave = abs(math.sin(i * 0.55 + now * 9) * math.sin(i * 0.21 - now * 4))
            goal = 0.06 + e * (0.25 + 0.9 * wave)
            self.bars[i] += (goal - self.bars[i]) * 0.5
            angle = i * 360 / self.BARS
            self.create_line(*self.point(s * 0.29, angle),
                             *self.point(s * (0.29 + 0.11 * min(1, self.bars[i])), angle),
                             fill=mix(main, 0.45 + 0.55 * min(1, self.bars[i])), width=3)
        self.ring(s * 0.272, outline=mix(main, 0.55), width=1)
        self.arcs(s * 0.248, 10, 24, -t * 0.8, mix(main, 0.8), 7)
        self.ring(s * 0.218, outline=mix(main, 0.35), width=1)
        breathe = 0.5 + 0.5 * math.sin(now * 1.8)
        core = s * (0.12 + 0.045 * e + 0.004 * breathe)
        for k in range(9, 0, -1):  # glow
            self.ring(core + k * s * (0.007 + 0.004 * e), outline="",
                      fill=mix(main, 0.015 * (10 - k)))
        self.ring(core, fill=mix(main, 0.16 + 0.3 * e), outline=main, width=2)
        self.arcs(core * 0.78, 3, 80, t * 2.2, mix(accent, 0.9), 3)
        self.ring(core * 0.42 * (1 + 0.5 * e), fill=mix("#eafcff", 0.75), outline=main)
