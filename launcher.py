"""Opens apps, games and links. Asks when there is more than one way."""
import glob, json, os, re, subprocess, webbrowser

CHOICES = os.path.join(os.path.expanduser("~"), "mysystem_choices.json")

class Choose(Exception):
    def __init__(self, key, options):
        super().__init__(key)
        self.key, self.options = key, options

def load():
    try:
        with open(CHOICES, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

def remember(key, source):
    data = {**load(), key: source}
    with open(CHOICES, "w", encoding="utf-8") as f:
        json.dump(data, f)

def forget():
    if os.path.exists(CHOICES):
        os.remove(CHOICES)

def offer(key, options, source=None):
    """options: {source name: function that opens it}"""
    for wanted in (source, load().get(key)):
        if wanted in options:
            return options[wanted]()
    if source:
        raise ValueError(f"{key} not found on {source}")
    if len(options) == 1:
        return next(iter(options.values()))()
    raise Choose(key, options)

def clean(s):
    return "".join(c for c in s.lower() if c.isalnum())

def read(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""

def steam_root():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            return winreg.QueryValueEx(k, "SteamPath")[0]
    except (ImportError, OSError):
        return r"C:\Program Files (x86)\Steam"

def steam_games():
    root = steam_root()
    text = read(os.path.join(root, "steamapps", "libraryfolders.vdf"))
    folders = {os.path.normpath(p.replace("\\\\", "\\"))
               for p in re.findall(r'"path"\s+"([^"]+)"', text)}
    folders.add(os.path.normpath(root))
    for folder in folders:
        for path in glob.glob(os.path.join(folder, "steamapps", "appmanifest_*.acf")):
            text = read(path)
            appid = re.search(r'"appid"\s+"(\d+)"', text)
            name = re.search(r'"name"\s+"([^"]+)"', text)
            if appid and name:
                yield name[1], "steam", f"steam://rungameid/{appid[1]}"

def epic_games():
    folder = os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"),
                          "Epic", "EpicGamesLauncher", "Data", "Manifests")
    for path in glob.glob(os.path.join(folder, "*.item")):
        try:
            d = json.loads(read(path))
            target = ("com.epicgames.launcher://apps/"
                      f"{d['CatalogNamespace']}%3A{d['CatalogItemId']}%3A{d['AppName']}"
                      "?action=launch&silent=true")
            yield d["DisplayName"], "epic", target
        except (ValueError, KeyError):
            continue

def shortcuts():
    for root in (os.environ.get("APPDATA", ""), os.environ.get("PROGRAMDATA", "")):
        pattern = os.path.join(root, r"Microsoft\Windows\Start Menu\Programs", "**", "*.*")
        for path in glob.glob(pattern, recursive=True):
            title, ext = os.path.splitext(os.path.basename(path))
            if ext.lower() in (".lnk", ".url") and "uninstall" not in title.lower():
                yield title, "windows", path

def match(name, titles):
    import difflib
    if name in titles:
        return name
    starts = [t for t in titles if len(name) > 3 and name in t]
    if starts:
        return min(starts, key=len)
    found = difflib.get_close_matches(name, list(titles), 1, 0.75)
    return found[0] if found else None

def open_app(name, source=None):
    apps = {}
    for title, where, target in [*steam_games(), *epic_games(), *shortcuts()]:
        apps.setdefault(clean(title), {}).setdefault(where, target)
    found = match(clean(name), apps)
    if not found:
        raise ValueError(f"app not found: {name}")
    places = apps[found]
    if len(places) > 1:
        places.pop("windows", None)  # a game shortcut just repeats Steam or Epic
    offer(found, {w: lambda t=t: os.startfile(t) for w, t in places.items()},
          source)

BROWSERS = {"chrome": r"Google\Chrome\Application\chrome.exe",
            "edge": r"Microsoft\Edge\Application\msedge.exe",
            "firefox": r"Mozilla Firefox\firefox.exe"}

def browsers():
    roots = [os.environ.get(v, "") for v in
             ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    found = {}
    for name, tail in BROWSERS.items():
        for root in roots:
            path = os.path.join(root, *tail.split("\\"))
            if root and os.path.exists(path):
                found[name] = path
                break
    return found

def browse(url, source=None):
    options = {n: lambda p=p: subprocess.Popen([p, url]) and None
               for n, p in browsers().items()}
    if not options:
        webbrowser.open(url)
        return
    offer("browser", options, source)
