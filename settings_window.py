"""Settings window with tabs, saved in your user folder."""
import asyncio, json, os, threading
import tkinter as tk
from tkinter import ttk
FILE = os.path.join(os.path.expanduser("~"), "mysystem_settings.json")
MICS = None

def mic_names():
    """Lists microphones once, before the mic is in use: asking the sound driver
    again while the mic is listening crashes Python on some PCs."""
    global MICS
    if MICS is None:
        try:
            import speech_recognition as sr
            MICS = sr.Microphone.list_microphone_names()
        except Exception:
            MICS = []
    return MICS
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
        "Indian": ("en-IN", "en-IN-PrabhatNeural", "en-IN-NeerjaNeural"),
        "Australian": ("en-AU", "en-AU-WilliamNeural", "en-AU-NatashaNeural"),
        "Canadian": ("en-CA", "en-CA-LiamNeural", "en-CA-ClaraNeural"),
        "Irish": ("en-IE", "en-IE-ConnorNeural", "en-IE-EmilyNeural"),
        "New Zealand": ("en-NZ", "en-NZ-MitchellNeural", "en-NZ-MollyNeural"),
        "South African": ("en-ZA", "en-ZA-LukeNeural", "en-ZA-LeahNeural"),
        "Nigerian": ("en-NG", "en-NG-AbeoNeural", "en-NG-EzinneNeural"),
        "Kenyan": ("en-KE", "en-KE-ChilembaNeural", "en-KE-AsiliaNeural"),
        "Filipino": ("en-PH", "en-PH-JamesNeural", "en-PH-RosaNeural"),
        "Singaporean": ("en-SG", "en-SG-WayneNeural", "en-SG-LunaNeural"),
        "Hong Kong": ("en-HK", "en-HK-SamNeural", "en-HK-YanNeural")},
 "fr": {"France": ("fr-FR", "fr-FR-HenriNeural", "fr-FR-DeniseNeural"),
        "Canada (Québec)": ("fr-CA", "fr-CA-AntoineNeural", "fr-CA-SylvieNeural"),
        "Belgium": ("fr-BE", "fr-BE-GerardNeural", "fr-BE-CharlineNeural"),
        "Switzerland": ("fr-CH", "fr-CH-FabriceNeural", "fr-CH-ArianeNeural")},
 "es": {"Spain": ("es-ES", "es-ES-AlvaroNeural", "es-ES-ElviraNeural"),
        "Mexico": ("es-MX", "es-MX-JorgeNeural", "es-MX-DaliaNeural"),
        "Argentina": ("es-AR", "es-AR-TomasNeural", "es-AR-ElenaNeural"),
        "Colombia": ("es-CO", "es-CO-GonzaloNeural", "es-CO-SalomeNeural"),
        "Chile": ("es-CL", "es-CL-LorenzoNeural", "es-CL-CatalinaNeural"),
        "Peru": ("es-PE", "es-PE-AlexNeural", "es-PE-CamilaNeural"),
        "United States": ("es-US", "es-US-AlonsoNeural", "es-US-PalomaNeural")},
 "ur": {"Pakistan": ("ur-PK", "ur-PK-AsadNeural", "ur-PK-UzmaNeural"),
        "India": ("ur-IN", "ur-IN-SalmanNeural", "ur-IN-GulNeural")},
 "sw": {"Kenya": ("sw-KE", "sw-KE-RafikiNeural", "sw-KE-ZuriNeural"),
        "Tanzania": ("sw-TZ", "sw-TZ-DaudiNeural", "sw-TZ-RehemaNeural")},
}
SENSITIVITY = {"Auto": None, "High (quiet room)": 150, "Normal": 350,
               "Low (noisy, gaming)": 900}
