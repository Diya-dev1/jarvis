"""MySystem v9. Keep orb.py, human_voice.py, launcher.py, extras.py, Keep settings_window.py, Keep brain.py, features.py, Keep mysystem.png and mysystem.ico in the same folder."""
import asyncio, ctypes, hashlib, math, os, queue, re, sys, tempfile, threading, time, webbrowser
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from array import array
from datetime import datetime
from urllib.parse import quote_plus

import brain
import human_voice
import orb
import launcher
import settings_window
from features import FEATURES, RISKY

LANGS = ["en", "ar", "ja", "sw"]
STT = {"en": "en-US", "ar": "ar-OM", "ja": "ja-JP", "sw": "sw-KE"}
VOICES = {  # (male, female)
    "en": ("en-US-GuyNeural", "en-US-JennyNeural"),
    "ar": ("ar-OM-AbdullahNeural", "ar-OM-AyshaNeural"),
    "ja": ("ja-JP-KeitaNeural", "ja-JP-NanamiNeural"),
    "sw": ("sw-KE-RafikiNeural", "sw-KE-ZuriNeural"),
}
REPLY_CHOICES = {"Same as me": None, "English": "en", "العربية": "ar",
                 "日本語": "ja", "Kiswahili": "sw"}

# command: phrases in en | ar | ja | sw  (separate phrases with ;)
COMMANDS = {
 "open discord": "open discord|افتح ديسكورد;افتح الديسكورد;شغل ديسكورد|ディスコードを開いて;Discordを開いて|fungua discord",
 "open steam": "open steam|افتح ستيم;شغل ستيم|スチームを開いて;Steamを開いて|fungua steam",
 "open rocket league": "open rocket league|افتح روكيت ليق;شغل روكيت ليق;افتح روكيت ليج|ロケットリーグを開いて|fungua rocket league",
 "open youtube": "open youtube|افتح يوتيوب|ユーチューブを開いて;YouTubeを開いて|fungua youtube",
 "open obs": "open obs;open o b s|افتح او بي اس;افتح OBS|OBSを開いて|fungua obs",
 "clip": "clip;clip it|كليب;سجل اللقطه|クリップ|klipu;clip",
 "start recording": "start recording|ابدا التسجيل;شغل التسجيل|録画開始;録画を開始|anza kurekodi",
 "stop recording": "stop recording|وقف التسجيل;اوقف التسجيل|録画停止;録画を停止|acha kurekodi;simamisha kurekodi",
 "start stream": "start stream;start streaming|ابدا البث;شغل البث|配信開始;配信を開始|anza matangazo",
 "stop stream": "stop stream;stop streaming|وقف البث;اوقف البث|配信停止;配信を停止|acha matangazo;simamisha matangazo",
 "mute": "mute|كتم الصوت;اكتم الصوت|ミュート|zima sauti",
 "volume up": "volume up|ارفع الصوت;علي الصوت|音量を上げて|ongeza sauti",
 "volume down": "volume down|وطي الصوت;اخفض الصوت;قصر الصوت|音量を下げて|punguza sauti",
 "play": "play;pause|شغل;وقف مؤقت|再生;一時停止|cheza;sitisha",
 "next": "next|التالي|次|inayofuata",
 "screenshot": "screenshot;take a screenshot|صور الشاشه;لقطه شاشه|スクリーンショット;スクショ|piga picha ya skrini",
 "time": "time;what time is it|كم الساعه|今何時|saa ngapi",
 "yes": "yes|نعم;ايه|はい|ndiyo",
 "no": "no|لا|いいえ|hapana",
 "read notes": "read notes|اقرا الملاحظات|メモを読んで|soma maelezo",
 "exit": "exit;goodbye|مع السلامه|さようなら|kwaheri",
}
PREFIX = {  # commands followed by free text
 "type": ["type ", "اكتب "],
    "search": ["search ", "ابحث عن ", "検索", "tafuta "],
 "note": ["note ", "ملاحظه ", "ملاحظة ", "メモして", "andika "],
}
TEXT = {
 "online": "MySystem ready.|النظام جاهز.|システム準備完了。|Mfumo uko tayari.",
 "done": "Done.|تم.|完了しました。|Imekamilika.",
 "confirm": "Are you sure? Say yes.|متأكد؟ قل نعم.|よろしいですか？はい、と言ってください。|Una uhakika? Sema ndiyo.",
 "cancel": "Cancelled.|تم الإلغاء.|キャンセルしました。|Imeghairiwa.",
 "unknown": "I don't know that one yet.|ما أعرف هذا الأمر.|そのコマンドは分かりません。|Sijui amri hiyo.",
 "time": "The time is {}.|الساعة {}.|今は{}です。|Sasa ni saa {}.",
 "timer": "Timer set: {} minutes.|المؤقت {} دقيقة.|{}分のタイマーを設定しました。|Kipima muda: dakika {}.",
 "timeup": "Time is up.|خلص الوقت.|時間です。|Muda umekwisha.",
 "empty": "No notes.|ما فيه ملاحظات.|メモはありません。|Hakuna maelezo.",
 "which": "Which one: {}?|أي واحد: {}؟|どれですか：{}？|Ipi: {}?",
 "error": "That did not work.|ما ضبط الأمر.|失敗しました。|Imeshindikana.",
}
OPEN = {"open discord": "discord://", "open steam": "steam://open/main",
        "open youtube": "https://youtube.com",
        "open rocket league": "com.epicgames.launcher://apps/Sugar?action=launch&silent=true"}
