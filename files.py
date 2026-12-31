"""Second brain: find your own files by name, by voice. Only looks in your
usual folders and only shows where a file is; it never runs it."""
import difflib, os, re, subprocess

FOLDERS = ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music",
           os.path.join("OneDrive", "Desktop"), os.path.join("OneDrive", "Documents")]
SKIP = {"node_modules", ".git", "__pycache__", "appdata", "$recycle.bin"}

def words(text):
    return [w for w in re.split(r"[\W_]+", text.lower()) if w]

def find(query, limit=5, budget=40000):
    """Best matching files and folders, best first."""
    wanted = words(query)
    if not wanted:
        return []
    home, seen, scored = os.path.expanduser("~"), 0, []
    for folder in FOLDERS:
        top = os.path.join(home, folder)
        for root, dirs, names in os.walk(top):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP and not d.startswith(".")]
            if root[len(top):].count(os.sep) >= 5:
                dirs[:] = []
            for name in names + dirs:
                seen += 1
                have = words(os.path.splitext(name)[0])
                hits = sum(1 for w in wanted if any(w in h or difflib.SequenceMatcher(
                    None, w, h).ratio() > 0.8 for h in have))
                if hits:
                    score = hits / len(wanted) - 0.01 * len(have)
                    scored.append((score, os.path.join(root, name)))
            if seen > budget:
                break
    scored.sort(key=lambda s: -s[0])
    return [path for score, path in scored[:limit] if score > 0.45]

def show(path):
    """Opens the folder with the file selected, in File Explorer."""
    subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
