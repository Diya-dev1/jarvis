"""Live 3D characters: a real 3D model that breathes, looks around, talks, waves
and dances, drawn every frame by three.js inside the window.

Needs PySide6-Addons (Qt WebEngine). The models are VRoid sample models
released as CC0, plus your own Meshy model; each one is downloaded once, the first
time it is chosen."""
import functools, http.server, json, os, threading, time, urllib.request

from PySide6.QtCore import QEvent, Qt, QTimer, QUrl, Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

try:
    from PySide6.QtWebEngineWidgets import QWebEngineView
    READY = True
except ImportError:
    READY = False

import robot

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = "https://raw.githubusercontent.com/Diya-dev1/jarvis/main/"
# design key: (model file, colour changes)
MODELS = {"f1": ("char_f1.vrm", None), "f2": ("char_f2.vrm", None),
          "f3": ("char_f3.vrm", None), "f4": ("char_f4.vrm", None),
          "f5": ("char_f5.vrm", None), "f6": ("char_f6.vrm", None),
          "f8": ("char_f2.vrm", {"hair": [215, 220, 235], "cloth": [120, 45, 65]}),
          "m1": ("char_m1.vrm", None), "m2": ("char_m2.vrm", None),
          "goth": ("char_goth.glb", None),
          # gamers: same models with a headset (and hair colours)
          "g1": ("char_f1.vrm", {"hair": [235, 120, 175], "cloth": [45, 45, 60], "set": "#ff5fae"}),
          "g2": ("char_m1.vrm", {"hair": [225, 230, 240], "cloth": [40, 42, 52], "set": "#3dff9a"}),
          "g3": ("char_f3.vrm", {"hair": [150, 120, 230], "cloth": [55, 50, 80], "set": "#b48cff"}),
          "g4": ("char_m2.vrm", {"hair": [70, 130, 230], "cloth": [35, 40, 55], "set": "#33d6ff"}),
          "g5": ("char_f2.vrm", {"hair": [70, 190, 180], "cloth": [40, 50, 60], "set": "#4dffd2"}),
          "g6": ("char_m1.vrm", {"hair": [200, 55, 55], "cloth": [185, 40, 50], "set": "#ffcc33"}),
          # new looks
          "n1": ("char_f3.vrm", {"hair": [245, 150, 200], "cloth": [235, 235, 245]}),
          "n2": ("char_f4.vrm", {"hair": [140, 200, 245], "cloth": [70, 90, 160]}),
          "n3": ("char_f5.vrm", {"hair": [200, 50, 60], "cloth": [40, 40, 50]}),
          "n4": ("char_f6.vrm", {"hair": [225, 225, 235], "cloth": [60, 30, 90]}),
          "n5": ("char_m2.vrm", {"hair": [235, 235, 245], "cloth": [25, 25, 35]}),
          "n6": ("char_m1.vrm", {"hair": [150, 100, 220], "cloth": [235, 235, 240]})}  # your own Meshy model: body moves, no face rig
SERVED = {"live3d.html", "live3d.js"} | {m for m, _ in MODELS.values()}
downloading = set()
server_port = None

def has(key):
    return key in MODELS and os.path.exists(os.path.join(HERE, MODELS[key][0]))

def fetch(key, done):
    """Downloads the model once in the background, then calls done()."""
    name = MODELS[key][0]
    if name in downloading:
        return
    downloading.add(name)

    def work():
        try:
            with urllib.request.urlopen(RAW + name, timeout=60) as r:
                data = r.read()
            if data[:4] != b"glTF":
                raise ValueError("not a model file")
            part = os.path.join(HERE, name + ".part")
            with open(part, "wb") as f:
                f.write(data)
            os.replace(part, os.path.join(HERE, name))
            done(None)
        except Exception as e:
            done(e)
        finally:
            downloading.discard(name)
    threading.Thread(target=work, daemon=True).start()

class Files(http.server.SimpleHTTPRequestHandler):
    """Serves only the 3D page and models, only to this PC."""
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.lstrip("/").split("?")[0] not in SERVED:
            return self.send_error(404)
        return super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

def serve():
    global server_port
    if server_port is None:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                                 functools.partial(Files, directory=HERE))
        server_port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
    return server_port

class Live3D(QWidget):
    clicked = Signal()
    failed = Signal()  # no 3D on this PC: the window falls back to pictures

    def __init__(self, look, called_at, key, full=False):
        super().__init__()
        self.look, self.called_at, self.key, self.full = look, called_at, key, full
        self.action = lambda: ("", 0.0)
        self.feeling = lambda: ("neutral", 0.0)
        self.loaded = False
        self.setMinimumSize(360, 360)
        self.setCursor(Qt.PointingHandCursor)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        self.view = QWebEngineView(self)
        self.view.page().setBackgroundColor(Qt.transparent)
        self.view.setAttribute(Qt.WA_TranslucentBackground)
        self.view.setContextMenuPolicy(Qt.NoContextMenu)
        self.view.loadFinished.connect(self.start)
        box.addWidget(self.view)
        self.view.setUrl(QUrl(f"http://127.0.0.1:{serve()}/live3d.html"))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.send)

    def start(self, ok):
        if not ok:
            return self.failed.emit()
        self.view.page().runJavaScript(
            "typeof window.load", 0, lambda kind: None if kind == "function" else self.failed.emit())
        model, colours = MODELS[self.key]
        self.view.page().runJavaScript(
            f"load({json.dumps(model)}, {json.dumps(colours)})")
        proxy = self.view.focusProxy()
        if proxy:
            proxy.installEventFilter(self)
        self.loaded = True
        self.timer.start(33)

    def eventFilter(self, item, event):
        if event.type() == QEvent.MouseButtonPress:
            self.clicked.emit()
        return False

    def send(self):
        state, level = self.look()
        move, started = self.action()
        now = time.time()
        data = {"state": state, "level": round(level, 3), "move": move or "",
                "since": now - started if move else 99, "called": now - self.called_at(),
                "colour": robot.COLOURS["idle"], "full": self.full}
        feeling, felt = self.feeling()
        data.update(emotion=feeling, felt=now - felt)
        self.view.page().runJavaScript(f"window.feed && feed({json.dumps(data)})")