OBS = r"C:\Program Files\obs-studio\bin\64bit\obs64.exe"
OBS_KEYS = {"clip": "f9", "start recording": "f10", "stop recording": "f7",
            "start stream": "f11", "stop stream": "f8"}
MEDIA = {"mute": ("volumemute", 1), "volume up": ("volumeup", 5),
         "volume down": ("volumedown", 5), "play": ("playpause", 1),
         "next": ("nexttrack", 1)}
NOTES = os.path.join(os.path.expanduser("~"), "jarvis_notes.txt")
WAKE = r"jarvis|جارفيس|ジャービス"

def norm(s):
    s = re.sub("[أإآ]", "ا", s.lower()).replace("ة", "ه")
    return re.sub(r"[\W_]+", "", s)

TABLE = {norm(p): (cmd, LANGS[i]) for cmd, row in COMMANDS.items()
         for i, part in enumerate(row.split("|")) for p in part.split(";")}

for name, (en, ar, _) in FEATURES.items():
    for lang, phrases in (("en", en), ("ar", ar)):
        for p in phrases.split(";"):
            TABLE[norm(p)] = (name, lang)
    COMMANDS[name] = en

SOURCES = {"steam": "steam|ستيم", "epic": "epic|ايبك|ابيك",
           "chrome": "chrome|كروم", "edge": "edge|ايدج|مايكروسوفت",
           "firefox": "firefox|فايرفوكس"}
FILLERS = r"^(?:(?:um+|uh+|er+|آ+|ا+م+|اممم|يعني|طيب)[\s,،]+)+"
choice = None  # (Choose, deadline, language)

def source_in(text):
    for name, words in SOURCES.items():
        found = re.search(rf"(?:(?:from|on|in|with|من|في|على|ب)\s*)?(?:{words})", text, re.I)
        if found:
            return name, (text[:found.start()] + text[found.end():]).strip()
    return None, text

def parse(text):
    """Return (command, argument, language) or None."""
    text = re.sub(WAKE, "", text, flags=re.I).strip(" .,!?。、؟،")
    text = re.sub(FILLERS, "", text, flags=re.I)
    source, rest = source_in(text)
    if source:
        lang = "ar" if re.search("[\u0600-\u06ff]", text) else "en"
        if choice and source in choice[0].options and time.time() < choice[1]:
            return "choose", (source, bool(re.search("always|دايما|دائما", text, re.I))), lang
        if norm(rest) in TABLE:
            return TABLE[norm(rest)][0], source, lang
    m = re.search(r"(?:timer|مؤقت|タイマー|kipima muda)\D*(\d+)|(\d+)分.*タイマー", text, re.I)
    if m:
        word = m.group(0)
        lang = ("ar" if "مؤقت" in word else "ja" if "タイマー" in word
                else "sw" if "kipima" in word.lower() else "en")
        return "timer", int(m.group(1) or m.group(2)), lang
    if norm(text) in TABLE:
        cmd, lang = TABLE[norm(text)]
        return cmd, None, lang
    for cmd, prefixes in PREFIX.items():
        for i, p in enumerate(prefixes):
            if text.lower().startswith(p):
                lang = LANGS[min(i, 3)] if cmd == "search" else ["en", "ar", "ar", "ja", "sw"][i]
                return cmd, text[len(p):].strip(), lang

