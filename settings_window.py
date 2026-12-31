"""Settings: microphone, listening languages and any free voice."""
import asyncio, json, os, threading
import tkinter as tk
from tkinter import ttk

FILE = os.path.join(os.path.expanduser("~"), "mysystem_settings.json")
STT = {"en": "en-US", "ar": "ar-OM", "ja": "ja-JP", "sw": "sw-KE", "hi": "hi-IN",
       "ur": "ur-PK", "fr": "fr-FR", "es": "es-ES", "tr": "tr-TR", "ko": "ko-KR"}
# name: (speech code, male voice, female voice)
DIALECTS = {
 "ar": {"Bahraini": ("ar-BH", "ar-BH-AliNeural", "ar-BH-LailaNeural"),
        "Qatari": ("ar-QA", "ar-QA-MoazNeural", "ar-QA-AmalNeural"),
        "Yemeni": ("ar-YE", "ar-YE-SalehNeural", "ar-YE-MaryamNeural"),
        "Jordanian": ("ar-JO", "ar-JO-TaimNeural", "ar-JO-SanaNeural"),
        "Lebanese": ("ar-LB", "ar-LB-RamiNeural", "ar-LB-LaylaNeural"),
        "Algerian": ("ar-DZ", "ar-DZ-IsmaelNeural", "ar-DZ-AminaNeural"),
        "Tunisian": ("ar-TN", "ar-TN-HediNeural", "ar-TN-ReemNeural"),
        "Libyan": ("ar-LY", "ar-LY-OmarNeural", "ar-LY-ImanNeural"),
        "Omani": ("ar-OM", "ar-OM-AbdullahNeural", "ar-OM-AyshaNeural"),
        "Saudi": ("ar-SA", "ar-SA-HamedNeural", "ar-SA-ZariyahNeural"),
        "Emirati": ("ar-AE", "ar-AE-HamdanNeural", "ar-AE-FatimaNeural"),
        "Kuwaiti": ("ar-KW", "ar-KW-FahedNeural", "ar-KW-NouraNeural"),
        "Egyptian": ("ar-EG", "ar-EG-ShakirNeural", "ar-EG-SalmaNeural"),
        "Syrian": ("ar-SY", "ar-SY-LaithNeural", "ar-SY-AmanyNeural"),
        "Iraqi": ("ar-IQ", "ar-IQ-BasselNeural", "ar-IQ-RanaNeural"),
        "Moroccan": ("ar-MA", "ar-MA-JamalNeural", "ar-MA-MounaNeural")},
 "en": {"American": ("en-US", "en-US-AndrewMultilingualNeural", "en-US-AvaMultilingualNeural"),
        "British": ("en-GB", "en-GB-RyanNeural", "en-GB-SoniaNeural"),
        "Indian": ("en-IN", "en-IN-PrabhatNeural", "en-IN-NeerjaNeural")},
}
SENSITIVITY = {"Auto": None, "High (quiet room)": 150, "Normal": 350,
               "Low (noisy, gaming)": 900}
DEFAULTS = {"voice": "", "speed": 0, "pitch": 0, "mic_index": None,
            "sensitivity": "Auto", "listen": ["en", "ar"],
            "pause": 9, "human": True, "dialect_ar": "Omani", "dialect_en": "American"}

def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            return {**DEFAULTS, **json.load(f)}
    except (OSError, ValueError):
        return dict(DEFAULTS)

def open_window(root, settings, preview):
    import speech_recognition as sr
    win = tk.Toplevel(root)
    win.title("MySystem Settings")
    pad = {"padx": 8, "pady": 3, "fill": "x"}

    def combo(label, values, current):
        tk.Label(win, text=label, anchor="w").pack(**pad)
        box = ttk.Combobox(win, values=values, state="readonly", width=44)
        box.set(current)
        box.pack(**pad)
        return box

    mics = ["Default"] + [f"{i}: {n}" for i, n in
                          enumerate(sr.Microphone.list_microphone_names())]
    index = settings["mic_index"]
    mic = combo("Microphone (restart to apply)", mics,
                "Default" if index is None else mics[min(index + 1, len(mics) - 1)])
    sens = combo("Mic sensitivity", list(SENSITIVITY), settings["sensitivity"])
    tk.Label(win, text="I speak (fewer = faster, less internet)").pack(**pad)
    grid = tk.Frame(win)
    grid.pack(**pad)
    langs = {c: tk.BooleanVar(value=c in settings["listen"]) for c in STT}
    for i, (code, var) in enumerate(langs.items()):
        tk.Checkbutton(grid, text=code, variable=var).grid(row=i // 5, column=i % 5)

    dialect_ar = combo("Arabic dialect", list(DIALECTS["ar"]), settings["dialect_ar"])
    dialect_en = combo("English accent", list(DIALECTS["en"]), settings["dialect_en"])
    voice = combo("Voice (empty = automatic)", [""], settings["voice"])
    search = tk.Entry(win)
    tk.Label(win, text="Filter voices, e.g. ar, ja, female", anchor="w").pack(**pad)
    search.pack(**pad)
    voices = []

    def show(*_):
        words = search.get().lower().split()
        voice["values"] = [""] + [name for name, info in voices
                                  if all(w in info for w in words)]

    def fetch():
        import edge_tts
        for v in asyncio.run(edge_tts.list_voices()):
            voices.append((v["ShortName"], (v["ShortName"] + " " + v["Gender"]).lower().replace("-", " ")))
        win.after(0, show)

    search.bind("<KeyRelease>", show)
    threading.Thread(target=fetch, daemon=True).start()

    def scale(label, key):
        s = tk.Scale(win, label=label, from_=-40, to=40, orient="horizontal")
        s.set(settings[key])
        s.pack(**pad)
        return s

    speed, pitch = scale("Speed", "speed"), scale("Pitch", "pitch")
    wait = tk.Scale(win, label="Wait after I stop talking (tenths of a second)",
                    from_=4, to=20, orient="horizontal")
    wait.set(settings["pause"])
    wait.pack(**pad)

    human = tk.BooleanVar(value=settings["human"])
    tk.Checkbutton(win, text="Human-like voice (Gemini, a bit slower)",
                   variable=human).pack(**pad)

    def save(test=False):
        chosen = mic.get()
        settings.update(
            voice=voice.get(), speed=speed.get(), pitch=pitch.get(), pause=wait.get(), human=human.get(),
            sensitivity=sens.get(),
            dialect_ar=dialect_ar.get(), dialect_en=dialect_en.get(),
            mic_index=None if chosen == "Default" else int(chosen.split(":")[0]),
            listen=[c for c, v in langs.items() if v.get()] or ["en"])
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump({k: settings[k] for k in DEFAULTS}, f)
        if test:
            preview()

    tk.Button(win, text="Save and test voice", command=lambda: save(True)).pack(**pad)
    tk.Button(win, text="Save", command=save).pack(**pad)
