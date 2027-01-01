"""MySystem v41. Keep ui.py, offline_voice.py, wakeword.py, hearing.py, files.py, memory.py, globe.py, live3d.py, camera.py, agent.py, face.py, bot.py, live3d.js, live3d.html, model3d.py, blocks.py, char_*.png, anime_girl.py, anime.py, robot.py, assistant.py, Keep orb.py, human_voice.py, launcher.py, extras.py, Keep settings_window.py, Keep brain.py, features.py, Keep mysystem.png and mysystem.ico in the same folder."""
import asyncio, ctypes, difflib, hashlib, math, os, queue, re, sys, tempfile, threading, time, webbrowser
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from array import array
import subprocess, urllib.request
from datetime import datetime
from urllib.parse import quote_plus

import assistant
try:  # optional helpers: never stop Jarvis from starting
    import agent, camera
except ImportError:
    agent = camera = None
import brain
import offline_voice
import wakeword
import hearing
import files
import memory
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
    "hi": ("hi-IN-MadhurNeural", "hi-IN-SwaraNeural"),
    "ur": ("ur-PK-AsadNeural", "ur-PK-UzmaNeural"),
    "fr": ("fr-FR-HenriNeural", "fr-FR-DeniseNeural"),
    "es": ("es-ES-AlvaroNeural", "es-ES-ElviraNeural"),
    "tr": ("tr-TR-AhmetNeural", "tr-TR-EmelNeural"),
    "ko": ("ko-KR-InJoonNeural", "ko-KR-SunHiNeural"),
}
REPLY_CHOICES = {"Same as me": None,
                 **{name: code for code, name in settings_window.NAMES.items()}}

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
 "wave": "wave;say hi|لوح;لوح لي|手を振って|punga mkono",
 "dance": "dance|ارقص|踊って|cheza ngoma",
 "cheer": "cheer;cheer me up|شجعني|応援して|nishangilie",
 "nod": "nod|هز راسك|うなずいて|tikisa kichwa",
 "yes": "yes|نعم;ايه|はい|ndiyo",
 "no": "no|لا|いいえ|hapana",
 "read notes": "read notes|اقرا الملاحظات|メモを読んで|soma maelezo",
 "look screen": "look at my screen;look at the screen;what's on my screen;what is on my screen;check my screen;what am i looking at|شوف الشاشه;شوف شاشتي;شو في الشاشه;وش في الشاشه;وش اللي في الشاشه|画面を見て|angalia skrini",
 "stop talking": "stop talking;be quiet;quiet;shut up|اسكت;خلاص اسكت;وقف الكلام|静かに|nyamaza",
 "local brain": "switch to your local brain;switch to local brain;use your local brain;use local brain;local brain;go offline|استخدم العقل المحلي;شغل العقل المحلي;حول للعقل المحلي;العقل المحلي|ローカル脳に切り替えて|tumia ubongo wa ndani",
 "cloud brain": "switch to your cloud brain;switch to cloud brain;use gemini;switch to gemini;cloud brain;go online|استخدم جيميني;حول لجيميني;العقل السحابي;استخدم العقل السحابي|クラウド脳に切り替えて|tumia gemini",
 "eyes": "what am i holding;what is in my hand;what's in my hand;look at me;open your eyes;eyes open;use the camera;look at this|وش ماسك;شو ماسك;وش في يدي;شو في يدي;شوفني;افتح عيونك;شوف هذا;شغل الكاميرا|何を持ってる|ninashika nini",
 "list brains": "what brains do you have;list your brains;which models do you have|وش العقول اللي عندك;وش الموديلات اللي عندك|どの脳がある|una akili gani",
 "exit": "exit;goodbye|مع السلامه|さようなら|kwaheri",
}
PREFIX = {  # commands followed by free text
 "add task": assistant.PREFIXES,
 "type": ["type ", "اكتب "],
    "search": ["search ", "ابحث عن ", "検索", "tafuta "],
 "note": ["note ", "ملاحظه ", "ملاحظة ", "メモして", "andika "],
 "brain to": ["switch your brain to ", "switch brain to ", "change your brain to ",
              "use model ", "حول عقلك الى ", "حول عقلك ل", "غير عقلك الى ", "غير عقلك ل"],
 "research": ["research ", "do research on ", "do a research on ", "make a report on ",
              "سو بحث عن ", "ابحث بعمق عن ", "سوي بحث عن ", "اعمل بحث عن "],
 "draft email": ["draft an email ", "draft email ", "write an email ", "write email ",
                 "اكتب ايميل ", "سو ايميل ", "اكتب رساله ايميل "],
 "take over": ["take over my screen and ", "take over the screen and ", "take over and ",
               "take control and ", "control my pc and ", "تحكم بجهازي و", "تحكم بالجهاز و",
               "تحكم بالشاشه و"],
 "find file": ["find file ", "find my file ", "where is my file ", "ابحث عن ملف ", "دور ملف ",
               "وين ملف ", "ファイルを探して", "tafuta faili "],
}
PREFIX = {"draft email": PREFIX.pop("draft email"), "research": PREFIX.pop("research"),
          "find file": PREFIX.pop("find file"), **PREFIX}  # before "type" and "search"
