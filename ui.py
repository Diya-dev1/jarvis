"""MySystem's main window (PySide6): a sci-fi control deck."""
import ctypes, math, os, random, shutil, subprocess, sys, threading, time
from datetime import datetime

from PySide6.QtCore import Qt, QPointF, QRectF, QSize, QTimer, Signal
from PySide6.QtGui import (QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPixmap, QRadialGradient)
from PySide6.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QCheckBox,
    QComboBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QPlainTextEdit, QProgressBar, QPushButton, QSlider, QStackedWidget,
    QTabWidget, QVBoxLayout, QWidget)

import anime, anime_girl, blocks, globe, human_voice, live3d, model3d, robot, settings_window as prefs

CYAN, AMBER, RED, TEAL = "#29d3ff", "#ffb31f", "#ff4b5c", "#27e8c4"
HEAD = "Bahnschrift"  # ships with Windows 10 and 11
STYLE = f"""
QWidget {{ color: #e8fbff; font-family: "Segoe UI"; font-size: 14px; background: transparent; }}
#brand {{ font-family: {HEAD}; font-size: 30px; font-weight: 700; color: #ffffff; }}
#tagline {{ font-family: {HEAD}; font-size: 13px; font-weight: 600; color: {CYAN}; }}
#greet {{ font-family: {HEAD}; font-size: 22px; font-weight: 600; color: #ffffff; }}
#ask {{ color: {CYAN}; font-size: 15px; }}
#big {{ font-family: {HEAD}; font-size: 24px; font-weight: 700; color: #ffffff; }}
#small {{ color: #9cc7d8; font-size: 12px; }}
#head {{ font-family: {HEAD}; font-size: 17px; font-weight: 700; color: #ffffff; }}
#feature {{ font-size: 17px; font-weight: 600; }}
#active {{ color: {TEAL}; font-size: 12px; }}
#off {{ color: #6d8a98; font-size: 12px; }}
#status {{ font-family: {HEAD}; color: {CYAN}; font-size: 17px; font-weight: 600; }}
#heard {{ color: #a9cfdd; font-size: 16px; }}
#reply {{ font-size: 20px; color: #ffffff; }}
#hint {{ color: {CYAN}; font-size: 13px; font-style: italic; }}
#nav {{ font-family: {HEAD}; font-size: 17px; font-weight: 600; color: #cfe9f3;
        border: 1px solid transparent; border-radius: 4px; padding: 7px 16px; }}
#nav:hover {{ color: #ffffff; background: rgba(41,211,255,0.08); }}
#nav:checked {{ color: #ffffff; background: rgba(41,211,255,0.14); border: 1px solid {CYAN};
        border-bottom: 3px solid {CYAN}; }}
#tile {{ font-weight: 700; font-size: 14px; background: rgba(8,35,62,0.75);
        border: 1px solid #1f6f96; border-radius: 3px; padding: 14px 6px; }}
#tile:hover {{ background: rgba(41,211,255,0.18); border-color: {CYAN}; }}
#move {{ background: rgba(8,35,62,0.6); border: 1px solid #1f6f96; border-radius: 13px;
        padding: 4px 14px; font-size: 12px; }}
#move:hover {{ border-color: {CYAN}; }}
#update {{ background: {AMBER}; color: #1b1000; border-radius: 6px; padding: 6px 12px;
        font-weight: 700; }}
QPushButton {{ background: rgba(8,35,62,0.8); border: 1px solid #1f6f96; border-radius: 6px;
        padding: 9px 16px; }}
QPushButton:hover {{ border-color: {CYAN}; background: rgba(41,211,255,0.16); }}
QLineEdit {{ background: rgba(3,16,30,0.9); border: 1px solid #2a86b3; border-radius: 4px;
        padding: 9px 12px; font-size: 16px; }}
QLineEdit:focus {{ border-color: {CYAN}; }}
QComboBox, QPlainTextEdit {{ background: rgba(3,16,30,0.85); border: 1px solid #1f6f96;
        border-radius: 4px; padding: 7px; }}
#log {{ background: transparent; border: none; color: #bfe3f0; font-size: 13px; }}
QComboBox QAbstractItemView {{ background: #041426; selection-background-color: #12476a; }}
QTabWidget::pane {{ border: 1px solid #1f6f96; background: rgba(4,20,38,0.85); }}
QTabBar::tab {{ background: rgba(8,35,62,0.8); color: #9cc7d8; padding: 10px 22px;
        font-family: {HEAD}; font-size: 15px; }}
QTabBar::tab:selected {{ background: {CYAN}; color: #021220; }}
QProgressBar {{ background: #031322; border: 1px solid #1f6f96; border-radius: 4px; height: 12px; }}
QProgressBar::chunk {{ background: {TEAL}; border-radius: 4px; }}
QScrollBar:vertical {{ background: transparent; width: 8px; }}
QScrollBar::handle:vertical {{ background: #1f6f96; border-radius: 4px; }}
"""
DESIGNS = {
    "Hologram": {"Globe": globe.Globe},
    "Female": {"Short hair": "f1", "Long hair": "f2", "Cat ears": "f3", "Blonde": "f4",
               "Brown bun": "f5", "Ruby qipao": "f6", "Silver hair": "f8",
               "Gamer pink": "g1", "Gamer violet": "g3", "Gamer mint": "g5",
               "Gothic (yours)": "goth", "Pink twin tails": "n1", "Sky idol": "n2",
               "Ruby bob": "n3", "Silver violet": "n4"},
    "Male": {"Hoodie": "m1", "School": "m2",
             "Gamer silver": "g2", "Gamer blue": "g4", "Gamer red": "g6",
             "White hair": "n5", "Purple hoodie": "n6"},
    "Blocks": {"Block buddy": blocks.Blocks},
    "Robot": {"Little robot": robot.Robot},
    "None": {"Rings only": blocks.Empty},
}
STATES = {"idle": "ONLINE", "listening": "LISTENING", "thinking": "THINKING",
          "speaking": "SPEAKING", "muted": "MIC OFF"}
WEATHER = {0: ("☀", "Clear"), 1: ("🌤", "Mostly clear"), 2: ("⛅", "Partly cloudy"),
           3: ("☁", "Cloudy"), 45: ("🌫", "Fog"), 48: ("🌫", "Fog"), 51: ("🌦", "Drizzle"),
           61: ("🌧", "Rain"), 63: ("🌧", "Rain"), 65: ("🌧", "Heavy rain"),
           80: ("🌦", "Showers"), 95: ("⛈", "Storm")}

def col(name, alpha=255):
    c = QColor(name)
    c.setAlpha(max(0, min(255, int(alpha))))
    return c