settings = {"reply": None, "female": 0, "wake": False, "mic": True,
            **settings_window.load()}
commands, messages, speech = queue.Queue(), queue.Queue(), queue.Queue()
speaking = threading.Event()
spoken = 0
thinking = threading.Event()
mic_level = 0.0
voice_wave = None  # (start time, loudness list) while a natural voice plays
pending = None  # (command, deadline)

def voice_lang():
    return settings["voice"].split("-")[0] or None

def dialect(lang):
    return settings_window.DIALECTS[lang][settings["dialect_" + lang]]

def say(key, lang, *args):
    wanted = settings["reply"] or voice_lang()
    lang = wanted if wanted in LANGS else lang if wanted is None else "en"
    speech.put((TEXT[key].split("|")[LANGS.index(lang)].format(*args), lang))

def natural(text, lang):
    style = "warm, relaxed, like a friend chatting, natural pauses, not an announcer"
    if lang in settings_window.DIALECTS:
        style += f', {settings["dialect_" + lang]} {"Arabic" if lang == "ar" else "English"} accent'
    female = settings["female"]
    name = hashlib.md5(f"{female}{style}{text}".encode()).hexdigest()
    path = os.path.join(tempfile.gettempdir(), f"mysystem_{name}.wav")
    if not os.path.exists(path):
        data = human_voice.speak(text, female, style)
        if not data:
            return None, None
        with open(path, "wb") as f:
            f.write(data)
    with open(path, "rb") as f:
        return path, human_voice.loudness(f.read())

def speaker():
    global spoken, voice_wave
    import edge_tts
    mci = ctypes.windll.winmm.mciSendStringW
    while True:
        text, lang = speech.get()
        messages.put("MySystem: " + text)
        speaking.set()
        spoken += 1
        try:
            voice = VOICES.get(lang, VOICES["en"])[settings["female"]]
            if lang in settings_window.DIALECTS:
                voice = dialect(lang)[1 + settings["female"]]
            if voice_lang() == lang:
                voice = settings["voice"]
            rate, pitch = f'{settings["speed"]:+d}%', f'{settings["pitch"]:+d}Hz'
            path, levels = None, None
            if settings["human"] and not settings["voice"]:
                path, levels = natural(text, lang)
            if not path:
                name = hashlib.md5((voice + rate + pitch + text).encode()).hexdigest()
                path = os.path.join(tempfile.gettempdir(), f"mysystem_{name}.mp3")
                if not os.path.exists(path):
                    asyncio.run(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path + ".part"))
                    os.replace(path + ".part", path)
            voice_wave = (time.time(), levels)
            mci(f'open "{path}" type mpegvideo alias v', None, 0, 0)
            mci("play v wait", None, 0, 0)
            mci("close v", None, 0, 0)
            voice_wave = None
        except Exception as e:
            messages.put(f"Voice problem: {e}")
        speaking.clear()

def obs_hotkey(key):
    import pyautogui
    keys = ("ctrl", "alt", key)
    for k in keys:
        pyautogui.keyDown(k)
    time.sleep(0.15)
    for k in reversed(keys):
        pyautogui.keyUp(k)