DEFAULTS = {"voice": "", "speed": 0, "pitch": 0, "mic_index": None,
            "sensitivity": "Auto", "listen": ["en", "ar"], "pause": 6,
            "human": True, "female": 1, "reply_name": "Same as me",
            "wake": False, "dialect_ar": "Omani", "dialect_en": "American",
            "dialect_fr": "France", "dialect_es": "Spain", "dialect_ur": "Pakistan",
            "dialect_sw": "Kenya", "wakeword": False,
            "name": "Jarvis, جارفيس, ジャービス",
            "character": "Robot", "design": "Robot assistant",
            "ring": "Cyan", "lively": True, "user": "", "hud": 0,
            "live3d": False, "full": False, "brain": "Gemini",
            "local_model": "qwen3.5:9b", "personality": "Jarvis (witty)",
            "hearing": "Google", "whisper_model": "small",
            "voice_engine": "Online"}
NAMES = {"en": "English", "ar": "العربية", "ja": "日本語", "sw": "Kiswahili",
         "hi": "हिन्दी", "ur": "اردو", "fr": "Français", "es": "Español",
         "tr": "Türkçe", "ko": "한국어"}
REPLIES = ["Same as me"] + list(NAMES.values())
BG, CARD, FG, DIM, ACCENT = "#06121a", "#0d212d", "#e6fbff", "#7ea6b5", "#2bb8d9"
STARTUP = os.path.join(os.environ.get("APPDATA", ""),
                       r"Microsoft\Windows\Start Menu\Programs\Startup", "MySystem.bat")

def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            saved = {**DEFAULTS, **json.load(f)}
        old = {"Anime 3D": "Female", "Anime girl": "Female", "Anime boy": "Male"}
        saved["character"] = old.get(saved["character"], saved["character"])
        return saved
    except (OSError, ValueError):
        return dict(DEFAULTS)

def write(settings):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump({k: settings[k] for k in DEFAULTS}, f, ensure_ascii=False)

def set_startup(on):
    here = os.path.dirname(os.path.abspath(__file__))
    if on:
        with open(STARTUP, "w", encoding="mbcs") as f:
            f.write(f'@echo off\ncall "{os.path.join(here, "MySystem.bat")}"\n')
    elif os.path.exists(STARTUP):
        os.remove(STARTUP)

