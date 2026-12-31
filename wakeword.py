"""Offline "Hey Jarvis" detector using openWakeWord (free, open source, Apache-2.0,
github.com/dscripka/openWakeWord). It listens to the same microphone sound,
on this PC only, and wakes the assistant the moment it hears "Hey Jarvis",
even in a noisy game, before Google or Whisper has finished."""
import queue, threading, time

problem = ""
_queue = queue.Queue(maxsize=50)
_buffer = []
_running = False

def ready():
    try:
        import openwakeword  # noqa: F401
        return True
    except ImportError:
        return False

def _model():
    import openwakeword
    from openwakeword.model import Model
    try:  # versions 0.5 and newer download the model from the project's GitHub releases
        import openwakeword.utils as tools
        if hasattr(tools, "download_models"):
            tools.download_models(["hey_jarvis_v0.1"])
        return Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
    except TypeError:  # version 0.4 ships the model inside the package
        return Model(wakeword_model_paths=[openwakeword.models["hey_jarvis"]["model_path"]])

def start(on_wake, threshold=0.5):
    """Starts the detector in the background; feed() gives it microphone sound."""
    global _running, problem
    if _running:
        return
    _running = True

    def work():
        global _running, problem
        import numpy as np
        try:
            model = _model()
        except Exception as e:
            problem = f"{type(e).__name__}: {e}"
            _running = False
            return
        last = 0.0
        while True:
            chunk = _queue.get()
            scores = model.predict(np.asarray(chunk, dtype=np.int16))
            if max(scores.values(), default=0) > threshold and time.time() - last > 2:
                last = time.time()
                model.reset() if hasattr(model, "reset") else None
                on_wake()
    threading.Thread(target=work, daemon=True).start()

def feed(data, rate):
    """data: 16-bit mono sound at any rate. Turned into 16 kHz pieces of 80 ms."""
    if not _running:
        return
    import numpy as np
    samples = np.frombuffer(data, np.int16)
    if rate != 16000 and len(samples):
        wanted = int(len(samples) * 16000 / rate)
        samples = np.interp(np.linspace(0, len(samples) - 1, wanted),
                            np.arange(len(samples)), samples).astype(np.int16)
    _buffer.extend(samples.tolist())
    while len(_buffer) >= 1280:
        piece = _buffer[:1280]
        del _buffer[:1280]
        try:
            _queue.put_nowait(piece)
        except queue.Full:
            pass  # never slow the microphone down
