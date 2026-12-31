"""Offline voices with Piper (free, open source, runs on this PC, no internet).

Voices come from Hugging Face the first time they are used:
- Arabic: a Gulf (Emirati) female voice, MIT licence
  (huggingface.co/vadimbelsky/arabic-emirati-female-piper)
- English: Ryan, a natural US male voice, free for personal use (CC BY-NC-SA)
  (huggingface.co/rhasspy/piper-voices)"""
import hashlib, os, tempfile, threading, urllib.request, wave

FOLDER = os.path.join(os.path.expanduser("~"), "MySystem Voices")
HF = "https://huggingface.co/"
VOICES = {
    "ar": ("vadimbelsky/arabic-emirati-female-piper/resolve/main/",
           "arabic-emirati-female-model.onnx"),
    "en": ("rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/",
           "en_US-ryan-high.onnx"),
}
loaded = {}
lock = threading.Lock()
problem = ""

def ready():
    try:
        import piper_tts  # noqa: F401
        return True
    except ImportError:
        try:
            import piper  # noqa: F401  (older name)
            return True
        except ImportError:
            return False

def has(lang):
    return lang in VOICES

def voice_file(lang):
    """Downloads the voice once (about 60-120 MB), then it works offline."""
    base, name = VOICES[lang]
    os.makedirs(FOLDER, exist_ok=True)
    path = os.path.join(FOLDER, name)
    for file, url in ((path, HF + base + name), (path + ".json", HF + base + name + ".json")):
        if not os.path.exists(file):
            with urllib.request.urlopen(url, timeout=120) as r:
                data = r.read()
            with open(file + ".part", "wb") as f:
                f.write(data)
            os.replace(file + ".part", file)
    return path

def speak(text, lang):
    """Returns the path of a WAV file with the text spoken offline."""
    try:
        from piper_tts import PiperVoice
    except ImportError:
        from piper import PiperVoice
    with lock:
        if lang not in loaded:
            loaded[lang] = PiperVoice.load(voice_file(lang))
        key = hashlib.md5((lang + text).encode()).hexdigest()
        path = os.path.join(tempfile.gettempdir(), f"mysystem_piper_{key}.wav")
        if not os.path.exists(path):
            with wave.open(path + ".part", "wb") as out:
                loaded[lang].synthesize_wav(text, out)
            os.replace(path + ".part", path)
    return path
