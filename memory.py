"""Long-term memory and projects.

Remembers facts you ask it to keep and recent conversation between restarts,
and keeps project folders with notes and plans the assistant can write and read.
Everything stays in your own user folder."""
import json, os, re

HOME = os.path.expanduser("~")
FILE = os.path.join(HOME, "mysystem_memory.json")
PROJECTS = os.path.join(HOME, "Documents", "MySystem Projects")
data = {"facts": [], "history": [], "local_history": [], "project": "",
        "routines": {}, "schedules": []}

def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            data.update(json.load(f))
    except (OSError, ValueError):
        pass
    return data

def save():
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, FILE)

def remember(fact):
    fact = fact.strip()
    if fact and fact not in data["facts"]:
        data["facts"] = (data["facts"] + [fact])[-60:]
        save()

def forget(words):
    words = words.lower().strip()
    before = len(data["facts"])
    data["facts"] = [f for f in data["facts"] if words not in f.lower()]
    save()
    return before - len(data["facts"])

def safe(name, default="untitled"):
    """A file or folder name that cannot leave the projects folder."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip(" .")
    return name[:60] or default

def project_dir(name=None):
    folder = os.path.join(PROJECTS, safe(name or data["project"] or "General"))
    os.makedirs(folder, exist_ok=True)
    return folder

def use_project(name):
    data["project"] = safe(name)
    folder = project_dir()
    save()
    return folder

def files():
    folder = project_dir()
    return sorted(n for n in os.listdir(folder) if os.path.isfile(os.path.join(folder, n)))

def write(name, text):
    name = safe(name, "notes")
    if not name.lower().endswith((".txt", ".md")):
        name += ".md"
    path = os.path.join(project_dir(), name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path

def read(name):
    folder, wanted = project_dir(), safe(name).lower()
    for n in files():
        if n.lower() == wanted or os.path.splitext(n)[0].lower() == wanted:
            with open(os.path.join(folder, n), encoding="utf-8", errors="replace") as f:
                return n, f.read()[:6000]
    raise FileNotFoundError(f"no file called {name} in project {data['project'] or 'General'}")

def context():
    """What the brain should know before answering."""
    lines = []
    if data["facts"]:
        lines.append("Things the user asked you to remember: " + "; ".join(data["facts"]) + ".")
    if data.get("routines"):
        lines.append("Saved routines (the user can run them by name): "
                     + "; ".join(f"{k}: {', '.join(v)}" for k, v in data["routines"].items()) + ".")
    if data.get("schedules"):
        lines.append("Scheduled: " + "; ".join(f"{x['time']} {x['repeat']} {x['what']}"
                                                for x in data["schedules"]) + ".")
    if data["project"]:
        lines.append(f"Current project: {data['project']}. Files in it: "
                     + (", ".join(files()) or "none yet") + ".")
    return " ".join(lines)
