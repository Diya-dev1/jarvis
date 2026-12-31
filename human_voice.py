"""Natural speech from Gemini, using the same key as the AI brain."""
import base64, io, json, time, urllib.request, wave
from array import array

import brain

MODEL = "gemini-3.8-flash-lite-tts"
blocked_until = 0

def speak(text, female, style):
    """Returns wav bytes, or None so the normal voice is used instead."""
    global blocked_until
    if time.time() < blocked_until or not brain.has_key():
        return None
    with open(brain.KEY_FILE, encoding="utf-8-sig") as f:
        key = f.read().strip()
    body = json.dumps({
        "contents": [{"role": "user", "parts": [
            {"text": text, "speech_metadata": {"style": style}}]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
            "voiceConfig": {"voice": "Kore" if female else "Charon"}}},
    }).encode()
    request = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{MODEL}:generateContent", body,
        {"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=12) as r:
            part = json.load(r)["candidates"][0]["content"]["parts"][0]
        return base64.b64decode(part["inlineData"]["data"])
    except (OSError, ValueError, KeyError, IndexError):
        blocked_until = time.time() + 120  # free limit or no access: wait a bit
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
