"""For releases: writes files.txt (sha1 and name of every app file) for update.py."""
import hashlib, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
names = subprocess.run(["git", "ls-files"], cwd=HERE, capture_output=True, text=True).stdout.split()
with open(os.path.join(HERE, "files.txt"), "w", newline="\n") as out:
    for name in sorted(names):
        if "/" in name or not (name.endswith((".py", ".png", ".ico", ".js", ".html")) or name == "version.txt"):
            continue
        with open(os.path.join(HERE, name), "rb") as f:
            out.write(hashlib.sha1(f.read()).hexdigest() + " " + name + "\n")
