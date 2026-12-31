"""Offline hearing with Whisper (OpenAI's free open-source speech model, run by
faster-whisper). Understands accents and Arabic dialects much better than the
free Google service, and works without internet. Runs on the CPU."""
import threading

model = None
model_name = None
lock = threading.Lock()
problem = ""

def ready():
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False

def load(name="small"):
    global model, model_name
    with lock:
        if model is None or model_name != name:
            from faster_whisper import WhisperModel
            # large-v3-turbo: the fast top Whisper, MIT licence, from Hugging Face
            source = {"large-v3-turbo": "deepdml/faster-whisper-large-v3-turbo-ct2"}.get(name, name)
            model = WhisperModel(source, device="cpu", compute_type="int8")
            model_name = name
    return model

def transcribe(audio, languages, name="small"):
    """audio is a speech_recognition AudioData. Returns (text, language)."""
    import numpy as np
    raw = audio.get_raw_data(convert_rate=16000, convert_width=2)
    samples = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    language = languages[0] if len(languages) == 1 else None
    segments, info = load(name).transcribe(
        samples, language=language, beam_size=1, vad_filter=True,
        condition_on_previous_text=False)
    text = " ".join(s.text.strip() for s in segments).strip()
    found = info.language if info.language in languages or not languages else languages[0]
    return text, found