def open_window(root, settings, preview, mic_level):
    import speech_recognition as sr
    win = tk.Toplevel(root)
    win.title("MySystem settings")
    win.configure(bg=BG)
    win.resizable(False, False)
    style = ttk.Style(win)
    style.theme_use("clam")
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=CARD, foreground=DIM, padding=(14, 7))
    style.map("TNotebook.Tab", background=[("selected", ACCENT)],
              foreground=[("selected", "#02121a")])
    book = ttk.Notebook(win)
    book.pack(padx=12, pady=12, fill="both")

    def tab(title):
        frame = tk.Frame(book, bg=BG, padx=16, pady=10)
        book.add(frame, text=title)
        return frame

    def label(parent, text, colour=FG):
        tk.Label(parent, text=text, bg=BG, fg=colour, anchor="w",
                 justify="left", wraplength=380).pack(fill="x", pady=(8, 2))

    def combo(parent, text, values, current):
        label(parent, text)
        box = ttk.Combobox(parent, values=values, state="readonly", width=46)
        box.set(current)
        box.pack(fill="x")
        return box

    def check(parent, text, value):
        var = tk.BooleanVar(value=value)
        tk.Checkbutton(parent, text=text, variable=var, bg=BG, fg=FG, anchor="w",
                       selectcolor=CARD, activebackground=BG, highlightthickness=0,
                       activeforeground=FG).pack(fill="x", pady=3)
        return var

    def scale(parent, text, low, high, value):
        label(parent, text)
        s = tk.Scale(parent, from_=low, to=high, orient="horizontal", bg=BG, fg=FG,
                     troughcolor=CARD, highlightthickness=0, activebackground=ACCENT)
        s.set(value)
        s.pack(fill="x")
        return s

    voice_tab, mic_tab = tab("Voice"), tab("Microphone")
    lang_tab, general = tab("Language"), tab("General")

    human = check(voice_tab, "Human-like voice (Gemini, takes a bit longer)",
                  settings["human"])
    gender = combo(voice_tab, "Voice type", ["Male", "Female"],
                   "Female" if settings["female"] else "Male")
    voice = combo(voice_tab, "Microsoft voice (leave empty for automatic)", [""],
                  settings["voice"])
    label(voice_tab, "Search voices, for example: ar female", DIM)
    search = tk.Entry(voice_tab, bg=CARD, fg=FG, insertbackground=FG, relief="flat")
    search.pack(fill="x", ipady=4)
    speed = scale(voice_tab, "Speed", -40, 40, settings["speed"])
    pitch = scale(voice_tab, "Pitch", -40, 40, settings["pitch"])
    voices = []

    def show(*_):
        words = search.get().lower().split()
        voice["values"] = [""] + [n for n, info in voices
                                  if all(w in info.split() for w in words)]

    def fetch():
        try:
            import edge_tts
            for v in asyncio.run(edge_tts.list_voices()):
                info = (v["ShortName"] + " " + v["Gender"]).lower().replace("-", " ")
                voices.append((v["ShortName"], info))
        except Exception:
            pass  # offline: the list stays empty

    search.bind("<KeyRelease>", show)
    voice.configure(postcommand=show)
    threading.Thread(target=fetch, daemon=True).start()

    mics = ["Default"] + [f"{i}: {n}" for i, n in
                          enumerate(mic_names())]
    index = settings["mic_index"]
    mic = combo(mic_tab, "Microphone (restart after changing)", mics,
                "Default" if index is None else mics[min(index + 1, len(mics) - 1)])
    label(mic_tab, "Mic test: talk and the bar should move")
    meter = ttk.Progressbar(mic_tab, maximum=100)
    meter.pack(fill="x")

    def pulse():
        if meter.winfo_exists():
            meter["value"] = mic_level() * 100
            win.after(60, pulse)

    pulse()
    sens = combo(mic_tab, "Sensitivity", list(SENSITIVITY), settings["sensitivity"])
    wait = scale(mic_tab, "Wait after I stop talking (tenths of a second)", 4, 20,
                 settings["pause"])
    wake = check(mic_tab, "Only answer when I say 'Jarvis'", settings["wake"])

    dialect_ar = combo(lang_tab, "Arabic dialect", list(DIALECTS["ar"]),
                       settings["dialect_ar"])
    dialect_en = combo(lang_tab, "English accent", list(DIALECTS["en"]),
                       settings["dialect_en"])
    reply = combo(lang_tab, "Answer me in", REPLIES, settings["reply_name"])
    label(lang_tab, "Languages I speak (fewer is faster)")
    grid = tk.Frame(lang_tab, bg=BG)
    grid.pack(fill="x")
    langs = {}
    for i, code in enumerate(STT):
        langs[code] = tk.BooleanVar(value=code in settings["listen"])
        tk.Checkbutton(grid, text=NAMES[code], variable=langs[code], bg=BG, fg=FG,
                       selectcolor=CARD, activebackground=BG, activeforeground=FG, highlightthickness=0
                       ).grid(row=i // 3, column=i % 3, sticky="w", padx=6)

    startup = check(general, "Open MySystem when Windows starts", os.path.exists(STARTUP))
    label(general, "Your AI key stays in mysystem_key.txt in your user folder.", DIM)

    def save(test=False):
        chosen = mic.get()
        settings.update(
            voice=voice.get(), speed=speed.get(), pitch=pitch.get(),
            human=human.get(), female=int(gender.get() == "Female"),
            mic_index=None if chosen == "Default" else int(chosen.split(":")[0]),
            sensitivity=sens.get(), pause=wait.get(), wake=wake.get(),
            dialect_ar=dialect_ar.get(), dialect_en=dialect_en.get(),
            reply_name=reply.get(),
            listen=[c for c, v in langs.items() if v.get()] or ["en"])
        write(settings)
        try:
            set_startup(startup.get())
        except OSError:
            pass
        if test:
            preview()
        else:
            win.destroy()

    buttons = tk.Frame(win, bg=BG)
    buttons.pack(fill="x", padx=12, pady=(0, 12))
    for text, command in (("Save", save), ("Save and hear voice", lambda: save(True))):
        tk.Button(buttons, text=text, command=command, bg=CARD, fg=FG, bd=0,
                  activebackground=ACCENT, padx=16, pady=7,
                  cursor="hand2").pack(side="right", padx=4)