def run(cmd, arg, lang):
    global pending, choice
    if cmd == "choose":
        asked, choice = choice[0], None
        source, always = arg
        if always:
            launcher.remember(asked.key, source)
        asked.options[source]()
        return say("done", lang)
    import pyautogui
    waiting, pending = pending, None
    if cmd in ("yes", "no"):
        if not waiting or time.time() > waiting[1]:
            return
        if cmd == "no":
            return say("cancel", lang)
        if waiting[0] in OBS_KEYS:
            obs_hotkey(OBS_KEYS[waiting[0]])
        else:
            FEATURES[waiting[0]][2](lang)
    elif cmd in RISKY:
        pending = (cmd, time.time() + 20)
        return say("confirm", lang)
    elif cmd in FEATURES and arg:
        launcher.browse("https://google.com", arg)
    elif cmd in FEATURES:
        answer = FEATURES[cmd][2](lang)
        if answer:
            return speech.put((answer, lang))
    elif cmd == "type":
        import pyautogui, pyperclip
        pyperclip.copy(arg)
        pyautogui.hotkey("ctrl", "v")
    elif cmd in OBS_KEYS:
        obs_hotkey(OBS_KEYS[cmd])
    elif cmd in MEDIA:
        pyautogui.press(MEDIA[cmd][0], presses=MEDIA[cmd][1])
        return
    elif cmd == "open rocket league":
        launcher.open_app("Rocket League", arg)
    elif cmd in OPEN:
        if OPEN[cmd].startswith("https"):
            launcher.browse(OPEN[cmd], arg)
        else:
            os.startfile(OPEN[cmd])
    elif cmd == "open obs":
        os.chdir(os.path.dirname(OBS))
        os.startfile(OBS)
    elif cmd == "screenshot":
        pyautogui.hotkey("win", "printscreen")
    elif cmd == "search":
        launcher.browse("https://www.google.com/search?q=" + quote_plus(arg))
    elif cmd == "time":
        return say("time", lang, datetime.now().strftime("%H:%M"))
    elif cmd == "timer":
        t = threading.Timer(arg * 60, say, ["timeup", lang])
        t.daemon = True
        t.start()
        return say("timer", lang, arg)
    elif cmd == "note":
        with open(NOTES, "a", encoding="utf-8") as f:
            f.write(arg + "\n")
    elif cmd == "read notes":
        if not os.path.exists(NOTES):
            return say("empty", lang)
        with open(NOTES, encoding="utf-8") as f:
            return speech.put((f.read(), settings["reply"] or lang))
    elif cmd == "exit":
        return messages.put(None)
    import winsound
    winsound.Beep(1200, 90)

def think(data):
    result = brain.ask(data, settings["reply"] or voice_lang(),
                       [c for c in COMMANDS if c not in ("yes", "no", "exit")],
                       f'When you speak Arabic use the {settings["dialect_ar"]} dialect. '
                       f'When you speak English use {settings["dialect_en"]} phrasing.')
    actions = result.get("actions") or []
    reply = result.get("reply") or ""
    lang = str(result.get("lang") or "en")[:2]
    if not reply and not actions:
        return
    messages.put("You: " + (result.get("heard") or ""))
    confirm = False
    for a in actions[:5]:
        kind, value = a.get("type"), str(a.get("value", ""))
        try:
            if kind == "open_app":
                launcher.open_app(value, a.get("source") or None)
            elif kind == "close_app":
                brain.close_app(value)
            elif kind == "open_url":
                brain.open_url(value, a.get("source") or None)
            elif kind == "note":
                with open(NOTES, "a", encoding="utf-8") as f:
                    f.write(value + "\n")
            elif kind == "timer":
                t = threading.Timer(float(value) * 60, say, ["timeup", lang])
                t.daemon = True
                t.start()
            elif kind == "command" and value in COMMANDS and value not in ("yes", "no", "exit"):
                if value in RISKY:
                    confirm = value
                else:
                    run(value, None, lang)
        except launcher.Choose:
            raise
        except Exception as e:
            messages.put(f"Error: {e}")
            reply = ""
            say("error", lang)
    if confirm:
        run(confirm, None, lang)  # asks you to say yes
    elif reply:
        speech.put((reply, settings["reply"] or voice_lang() or lang))

def worker():
    while True:
        cmd, arg, lang = commands.get()
        try:
            if cmd == "ai":
                thinking.set()
                think(arg)
            else:
                run(cmd, arg, lang)
        except launcher.Choose as asked:
            global choice
            choice = (asked, time.time() + 30, lang)
            say("which", lang, ", ".join(asked.options))
        except Exception as e:
            messages.put(f"Error: {e}")
            say("error", lang)
        finally:
            thinking.clear()

