"""Instant commands (no AI needed). id: (English phrases, Arabic phrases, action)"""
import os, random, subprocess, webbrowser
from datetime import datetime

import assistant, extras, launcher

def keys(*k):
    def action(lang):
        import pyautogui
        pyautogui.hotkey(*k)
    return action

def start(target):
    return lambda lang: os.startfile(target)

def web(url):
    return lambda lang: launcher.browse(url)

def cmd(*args):
    def action(lang):
        subprocess.run(args)
    return action

def scroll(amount):
    def action(lang):
        import pyautogui
        pyautogui.scroll(amount)
    return action

def date(lang):
    return datetime.now().strftime("%d/%m/%Y")

def coin(lang):
    return random.choice(["صورة", "كتابة"] if lang == "ar" else ["Heads", "Tails"])

def dice(lang):
    return str(random.randint(1, 6))

FEATURES = {
 "show desktop": ("show desktop", "سطح المكتب;وريني سطح المكتب", keys("win", "d")),
 "minimize": ("minimize", "صغر النافذه", keys("win", "down")),
 "maximize": ("maximize", "كبر النافذه", keys("win", "up")),
 "switch window": ("switch window", "بدل النافذه", keys("alt", "tab")),
 "close window": ("close window", "سكر النافذه", keys("alt", "f4")),
 "new tab": ("new tab", "تبويب جديد", keys("ctrl", "t")),
 "close tab": ("close tab", "سكر التبويب", keys("ctrl", "w")),
 "reopen tab": ("reopen tab", "رجع التبويب", keys("ctrl", "shift", "t")),
 "refresh": ("refresh", "حدث الصفحه", keys("f5")),
 "full screen": ("full screen", "ملء الشاشه", keys("f11")),
 "copy": ("copy", "انسخ", keys("ctrl", "c")),
 "paste": ("paste", "الصق", keys("ctrl", "v")),
 "undo": ("undo", "تراجع", keys("ctrl", "z")),
 "save": ("save", "احفظ", keys("ctrl", "s")),
 "select all": ("select all", "حدد الكل", keys("ctrl", "a")),
 "zoom in": ("zoom in", "كبر الخط", keys("ctrl", "+")),
 "zoom out": ("zoom out", "صغر الخط", keys("ctrl", "-")),
 "scroll down": ("scroll down", "انزل تحت", scroll(-700)),
 "scroll up": ("scroll up", "اطلع فوق", scroll(700)),
 "previous": ("previous;previous song", "السابق", keys("prevtrack")),
 "snip": ("snip", "قص الشاشه", keys("win", "shift", "s")),
 "emoji": ("emoji", "ايموجي", keys("win", ".")),
 "clipboard": ("clipboard", "الحافظه", keys("win", "v")),
 "lock": ("lock computer;lock pc", "اقفل الكمبيوتر", cmd("rundll32.exe", "user32.dll,LockWorkStation")),
 "task manager": ("task manager", "مدير المهام", keys("ctrl", "shift", "esc")),
 "file explorer": ("file explorer", "افتح الملفات", keys("win", "e")),
 "downloads": ("open downloads", "افتح التنزيلات", start("shell:Downloads")),
 "calculator": ("open calculator", "افتح الحاسبه", start("calc.exe")),
 "notepad": ("open notepad", "افتح المفكره", start("notepad.exe")),
 "settings": ("open settings", "افتح الاعدادات", start("ms-settings:")),
 "bluetooth": ("bluetooth settings", "اعدادات البلوتوث", start("ms-settings:bluetooth")),
 "sound": ("sound settings", "اعدادات الصوت", start("ms-settings:sound")),
 "google": ("open google", "افتح قوقل;افتح جوجل;قوقل", web("https://google.com")),
 "gmail": ("open gmail", "افتح الايميل", web("https://mail.google.com")),
 "whatsapp": ("open whatsapp", "افتح الواتساب;افتح واتساب", web("https://web.whatsapp.com")),
 "translate": ("open translate", "افتح الترجمه", web("https://translate.google.com")),
 "maps": ("open maps", "افتح الخرائط", web("https://maps.google.com")),
 "github": ("open github", "افتح قيت هب", web("https://github.com")),
 "date": ("date;what is the date", "كم التاريخ;التاريخ", date),
 "coin": ("flip a coin", "ارم عمله", coin),
 "dice": ("roll a dice", "ارم النرد", dice),
 "shutdown pc": ("shutdown computer;shut down computer", "طف الكمبيوتر", cmd("shutdown", "/s", "/t", "60")),
 "restart pc": ("restart computer", "اعد تشغيل الكمبيوتر", cmd("shutdown", "/r", "/t", "60")),
 "cancel shutdown": ("cancel shutdown", "الغ الاطفاء", cmd("shutdown", "/a")),
}
FEATURES.update(extras.FEATURES)
FEATURES.update(assistant.FEATURES)
RISKY = ("start stream", "stop stream", "shutdown pc", "restart pc")
