"""Briefing, prayer times, weather, PC status and game or stream modes."""
import ctypes, json, os, shutil, urllib.request
from datetime import datetime

import launcher

def get(url):
    with urllib.request.urlopen(url, timeout=8) as r:
        return json.load(r)

def prayers(lang):
    t = get("https://api.aladhan.com/v1/timingsByCity?city=Muscat&country=Oman&method=8"
            )["data"]["timings"]
    names = (["الفجر", "الظهر", "العصر", "المغرب", "العشاء"] if lang == "ar"
             else ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"])
    keys = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
    return ". ".join(f"{n} {t[k]}" for n, k in zip(names, keys))

def weather(lang):
    now = get("https://api.open-meteo.com/v1/forecast?latitude=23.59&longitude=58.41"
              "&current=temperature_2m")["current"]["temperature_2m"]
    return (f"الحرارة في مسقط {round(now)} درجة" if lang == "ar"
            else f"It is {round(now)} degrees in Muscat")

def status(lang):
    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                    ("rest", ctypes.c_ulonglong * 7)]
    m = Memory()
    m.length = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    free = shutil.disk_usage(os.path.abspath(os.sep)).free // 10**9
    return (f"الرام مستخدم {m.load} بالمية، والمساحة الفاضية {free} قيقا" if lang == "ar"
            else f"Memory is {m.load} percent used, and {free} gigabytes are free")

def briefing(lang):
    parts = [datetime.now().strftime("%H:%M")]
    for part in (weather, prayers):
        try:
            parts.append(part(lang))
        except (OSError, KeyError, ValueError):
            pass
    return ". ".join(parts)

def gaming(lang):
    launcher.open_app("Discord")
    launcher.open_app("Rocket League")

def streaming(lang):
    launcher.open_app("Discord")
    launcher.open_app("OBS Studio")

def forget(lang):
    launcher.forget()

FEATURES = {
 "prayer times": ("prayer times", "مواقيت الصلاه;متى الصلاه;اوقات الصلاه", prayers),
 "weather": ("weather;what is the weather", "الطقس;كيف الجو", weather),
 "pc status": ("pc status", "حاله الكمبيوتر;حاله الجهاز", status),
 "briefing": ("daily briefing", "موجز اليوم;عطني الموجز", briefing),
 "gaming mode": ("gaming mode", "وضع اللعب;وضع القيمنق", gaming),
 "stream mode": ("stream mode", "وضع البث", streaming),
 "forget choices": ("forget my choices", "انس اختياراتي", forget),
}
