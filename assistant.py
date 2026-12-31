"""Helpers for daily work: to-do list, work timer and reminders."""
import os, time

TODO = os.path.join(os.path.expanduser("~"), "mysystem_todo.txt")
work_started = None

def items():
    try:
        with open(TODO, encoding="utf-8") as f:
            return [line for line in f.read().splitlines() if line]
    except OSError:
        return []

def add(text):
    with open(TODO, "a", encoding="utf-8") as f:
        f.write(text + "\n")

def read_todo(lang):
    tasks = items()
    if not tasks:
        return "ما عندك مهام" if lang == "ar" else "Your list is empty"
    return ". ".join(tasks)

def done_first(lang):
    tasks = items()
    if not tasks:
        return read_todo(lang)
    with open(TODO, "w", encoding="utf-8") as f:
        f.write("".join(t + "\n" for t in tasks[1:]))
    return f"خلصنا: {tasks[0]}" if lang == "ar" else f"Done: {tasks[0]}"

def start_work(lang):
    global work_started
    work_started = time.time()
    return "بدأت أحسب الوقت" if lang == "ar" else "Work timer started"

def stop_work(lang):
    global work_started
    if not work_started:
        return "ما بدأت مؤقت الشغل" if lang == "ar" else "The work timer is not running"
    minutes = round((time.time() - work_started) / 60)
    work_started = None
    with open(os.path.join(os.path.expanduser("~"), "mysystem_work.csv"), "a",
              encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M')},{minutes}\n")
    return f"اشتغلت {minutes} دقيقة" if lang == "ar" else f"You worked {minutes} minutes"

FEATURES = {
 "read todo": ("my tasks;read my tasks", "مهامي;وش مهامي", read_todo),
 "done task": ("task done", "خلصت المهمه", done_first),
 "start work": ("start work;start order", "ابدا الشغل;بدا الطلب", start_work),
 "stop work": ("stop work;finish order", "خلصت الشغل;انتهى الطلب", stop_work),
}
PREFIXES = ["add task ", "ضيف مهمه ", "ضيف مهمة "]