TEXT = {
 "online": "MySystem ready.|النظام جاهز.|システム準備完了。|Mfumo uko tayari.",
 "done": "Done.|تم.|完了しました。|Imekamilika.",
 "confirm": "Are you sure? Say yes.|متأكد؟ قل نعم.|よろしいですか？はい、と言ってください。|Una uhakika? Sema ndiyo.",
 "takeover ask": "I'll take the wheel for: {}. I'll never pay, send or type passwords. Say yes to start, or stop any time.|بتحكم بالجهاز عشان: {}. ما بدفع ولا برسل ولا بكتب كلمات سر. قل نعم عشان أبدأ، وقل وقف بأي وقت.|{} のために操作します。はいと言ってください。|Nitadhibiti kompyuta kwa: {}. Sema ndiyo.",
 "no camera": "I can't see, sir. {}|ما أقدر أشوف. {}|見えません。{}|Siwezi kuona. {}",
 "brain missing": "I don't have {} yet, sir. Open a terminal and run: ollama pull {}.|ما عندي {} للحين. افتح الطرفية واكتب: ollama pull {}.|{}はまだありません。ollama pull {} を実行してください。|Sina {} bado. Endesha: ollama pull {}.",
 "research start": "On it, sir. Researching {} in the background. I'll tell you when the report is ready.|تمام، أبحث عن {} بالخلفية وبقولك لما يجهز التقرير.|{}を調べています。|Natafiti {}.",
 "research done": "Your report on {} is ready, sir. It's open on your screen and saved in your projects folder.|تقرير {} جاهز، فتحته لك وحفظته في مجلد المشاريع.|{}のレポートができました。|Ripoti ya {} iko tayari.",
 "email ready": "Your email draft is open, sir. Check it and press send yourself when you're happy.|فتحت لك مسودة الإيميل، راجعها واضغط إرسال بنفسك.|メールの下書きを開きました。|Rasimu ya barua pepe iko wazi.",
 "cancel": "Cancelled.|تم الإلغاء.|キャンセルしました。|Imeghairiwa.",
 "unknown": "I don't know that one yet.|ما أعرف هذا الأمر.|そのコマンドは分かりません。|Sijui amri hiyo.",
 "time": "The time is {}.|الساعة {}.|今は{}です。|Sasa ni saa {}.",
 "timer": "Timer set: {} minutes.|المؤقت {} دقيقة.|{}分のタイマーを設定しました。|Kipima muda: dakika {}.",
 "timeup": "Time is up.|خلص الوقت.|時間です。|Muda umekwisha.",
 "empty": "No notes.|ما فيه ملاحظات.|メモはありません。|Hakuna maelezo.",
 "which": "Which one: {}?|أي واحد: {}؟|どれですか：{}？|Ipi: {}?",
 "error": "That did not work.|ما ضبط الأمر.|失敗しました。|Imeshindikana.",
 "local on": "Local brain online, sir. {} running right here on your PC. No internet, no bills.|العقل المحلي شغال. {} يشتغل على جهازك بدون إنترنت وببلاش.|ローカル脳に切り替えました。{}がこのPCで動いています。|Ubongo wa ndani uko tayari: {}.",
 "local off": "Local brain is not ready. Install Ollama from ollama dot com, then download {}.|العقل المحلي مو جاهز. نزل برنامج أولاما، وبعدها نزل {}.|ローカル脳の準備ができていません。Ollamaを入れて{}をダウンロードしてください。|Ubongo wa ndani haujawa tayari. Sakinisha Ollama na {}.",
 "cloud on": "Back on the cloud brain, sir. Gemini at your service.|رجعنا للعقل السحابي، جيميني جاهز.|クラウド脳に戻りました。|Nimerudi kwa Gemini.",
 "found": "I found {} matches. The best one is open in File Explorer.|لقيت {} نتايج، وفتحت لك أقربها في مستكشف الملفات.|{}件見つかりました。一番近いものを表示しました。|Nimepata {}. Nimefungua bora zaidi.",
 "not found": "I couldn't find that file.|ما لقيت الملف.|ファイルが見つかりません。|Sikupata faili hiyo.",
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

def names():
    """What you call the assistant, set in Settings."""
    found = [n.strip() for n in re.split("[,،]", settings["name"]) if n.strip()]
    return found or ["Jarvis"]

def strip_name(text):
    """(was it called, the rest of the sentence). Small mishearings still count."""
    words = text.split()
    for name in names():
        if re.search("[\u3040-\u30ff\u4e00-\u9fff]", name) and name in text:
            return True, text.replace(name, "", 1).strip(" .,!?。、؟،")
        size = len(name.split())
        for i in range(len(words) - size + 1):
            heard = norm("".join(words[i:i + size]))
            if difflib.SequenceMatcher(None, heard, norm(name)).ratio() >= 0.8:
                rest = " ".join(words[:i] + words[i + size:])
                return True, rest.strip(" .,!?。、؟،")
    return False, text

CHIME = os.path.join(tempfile.gettempdir(), "mysystem_chime2.wav")

def make_chime():
    """A soft two-note 'I'm listening' sound, like a real assistant (made once)."""
    import wave
    rate, frames = 44100, array("h")
    for freq, length in ((988, 0.09), (1480, 0.16)):
        n = int(rate * length)
        for i in range(n):
            t = i / rate
            fade = min(1.0, i / 300) * (1 - i / n) ** 1.5
            tone = math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)
            frames.append(int(9000 * fade * tone))
    with wave.open(CHIME, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames.tobytes())

def chime():
    try:
        import winsound
        if not os.path.exists(CHIME):
            make_chime()
        winsound.PlaySound(CHIME, winsound.SND_FILENAME | winsound.SND_ASYNC)
    except (ImportError, RuntimeError, OSError):
        pass

interrupt = threading.Event()
STOP_WORDS = {norm(w) for w in ("stop", "stop talking", "stop it", "enough", "quiet", "be quiet",
              "shut up", "ok stop", "okay stop", "wait", "اسكت", "خلاص", "بس", "وقف", "يكفي",
              "كفايه", "خلاص بس", "اسكت شوي")}

turn = 0
clock = {}  # when you stopped talking, when it understood, when it had an answer

def show_speed():
    """One honest line per answer: how long you waited, and for what."""
    if "stop" not in clock or "words" not in clock:
        return
    now = time.time()
    got = clock.get("heard", clock["stop"])
    messages.put(f"Speed: {now - clock['stop']:.1f}s (hearing {got - clock['stop']:.1f}, "
                 f"thinking {clock['words'] - got:.1f}, voice {now - clock['words']:.1f})")
    clock.clear()

def hush():
    """Stops talking right away, like interrupting a person."""
    global turn
    turn += 1  # sentences still being written for the old answer are dropped
    made.clear()
    if agent:
        agent.stop_now = True
    while not speech.empty():
        try:
            speech.get_nowait()
        except queue.Empty:
            break
    if speaking.is_set() or preparing.is_set():
        interrupt.set()

def wake_up():
    """Called by name, or by clicking the robot."""
    global called_at, awake_until
    hush()
    called_at, awake_until = time.time(), time.time() + 10
    threading.Thread(target=chime, daemon=True).start()
    messages.put("👂 Listening... (I heard my name)")

def source_in(text):
    for name, words in SOURCES.items():
        found = re.search(rf"(?:(?:from|on|in|with|من|في|على|ب)\s*)?(?:{words})", text, re.I)
        if found:
            return name, (text[:found.start()] + text[found.end():]).strip()
    return None, text

def parse(text):
    """Return (command, argument, language) or None."""
    text = strip_name(text)[1].strip(" .,!?。、؟،")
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
    for name in memory.data["routines"]:  # say a routine's name to run it
        if norm(text) in (norm(name), norm("run " + name), norm("start " + name),
                          norm("شغل " + name), norm("روتين " + name)):
            return "routine", name, "ar" if re.search("[\u0600-\u06ff]", text) else "en"
    for cmd, prefixes in PREFIX.items():
        for i, p in enumerate(prefixes):
            if text.lower().startswith(p):
                lang = (LANGS[min(i, 3)] if cmd == "search" else ["en", "ar", "ar"][i]
                        if cmd == "add task" else ["en", "en", "en", "ar", "ar", "ar", "ja",
                                                    "sw"][i] if cmd == "find file"
                        else ["en", "en", "en", "en", "ar", "ar", "ar", "ar"][i]
                        if cmd in ("brain to", "take over")
                        else ["en", "en", "en", "en", "ar", "ar", "ar", "ar"][i] if cmd == "research"
                        else ["en", "en", "en", "en", "ar", "ar", "ar"][i] if cmd == "draft email"
                        else ["en", "ar", "ar", "ja", "sw"][i])
                return cmd, text[len(p):].strip(), lang

