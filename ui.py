"""MySystem's main window (PySide6)."""
import ctypes, os, random, shutil, subprocess, sys, threading, time
from datetime import datetime

from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPlainTextEdit, QProgressBar,
    QPushButton, QSlider, QStackedWidget, QTabWidget, QVBoxLayout, QWidget)

import anime, anime_girl, blocks, human_voice, model3d, robot, settings_window as prefs

STYLE = """
QMainWindow, QStackedWidget, #page { background: #04101a; }
QWidget { color: #e6fbff; font-family: "Segoe UI"; font-size: 14px; }
#panel { background: #0a1b28; border: 1px solid #164b63; border-radius: 14px; }
#title { font-size: 24px; font-weight: 700; }
#head { color: #5fd6f5; font-size: 15px; font-weight: 600; }
#dim { color: #7ea6b5; font-size: 12px; }
#status { color: #5fd6f5; font-size: 15px; font-weight: 600; }
#heard { color: #9cc3d1; font-size: 17px; }
#reply { font-size: 22px; }
QPushButton { background: #0f2a3b; border: 1px solid #1d6180; border-radius: 9px; padding: 9px 16px; }
QPushButton:hover { background: #164058; border-color: #3fc4ee; }
QPushButton:checked { background: #2bc4ee; color: #02121a; }
QPushButton#alert { background: #ffb14a; color: #1a0f00; border-color: #ffb14a; }
QLineEdit, QComboBox, QPlainTextEdit { background: #061520; border: 1px solid #164b63; border-radius: 8px; padding: 7px; }
QComboBox QAbstractItemView { background: #061520; selection-background-color: #164058; }
QTabWidget::pane { border: 1px solid #164b63; border-radius: 10px; }
QTabBar::tab { background: #0a1b28; color: #7ea6b5; padding: 10px 22px; }
QTabBar::tab:selected { background: #2bc4ee; color: #02121a; }
QProgressBar { background: #061520; border: 1px solid #164b63; border-radius: 6px; height: 12px; }
QProgressBar::chunk { background: #4dffd2; border-radius: 6px; }
"""
DESIGNS = {  # character -> design name -> how to draw it
    "Female": {"Short hair": "f1", "Long hair": "f2", "Cat ears": "f3",
               "Blonde": "f4", "Brown bun": "f5", "Cartoon": anime_girl.AnimeGirl},
    "Male": {"Hoodie": "m1", "School": "m2", "Astronaut": "astro", "Pirate": "pirate",
             "Cartoon": anime.Anime},
    "Animals": {"Penguin": "penguin", "Bunny": "bunny", "Teddy bear": "teddy",
                "Frog": "frog", "Turtle": "turtle", "Cow": "cow", "Dino kid": "dino",
                "Falcon": "falcon", "Lobster captain": "lobster"},
    "Fun": {"Banana": "banana", "Taco": "taco", "Mushroom": "mushroom",
            "Avocado": "avocado", "Orange": "orange", "Flashlight": "lantern",
            "Fish bag": "goldfish"},
    "Blocks": {"Block buddy": blocks.Blocks},
    "Robot": {"Little robot": robot.Robot, "Green bot": "polybot"},
    "None": {"Rings only": blocks.Empty},
}
STATES = {"idle": "Online", "listening": "Listening", "thinking": "Thinking",
          "speaking": "Speaking", "muted": "Mic off"}

class Gauge(QWidget):
    def __init__(self, name):
        super().__init__()
        self.name, self.value = name, 0
        self.setFixedSize(78, 78)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        box = QRectF(7, 7, 64, 64)
        p.setPen(QPen(QColor("#12384b"), 7))
        p.drawEllipse(box)
        p.setPen(QPen(QColor("#ff6b6b" if self.value > 85 else "#2bc4ee"), 7,
                      Qt.SolidLine, Qt.RoundCap))
        p.drawArc(box, 90 * 16, -int(self.value * 57.6))
        p.setPen(QColor("#e6fbff"))
        p.drawText(box, Qt.AlignCenter, f"{self.name}\n{self.value}%")
        p.end()