def heading_font(size, weight=QFont.Bold, spacing=0):
    f = QFont(HEAD, size)
    f.setWeight(weight)
    if spacing:
        f.setLetterSpacing(QFont.PercentageSpacing, spacing)
    return f

# ---------- PC readings (Windows) ----------
def cpu_times():
    idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel),
                                          ctypes.byref(user))
    return idle.value, kernel.value + user.value

def memory():
    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                    ("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong),
                    ("rest", ctypes.c_ulonglong * 5)]
    m = Memory()
    m.length = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.load, (m.total - m.free) / 2**30, m.total / 2**30

def net_bytes():
    """Bytes received and sent by all network adapters so far (GetIfTable)."""
    size = ctypes.c_ulong(0)
    api = ctypes.windll.iphlpapi
    api.GetIfTable(None, ctypes.byref(size), False)
    buffer = ctypes.create_string_buffer(size.value)
    if api.GetIfTable(buffer, ctypes.byref(size), False):
        return None
    count = int.from_bytes(buffer.raw[:4], "little")
    down = up = 0
    for i in range(count):
        row = buffer.raw[4 + i * 860: 4 + (i + 1) * 860]
        kind = int.from_bytes(row[516:520], "little")
        if kind == 24:  # loopback
            continue
        down += int.from_bytes(row[552:556], "little")
        up += int.from_bytes(row[576:580], "little")
    return down, up

def speed(per_second):
    for unit in ("B/s", "KB/s", "MB/s"):
        if per_second < 1000:
            return f"{per_second:.0f} {unit}"
        per_second /= 1024
    return f"{per_second:.1f} GB/s"

# ---------- drawn widgets ----------
class Space(QWidget):
    """Deep space, stars and the glow of a planet's edge."""
    def __init__(self):
        super().__init__()
        rnd = random.Random(3)
        self.stars = [(rnd.random(), rnd.random(), rnd.uniform(0.4, 1.6), rnd.random())
                      for _ in range(260)]
        timer = QTimer(self)
        timer.timeout.connect(self.update)
        timer.start(80)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h, now = self.width(), self.height(), time.time()
        sky = QLinearGradient(0, 0, 0, h)
        sky.setColorAt(0, QColor("#010812"))
        sky.setColorAt(0.55, QColor("#03142b"))
        sky.setColorAt(1, QColor("#062a52"))
        p.fillRect(self.rect(), sky)
        p.setPen(Qt.NoPen)
        for x, y, size, phase in self.stars:
            p.setBrush(col("#cdefff", 60 + 150 * (0.5 + 0.5 * math.sin(now * 1.3 + phase * 9))))
            p.drawEllipse(QPointF(x * w, y * h * 0.85), size, size)
        planet = QRectF(-w * 0.35, h * 0.80, w * 1.7, h * 1.4)
        glow = QRadialGradient(QPointF(w / 2, h * 0.80), w * 0.55)
        glow.setColorAt(0, col(CYAN, 120))
        glow.setColorAt(0.4, col("#1d78c9", 50))
        glow.setColorAt(1, col("#1d78c9", 0))
        p.setBrush(glow)
        p.drawEllipse(QPointF(w / 2, h * 0.80), w * 0.55, h * 0.22)
        ground = QLinearGradient(0, h * 0.80, 0, h)
        ground.setColorAt(0, QColor("#0b3a6e"))
        ground.setColorAt(1, QColor("#020b18"))
        p.setBrush(ground)
        p.drawEllipse(planet)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(col("#8fe8ff", 170), 2))
        p.drawArc(planet, 40 * 16, 100 * 16)
        p.end()

class Hud(QFrame):
    """A glass panel with bright corner brackets and a title."""
    def __init__(self, title=None, icon="bars"):
        super().__init__()
        self.icon = icon
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(18, 14, 18, 16)
        self.box.setSpacing(10)
        if title:
            row = QHBoxLayout()
            row.addSpacing(26)
            row.addWidget(label(title.upper(), "head"))
            row.addStretch()
            self.box.addLayout(row)
            line = QFrame()
            line.setFixedHeight(1)
            line.setStyleSheet("background: rgba(41,211,255,0.35);")
            self.box.addWidget(line)
        self.titled = bool(title)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(col("#1f6f96", 200), 1))
        p.setBrush(col("#04172c", 200))
        p.drawRect(r)
        p.setPen(QPen(col(CYAN), 2.5))
        k = 16
        for x, y, dx, dy in ((r.left(), r.top(), 1, 1), (r.right(), r.top(), -1, 1),
                             (r.left(), r.bottom(), 1, -1), (r.right(), r.bottom(), -1, -1)):
            p.drawLine(QPointF(x, y), QPointF(x + dx * k, y))
            p.drawLine(QPointF(x, y), QPointF(x, y + dy * k))
        if self.titled:
            p.setPen(Qt.NoPen)
            p.setBrush(col(CYAN))
            if self.icon == "bars":
                for i, hgt in enumerate((7, 12, 16, 10)):
                    p.drawRect(QRectF(19 + i * 4.5, 33 - hgt, 2.6, hgt))
            elif self.icon == "chat":
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(col(CYAN), 2))
                p.drawRoundedRect(QRectF(18, 18, 18, 14), 4, 4)
                p.drawLine(QPointF(23, 32), QPointF(21, 37))
            elif self.icon == "clock":
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(col(CYAN), 2))
                p.drawEllipse(QPointF(27, 25), 8, 8)
                p.drawLine(QPointF(27, 25), QPointF(27, 20))
                p.drawLine(QPointF(27, 25), QPointF(31, 27))
        p.end()