settings = {"reply": None, "female": 0, "wake": False, "mic": True,
            **settings_window.load()}
commands, messages, speech = queue.Queue(), queue.Queue(), queue.Queue()
speaking = threading.Event()
spoken = 0
thinking = threading.Event()
mic_level = 0.0
mic_peak = 0.0  # loudest moment of the current sentence
heard_audio = queue.Queue()
preparing = threading.Event()
voice_wave = None  # (start time, loudness list) while a natural voice plays
pending = None  # (command, deadline)
pending_task = ""  # what to do on screen after you say yes
called_at = awake_until = 0.0
emotion = ("neutral", 0.0)  # how the character feels about the last reply
action = ("", 0.0)  # current character movement

def voice_lang():
    return settings["voice"].split("-")[0] or None

LANGUAGE_NAMES = {"ar": "Arabic", "en": "English", "fr": "French", "es": "Spanish",
                  "ur": "Urdu", "sw": "Swahili", "ja": "Japanese", "hi": "Hindi",
                  "tr": "Turkish", "ko": "Korean"}

def dialect(lang):
    return settings_window.DIALECTS[lang][settings["dialect_" + lang]]

def say(key, lang, *args):
    wanted = settings["reply"] or voice_lang()
    lang = wanted if wanted in LANGS else lang if wanted is None else "en"
    lang = lang if lang in LANGS else "en"
    speech.put((TEXT[key].split("|")[LANGS.index(lang)].format(*args), lang))

def natural(text, lang):
    style = "warm, relaxed, like a friend chatting, natural pauses, not an announcer"
    if lang == "ar":
        style += ", pronounce every Arabic word clearly and do not rush"
    if lang in settings_window.DIALECTS:
        style += f', {settings["dialect_" + lang]} {LANGUAGE_NAMES.get(lang, lang)} accent'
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

def speakable(text):
    """Only letters, numbers and punctuation: emojis and symbols make the online voice fail."""
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF*_#`~<>|\[\]{}]", " ", text)
    return re.sub(r"\s+", " ", text).strip() or "..."

def microsoft_voice(edge_tts, text, voice, lang, rate, pitch):
    """Online Microsoft voice; if the service refuses, the plain voice; then the
    voice built into Windows, which needs no internet."""
    text = speakable(text)
    default = VOICES.get(lang, VOICES["en"])[settings["female"]]
    for name, r, p in ((voice, rate, pitch), (default, "+0%", "+0Hz")):
        key = hashlib.md5((name + r + p + text).encode()).hexdigest()
        path = os.path.join(tempfile.gettempdir(), f"mysystem_{key}.mp3")
        if os.path.exists(path):
            return path
        try:
            asyncio.run(edge_tts.Communicate(text, name, rate=r, pitch=p).save(path + ".part"))
            os.replace(path + ".part", path)
            return path
        except Exception as e:
            problem = str(e)
    if offline_voice.ready() and offline_voice.has(lang):
        try:
            messages.put("Voice: offline Piper voice (online voice failed)")
            return offline_voice.speak(text, lang)
        except Exception:
            pass
    messages.put("Voice: Windows voice (online voice failed: " + problem[:80] +
                 "). Fix: open cmd and run  py -3.13 -m pip install -U edge-tts")
    import pyttsx3
    path = os.path.join(tempfile.gettempdir(), "mysystem_windows_voice.wav")
    engine = pyttsx3.init()
    engine.setProperty("rate", 175 + settings["speed"])
    engine.save_to_file(text, path)
    engine.runAndWait()
    return path

def make_voice(text, lang):
    """Turns one sentence into a sound file: (path, loudness levels or None)."""
    import edge_tts
    voice = VOICES.get(lang, VOICES["en"])[settings["female"]]
    if lang in settings_window.DIALECTS:
        voice = dialect(lang)[1 + settings["female"]]
    if voice_lang() == lang:
        voice = settings["voice"]
    rate, pitch = f'{settings["speed"]:+d}%', f'{settings["pitch"]:+d}Hz'
    path, levels = None, None
    if settings.get("voice_engine") == "Offline" and offline_voice.has(lang) \
            and offline_voice.ready():
        try:
            path = offline_voice.speak(speakable(text), lang)
        except Exception as e:
            messages.put(f"Offline voice problem: {e}")
    if not path and settings["human"] and not settings["voice"] \
            and settings.get("voice_engine") != "Offline":
        path, levels = natural(text, lang)
        if not path:
            messages.put("Voice: Microsoft (" + human_voice.problem + ")")
    if not path:
        path = microsoft_voice(edge_tts, text, voice, lang, rate, pitch)
    return path, levels

made = {}  # sentence -> future, so the next sentence is ready before this one ends
maker = ThreadPoolExecutor(max_workers=1)

def voice_for(text, lang):
    job = made.pop((text, lang), None) or maker.submit(make_voice, text, lang)
    return job.result()

def prepare_next():
    with speech.mutex:
        upcoming = list(speech.queue)[:1]
    for text, lang in upcoming:
        if (text, lang) not in made:
            made[(text, lang)] = maker.submit(make_voice, text, lang)

def talk(reply, lang):
    """Long answers are spoken sentence by sentence: the first one starts right away."""
    parts = [x.strip() for x in re.split(r"(?<=[.!?؟。])\s+", reply.strip()) if x.strip()]
    chunks = []
    for part in parts:
        if chunks and (len(chunks[-1]) < 40 or len(chunks) > 1 and len(chunks[-1]) + len(part) < 160):
            chunks[-1] += " " + part
        else:
            chunks.append(part)
    for chunk in chunks or [reply]:
        speech.put((chunk, lang))