class Wave(QWidget):
    """A scrolling picture of what the mic hears."""
    def __init__(self):
        super().__init__()
        self.levels = [0.0] * 60
        self.setMinimumSize(180, 40)

    def push(self, level):
        self.levels = self.levels[1:] + [level]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        step, middle = self.width() / len(self.levels), self.height() / 2
        for i, level in enumerate(self.levels):
            high = 2 + min(1, level * 1.6) * (self.height() - 4)
            p.fillRect(QRectF(i * step, middle - high / 2, max(2, step - 2), high),
                       QColor("#2bc4ee"))
        p.end()

def cpu_times():
    idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel),
                                          ctypes.byref(user))
    return idle.value, kernel.value + user.value

def ram_percent():
    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                    ("rest", ctypes.c_ulonglong * 7)]
    m = Memory()
    m.length = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.load

def panel(title=None):
    frame = QFrame()
    frame.setObjectName("panel")
    box = QVBoxLayout(frame)
    box.setContentsMargins(14, 12, 14, 14)
    if title:
        box.addWidget(label(title, "head"))
    return frame, box

def label(text="", name=None, centre=False, wrap=False):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    if name:
        item.setObjectName(name)
    if centre:
        item.setAlignment(Qt.AlignCenter)
    item.setWordWrap(wrap)
    return item

def button(text, action):
    item = QPushButton(text)
    item.setCursor(Qt.PointingHandCursor)
    item.clicked.connect(lambda *_: action())
    return item