class Ring(QWidget):
    """A neon gauge: name and value inside, details underneath."""
    def __init__(self, name, colour):
        super().__init__()
        self.name, self.colour = name, colour
        self.value, self.text = 0.0, "0%"
        self.setMinimumSize(96, 96)

    def sizeHint(self):
        return QSize(110, 110)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 14
        box = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        p.setPen(QPen(col("#0c2e45"), 9))
        p.drawEllipse(box)
        p.setPen(QPen(col(self.colour, 70), 15, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(box, 90 * 16, -int(self.value * 3.6 * 16))
        p.setPen(QPen(col(self.colour), 8, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(box, 90 * 16, -int(self.value * 3.6 * 16))
        p.setPen(col(self.colour))
        p.setFont(heading_font(max(9, int(side * 0.12))))
        p.drawText(box.adjusted(0, side * 0.2, 0, 0), Qt.AlignHCenter | Qt.AlignTop, self.name)
        p.setPen(QColor("#ffffff"))
        p.setFont(heading_font(max(11, int(side * 0.2))))
        p.drawText(box.adjusted(0, side * 0.12, 0, 0), Qt.AlignCenter, self.text)
        p.end()

class Switch(QAbstractButton):
    def __init__(self, on):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(on)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(56, 28)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        p.setPen(QPen(col(CYAN if on else "#2a4a5c"), 1.5))
        p.setBrush(col("#1aa9d6" if on else "#0b2233"))
        p.drawRoundedRect(QRectF(1, 1, 54, 26), 13, 13)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffffff" if on else "#5d7a89"))
        p.drawEllipse(QPointF(41 if on else 15, 14), 9, 9)
        p.end()

class Icon(QAbstractButton):
    """Round glowing buttons in the header: update, settings, power."""
    def __init__(self, kind, colour=CYAN):
        super().__init__()
        self.kind, self.colour = kind, colour
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(46, 46)
        self.setToolTip({"update": "Check for updates", "settings": "Settings",
                         "power": "Close MySystem"}[kind])

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = col(self.colour, 255 if self.underMouse() else 210)
        p.setPen(QPen(c, 2))
        p.setBrush(col(self.colour, 40 if self.underMouse() else 18))
        p.drawEllipse(QRectF(2, 2, 42, 42))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(c, 2.4, Qt.SolidLine, Qt.RoundCap))
        if self.kind == "power":
            p.drawArc(QRectF(14, 14, 18, 18), 120 * 16, 300 * 16)
            p.drawLine(QPointF(23, 11), QPointF(23, 22))
        elif self.kind == "update":
            p.drawArc(QRectF(14, 14, 18, 18), 60 * 16, 290 * 16)
            p.drawLine(QPointF(30, 13), QPointF(30, 19))
            p.drawLine(QPointF(30, 19), QPointF(24, 19))
        else:
            for k in range(8):
                a = math.radians(k * 45)
                p.drawLine(QPointF(23 + math.cos(a) * 7, 23 + math.sin(a) * 7),
                           QPointF(23 + math.cos(a) * 11, 23 + math.sin(a) * 11))
            p.drawEllipse(QPointF(23, 23), 5, 5)
        p.end()

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()

class Mic(QAbstractButton):
    """The big round microphone button; glows with your voice."""
    def __init__(self, level):
        super().__init__()
        self.level = level
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(112, 112)
        timer = QTimer(self)
        timer.timeout.connect(self.update)
        timer.start(33)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        off = self.isChecked()
        c = "#5d7a89" if off else CYAN
        level = 0 if off else self.level()
        glow = QRadialGradient(QPointF(56, 56), 56)
        glow.setColorAt(0.55, col(c, 90 + 120 * level))
        glow.setColorAt(1, col(c, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QRectF(0, 0, 112, 112))
        p.setBrush(QColor("#03162a"))
        p.setPen(QPen(col(c), 3))
        p.drawEllipse(QRectF(14, 14, 84, 84))
        p.setPen(QPen(col(c, 120), 1))
        p.drawEllipse(QRectF(22, 22, 68, 68))
        p.setPen(QPen(QColor("#ffffff") if not off else col(c), 3, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(48, 33, 16, 28), 8, 8)
        p.drawArc(QRectF(41, 41, 30, 30), 200 * 16, 140 * 16)
        p.drawLine(QPointF(56, 71), QPointF(56, 78))
        p.drawLine(QPointF(49, 78), QPointF(63, 78))
        if off:
            p.setPen(QPen(col(RED), 3, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(40, 36), QPointF(72, 80))
        p.end()

class Wave(QWidget):
    """Bars that dance with your voice, with a heartbeat spike in the middle."""
    def __init__(self):
        super().__init__()
        self.levels = [0.0] * 48
        self.setMinimumSize(200, 60)

    def push(self, level):
        self.levels = self.levels[1:] + [level]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        step, mid = w / len(self.levels), h / 2
        for i, level in enumerate(self.levels):
            high = 8 + min(1, level * 1.8) * (h - 12)
            p.fillRect(QRectF(i * step, mid - high / 2, max(2, step - 2.5), high),
                       col(CYAN, 150 + 105 * min(1, level * 2)))
        spike = max(self.levels[-6:]) * 1.6 + 0.25
        path = QPainterPath(QPointF(w * 0.42, mid))
        for x, y in ((0.46, -0.4), (0.49, 0.9), (0.52, -1.0), (0.55, 0.5), (0.58, 0)):
            path.lineTo(w * x, mid + y * min(1, spike) * mid * 0.95)
        p.setPen(QPen(col("#bff4ff"), 2))
        p.drawPath(path)
        p.end()

def label(text="", name=None, centre=False, wrap=False):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    if name:
        item.setObjectName(name)
    if centre:
        item.setAlignment(Qt.AlignCenter)
    item.setWordWrap(wrap)
    return item

def button(text, action, name=None):
    item = QPushButton(text)
    item.setCursor(Qt.PointingHandCursor)
    if name:
        item.setObjectName(name)
    item.clicked.connect(lambda *_: action())
    return item

# ---------- window ----------
class Window(QMainWindow):
    NAV = ["Home", "Character", "Name", "Voice", "Microphone", "Languages", "Brain"]

    def __init__(self, app):
        super().__init__()
        self.app, self.settings = app, app.settings
        if not self.settings.get("hud"):  # first start of the new look: show the hologram
            self.settings.update(hud=1, character="Hologram", design="Globe")
            prefs.write(self.settings)
        self.cpu_before = self.net_before = None
        self.weather_text = None
        self.setWindowTitle("MySystem")
        self.setWindowIcon(QIcon(os.path.join(app.HERE, "mysystem.ico")))
        self.resize(1480, 900)
        self.setMinimumSize(1180, 740)
        space = Space()
        outer = QVBoxLayout(space)
        outer.setContentsMargins(18, 12, 18, 14)
        outer.setSpacing(10)
        outer.addLayout(self.header())
        outer.addLayout(self.navigation())
        self.pages = QStackedWidget()
        self.pages.addWidget(self.home())
        self.pages.addWidget(self.settings_page())
        outer.addWidget(self.pages, 1)
        self.setCentralWidget(space)
        self.setAcceptDrops(True)  # drop a PDF, picture or text file on the window
        for every, work in ((33, self.tick), (100, self.poll), (1500, self.measure),
                            (1000, self.clock_tick), (30 * 60 * 1000, self.fetch_weather)):
            timer = QTimer(self)
            timer.timeout.connect(work)
            timer.start(every)
        self.measure()
        self.clock_tick()
        self.fetch_weather()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls()[:3]:
            path = url.toLocalFile()
            if path and os.path.isfile(path):
                threading.Thread(target=self.app.read_dropped, args=(path,), daemon=True).start()

    # ---------- header and navigation ----------
    def header(self):
        row = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(QPixmap(os.path.join(self.app.HERE, "mysystem.png")).scaled(
            58, 58, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        row.addWidget(logo)
        brand = QVBoxLayout()
        brand.setSpacing(0)
        self.title = label(self.name().upper(), "brand")
        self.title.setFont(heading_font(26, spacing=112))
        brand.addWidget(self.title)
        brand.addWidget(label("Your personal system  ·  MySystem", "tagline"))
        row.addLayout(brand)
        row.addStretch(1)
        middle = QVBoxLayout()
        middle.setSpacing(2)
        self.greet = label("", "greet", centre=True)
        middle.addWidget(self.greet)
        middle.addWidget(label("How can I help you today?", "ask", centre=True))
        row.addLayout(middle)
        row.addStretch(1)

        clock_box = Hud()
        clock_box.setMinimumWidth(190)
        self.clock = label("", "big")
        self.date = label("", "small")
        clock_box.box.setContentsMargins(18, 8, 18, 8)
        clock_box.box.setSpacing(0)
        clock_box.box.addWidget(self.clock)
        clock_box.box.addWidget(self.date)
        row.addWidget(clock_box)
        weather_box = Hud()
        weather_box.setMinimumWidth(210)
        weather_box.box.setContentsMargins(18, 8, 18, 8)
        weather_box.box.setSpacing(0)
        self.temp = label("--°C", "big")
        self.sky = label("Muscat", "small")
        weather_box.box.addWidget(self.temp)
        weather_box.box.addWidget(self.sky)
        row.addWidget(weather_box)
        row.addSpacing(8)
        self.update_icon = Icon("update")
        self.update_icon.clicked.connect(self.install)
        settings_icon = Icon("settings")
        settings_icon.clicked.connect(lambda: self.go(1))
        power = Icon("power", RED)
        power.clicked.connect(self.close)
        for item in (self.update_icon, settings_icon, power):
            row.addWidget(item)
        return row

    def navigation(self):
        row = QHBoxLayout()
        row.setSpacing(6)
        self.nav = QButtonGroup(self)
        for i, text in enumerate(self.NAV):
            item = QPushButton(text)
            item.setObjectName("nav")
            item.setCheckable(True)
            item.setCursor(Qt.PointingHandCursor)
            item.clicked.connect(lambda *_, n=i: self.go(n))
            self.nav.addButton(item, i)
            row.addWidget(item)
        self.nav.button(0).setChecked(True)
        row.addStretch()
        self.update_badge = button("", self.install, "update")
        self.update_badge.hide()
        row.addWidget(self.update_badge)
        return row

    def go(self, n):
        """0 is Home, the rest open that settings tab."""
        self.nav.button(n).setChecked(True)
        self.pages.setCurrentIndex(0 if n == 0 else 1)
        if n:
            self.tabs.setCurrentIndex(n - 1)

    # ---------- home ----------
    def home(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 4, 0, 0)
        middle = QHBoxLayout()
        middle.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(14)
        status = Hud("System status")
        rings = QGridLayout()
        rings.setHorizontalSpacing(6)
        self.rings = {"cpu": Ring("CPU", CYAN), "ram": Ring("RAM", AMBER),
                      "disk": Ring("DISK", RED), "net": Ring("NET", TEAL)}
        self.details = {}
        for i, key in enumerate(self.rings):
            rings.addWidget(self.rings[key], 0, i)
            self.details[key] = label("", "small", centre=True)
            rings.addWidget(self.details[key], 1, i)
        status.box.addLayout(rings)
        left.addWidget(status)

        quick = Hud("Quick actions")
        grid = QGridLayout()
        grid.setSpacing(10)
        actions = (("Briefing", "briefing"), ("Weather", "weather"),
                   ("Prayer times", "prayer times"), ("Game mode", "gaming mode"),
                   ("Stream mode", "stream mode"), ("Screenshot", "screenshot"),
                   ("Clip", "clip"), ("My tasks", "read todo"), ("PC status", "pc status"))
        for i, (text, cmd) in enumerate(actions):
            tile = button(text, lambda c=cmd: self.app.commands.put((c, None, "en")), "tile")
            tile.setMinimumHeight(58)
            grid.addWidget(tile, i // 3, i % 3)
        quick.box.addLayout(grid)
        orders = QHBoxLayout()
        for text, cmd in (("Start order", "start work"), ("Finish order", "stop work")):
            orders.addWidget(button(text, lambda c=cmd: self.app.commands.put((c, None, "en")),
                                    "tile"))
        quick.box.addLayout(orders)
        quick.box.addStretch()
        left.addWidget(quick, 1)
        middle.addLayout(left, 27)

        centre = QVBoxLayout()
        centre.setSpacing(4)
        self.stage = QVBoxLayout()
        self.robot = None
        self.make_character()
        centre.addLayout(self.stage, 1)
        moves = QHBoxLayout()
        moves.addStretch()
        for text, name in (("Wave", "wave"), ("Dance", "dance"),
                           ("Cheer", "cheer"), ("Nod", "nod")):
            moves.addWidget(button(text, lambda n=name: self.app.move(n), "move"))
        moves.addStretch()
        centre.addLayout(moves)
        self.status = label(name="status", centre=True)
        self.heard = label(name="heard", centre=True, wrap=True)
        self.reply = label(name="reply", centre=True, wrap=True)
        for item in (self.status, self.heard, self.reply):
            centre.addWidget(item)
        middle.addLayout(centre, 46)

        right = QVBoxLayout()
        right.setSpacing(14)
        features = Hud("AI features", "chat")
        s = self.settings
        self.switches = {}
        for key, text, on in (("mic", "Voice recognition", s["mic"]),
                              ("local", "Local brain (offline, free)", s.get("brain") == "Local"),
                              ("wake", "Wake word", s["wake"]),
                              ("human", "Human voice", s["human"]),
                              ("lively", "Lively character", s["lively"]),
                              ("startup", "Start with Windows", os.path.exists(prefs.STARTUP))):
            row = QHBoxLayout()
            words = QVBoxLayout()
            words.setSpacing(0)
            words.addWidget(label(text, "feature"))
            state = label("Active" if on else "Off", "active" if on else "off")
            words.addWidget(state)
            row.addLayout(words)
            row.addStretch()
            switch = Switch(on)
            switch.toggled.connect(lambda value, k=key, st=state: self.feature(k, value, st))
            row.addWidget(switch)
            features.box.addLayout(row)
            self.switches[key] = switch
        right.addWidget(features)
        history = Hud("Recent activity", "clock")
        self.log = QPlainTextEdit()
        self.log.setObjectName("log")
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(200)
        history.box.addWidget(self.log, 1)
        self.engine = label(name="small", wrap=True)
        history.box.addWidget(self.engine)
        history.box.addWidget(label(f"MySystem version {self.app.version()}", "small"))
        right.addWidget(history, 1)
        middle.addLayout(right, 27)
        outer.addLayout(middle, 1)

        bar = Hud()
        bar.setMaximumWidth(980)
        bar.box.setContentsMargins(18, 8, 18, 8)
        row = QHBoxLayout()
        row.setSpacing(16)
        self.mic = Mic(lambda: self.app.mic_level)
        self.mic.setChecked(not self.settings["mic"])
        self.mic.clicked.connect(lambda: self.switches["mic"].setChecked(not self.mic.isChecked()))
        self.wave = Wave()
        typing = QVBoxLayout()
        typing.setSpacing(4)
        typing.addWidget(label("How can I help you today?", "hint"))
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Type a command, or drop a file here (English, العربية, ...)")
        self.entry.returnPressed.connect(self.send)
        typing.addWidget(self.entry)
        send = QPushButton("➤")
        send.setCursor(Qt.PointingHandCursor)
        send.setFixedSize(58, 58)
        send.setStyleSheet(f"border-radius: 29px; font-size: 22px; border: 2px solid {CYAN};")
        send.clicked.connect(self.send)
        row.addWidget(self.mic)
        row.addWidget(self.wave, 3)
        row.addLayout(typing, 4)
        row.addWidget(send)
        bar.box.addLayout(row)
        bottom = QHBoxLayout()
        bottom.addStretch()
        bottom.addWidget(bar, 1)
        bottom.addStretch()
        outer.addLayout(bottom)
        return page

    def make_character(self):
        """Builds the chosen character; works while the app is running."""
        designs = DESIGNS.get(self.settings["character"], DESIGNS["Hologram"])
        kind = designs.get(self.settings["design"], next(iter(designs.values())))
        args = (self.app.current_look, lambda: self.app.called_at)
        if isinstance(kind, str) and self.wants_live(kind) and live3d.has(kind):
            widget = live3d.Live3D(*args, kind, self.settings.get("full", False))
        elif isinstance(kind, str) and not os.path.exists(
                os.path.join(self.app.HERE, f"char_{kind}_calm.png")):
            if self.wants_live(kind):
                live3d.fetch(kind, self.model_ready)
            self.app.messages.put("This character's files are not on this PC yet. Put the model "
                                  f"file in the Jarvis folder as {live3d.MODELS.get(kind, ('?',))[0]}.")
            widget = globe.Globe(*args)
        elif isinstance(kind, str):
            if self.wants_live(kind):
                self.app.messages.put("Downloading the live 3D model (once, about 7 MB)...")
                live3d.fetch(kind, self.model_ready)
            widget = model3d.Model3D(*args, kind)
        else:
            widget = kind(*args)
        widget.action = lambda: self.app.action
        if hasattr(widget, "failed"):
            widget.failed.connect(self.live_failed)
        if hasattr(widget, "feeling"):
            widget.feeling = lambda: getattr(self.app, "emotion", ("neutral", 0.0))
        widget.clicked.connect(self.app.wake_up)
        robot.ring_colour(self.settings["ring"])
        if self.robot:
            self.robot.hide()
            self.stage.removeWidget(self.robot)
            self.robot.deleteLater()
        self.robot = widget
        self.stage.addWidget(widget)
        self.idle_move = time.time() + random.uniform(20, 40)

    def wants_live(self, kind):
        return (live3d.READY and self.settings.get("live3d", True) and kind in live3d.MODELS
                and not getattr(self, "no_live", False))

    def live_failed(self):
        if not getattr(self, "no_live", False):
            self.no_live = True
            self.app.messages.put("Live 3D could not start on this PC (no 3D graphics in the "
                                  "web view). Showing the picture version instead.")
            self.rebuild = True

    def model_ready(self, error):
        """Runs in the download thread; the window rebuilds on its own clock."""
        if error:
            self.app.messages.put(f"Live 3D download failed: {error}")
        else:
            self.app.messages.put("Live 3D model ready.")
            self.rebuild = True

    def offer_piper(self):
        import offline_voice
        if self.settings.get("voice_engine") != "Offline" or offline_voice.ready():
            return
        from PySide6.QtWidgets import QMessageBox
        yes = QMessageBox.question(
            self, "MySystem", "The offline voice needs Piper, a free open-source voice library "
            "(about 30 MB now; each voice downloads once from Hugging Face the first time it "
            "speaks, about 60-120 MB). Install it now?\n\nالصوت بدون نت يحتاج تنزيل Piper. أنزله الحين؟")
        if yes != QMessageBox.Yes:
            self.settings["voice_engine"] = "Online"
            self.f_engine.setCurrentText("Online")
            prefs.write(self.settings)
            return
        python = sys.executable.replace("pythonw", "python")
        subprocess.Popen([python, "-m", "pip", "install", "piper-tts"],
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        self.app.messages.put("Installing the offline voice. When the black window closes, close "
                              "MySystem and open it again.")

    def offer_wakeword(self):
        import wakeword
        if not self.settings.get("wakeword") or wakeword.ready():
            return
        from PySide6.QtWidgets import QMessageBox
        yes = QMessageBox.question(
            self, "MySystem", "The \"Hey Jarvis\" detector needs openWakeWord, a free open-source "
            "library from GitHub (about 100 MB with its parts). It runs only on your PC. "
            "Install it now?\n\nكاشف \"هاي جارفيس\" يحتاج تنزيل مكتبة مجانية. أنزلها الحين؟")
        if yes != QMessageBox.Yes:
            self.settings["wakeword"] = False
            self.f_hey.setChecked(False)
            prefs.write(self.settings)
            return
        python = sys.executable.replace("pythonw", "python")
        subprocess.Popen([python, "-m", "pip", "install", "openwakeword", "onnxruntime"],
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        self.app.messages.put("Installing the Hey Jarvis detector. When the black window closes, "
                              "close MySystem and open it again.")

    def offer_whisper(self):
        """Whisper needs the faster-whisper library: ask before downloading it."""
        import hearing
        if self.settings.get("hearing") != "Whisper" or hearing.ready():
            return
        from PySide6.QtWidgets import QMessageBox
        yes = QMessageBox.question(
            self, "MySystem", "Whisper understands your voice much better, even offline. "
            "It needs the free faster-whisper library (about 100 MB now, and its speech model "
            "downloads once the first time you talk, about 500 MB for small). Install it now?"
            "\n\nWhisper يفهم صوتك أحسن بكثير وبدون نت. أنزله الحين؟")
        if yes != QMessageBox.Yes:
            self.settings["hearing"] = "Google"
            self.f_hearing.setCurrentText("Google")
            prefs.write(self.settings)
            return
        python = sys.executable.replace("pythonw", "python")
        subprocess.Popen([python, "-m", "pip", "install", "faster-whisper"],
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        self.app.messages.put("Installing Whisper. When the black window closes, close MySystem "
                              "and open it again.")

    def offer_live3d(self):
        """Live 3D needs Qt WebEngine: ask once before downloading it."""
        if live3d.READY or not self.settings.get("live3d", True):
            return
        if self.settings["character"] not in ("Female", "Male"):
            return
        from PySide6.QtWidgets import QMessageBox
        import PySide6
        yes = QMessageBox.question(
            self, "MySystem", "Live 3D lets the character move like a real 3D character. "
            "It needs Qt WebEngine, a free part of PySide6 (about 150 MB, once). Install it now?"
            "\n\nالشخصية ثلاثية الأبعاد المتحركة تحتاج تنزيل Qt WebEngine مرة وحدة. أنزله الحين؟")
        if yes != QMessageBox.Yes:
            self.settings["live3d"] = False
            self.f_live.setChecked(False)
            prefs.write(self.settings)
            return
        python = sys.executable.replace("pythonw", "python")
        subprocess.Popen([python, "-m", "pip", "install",
                          f"PySide6=={PySide6.__version__}"],
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        self.app.messages.put("Installing Qt WebEngine. When the black window closes, "
                              "close MySystem and open it again.")

    def feature(self, key, value, state):
        state.setText("Active" if value else "Off")
        state.setObjectName("active" if value else "off")
        state.setStyleSheet("")  # applies the new colour
        if key == "local":
            self.app.commands.put(("local brain" if value else "cloud brain", None, "en"))
            self.f_brain.setCurrentText("Local" if value else "Gemini")
            return
        if key == "startup":
            try:
                prefs.set_startup(value)
            except OSError as e:
                self.app.messages.put(f"Startup setting failed: {e}")
            self.f_startup.setChecked(value)
            return
        self.settings[key] = value
        if key == "mic":
            self.mic.setChecked(not value)
            return  # the mic switch is not saved: it starts on every time
        box = {"wake": self.f_wake, "human": self.f_human, "lively": self.f_lively}[key]
        box.setChecked(value)
        prefs.write(self.settings)

    # ---------- settings ----------
    def settings_page(self):
        s = self.settings
        page = Hud("Settings", "bars")
        outer = page.box
        tabs = QTabWidget()
        self.tabs = tabs
        outer.addWidget(tabs, 1)

        def tab(title):
            widget = QWidget()
            form = QFormLayout(widget)
            form.setContentsMargins(24, 20, 24, 20)
            form.setVerticalSpacing(14)
            tabs.addTab(widget, title)
            return form

        def combo(form, text, values, current):
            item = QComboBox()
            item.addItems(values)
            item.setCurrentText(current)
            form.addRow(text, item)
            return item

        def check(form, text, value):
            item = QCheckBox(text)
            item.setChecked(value)
            form.addRow("", item)
            return item

        def slider(form, text, low, high, value):
            item = QSlider(Qt.Horizontal)
            item.setRange(low, high)
            item.setValue(value)
            shown = label(str(value))
            item.valueChanged.connect(lambda v: shown.setText(str(v)))
            row = QHBoxLayout()
            row.addWidget(item)
            row.addWidget(shown)
            form.addRow(text, row)
            return item

        looks, general, voice, mic, lang, mind = (tab("Character"), tab("Name"), tab("Voice"),
                                                   tab("Microphone"), tab("Languages"), tab("Brain"))
        self.f_look = combo(looks, "Who", list(DESIGNS), s["character"])
        self.f_design = combo(looks, "Design", list(DESIGNS.get(s["character"],
                              DESIGNS["Hologram"])), s["design"])

        def fill(who):
            self.f_design.clear()
            self.f_design.addItems(list(DESIGNS[who]))

        self.f_look.currentTextChanged.connect(fill)
        preview = label(centre=True)
        preview.setFixedHeight(230)

        def show(design):
            kind = DESIGNS[self.f_look.currentText()].get(design)
            if isinstance(kind, str):
                picture = QPixmap(os.path.join(self.app.HERE, f"char_{kind}_wave1.png"))
                preview.setPixmap(picture.scaledToHeight(230, Qt.SmoothTransformation))
            else:
                preview.setPixmap(QPixmap())
                preview.setText("" if kind is None else "Press Save to see it")

        self.f_design.currentTextChanged.connect(show)
        looks.addRow("", preview)
        show(self.f_design.currentText())
        self.f_ring = combo(looks, "Colour", list(robot.RINGS), s["ring"])
        self.f_lively = check(looks, "Moves on its own now and then", s["lively"])
        self.f_live = check(looks, "Live 3D movement for girls and boys (one-time download)",
                            s.get("live3d", True))
        self.f_full = check(looks, "Show the whole body (Live 3D)", s.get("full", False))
        looks.addRow("", label("Say: wave, dance, cheer, nod. بالعربي: لوح، ارقص، "
                               "شجعني، هز راسك", "small", wrap=True))
        self.f_name = QLineEdit(s["name"])
        general.addRow("Call me", self.f_name)
        general.addRow("", label("Write it in English and Arabic with a comma, for example: "
                                 "Jarvis, جارفيس. I beep when I hear it.", "small", wrap=True))
        self.f_user = QLineEdit(s.get("user", ""))
        general.addRow("Your name", self.f_user)
        self.f_wake = check(general, "Only answer after I hear my name", s["wake"])
        self.f_hey = check(general, "Offline \"Hey Jarvis\" detector (openWakeWord, free and "
                                    "open source; faster and works in noisy games)",
                           s.get("wakeword", False))
        self.f_startup = check(general, "Open when Windows starts", os.path.exists(prefs.STARTUP))
        self.f_engine = combo(voice, "Voice engine", ["Online", "Offline"], s.get("voice_engine", "Online"))
        voice.addRow("", label("Offline uses Piper on your PC, no internet: a Gulf (Emirati) Arabic "
                               "voice and a natural English voice, from Hugging Face (about 100 MB "
                               "each, downloaded once). Other languages stay online.", "small", wrap=True))
        self.f_human = check(voice, "Human-like voice (Gemini, a bit slower)", s["human"])
        self.f_gender = combo(voice, "Voice type", ["Male", "Female"],
                              "Female" if s["female"] else "Male")
        self.f_voice = QLineEdit(s["voice"])
        voice.addRow("Exact Microsoft voice", self.f_voice)
        voice.addRow("", label("Leave empty for automatic. Example: ar-OM-AyshaNeural",
                               "small", wrap=True))
        self.f_speed = slider(voice, "Speed", -40, 40, s["speed"])
        self.f_pitch = slider(voice, "Pitch", -40, 40, s["pitch"])

        found = prefs.mic_names()
        mics = ["Default"] + [f"{i}: {n}" for i, n in enumerate(found)]
        index = s["mic_index"]
        self.f_mic = combo(mic, "Microphone (restart after changing)", mics,
                           mics[index + 1] if index is not None and index + 1 < len(mics)
                           else "Default")
        self.meter = QProgressBar()
        self.meter.setTextVisible(False)
        mic.addRow("Talk to test it", self.meter)
        self.f_sens = combo(mic, "Sensitivity", list(prefs.SENSITIVITY), s["sensitivity"])
        self.f_pause = slider(mic, "Wait after I stop (tenths of a second)", 4, 20, s["pause"])

        self.f_reply = combo(lang, "Answer me in", prefs.REPLIES, s["reply_name"])
        titles = {"ar": "Arabic dialect", "en": "English accent", "fr": "French accent",
                  "es": "Spanish accent", "ur": "Urdu accent", "sw": "Swahili accent"}
        self.f_dialect = {code: combo(lang, titles.get(code, code), list(options),
                                      s.get("dialect_" + code, next(iter(options))))
                          for code, options in prefs.DIALECTS.items()}
        grid = QGridLayout()
        self.f_listen = {}
        for i, code in enumerate(prefs.STT):
            self.f_listen[code] = QCheckBox(prefs.NAMES[code])
            self.f_listen[code].setChecked(code in s["listen"])
            grid.addWidget(self.f_listen[code], i // 3, i % 3)
        lang.addRow("I speak (fewer is faster)", grid)
        self.f_brain = combo(mind, "Brain", ["Gemini", "Local"], s.get("brain", "Gemini"))
        mind.addRow("", label("Gemini: smart, needs internet and your key. Local: runs on your "
                              "own PC with Ollama, free and offline. Say \"switch to your local "
                              "brain\" or \"استخدم العقل المحلي\".", "small", wrap=True))
        self.f_model = QLineEdit(s.get("local_model", "qwen3.5:9b"))
        mind.addRow("Local model", self.f_model)
        mind.addRow("", label("For your RX 7900 GRE: qwen3.5:9b (fast) or gemma4:12b (smarter). "
                              "Download it once with: ollama pull qwen3.5:9b", "small", wrap=True))
        self.ollama = label("", "small", wrap=True)
        mind.addRow("Ollama", self.ollama)
        row = QHBoxLayout()
        row.addWidget(button("Get Ollama (free)",
                             lambda: __import__("webbrowser").open("https://ollama.com/download")))
        row.addWidget(button("Check again", self.check_ollama))
        row.addStretch()
        mind.addRow("", row)
        self.f_hearing = combo(mind, "Hearing", ["Google", "Whisper"], s.get("hearing", "Google"))
        self.f_whisper = combo(mind, "Whisper size", ["base", "small", "medium", "large-v3-turbo"],
                               s.get("whisper_model", "small"))
        mind.addRow("", label("Whisper is OpenAI's free open-source speech model. It understands "
                              "accents and Gulf Arabic much better and works offline. small is fast; "
                              "medium or large-v3-turbo understand more but take longer.",
                              "small", wrap=True))
        self.f_persona = combo(mind, "Personality", list(__import__("brain").PERSONALITIES),
                               s.get("personality", "Jarvis (witty)"))
        mind.addRow("", label("Find files by voice: \"find file database project\" or "
                              "\"ابحث عن ملف المشروع\". It shows the file in File Explorer.",
                              "small", wrap=True))
        mind.addRow("", label("Memory: say \"remember that ...\" and it keeps it, even after a "
                              "restart. Projects: \"make a project called robot arm\", \"write a "
                              "plan for it\", \"read the plan\". Screen: \"what's on my screen?\" "
                              "Interrupt: say its name or \"stop\", or click the character.",
                              "small", wrap=True))
        row = QHBoxLayout()
        row.addWidget(button("Open projects folder", lambda: os.startfile(
            __import__("memory").project_dir()) if hasattr(os, "startfile") else None))
        row.addWidget(button("Forget everything", self.forget_all))
        row.addStretch()
        mind.addRow("", row)
        self.check_ollama()
        tabs.currentChanged.connect(lambda i: self.nav.button(i + 1).setChecked(True))

        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Back", lambda: self.go(0)))
        row.addWidget(button("Save and hear voice", self.save_and_test))
        row.addWidget(button("Save", self.save))
        outer.addLayout(row)
        return page

    def save(self):
        chosen = self.f_mic.currentText()
        who = self.f_look.currentText()
        if who != self.settings["character"] and who in ("Female", "Male"):
            self.f_gender.setCurrentIndex(int(who == "Female"))  # matching voice
        self.settings.update(
            character=who, design=self.f_design.currentText(),
            ring=self.f_ring.currentText(), lively=self.f_lively.isChecked(),
            live3d=self.f_live.isChecked(), full=self.f_full.isChecked(),
            brain=self.f_brain.currentText(), local_model=self.f_model.text().strip() or "qwen3.5:9b",
            personality=self.f_persona.currentText(),
            hearing=self.f_hearing.currentText(), whisper_model=self.f_whisper.currentText(),
            voice_engine=self.f_engine.currentText(),
            name=self.f_name.text().strip() or "Jarvis", user=self.f_user.text().strip(),
            wake=self.f_wake.isChecked(),
            human=self.f_human.isChecked(), female=self.f_gender.currentIndex(),
            voice=self.f_voice.text().strip(), speed=self.f_speed.value(),
            pitch=self.f_pitch.value(), sensitivity=self.f_sens.currentText(),
            mic_index=None if chosen == "Default" else int(chosen.split(":")[0]),
            pause=self.f_pause.value(), reply_name=self.f_reply.currentText(),
            **{"dialect_" + code: box.currentText() for code, box in self.f_dialect.items()},
            wakeword=self.f_hey.isChecked(),
            listen=[c for c, box in self.f_listen.items() if box.isChecked()] or ["en"])
        self.settings["reply"] = self.app.REPLY_CHOICES[self.settings["reply_name"]]
        prefs.write(self.settings)
        try:
            prefs.set_startup(self.f_startup.isChecked())
        except OSError as e:
            self.app.messages.put(f"Startup setting failed: {e}")
        for key, box in (("wake", self.f_wake), ("human", self.f_human),
                         ("lively", self.f_lively), ("startup", self.f_startup)):
            self.switches[key].setChecked(box.isChecked())
        self.title.setText(self.name().upper())
        self.make_character()
        self.go(0)
        QTimer.singleShot(300, self.offer_live3d)
        QTimer.singleShot(400, self.offer_whisper)
        QTimer.singleShot(500, self.offer_wakeword)
        QTimer.singleShot(600, self.offer_piper)

    def forget_all(self):
        from PySide6.QtWidgets import QMessageBox
        import brain, memory
        if QMessageBox.question(self, "MySystem", "Forget everything it remembers and the "
                                "conversation so far? Project files stay.") == QMessageBox.Yes:
            memory.data["facts"].clear()
            brain.history.clear()
            brain.local_history.clear()
            memory.save()
            self.app.messages.put("Memory cleared.")

    def check_ollama(self):
        def work():
            found = __import__("brain").local_models()
            self.ollama_text = ("Not running. Install it, then open it once." if found is None
                                else "Running. Models: " + (", ".join(found) or "none yet"))
        self.ollama.setText("Checking...")
        threading.Thread(target=work, daemon=True).start()

    def save_and_test(self):
        self.save()
        human_voice.blocked_until = 0
        self.app.say("online", self.app.voice_lang() or "en")

    # ---------- behaviour ----------
    def name(self):
        return self.app.names()[0]

    def send(self):
        text = self.entry.text().strip()
        if text:
            self.app.send(text)
            self.entry.clear()

    def clock_tick(self):
        now = datetime.now()
        self.clock.setText(now.strftime("%H:%M:%S"))
        self.date.setText(now.strftime("%a, %d %b %Y"))
        part = ("Good morning" if 4 <= now.hour < 12 else
                "Good afternoon" if now.hour < 17 else "Good evening")
        user = self.settings.get("user", "")
        self.greet.setText(f"“{part}{', ' + user if user else ''}...”")
        if self.weather_text:
            self.temp.setText(self.weather_text[0])
            self.sky.setText(self.weather_text[1])

    def fetch_weather(self):
        def work():
            try:
                import extras
                now = extras.get("https://api.open-meteo.com/v1/forecast?latitude=23.59"
                                 "&longitude=58.41&current=temperature_2m,weather_code")["current"]
                icon, words = WEATHER.get(now["weather_code"], ("⛅", "Cloudy"))
                self.weather_text = (f"{icon}  {round(now['temperature_2m'])}°C",
                                     f"Muscat · {words}")
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def tick(self):
        if getattr(self, "ollama_text", None):
            self.ollama.setText(self.ollama_text)
            self.ollama_text = None
        local = self.settings.get("brain") == "Local"
        if self.switches["local"].isChecked() != local:
            self.switches["local"].blockSignals(True)
            self.switches["local"].setChecked(local)
            self.switches["local"].blockSignals(False)
        if getattr(self, "rebuild", False):
            self.rebuild = False
            self.make_character()
        self.status.setText("●  " + STATES[self.app.current_look()[0]])
        level = self.app.mic_level if self.settings["mic"] else 0
        self.wave.push(level)
        self.meter.setValue(int(level * 100))
        if time.time() > self.idle_move:
            self.idle_move = time.time() + random.uniform(14, 32)
            if self.settings["lively"] and self.app.current_look()[0] == "idle":
                self.app.move(random.choice(("nod", "nod", "wave", "wave", "cheer", "dance")))

    def measure(self):
        r, d = self.rings, self.details
        try:
            now = cpu_times()
            if self.cpu_before:
                idle, total = (a - b for a, b in zip(now, self.cpu_before))
                r["cpu"].value = max(0, round(100 * (1 - idle / total))) if total else 0
            self.cpu_before = now
            load, used, total = memory()
            r["ram"].value = load
            d["ram"].setText(f"{used:.1f}/{total:.1f} GB")
        except (AttributeError, OSError):
            pass  # not Windows
        r["cpu"].text = f"{r['cpu'].value:.0f}%"
        d["cpu"].setText(f"{os.cpu_count()} threads")
        r["ram"].text = f"{r['ram'].value:.0f}%"
        disk = shutil.disk_usage(os.path.abspath(os.sep))
        r["disk"].value = round(100 * disk.used / disk.total)
        r["disk"].text = f"{r['disk'].value}%"
        d["disk"].setText(f"C: {disk.used // 2**30}/{disk.total // 2**30} GB")
        try:
            counted, moment = net_bytes(), time.time()
            if counted and self.net_before:
                (down0, up0), before = self.net_before
                gap = max(0.1, moment - before)
                down = ((counted[0] - down0) % 2**32) / gap
                up = ((counted[1] - up0) % 2**32) / gap
                r["net"].text = speed(down).split()[0]
                r["net"].value = min(100, down / 2**20 * 10)  # full ring at 10 MB/s
                d["net"].setText(f"▼ {speed(down)}\n▲ {speed(up)}")
            if counted:
                self.net_before = (counted, moment)
        except (AttributeError, OSError):
            r["net"].text = "--"
        for g in r.values():
            g.update()
        newest = self.app.newest
        if newest and newest > self.app.version() and self.update_badge.isHidden():
            self.update_badge.setText(f"Update to v{newest}")
            self.update_badge.show()

    def poll(self):
        while not self.app.messages.empty():
            msg = self.app.messages.get()
            if msg is None:
                return self.close()
            self.log.appendPlainText(datetime.now().strftime("%H:%M  ") + msg)
            if msg.startswith("You: "):
                self.heard.setText(msg[5:][:160])
                self.reply.setText("")
            elif msg.startswith("MySystem: "):
                self.reply.setText(msg[10:][:260])
            elif msg.startswith("Voice: "):
                self.engine.setText(msg)
            elif msg != "Mic on.":
                self.heard.setText(msg[:220])

    def install(self):
        if not self.app.newest or self.app.newest <= self.app.version():
            self.app.messages.put("Checking for updates...")
            worker = threading.Thread(target=self.app.check_update, daemon=True)
            worker.start()

            def answer():
                if worker.is_alive():
                    return QTimer.singleShot(300, answer)
                newest = self.app.newest
                if newest < 0:
                    self.app.messages.put("Could not check for updates.")
                elif newest <= self.app.version():
                    self.app.messages.put(f"You have the latest version ({self.app.version()}).")
                else:
                    self.measure()
                    self.app.messages.put(f"Version {newest} is ready: press Update.")
            return answer()
        try:
            import update
            update.update()
        except Exception as e:
            return self.app.messages.put(f"Update failed: {e}")
        subprocess.Popen([sys.executable, os.path.join(self.app.HERE, "mysystem_app.py")])
        self.close()

def run(app):
    if live3d.READY:
        from PySide6.QtCore import QCoreApplication
        QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    qt = QApplication.instance() or QApplication(sys.argv)
    qt.setStyleSheet(STYLE)
    window = Window(app)
    window.show()
    QTimer.singleShot(1500, window.offer_live3d)
    qt.exec()