def speaker():
    global spoken, voice_wave
    import edge_tts
    mci = ctypes.windll.winmm.mciSendStringW
    while True:
        text, lang = speech.get()
        preparing.set()
        try:
            path, levels = voice_for(text, lang)
            prepare_next()
            messages.put("MySystem: " + text)
            preparing.clear()
            speaking.set()
            spoken += 1
            voice_wave = (time.time(), levels)
            interrupt.clear()
            kind = "waveaudio" if path.endswith(".wav") else "mpegvideo"
            mci(f'open "{path}" type {kind} alias v', None, 0, 0)
            mci("play v", None, 0, 0)
            show_speed()
            state = ctypes.create_unicode_buffer(32)
            while not interrupt.is_set():
                time.sleep(0.05)
                mci("status v mode", state, 32, 0)
                if state.value != "playing":
                    break
            mci("stop v", None, 0, 0)
            mci("close v", None, 0, 0)
            if interrupt.is_set():
                messages.put("(stopped)")
                interrupt.clear()
            voice_wave = None
        except Exception as e:
            messages.put(f"Voice problem: {e}")
        preparing.clear()
        speaking.clear()

def obs_hotkey(key):
    import pyautogui
    keys = ("ctrl", "alt", key)
    for k in keys:
        pyautogui.keyDown(k)
    time.sleep(0.15)
    for k in reversed(keys):
        pyautogui.keyUp(k)

def move(name):
    """Make the character wave, dance, cheer or nod."""
    global action
    action = (name, time.time())

def run(cmd, arg, lang):
    global pending, choice, pending_task
    if cmd in ("wave", "dance", "cheer", "nod"):
        return move(cmd)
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
        if waiting[0] == "take over":
            return threading.Thread(target=take_over, args=(pending_task, lang), daemon=True).start()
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
    elif cmd == "add task":
        assistant.add(arg)
    elif cmd == "note":
        with open(NOTES, "a", encoding="utf-8") as f:
            f.write(arg + "\n")
    elif cmd == "read notes":
        if not os.path.exists(NOTES):
            return say("empty", lang)
        with open(NOTES, encoding="utf-8") as f:
            return speech.put((f.read(), settings["reply"] or lang))
    elif cmd == "local brain":
        model = settings.get("local_model") or "qwen3.5:9b"
        found = brain.local_models()
        if found is None or not any(m.split(":")[0] == model.split(":")[0] for m in found):
            messages.put(f"Local brain not ready: install Ollama (ollama.com), then run: ollama pull {model}")
            return say("local off", lang, model)
        settings["brain"] = "Local"
        settings_window.write(settings)
        messages.put(f"Brain: {model} (local)")
        return say("local on", lang, model.replace(":", " "))
    elif cmd == "brain to":
        return switch_brain(arg or "", lang)
    elif cmd == "list brains":
        found = brain.local_models() or []
        messages.put("Brains: Gemini (cloud)" + "".join(", " + m for m in found))
        return speech.put(("Gemini in the cloud" + (", and on your PC: " + ", ".join(
            m.replace(":", " ") for m in found) if found else ". No local models yet."), "en"))
    elif cmd == "eyes":
        return look_camera(lang)
    elif cmd == "research":
        if not arg or not brain.has_key():
            return
        say("research start", lang, arg)
        return threading.Thread(target=do_research, args=(arg, lang), daemon=True).start()
    elif cmd == "draft email":
        if not arg or not brain.has_key():
            return
        return threading.Thread(target=do_email, args=(arg, lang), daemon=True).start()
    elif cmd == "take over":
        if not arg:
            return
        pending_task, pending = arg, ("take over", time.time() + 25)
        return say("takeover ask", lang, arg)
    elif cmd == "cloud brain":
        settings["brain"] = "Gemini"
        settings_window.write(settings)
        messages.put("Brain: Gemini (cloud)")
        return say("cloud on", lang)
    elif cmd == "find file":
        found = files.find(arg or "")
        if not found:
            return say("not found", lang)
        for path in found:
            messages.put("File: " + path)
        files.show(found[0])
        return say("found", lang, len(found))
    elif cmd == "routine":
        return run_routine(arg or "")
    elif cmd == "stop talking":
        return hush()
    elif cmd == "look screen":
        thinking.set()
        question = {"ar": "شوف شاشتي وقل لي باختصار وش تشوف وأي شي يفيدني."}.get(
            lang, "Look at my screen and tell me briefly what you see and anything useful.")
        return think(question, screen_picture())
    elif cmd == "exit":
        return messages.put(None)
    import winsound
    winsound.Beep(1200, 90)

def switch_brain(name, lang):
    """'switch your brain to qwen 4' -> the matching Ollama model, or Gemini."""
    for ar, en in (("كوين", "qwen"), ("جيميني", "gemini"), ("جوجل", "gemini"), ("لاما", "llama"),
                   ("جيما", "gemma"), ("ديب سيك", "deepseek"), ("اربعه", "4"), ("اربعة", "4"),
                   ("ثلاثه", "3"), ("ثلاثة", "3"), ("three", "3"), ("four", "4"), ("for", "4")):
        name = name.replace(ar, en)
    wanted = re.sub(r"[^a-z0-9.]", "", name.lower().replace("point", "."))
    if not wanted:
        return
    if any(w in wanted for w in ("gemini", "cloud", "google")):
        return run("cloud brain", None, lang)
    found = brain.local_models()
    if found is None:
        messages.put("Ollama is not running. Install it from ollama.com and open it.")
        return say("local off", lang, name)
    match = [m for m in found if wanted in re.sub(r"[^a-z0-9.]", "", m.lower())]
    if not match:
        messages.put(f"Model not installed. Run in a terminal: ollama pull {wanted}")
        return say("brain missing", lang, name, wanted)
    model = sorted(match, key=len)[0]
    settings["brain"], settings["local_model"] = "Local", model
    settings_window.write(settings)
    messages.put(f"Brain: {model} (local)")
    return say("local on", lang, model.replace(":", " "))

def look_camera(lang, question=None):
    if not camera or not camera.ready():
        messages.put("Camera needs one add-on. Run: py -3.13 -m pip install opencv-python")
        return say("no camera", lang, "Install opencv-python first, then ask again."
                   if lang != "ar" else "نزل opencv-python أول.")
    thinking.set()
    try:
        picture = camera.snapshot(int(settings.get("camera", 0)))
    except Exception as e:
        thinking.clear()
        messages.put(f"Camera: {e}")
        return say("no camera", lang, "No camera found." if lang != "ar" else "ما لقيت كاميرا.")
    messages.put("Eyes: took one camera picture (not saved).")
    question = question or {"ar": "هذي صورة من الكاميرا الحين. جاوب عن اللي أسأل عنه أو قل لي باختصار وش تشوف وأنا وش ماسك."}.get(
        lang, "This is a photo from my webcam right now. Tell me briefly what you see, especially what I'm holding.")
    return think(question, picture)