class Tap:
    """Passes mic audio through and remembers how loud it is."""
    def __init__(self, stream):
        self.stream = stream

    def read(self, size):
        global mic_level
        data = self.stream.read(size)
        samples = array("h", data)
        rms = (sum(x * x for x in samples) / max(len(samples), 1)) ** 0.5
        mic_level = min(1.0, rms / 3000)
        return data

    def __getattr__(self, name):
        return getattr(self.stream, name)

def listen():
    try:
        import speech_recognition as sr
        r = sr.Recognizer()
        r.non_speaking_duration = 0.3  # answer sooner after you stop talking
        pool = ThreadPoolExecutor(8)

        def recognize(audio, lang):
            try:
                return r.recognize_google(audio, language=dialect(lang)[0]
                                          if lang in settings_window.DIALECTS
                                          else settings_window.STT[lang])
            except sr.UnknownValueError:
                return ""

        with sr.Microphone(device_index=settings["mic_index"]) as mic:
            mic.stream = Tap(mic.stream)
            r.adjust_for_ambient_noise(mic, duration=1)
            messages.put("Mic on.")
            while True:
                level = settings_window.SENSITIVITY[settings["sensitivity"]]
                r.dynamic_energy_threshold = level is None
                if level:
                    r.energy_threshold = level
                r.pause_threshold = settings["pause"] / 10
                before = spoken
                try:
                    audio = r.listen(mic, timeout=2, phrase_time_limit=15)
                except sr.WaitTimeoutError:
                    continue
                # skip if the mic is off or it heard our own voice
                if not settings["mic"] or speaking.is_set() or spoken != before:
                    continue
                try:
                    heard = []
                    jobs = [pool.submit(recognize, audio, l) for l in settings["listen"]]
                    for job in as_completed(jobs):
                        heard.append(job.result())
                        if parse(heard[-1]) and (not settings["wake"] or
                                re.search(WAKE, heard[-1], re.I)):
                            break
                except sr.RequestError:
                    messages.put("No internet for speech.")
                    continue
                raw = any(heard)
                if settings["wake"]:
                    heard = [h if re.search(WAKE, h, re.I) else "" for h in heard]
                found = next(filter(None, map(parse, heard)), None)
                if found:
                    messages.put("You: " + next(h for h in heard if parse(h)))
                    commands.put(found)
                elif brain.has_key() and raw and (not settings["wake"] or any(heard)):
                    commands.put(("ai", audio.get_wav_data(convert_rate=16000), "en"))
                elif any(heard):
                    messages.put("Heard: " + " / ".join(h for h in heard if h))
    except Exception as e:
        messages.put(f"Mic problem: {e}")

def send(text):
    found = parse(text)
    messages.put("You: " + text)
    if found:
        commands.put(found)
    elif brain.has_key():
        commands.put(("ai", text, "en"))
    else:
        say("unknown", "en")

def current_look():
    """Which mood the circle is in, and how strong."""
    if speaking.is_set():
        if voice_wave and voice_wave[1]:
            i = int((time.time() - voice_wave[0]) * 30)
            return "speaking", voice_wave[1][i] if i < len(voice_wave[1]) else 0
        t = time.time()
        return "speaking", 0.25 + 0.25 * abs(math.sin(t * 7) * math.sin(t * 2.3))
    if thinking.is_set():
        return "thinking", 0
    if not settings["mic"]:
        return "muted", 0
    return ("listening", mic_level) if mic_level > 0.08 else ("idle", 0)

def animate():
    state, level = current_look()
    circle.draw(state, level)
    status.config(text={"idle": "Ready", "listening": "Listening", "muted": "Mic off",
                        "thinking": "Thinking", "speaking": "Speaking"}[state])
    root.after(33, animate)

