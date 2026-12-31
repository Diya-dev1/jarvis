"""MySystem v7. Keep settings_window.py, Keep brain.py, features.py, Keep mysystem.png and mysystem.ico in the same folder."""
import asyncio, ctypes, hashlib, os, queue, re, sys, tempfile, threading, time, webbrowser
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from urllib.parse import quote_plus

import brain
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

def parse(text):
    """Return (command, argument, language) or None."""
    text = re.sub(WAKE, "", text, flags=re.I).strip(" .,!?。、؟،")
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
pending = None  # (command, deadline)

def voice_lang():
    return settings["voice"].split("-")[0] or None

def dialect(lang):
    return settings_window.DIALECTS[lang][settings["dialect_" + lang]]

def say(key, lang, *args):
    wanted = settings["reply"] or voice_lang()
    lang = wanted if wanted in LANGS else lang if wanted is None else "en"
    speech.put((TEXT[key].split("|")[LANGS.index(lang)].format(*args), lang))

def speaker():
    global spoken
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
            name = hashlib.md5((voice + rate + pitch + text).encode()).hexdigest()
            path = os.path.join(tempfile.gettempdir(), f"mysystem_{name}.mp3")
            if not os.path.exists(path):
                asyncio.run(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path + ".part"))
                os.replace(path + ".part", path)
            mci(f'open "{path}" type mpegvideo alias v', None, 0, 0)
            mci("play v wait", None, 0, 0)
            mci("close v", None, 0, 0)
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
    global pending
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
    elif cmd in OPEN:
        os.startfile(OPEN[cmd])
    elif cmd == "open obs":
        os.chdir(os.path.dirname(OBS))
        os.startfile(OBS)
    elif cmd == "screenshot":
        pyautogui.hotkey("win", "printscreen")
    elif cmd == "search":
        webbrowser.open("https://www.google.com/search?q=" + quote_plus(arg))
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
                brain.open_app(value)
            elif kind == "close_app":
                brain.close_app(value)
            elif kind == "open_url":
                brain.open_url(value)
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
                think(arg)
            else:
                run(cmd, arg, lang)
        except Exception as e:
            messages.put(f"Error: {e}")
            say("error", lang)

def listen():
    try:
        import speech_recognition as sr
        r = sr.Recognizer()
        r.non_speaking_duration = 0.3
        r.pause_threshold = 0.4  # answer sooner after you stop talking
        pool = ThreadPoolExecutor(8)

        def recognize(audio, lang):
            try:
                return r.recognize_google(audio, language=dialect(lang)[0]
                                          if lang in settings_window.DIALECTS
                                          else settings_window.STT[lang])
            except sr.UnknownValueError:
                return ""

        with sr.Microphone(device_index=settings["mic_index"]) as mic:
            r.adjust_for_ambient_noise(mic, duration=1)
            messages.put("Mic on.")
            while True:
                level = settings_window.SENSITIVITY[settings["sensitivity"]]
                r.dynamic_energy_threshold = level is None
                if level:
                    r.energy_threshold = level
                before = spoken
                try:
                    audio = r.listen(mic, timeout=2, phrase_time_limit=5)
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

def poll():
    while not messages.empty():
        msg = messages.get()
        if msg is None:
            return root.destroy()
        log.insert("end", msg + "\n")
        log.see("end")
    root.after(100, poll)

if __name__ == "__main__":
    BG, FG, BTN = "#0d1117", "#58d6ff", "#161b22"
    root = tk.Tk()
    root.title("MySystem")
    root.configure(bg=BG)
    style = {"bg": BTN, "fg": FG, "font": ("Segoe UI", 10)}
    HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    try:
        root.iconbitmap(default=os.path.join(HERE, "mysystem.ico"))
        logo = tk.PhotoImage(file=os.path.join(HERE, "mysystem.png")).subsample(7)
        tk.Label(root, image=logo, bg=BG).pack(pady=(6, 0))
    except tk.TclError:
        pass
    bar = tk.Frame(root, bg=BG)
    bar.pack(pady=6)
    reply = tk.StringVar(value="Same as me")
    voice = tk.StringVar(value="Male")
    mic_on, wake = tk.BooleanVar(value=True), tk.BooleanVar(value=False)

    def update(*_):
        settings.update(reply=REPLY_CHOICES[reply.get()], mic=mic_on.get(),
                        female=int(voice.get() == "Female"), wake=wake.get())

    for label, var, options in (("Reply", reply, list(REPLY_CHOICES)),
                                ("Voice", voice, ["Male", "Female"])):
        tk.Label(bar, text=label, bg=BG, fg=FG).pack(side="left")
        menu = tk.OptionMenu(bar, var, *options, command=update)
        menu.config(**style)
        menu.pack(side="left", padx=4)
    checks = tk.Frame(root, bg=BG)
    checks.pack()
    for label, var in (("Mic", mic_on), ("Need 'Jarvis' first", wake)):
        tk.Checkbutton(checks, text=label, variable=var, command=update, bg=BG,
                       fg=FG, selectcolor=BTN).pack(side="left", padx=6)
    def test_voice():
        lang = voice_lang() or "en"
        say("online", lang if lang in LANGS else "en")

    tk.Button(root, text="Settings (mic, voice, languages)", **style,
              command=lambda: settings_window.open_window(root, settings, test_voice)
              ).pack(pady=4)
    log = tk.Text(root, height=14, width=46, wrap="word", bg=BG, fg=FG)
    log.pack(padx=8, pady=6, fill="both", expand=True)
    entry = tk.Entry(root, insertbackground=FG, **style)
    entry.pack(padx=8, pady=(0, 8), fill="x")
    entry.bind("<Return>", lambda e: (send(entry.get()), entry.delete(0, "end")))
    for target in (worker, speaker, listen):
        threading.Thread(target=target, daemon=True).start()
    say("online", "en")
    poll()
    root.mainloop()