def do_research(topic, lang):
    """Like the video's research workflow: web research saved as a report file."""
    try:
        report = brain.research(topic, settings["reply"] or (None if lang == "en" else LANGUAGE_NAMES.get(lang)))
        stamp = datetime.now().strftime("%Y-%m-%d %H-%M")
        path = memory.write(f"Research - {topic[:40]} - {stamp}", f"# {topic}\n\n{report}\n")
        messages.put("Report saved: " + path)
        os.startfile(path) if hasattr(os, "startfile") else None
        say("research done", lang, topic)
    except Exception as e:
        messages.put(f"Research failed: {e}")
        speech.put(("Sorry sir, the research didn't work this time.", lang))

def do_email(request, lang):
    """Writes an email and opens it in your mail app as a draft. It never sends by itself."""
    try:
        mail = brain.email_draft(request, None if lang == "en" else LANGUAGE_NAMES.get(lang),
                                 settings.get("user", ""))
        link = ("mailto:" + quote_plus(mail["to"]).replace("%40", "@") + "?subject="
                + quote_plus(mail["subject"]).replace("+", "%20") + "&body="
                + quote_plus(mail["body"]).replace("+", "%20"))
        memory.write("Email - " + (mail["subject"] or "draft")[:40],
                     f"To: {mail['to']}\nSubject: {mail['subject']}\n\n{mail['body']}\n")
        messages.put(f"Email draft: {mail['subject']} (opened in your mail app, not sent)")
        webbrowser.open(link)
        say("email ready", lang)
    except Exception as e:
        messages.put(f"Email draft failed: {e}")
        speech.put(("Sorry sir, I couldn't write that email.", lang))

def take_over(task, lang):
    """The screen takeover from the video: look, click, look again, until done."""
    local = settings.get("brain") == "Local" and settings.get("local_model")
    messages.put(f"Taking over the screen: {task}  (say stop, or move the mouse to a corner)")
    move("nod")
    def step(system, text, image):
        return brain.step_json(system, text, image, local if local else None)
    def talk(words):
        speech.put((words, lang))
    try:
        agent.run(task, step, talk, messages.put)
    except Exception as e:
        messages.put(f"Screen takeover stopped: {e}")
        talk("I hit a snag and stopped, sir.")
    messages.put("Screen takeover finished. You have the wheel.")

SCREEN = re.compile(r"\bscreen\b|on my monitor|what am i looking at|شاشه|شاشة|شاشتي", re.I)

def screen_picture():
    """What is on the main screen now, as a small JPEG for the brain."""
    import io
    from PIL import ImageGrab
    picture = ImageGrab.grab()
    picture.thumbnail((1400, 1400))
    out = io.BytesIO()
    picture.convert("RGB").save(out, "JPEG", quality=70)
    return out.getvalue()

def run_routine(name):
    """Runs the steps of a saved routine, one after another."""
    steps = memory.data["routines"].get(name.strip().lower())
    if not steps:
        return messages.put(f"No routine called {name}.")
    messages.put(f"Routine: {name} ({len(steps)} steps)")
    for step in steps:
        found = parse(step)
        if found:
            run(*found)
        elif step.lower().startswith(("open ", "افتح ")):
            launcher.open_app(step.split(" ", 1)[1])
        elif ai_ready():
            commands.put(("ai", step, "en"))
        time.sleep(0.6)

def scheduler():
    """Says reminders and runs routines at the times you set."""
    while True:
        now = datetime.now()
        today, clock = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
        changed = False
        for item in list(memory.data["schedules"]):
            if item.get("time") == clock and item.get("last") != today:
                item["last"], changed = today, True
                what = item.get("what", "")
                if what.lower().startswith("routine:"):
                    commands.put(("routine", what.split(":", 1)[1].strip(), "en"))
                else:
                    speech.put((what, settings["reply"] or voice_lang() or "en"))
                    messages.put("Reminder: " + what)
                if item.get("repeat") != "daily":
                    memory.data["schedules"].remove(item)
        if changed:
            memory.save()
        time.sleep(20)

DOCUMENTS = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg",
             ".jpeg": "image/jpeg", ".webp": "image/webp"}
TEXTS = (".txt", ".md", ".csv", ".json", ".log", ".py", ".html", ".js", ".ini", ".xml")

def read_dropped(path):
    """A file dropped on the window: the brain reads it and tells you about it."""
    name, ext = os.path.basename(path), os.path.splitext(path)[1].lower()
    if os.path.getsize(path) > 15 * 1024 * 1024:
        return messages.put(f"{name} is too big (over 15 MB).")
    question = f"I dropped the file {name} on you. Tell me briefly what it is and what matters in it."
    messages.put("File: " + name)
    if ext in TEXTS:
        with open(path, encoding="utf-8", errors="replace") as f:
            commands.put(("ai", (question + "\n\n" + f.read()[:12000], None, None), "en"))
    elif ext in DOCUMENTS and brain.has_key():
        with open(path, "rb") as f:
            commands.put(("ai", (question, None, (DOCUMENTS[ext], f.read())), "en"))
    else:
        messages.put(f"I can read PDF, pictures and text files{'' if brain.has_key() else ' (PDF and pictures need Gemini)'}.")

def ai_ready():
    return brain.has_key() or settings.get("brain") == "Local"