def poll():
    while not messages.empty():
        msg = messages.get()
        if msg is None:
            return root.destroy()
        log.insert("end", msg + "\n")
        log.see("end")
        if msg.startswith("You: "):
            heard_line.config(text=msg[5:])
            reply_line.config(text="")
        elif msg.startswith("MySystem: "):
            reply_line.config(text=msg[10:][:220])
        elif msg != "Mic on.":
            reply_line.config(text=msg[:220])
    root.after(100, poll)

if __name__ == "__main__":
    BG, FG, DIM, BTN = orb.BG, "#eef4ff", "#7d89a8", "#141a2b"
    root = tk.Tk()
    root.title("MySystem")
    root.configure(bg=BG)
    root.minsize(400, 640)
    style = {"bg": BTN, "fg": FG, "activebackground": "#222b45", "bd": 0, "highlightthickness": 0,
             "activeforeground": FG, "font": ("Segoe UI", 10), "cursor": "hand2"}
    HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    try:
        root.iconbitmap(default=os.path.join(HERE, "mysystem.ico"))
    except tk.TclError:
        pass

    circle = orb.Orb(root)
    circle.pack(pady=(16, 0))
    status = tk.Label(root, bg=BG, fg=DIM, font=("Segoe UI", 10))
    status.pack()
    heard_line = tk.Label(root, bg=BG, fg=DIM, font=("Segoe UI", 11), wraplength=360)
    heard_line.pack(pady=(14, 4), padx=16)
    reply_line = tk.Label(root, bg=BG, fg=FG, font=("Segoe UI", 15), wraplength=360)
    reply_line.pack(padx=16)

    bottom = tk.Frame(root, bg=BG)
    bottom.pack(side="bottom", pady=14)
    more = tk.Frame(root, bg=BG)  # typing, history and quick choices

    reply = tk.StringVar(value="Same as me")
    voice = tk.StringVar(value="Male")
    mic_on, wake = tk.BooleanVar(value=True), tk.BooleanVar(value=False)

    def update(*_):
        settings.update(reply=REPLY_CHOICES[reply.get()], mic=mic_on.get(),
                        female=int(voice.get() == "Female"), wake=wake.get())

    bar = tk.Frame(more, bg=BG)
    bar.pack()
    for label, var, options in (("Reply", reply, list(REPLY_CHOICES)),
                                ("Voice", voice, ["Male", "Female"])):
        tk.Label(bar, text=label, bg=BG, fg=DIM).pack(side="left")
        menu = tk.OptionMenu(bar, var, *options, command=update)
        menu.config(**style)
        menu.pack(side="left", padx=4)
    tk.Checkbutton(more, text="Need 'Jarvis' first", variable=wake, command=update,
                   bg=BG, fg=DIM, selectcolor=BTN, activebackground=BG).pack()
    log = tk.Text(more, height=6, width=44, wrap="word", bg=BTN, fg=DIM, bd=0)
    log.pack(padx=12, pady=6)
    entry = tk.Entry(more, bg=BTN, fg=FG, insertbackground=FG, bd=6, relief="flat")
    entry.pack(padx=12, fill="x")
    entry.bind("<Return>", lambda e: (send(entry.get()), entry.delete(0, "end")))

    def toggle_mic():
        mic_on.set(not mic_on.get())
        update()
        mic_button.config(text="Mute mic" if mic_on.get() else "Unmute mic")

    def toggle_more():
        if more.winfo_ismapped():
            more.pack_forget()
            circle.pack_configure(pady=(16, 0))
            root.geometry("400x640")
        else:
            more.pack(side="bottom")
            root.geometry("400x900")

    def test_voice():
        lang = voice_lang() or "en"
        say("online", lang if lang in LANGS else "en")

    mic_button = tk.Button(bottom, text="Mute mic", width=11, command=toggle_mic, **style)
    for button in (mic_button,
                   tk.Button(bottom, text="Type", width=11, command=toggle_more, **style),
                   tk.Button(bottom, text="Settings", width=11, **style,
                             command=lambda: settings_window.open_window(root, settings, test_voice))):
        button.pack(side="left", padx=5, ipady=5)

    for target in (worker, speaker, listen):
        threading.Thread(target=target, daemon=True).start()
    say("online", "en")
    poll()
    animate()
    root.mainloop()