class Window(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self.app, self.settings = app, app.settings
        self.cpu_before = None
        self.setWindowTitle("MySystem")
        self.setWindowIcon(QIcon(os.path.join(app.HERE, "mysystem.ico")))
        self.resize(1100, 700)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.home())
        self.pages.addWidget(self.settings_page())
        self.setCentralWidget(self.pages)
        for every, work in ((33, self.tick), (100, self.poll), (1500, self.measure)):
            timer = QTimer(self)
            timer.timeout.connect(work)
            timer.start(every)
        self.measure()

    # ---------- home ----------
    def home(self):
        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        top = QHBoxLayout()
        self.title = label(self.name(), "title")
        self.clock = label(name="head")
        self.update_button = button("Check for updates", self.install)
        for item in (self.title, None, self.clock, self.update_button,
                     button("Settings", lambda: self.pages.setCurrentIndex(1))):
            top.addStretch() if item is None else top.addWidget(item)
        outer.addLayout(top)

        middle = QHBoxLayout()
        left = QVBoxLayout()
        status_panel, box = panel("This PC")
        row = QHBoxLayout()
        self.gauges = [Gauge("CPU"), Gauge("RAM"), Gauge("Disk")]
        for g in self.gauges:
            row.addWidget(g)
        box.addLayout(row)
        left.addWidget(status_panel)
        quick_panel, box = panel("Quick actions")
        grid = QGridLayout()
        actions = (("Briefing", "briefing"), ("Prayer times", "prayer times"),
                   ("Weather", "weather"), ("My tasks", "read todo"),
                   ("Game mode", "gaming mode"), ("Stream mode", "stream mode"),
                   ("Screenshot", "screenshot"), ("Clip", "clip"),
                   ("Start order", "start work"), ("Finish order", "stop work"))
        for i, (text, cmd) in enumerate(actions):
            grid.addWidget(button(text, lambda c=cmd: self.app.commands.put((c, None, "en"))),
                           i // 2, i % 2)
        box.addLayout(grid)
        left.addWidget(quick_panel)
        left.addStretch()
        middle.addLayout(left, 3)

        centre = QVBoxLayout()
        self.stage = QVBoxLayout()
        self.robot = None
        self.make_character()
        moves = QHBoxLayout()
        moves.addStretch()
        for text, name in (("Wave", "wave"), ("Dance", "dance"),
                           ("Cheer", "cheer"), ("Nod", "nod")):
            moves.addWidget(button(text, lambda n=name: self.app.move(n)))
        moves.addStretch()
        self.status = label(name="status", centre=True)
        self.heard = label(name="heard", centre=True, wrap=True)
        self.reply = label(name="reply", centre=True, wrap=True)
        centre.addLayout(self.stage, 1)
        centre.addLayout(moves)
        for item in (self.status, self.heard, self.reply):
            centre.addWidget(item)
        middle.addLayout(centre, 5)

        history_panel, box = panel("Recent activity")
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(200)
        box.addWidget(self.log)
        self.engine = label(name="dim", wrap=True)
        box.addWidget(self.engine)
        box.addWidget(label(f"Version {self.app.version()}", "dim"))
        middle.addWidget(history_panel, 3)
        outer.addLayout(middle, 1)

        bar, box = panel()
        row = QHBoxLayout()
        self.mic_button = button("Mute mic", self.toggle_mic)
        self.wave = Wave()
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Type here / اكتب هنا")
        self.entry.returnPressed.connect(self.send)
        row.addWidget(self.mic_button)
        row.addWidget(self.wave, 2)
        row.addWidget(self.entry, 3)
        row.addWidget(button("Send", self.send))
        box.addLayout(row)
        outer.addWidget(bar)
        return page

    def make_character(self):
        """Builds the chosen character; works while the app is running."""
        designs = DESIGNS.get(self.settings["character"], DESIGNS["Female"])
        kind = designs.get(self.settings["design"], next(iter(designs.values())))
        args = (self.app.current_look, lambda: self.app.called_at)
        widget = model3d.Model3D(*args, kind) if isinstance(kind, str) else kind(*args)
        widget.action = lambda: self.app.action
        widget.clicked.connect(self.app.wake_up)
        robot.ring_colour(self.settings["ring"])
        if self.robot:
            self.robot.hide()
            self.stage.removeWidget(self.robot)
            self.robot.deleteLater()
        self.robot = widget
        self.stage.addWidget(widget)
        self.idle_move = time.time() + random.uniform(20, 40)

    # ---------- settings ----------
    def settings_page(self):
        s = self.settings
        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        outer.addWidget(label("Settings", "title"))
        tabs = QTabWidget()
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

        looks, general, voice, mic, lang = (tab("Character"), tab("Name"), tab("Voice"),
                                             tab("Microphone"), tab("Languages"))
        self.f_look = combo(looks, "Who", list(DESIGNS), s["character"])
        self.f_design = combo(looks, "Design", list(DESIGNS.get(s["character"],
                              DESIGNS["Female"])), s["design"])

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
                preview.setText("" if kind is None else "Drawn character: press Save to see it")

        self.f_design.currentTextChanged.connect(show)
        looks.addRow("", preview)
        show(self.f_design.currentText())
        self.f_ring = combo(looks, "Ring colour", list(robot.RINGS), s["ring"])
        self.f_lively = check(looks, "Moves on its own now and then", s["lively"])
        looks.addRow("", label("Say: wave, dance, cheer, nod. بالعربي: لوح، ارقص، "
                               "شجعني، هز راسك", "dim", wrap=True))
        self.f_name = QLineEdit(s["name"])
        general.addRow("Call me", self.f_name)
        general.addRow("", label("Write it in English and Arabic with a comma, for example: "
                                 "Jarvis, جارفيس. I beep when I hear it.", "dim", wrap=True))
        self.f_wake = check(general, "Only answer after I hear my name", s["wake"])
        self.f_startup = check(general, "Open when Windows starts", os.path.exists(prefs.STARTUP))
        self.f_human = check(voice, "Human-like voice (Gemini, a bit slower)", s["human"])
        self.f_gender = combo(voice, "Voice type", ["Male", "Female"],
                              "Female" if s["female"] else "Male")
        self.f_voice = QLineEdit(s["voice"])
        voice.addRow("Exact Microsoft voice", self.f_voice)
        voice.addRow("", label("Leave empty for automatic. Example: ar-OM-AyshaNeural",
                               "dim", wrap=True))
        self.f_speed = slider(voice, "Speed", -40, 40, s["speed"])
        self.f_pitch = slider(voice, "Pitch", -40, 40, s["pitch"])

        import speech_recognition as sr
        try:
            found = sr.Microphone.list_microphone_names()
        except Exception:
            found = []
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
        self.f_ar = combo(lang, "Arabic dialect", list(prefs.DIALECTS["ar"]), s["dialect_ar"])
        self.f_en = combo(lang, "English accent", list(prefs.DIALECTS["en"]), s["dialect_en"])
        grid = QGridLayout()
        self.f_listen = {}
        for i, code in enumerate(prefs.STT):
            self.f_listen[code] = QCheckBox(prefs.NAMES[code])
            self.f_listen[code].setChecked(code in s["listen"])
            grid.addWidget(self.f_listen[code], i // 3, i % 3)
        lang.addRow("I speak (fewer is faster)", grid)

        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Back", lambda: self.pages.setCurrentIndex(0)))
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
            name=self.f_name.text().strip() or "Jarvis", wake=self.f_wake.isChecked(),
            human=self.f_human.isChecked(), female=self.f_gender.currentIndex(),
            voice=self.f_voice.text().strip(), speed=self.f_speed.value(),
            pitch=self.f_pitch.value(), sensitivity=self.f_sens.currentText(),
            mic_index=None if chosen == "Default" else int(chosen.split(":")[0]),
            pause=self.f_pause.value(), reply_name=self.f_reply.currentText(),
            dialect_ar=self.f_ar.currentText(), dialect_en=self.f_en.currentText(),
            listen=[c for c, box in self.f_listen.items() if box.isChecked()] or ["en"])
        self.settings["reply"] = self.app.REPLY_CHOICES[self.settings["reply_name"]]
        prefs.write(self.settings)
        try:
            prefs.set_startup(self.f_startup.isChecked())
        except OSError as e:
            self.app.messages.put(f"Startup setting failed: {e}")
        self.title.setText(self.name())
        self.make_character()
        self.pages.setCurrentIndex(0)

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

    def toggle_mic(self):
        self.settings["mic"] = not self.settings["mic"]
        self.mic_button.setText("Mute mic" if self.settings["mic"] else "Unmute mic")

    def tick(self):
        self.status.setText(STATES[self.app.current_look()[0]])
        self.clock.setText(datetime.now().strftime("%H:%M"))
        level = self.app.mic_level if self.settings["mic"] else 0
        self.wave.push(level)
        self.meter.setValue(int(level * 100))
        if time.time() > self.idle_move:
            self.idle_move = time.time() + random.uniform(25, 60)
            if self.settings["lively"] and self.app.current_look()[0] == "idle":
                self.app.move(random.choice(("nod", "wave")))

    def measure(self):
        try:
            now = cpu_times()
            if self.cpu_before:
                idle, total = (a - b for a, b in zip(now, self.cpu_before))
                self.gauges[0].value = max(0, round(100 * (1 - idle / total))) if total else 0
            self.cpu_before = now
            self.gauges[1].value = ram_percent()
        except AttributeError:
            pass  # not Windows
        disk = shutil.disk_usage(os.path.abspath(os.sep))
        self.gauges[2].value = round(100 * disk.used / disk.total)
        for g in self.gauges:
            g.update()
        newest = self.app.newest
        if newest and newest > self.app.version() and self.update_button.objectName() != "alert":
            self.update_button.setText(f"Update to v{newest}")
            self.update_button.setObjectName("alert")
            self.update_button.setStyleSheet("background:#ffb14a;color:#1a0f00")

    def poll(self):
        while not self.app.messages.empty():
            msg = self.app.messages.get()
            if msg is None:
                return self.close()
            self.log.appendPlainText(msg)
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
            self.update_button.setText("Checking...")
            worker = threading.Thread(target=self.app.check_update, daemon=True)
            worker.start()

            def answer():
                if worker.is_alive():
                    return QTimer.singleShot(300, answer)
                newest = self.app.newest
                self.update_button.setText("Check for updates")
                if newest < 0:
                    self.app.messages.put("Could not check for updates.")
                elif newest <= self.app.version():
                    self.app.messages.put(f"You have the latest version ({self.app.version()}).")
            return answer()
        try:
            import update
            update.update()
        except Exception as e:
            return self.app.messages.put(f"Update failed: {e}")
        subprocess.Popen([sys.executable, os.path.join(self.app.HERE, "mysystem_app.py")])
        self.close()

def run(app):
    qt = QApplication.instance() or QApplication(sys.argv)
    qt.setStyleSheet(STYLE)
    window = Window(app)
    window.show()
    qt.exec()