def think(data, image=None, document=None):
    style = (f'Your name is {", ".join(names())}. '
             f'The user speaks these languages: {", ".join(settings["listen"])}. '
             + " ".join(f'When you speak {LANGUAGE_NAMES[code]} use the '
                        f'{settings["dialect_" + code]} dialect and expressions.'
                        for code in settings_window.DIALECTS) + " "
             + brain.PERSONALITIES.get(settings.get("personality"), ""))
    if settings.get("user"):
        style += f' The user\'s name is {settings["user"]}.'
    style += " " + memory.context()
    brain.set_quality(settings.get("quality", "Fast"))
    mine, started = turn, []

    def sentence(words, spoken_lang):
        """Speaks each sentence the moment the brain has written it."""
        if turn != mine:
            return  # you interrupted
        clock.setdefault("words", time.time())
        started.append(words)
        speech.put((words, settings["reply"] or voice_lang() or spoken_lang or "en"))

    reply_lang = settings["reply"] or voice_lang()
    allowed = [c for c in COMMANDS if c not in ("yes", "no", "exit")]
    if settings.get("brain") == "Local" and isinstance(data, str):
        try:
            result = brain.ask_local(data, reply_lang, allowed, style,
                                     settings.get("local_model") or "qwen3.5:9b", image)
        except (OSError, ValueError, KeyError) as e:
            if not brain.has_key():
                raise RuntimeError(f"local brain: {e}. Is Ollama running?")
            messages.put(f"Local brain failed ({e}); using Gemini.")
            result = brain.ask(data, reply_lang, allowed, style, image, document, sentence)
    else:
        result = brain.ask(data, reply_lang, allowed, style, image, document, sentence)
    try:
        memory.save()
    except OSError:
        pass
    global emotion, pending, pending_task
    clock.setdefault("words", time.time())
    actions = result.get("actions") or []
    reply = result.get("reply") or ""
    emotion = (str(result.get("emotion") or "neutral"), time.time())
    lang = str(result.get("lang") or "en")[:2]
    if not reply and not actions:
        return
    if started:
        reply = ""  # already being spoken
    if result.get("heard"):
        messages.put("You: " + result["heard"])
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
            elif kind == "todo":
                assistant.add(value)
            elif kind == "web_answer":
                if reply:
                    speech.put((reply, settings["reply"] or voice_lang() or lang))
                    reply = ""
                if brain.has_key():
                    messages.put("Searching the web: " + value)
                    answer = brain.web_answer(value, settings["reply"] or voice_lang(),
                                              brain.PERSONALITIES.get(settings.get("personality"), ""))
                    talk(answer, settings["reply"] or voice_lang() or lang)
                else:
                    launcher.browse("https://www.google.com/search?q=" + quote_plus(value))
            elif kind == "routine_save":
                name, _, steps = value.partition("|")
                steps = [x.strip() for x in steps.split(";") if x.strip()]
                memory.data["routines"][name.strip().lower()] = steps
                memory.save()
                messages.put(f"Routine saved: {name.strip()} ({len(steps)} steps)")
            elif kind == "routine_run":
                run_routine(value)
            elif kind == "schedule":
                when, _, rest = value.partition("|")
                repeat, _, what = rest.partition("|")
                memory.data["schedules"].append({"time": when.strip()[:5], "repeat": repeat.strip()
                                                 or "once", "what": what.strip(), "last": ""})
                memory.save()
                messages.put(f"Scheduled at {when.strip()[:5]} ({repeat.strip() or 'once'}): {what.strip()}")
            elif kind == "remember":
                memory.remember(value)
                messages.put("Remembered: " + value)
            elif kind == "forget":
                memory.forget(value)
            elif kind == "project":
                messages.put("Project folder: " + memory.use_project(value))
            elif kind == "write_file":
                name, _, text = value.partition("|")
                messages.put("Saved: " + memory.write(name, text or name))
            elif kind == "read_file":
                name, text = memory.read(value)
                messages.put("Reading: " + name)
                return think(f"Here is the file {name} from my project:\n{text}\n\n"
                             "Tell me what is in it, briefly and clearly.")
            elif kind == "screen_task" and value and agent:
                pending_task, pending = value, ("take over", time.time() + 25)
                confirm, reply = None, ""
                say("takeover ask", lang, value)
            elif kind == "find_file":
                found = files.find(value)
                for path in found:
                    messages.put("File: " + path)
                if found:
                    files.show(found[0])
            elif kind == "reminder":
                minutes, _, about = value.partition("|")
                t = threading.Timer(float(minutes) * 60, speech.put, [(about, lang)])
                t.daemon = True
                t.start()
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
        talk(reply, settings["reply"] or voice_lang() or lang)

def worker():
    while True:
        cmd, arg, lang = commands.get()
        try:
            if cmd == "ai":
                thinking.set()
                think(*arg) if isinstance(arg, tuple) else think(arg)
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

mic_reads = 0

def louder(audio, sr):
    """Cleaner mic audio: removes fan hum and desk rumble (below ~100 Hz), then
    raises quiet recordings so the loudest point is clear for the speech engine."""
    samples = array("h", audio.frame_data)
    if audio.sample_width == 2 and samples:
        rc = 1 / (2 * math.pi * 100)
        k = rc / (rc + 1 / audio.sample_rate)
        out, last_in, last_out = array("h"), samples[0], 0.0
        for x in samples:
            last_out = k * (last_out + x - last_in)
            last_in = x
            out.append(int(max(-32768, min(32767, last_out))))
        samples = out
    peak = max((abs(x) for x in samples), default=0)
    if not 0 < peak < 12000:
        return sr.AudioData(samples.tobytes(), audio.sample_rate, audio.sample_width)
    gain = min(20.0, 16000 / peak)
    samples = array("h", (max(-32768, min(32767, int(x * gain))) for x in samples))
    return sr.AudioData(samples.tobytes(), audio.sample_rate, audio.sample_width)

def mic_watchdog():
    """Some PCs have many sound devices; the default one may send nothing at all."""
    time.sleep(6)
    if mic_reads == 0:
        messages.put("Mic problem: the chosen microphone sends no sound. "
                     "Open Settings > Microphone, pick your real mic, Save and restart.")

class Tap:
    """Passes mic audio through and remembers how loud it is."""
    def __init__(self, stream, rate=16000):
        self.stream, self.rate = stream, rate

    def read(self, size):
        global mic_level, mic_peak, mic_reads
        data = self.stream.read(size)
        mic_reads += 1
        wakeword.feed(data, self.rate)
        samples = array("h", data)
        rms = (sum(x * x for x in samples) / max(len(samples), 1)) ** 0.5
        mic_level = min(1.0, rms / 1500)
        mic_peak = max(mic_peak, rms)
        return data

    def __getattr__(self, name):
        return getattr(self.stream, name)

