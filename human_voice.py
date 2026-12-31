"""Natural speech from Gemini, using the same key as the AI brain."""
import base64, io, json, time, urllib.error, urllib.request, wave
from array import array

import brain

MODELS = ["gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview"]
blocked_until = 0
problem = ""  # why the last try failed, shown in the app

def bodies(model, text, voice, style):
    """Newer and older request shapes."""
    audio = {"responseModalities": ["AUDIO"]}
    if model.startswith("gemini-3.8"):
        yield {"contents": [{"role": "user", "parts": [
                   {"text": text, "speech_metadata": {"style": style}}]}],
               "generationConfig": {**audio, "speechConfig": {
                   "voiceConfig": {"voice": voice}}}}
    yield {"contents": [{"parts": [{"text": f"Say this {style}: {text}"}]}],
           "generationConfig": {**audio, "speechConfig": {"voiceConfig": {
               "prebuiltVoiceConfig": {"voiceName": voice}}}}}

def to_wav(data):
    if data[:4] == b"RIFF":
        return data
    out = io.BytesIO()  # raw 24 kHz audio: add the header
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(data)
    return out.getvalue()

def speak(text, female, style):
    """Returns wav bytes, or None so the normal voice is used instead."""
    global blocked_until, problem
    if time.time() < blocked_until:
        return None
    if not brain.has_key():
        problem = "no API key file"
        return None
    with open(brain.KEY_FILE, encoding="utf-8-sig") as f:
        key = f.read().strip()
    voice = "Kore" if female else "Charon"
    for model in MODELS:
        for body in bodies(model, text, voice, style):
            request = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent", json.dumps(body).encode(),
                {"Content-Type": "application/json", "x-goog-api-key": key})
            try:
                with urllib.request.urlopen(request, timeout=12) as r:
                    part = json.load(r)["candidates"][0]["content"]["parts"][0]
                problem = ""
                return to_wav(base64.b64decode(part["inlineData"]["data"]))
            except urllib.error.HTTPError as e:
                problem = f"Google error {e.code}"
                if e.code == 429:
                    problem = "free voice limit reached"
                    break
            except (OSError, ValueError, KeyError, IndexError) as e:
                problem = type(e).__name__
    blocked_until = time.time() + 60
    return None

def loudness(data):
    """Volume of each 1/30 second, so the circle can move with the voice."""
    with wave.open(io.BytesIO(data)) as w:
        step = w.getframerate() // 30
        levels = []
        while chunk := w.readframes(step):
            samples = array("h", chunk[:len(chunk) // 2 * 2])
            rms = (sum(s * s for s in samples) / max(len(samples), 1)) ** 0.5
            levels.append(min(1.0, rms / 6000))
    return levels
