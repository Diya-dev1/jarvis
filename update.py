"""Gets a newer version from GitHub before MySystem starts."""
import io, os, urllib.request, zipfile

URL = "https://github.com/Diya-dev1/jarvis/archive/refs/heads/main.zip"
HERE = os.path.dirname(os.path.abspath(__file__))

def number(text):
    return int(text.strip() or 0)

def update():
    with urllib.request.urlopen(URL, timeout=8) as r:
        archive = zipfile.ZipFile(io.BytesIO(r.read()))
    files = {}
    for item in archive.namelist():
        parts = item.split("/")
        if len(parts) == 2 and parts[1].endswith((".py", ".png", ".ico", ".txt")):
            files[parts[1]] = archive.read(item)
    try:
        with open(os.path.join(HERE, "version.txt")) as f:
            current = number(f.read())
    except OSError:
        current = 0
    if number(files.get("version.txt", b"0").decode("utf-8-sig")) <= current:
        return
    for name, data in files.items():
        if name.endswith(".py"):
            compile(data, name, "exec")  # never install broken code
    for name in sorted(files, key=lambda n: n == "version.txt"):
        with open(os.path.join(HERE, name), "wb") as f:
            f.write(files[name])

if __name__ == "__main__":
    try:
        update()
    except Exception as e:
        print("Update skipped:", e)