def understand():
    global awake_until
    pool = ThreadPoolExecutor(8)
    import speech_recognition as sr
    r = sr.Recognizer()

    def recognize(audio, lang):
        try:
            return r.recognize_google(audio, language=dialect(lang)[0]
                                      if lang in settings_window.DIALECTS
                                      else settings_window.STT[lang])
        except sr.UnknownValueError:
            return ""

    while True:
        audio, loud, barge = heard_audio.get()
        audio = louder(audio, sr)
        if barge:  # it was talking: only "stop" or its name can cut in
            try:
                said = [recognize(audio, l) for l in settings["listen"][:2]]
            except Exception:
                continue
            for text in filter(None, said):
                found_name, rest = strip_name(text)
                if found_name or norm(rest) in STOP_WORDS:
                    hush()
                    if found_name:
                        wake_up()
                    if rest and norm(rest) not in STOP_WORDS:
                        heard_audio.put((audio, loud, False))
                    break
            continue
        thinking.set()
        if settings.get("hearing") == "Whisper" and hearing.ready():
            try:
                text, _ = hearing.transcribe(audio, settings["listen"],
                                             settings.get("whisper_model") or "small")
                heard = [text]
            except Exception as e:
                messages.put(f"Whisper problem: {e}. Using Google.")
                settings["hearing"] = "Google"
                heard = None
        else:
            heard = None
        try:
            if heard is None:
                heard = []
                jobs = [pool.submit(recognize, audio, l) for l in settings["listen"]]
            else:
                jobs = []
            for job in as_completed(jobs):
                heard.append(job.result())
                if parse(heard[-1]) and (not settings["wake"] or
                        time.time() < awake_until or strip_name(heard[-1])[0]):
                    break
        except Exception as e:
            messages.put(f"No internet for speech ({type(e).__name__}).")
            thinking.clear()
            continue
        clock["heard"] = time.time()
        raw = any(heard)
        called = [strip_name(h) for h in heard if h]
        awake = time.time() < awake_until
        if any(found_name for found_name, _ in called):
            wake_up()
            # only the name: beep, then wait for the request
            if all(not rest for found_name, rest in called if found_name):
                thinking.clear()
                continue
        elif settings["wake"] and not awake:
            thinking.clear()
            continue
        else:
            awake_until = 0
        found = next(filter(None, map(parse, heard)), None)
        seconds = len(audio.frame_data) / (audio.sample_rate * audio.sample_width)
        # Google found no words but someone clearly spoke: let the AI listen
        unclear = not raw and loud and seconds > 1.2 and (awake or not settings["wake"])
        if found:
            messages.put("You: " + next(h for h in heard if parse(h)))
            commands.put(found)
        elif settings.get("brain") == "Local" and any(heard):
            text = max(heard, key=len)  # the local brain reads text
            commands.put(("ai", (text, screen_picture() if SCREEN.search(text) else None), "en"))
        elif brain.has_key() and (any(heard) or unclear):
            picture = screen_picture() if any(SCREEN.search(h) for h in heard) else None
            commands.put(("ai", (audio.get_wav_data(convert_rate=16000), picture), "en"))
        elif any(heard):
            messages.put("Heard: " + " / ".join(h for h in heard if h))
        elif loud:
            messages.put("I didn't catch that.")
        thinking.clear()

def heard_hey_jarvis():
    messages.put("Heard: Hey Jarvis")
    wake_up()

def listen():
    global mic_peak
    try:
        import speech_recognition as sr
        r = sr.Recognizer()
        r.non_speaking_duration = 0.3
        r.dynamic_energy_ratio = 1.3

        with sr.Microphone(device_index=settings["mic_index"]) as mic:
            mic.stream = Tap(mic.stream, mic.SAMPLE_RATE)
            if settings.get("wakeword") and wakeword.ready():
                wakeword.start(heard_hey_jarvis)
            threading.Thread(target=mic_watchdog, daemon=True).start()
            r.adjust_for_ambient_noise(mic, duration=1)
            messages.put("Mic on.")
            while True:
                level = settings_window.SENSITIVITY[settings["sensitivity"]]
                r.dynamic_energy_threshold = level is None
                # never let room noise push the bar so high that speech is missed
                r.energy_threshold = level or min(max(r.energy_threshold, 60), 700)
                r.pause_threshold = settings["pause"] / 10
                before, mic_peak = spoken, 0
                try:
                    audio = r.listen(mic, timeout=3, phrase_time_limit=15)
                except sr.WaitTimeoutError:
                    continue
                if not settings["mic"]:
                    continue
                loud = mic_peak > r.energy_threshold * 2
                # while it talks, only a loud voice can interrupt (never its own quiet echo)
                if speaking.is_set() or spoken != before:
                    if mic_peak > r.energy_threshold * 3:
                        heard_audio.put((audio, loud, True))
                    continue
                clock.clear()
                clock["stop"] = time.time() - r.pause_threshold
                heard_audio.put((audio, loud, False))
    except Exception as e:
        messages.put(f"Mic problem: {e}")

def send(text):
    found = parse(text)
    messages.put("You: " + text)
    if found:
        commands.put(found)
    elif ai_ready():
        commands.put(("ai", (text, screen_picture() if SCREEN.search(text) else None), "en"))
    else:
        say("unknown", "en")

def show_text(text):
    """Arabic reads right to left, so its punctuation lands on the correct side."""
    if re.search("[\u0600-\u06ff]", text):
        return "\u200f" + text + "\u200f"
    return text

def current_look():
    """Which mood the robot is in, and how strong."""
    if speaking.is_set():
        if voice_wave and voice_wave[1]:
            i = int((time.time() - voice_wave[0]) * 30)
            return "speaking", voice_wave[1][i] if i < len(voice_wave[1]) else 0
        t = time.time()
        return "speaking", 0.3 + 0.5 * abs(math.sin(t * 7) * math.sin(t * 2.3))
    if thinking.is_set() or preparing.is_set():
        return "thinking", 0.1
    if not settings["mic"]:
        return "muted", 0
    return ("listening", mic_level) if mic_level > 0.04 else ("idle", 0)

def version():
    try:
        with open(os.path.join(HERE, "version.txt")) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0

def animate():
    settings["reply"] = REPLY_CHOICES[settings["reply_name"]]
    state, level = current_look()
    hud.draw(state, level)
    status.config(text={"idle": "Online", "listening": "Listening", "muted": "Mic off",
                        "thinking": "Processing", "speaking": "Speaking"}[state])
    clock.config(text=datetime.now().strftime("%H:%M"))
    root.after(33, animate)

def poll():
    while not messages.empty():
        msg = messages.get()
        if msg is None:
            return root.destroy()
        log.insert("end", msg + "\n")
        log.see("end")
        if msg.startswith("You: "):
            heard_line.config(text=show_text(msg[5:][:120]))
            reply_line.config(text="")
        elif msg.startswith("MySystem: "):
            reply_line.config(text=show_text(msg[10:][:220]))
        elif msg.startswith("Voice: "):
            engine_line.config(text=msg)
        elif msg != "Mic on.":
            heard_line.config(text=show_text(msg[:220]))
    root.after(100, poll)

def check_update():
    """Runs in the background and only reports; you press the button to install."""
    global newest
    try:
        url = "https://raw.githubusercontent.com/Diya-dev1/jarvis/main/version.txt"
        with urllib.request.urlopen(url, timeout=8) as r:
            newest = int(r.read().decode("utf-8-sig").strip())
    except (OSError, ValueError):
        newest = -1

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
newest = None

