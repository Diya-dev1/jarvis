"""Gets a newer version from GitHub before MySystem starts.

Downloads only the files that changed, from raw.githubusercontent.com
(the same address the version check uses), and checks each one."""
import hashlib, io, os, urllib.request, zipfile

RAW = "https://raw.githubusercontent.com/Diya-dev1/jarvis/main/"
ZIP = "https://github.com/Diya-dev1/jarvis/archive/refs/heads/main.zip"
HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = (".py", ".png", ".ico", ".txt", ".js", ".html")

def number(text):
    return int(text.strip() or 0)

def get(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return r.read()

def current():
    try:
        with open(os.path.join(HERE, "version.txt")) as f:
            return number(f.read())
    except (OSError, ValueError):
        return 0

def same(name, sha):
    try:
        with open(os.path.join(HERE, name), "rb") as f:
            return hashlib.sha1(f.read()).hexdigest() == sha
    except OSError:
        return False

class Refreshing(Exception):
    pass

def changed_files(version_file):
    """Uses files.txt (sha1 and name per line) to fetch only what changed."""
    files = {}
    lines = get(RAW + "files.txt").decode("utf-8-sig").splitlines()
    listed = dict(line.split(" ", 1)[::-1] for line in lines)
    if listed.get("version.txt") != hashlib.sha1(version_file).hexdigest():
        raise Refreshing("GitHub is still refreshing; try again in a few minutes")
    for line in lines:
        sha, name = line.split(" ", 1)
        if name == "version.txt" or same(name, sha):
            continue
        data = get(RAW + name)
        if hashlib.sha1(data).hexdigest() != sha:
            raise Refreshing("GitHub is still refreshing; try again in a few minutes")
        files[name] = data
    return files

def zip_files():
    archive = zipfile.ZipFile(io.BytesIO(get(ZIP)))
    files = {}
    for item in archive.namelist():
        parts = item.split("/")
        if len(parts) == 2 and parts[1].endswith(KINDS) and parts[1] != "version.txt":
            files[parts[1]] = archive.read(item)
    return files

def update():
    version_file = get(RAW + "version.txt")
    newest = number(version_file.decode("utf-8-sig"))
    if newest <= current():
        return
    try:
        files = changed_files(version_file)
    except Refreshing:
        raise
    except Exception:
        files = zip_files()
    for name, data in files.items():
        if name.endswith(".py"):
            compile(data, name, "exec")  # never install broken code
    for name, data in files.items():
        with open(os.path.join(HERE, name), "wb") as f:
            f.write(data)
    with open(os.path.join(HERE, "version.txt"), "w") as f:
        f.write(str(newest))  # written last, so a half update is tried again

if __name__ == "__main__":
    try:
        update()
    except Exception as e:
        print("Update skipped:", e)