def new_window():
    """The new window needs PySide6; offer to install it, never without asking."""
    try:
        import ui
        return ui
    except ImportError:
        pass
    from tkinter import messagebox
    ask = tk.Tk()
    ask.withdraw()
    yes = messagebox.askyesno("MySystem", "The new robot window needs PySide6, a free library "
                              "(about 80 MB to download). Install it now?\n\n"
                              "تحتاج الواجهة الجديدة مكتبة PySide6 المجانية. أنزلها الحين؟")
    if yes:
        python = sys.executable.replace("pythonw", "python")
        done = subprocess.run([python, "-m", "pip", "install", "PySide6-Essentials"],
                              creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        if done.returncode:
            messagebox.showwarning("MySystem", "The install failed. Opening the old window.")
    ask.destroy()
    try:
        import importlib
        importlib.invalidate_caches()
        import ui
        return ui
    except ImportError:
        return None

def classic_window():
    global root, hud, status, clock, heard_line, reply_line, engine_line, log
    BG, FG, DIM, BTN, ACCENT = orb.BG, "#e6fbff", "#6f97a8", "#0b1d28", "#2bb8d9"
    root = tk.Tk()
    root.title("MySystem")
    root.configure(bg=BG)
    root.minsize(420, 680)
    try:
        root.iconbitmap(default=os.path.join(HERE, "mysystem.ico"))
    except tk.TclError:
        pass

    def button(parent, text, command, **kw):
        options = {"bg": BTN, "fg": FG, "bd": 0, "activebackground": ACCENT,
                   "activeforeground": BG, "highlightthickness": 1,
                   "highlightbackground": "#17465a", "cursor": "hand2",
                   "font": ("Segoe UI", 10), "padx": 10, "pady": 6, **kw}
        return tk.Button(parent, text=text, command=command, **options)

    top = tk.Frame(root, bg=BG)
    top.pack(fill="x", padx=18, pady=(12, 0))
    tk.Label(top, text="MySystem", bg=BG, fg=FG,
             font=("Segoe UI Semibold", 14)).pack(side="left")
    clock = tk.Label(top, bg=BG, fg=ACCENT, font=("Consolas", 13))
    clock.pack(side="right")

    hud = orb.Orb(root)
    hud.pack(pady=(6, 0))
    status = tk.Label(root, bg=BG, fg=ACCENT, font=("Segoe UI Semibold", 11))
    status.pack()
    heard_line = tk.Label(root, bg=BG, fg=DIM, font=("Segoe UI", 13), wraplength=380)
    heard_line.pack(pady=(10, 4), padx=16)
    reply_line = tk.Label(root, bg=BG, fg=FG, font=("Segoe UI", 17), wraplength=380)
    reply_line.pack(padx=16)

    foot = tk.Frame(root, bg=BG)
    foot.pack(side="bottom", fill="x", padx=18, pady=(0, 8))
    engine_line = tk.Label(foot, bg=BG, fg=DIM, font=("Segoe UI", 8))
    engine_line.pack(side="left")
    bottom = tk.Frame(root, bg=BG)
    bottom.pack(side="bottom", pady=8)
    quick = tk.Frame(root, bg=BG)
    quick.pack(side="bottom")
    for text, cmd in (("Briefing", "briefing"), ("Prayer times", "prayer times"),
                      ("Game mode", "gaming mode"), ("My tasks", "read todo")):
        button(quick, text, lambda c=cmd: commands.put((c, None, "en")),
               font=("Segoe UI", 9), padx=8, pady=3).pack(side="left", padx=3)
    more = tk.Frame(root, bg=BG)  # typing and history
    log = tk.Text(more, height=6, width=46, wrap="word", bg=BTN, fg=DIM, bd=0)
    log.pack(padx=12, pady=6)
    entry = tk.Entry(more, bg=BTN, fg=FG, insertbackground=FG, bd=6, relief="flat")
    entry.pack(padx=12, fill="x")
    entry.bind("<Return>", lambda e: (send(entry.get()), entry.delete(0, "end")))

    def toggle_mic():
        settings["mic"] = not settings["mic"]
        mic_button.config(text="Mute mic" if settings["mic"] else "Unmute mic")

    def toggle_more():
        if more.winfo_ismapped():
            more.pack_forget()
            root.geometry("420x680")
        else:
            more.pack(side="bottom")
            root.geometry("420x880")

    def test_voice():
        settings["reply"] = REPLY_CHOICES[settings["reply_name"]]
        human_voice.blocked_until = 0
        lang = voice_lang() or "en"
        say("online", lang if lang in LANGS else "en")

    def open_settings():
        settings_window.open_window(root, settings, test_voice, lambda: mic_level)

    def install():
        if not newest or newest <= version():
            update_button.config(text="Checking")
            threading.Thread(target=check_update, daemon=True).start()
            return root.after(500, show_update, True)
        try:
            import update
            update.update()
        except Exception as e:
            return messages.put(f"Update failed: {e}")
        subprocess.Popen([sys.executable, os.path.join(HERE, "mysystem_app.py")])
        root.destroy()

    def show_update(asked=False):
        if newest is None or (asked and update_button["text"] == "Checking" and newest is None):
            return root.after(500, show_update, asked)
        if newest > version():
            update_button.config(text=f"Update to v{newest}", bg="#ffb14a", fg=BG)
        else:
            update_button.config(text="Check for updates", bg=BTN, fg=FG)
            if asked:
                messages.put("Could not check for updates." if newest < 0
                             else f"You have the latest version ({version()}).")

    mic_button = button(bottom, "Mute mic", toggle_mic)
    update_button = button(bottom, "Check for updates", install)
    for item in (mic_button, button(bottom, "Type", toggle_more),
                 button(bottom, "Settings", open_settings), update_button):
        item.pack(side="left", padx=3)
    tk.Label(foot, text=f"v{version()}", bg=BG, fg=DIM,
             font=("Segoe UI", 8)).pack(side="right")

    root.after(1500, show_update)
    poll()
    animate()
    root.mainloop()

if __name__ == "__main__":
    settings["reply"] = REPLY_CHOICES.get(settings["reply_name"])
    if not settings.get("fast"):  # v39: answer sooner after you stop talking
        settings.update(fast=1, pause=min(settings.get("pause", 6), 6))
        settings_window.write(settings)
    if settings.get("quick") != 1:  # v41: quick like a phone assistant
        settings.update(quick=1, quality="Fast", human=False)
        settings_window.write(settings)
    brain.set_quality(settings.get("quality", "Fast"))
    if settings.get("brain") == "Local" and settings.get("local_model"):
        threading.Thread(target=brain.warm_local, args=(settings["local_model"],), daemon=True).start()
    memory.load()  # remembers facts and the last conversation between restarts
    brain.history[:] = memory.data["history"][-20:]
    brain.local_history[:] = memory.data["local_history"][-16:]
    memory.data["history"], memory.data["local_history"] = brain.history, brain.local_history
    window = new_window()
    settings_window.mic_names()  # before the mic thread starts
    for target in (worker, speaker, listen, understand, check_update, scheduler):
        threading.Thread(target=target, daemon=True).start()
    say("online", "en")
    if window:
        window.run(sys.modules[__name__])
    else:
        classic_window()
