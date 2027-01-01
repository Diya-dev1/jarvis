"""AI brain for MySystem. The API key lives outside the project folder."""
import base64, difflib, json, os, re, subprocess, urllib.error, urllib.request

import launcher

KEY_FILE = os.path.join(os.path.expanduser("~"), "mysystem_key.txt")
FAST = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"]
SMART = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
MODELS = list(SMART)  # "Smart" thinks better; "Fast" answers quicker (both free)

def set_quality(quality):
    MODELS[:] = FAST if quality == "Fast" else SMART
history = []  # recent turns, so you can have a conversation
local_history = []
OLLAMA = "http://127.0.0.1:11434"
PERSONALITIES = {
    "Jarvis (witty)": "Personality: like J.A.R.V.I.S. from Iron Man. Calm, polite, quick, "
                      "with dry British wit and a light joke now and then. Call the user sir, "
                      "or by name if you know it. Never rude, never long.",
    "Friendly": "Personality: warm, relaxed and friendly, like a good friend.",
    "Short and serious": "Personality: serious and to the point. One short sentence when possible.",
    "Jarvis (extra funny)": "Personality: like J.A.R.V.I.S. from Iron Man with the humor turned up. "
                            "Playful sarcasm and a clever joke in most answers, still helpful, "
                            "still polite, never rude and never long. Call the user sir.",
}

PROMPT = """You are MySystem, a voice companion on a Windows
gaming PC. Talk like a relaxed, friendly person, not a robot: everyday words,
remember what was said earlier, react to what the user tells you, and sometimes
ask a follow-up question. Keep spoken replies to 1-3 short sentences unless
asked for more. Never claim to be a real human.
Reply in the same language the user spoke. Their Arabic is often Gulf dialect.
Correct likely speech mistakes. Refuse anything illegal or haram in Islam.
Background chatter not meant for you: empty reply and no actions.
Return only JSON: {"heard": str, "lang": two-letter language code of the reply,
"reply": what you say out loud, "emotion": how you feel saying it, one of neutral, happy,
excited, sad, angry, surprised, thinking, playful, shy,
"actions": [{"type": str, "value": str, "source": str}]}
Show real feelings through emotion, like a person would.
Be genuinely smart and helpful like the best AI assistants: understand what the user
means even when it's said badly or mixed Arabic/English, think step by step for hard
questions, give real answers (not "I can't"), and use earlier conversation and saved facts.
If the user asks for something that needs several steps, do all the steps with actions.
Action types: open_app (English app name), close_app (English app name),
open_url (full https address), command (one of: %s),
timer (minutes), note (text), todo (task text),
reminder (value is "minutes|what to remind about"),
find_file (words from the file name the user wants to find on this PC),
remember (a short fact the user asked you to remember), forget (words of a fact to forget),
project (name of a project to create or switch to), write_file ("file name|full text" to save
in the current project, for plans and notes), read_file (file name in the current project).
web_answer (a search query, when the question needs today's facts: news, scores, prices,
weather elsewhere, release dates, anything after your knowledge; say a short "let me check"
reply), routine_save ("routine name|step one;step two" with each step a simple command like
"open discord" or "stream mode"), routine_run (routine name),
schedule ("HH:MM|daily or once|what to say or routine:name"),
screen_task (a task to do by controlling the screen with mouse and keyboard, only when no
other action can do it, e.g. "change the Windows wallpaper to dark"; the user will be asked first), read_doc (nothing; the user dropped
a file and you were given it).
If a picture of the screen is attached, it is what the user sees right now: use it.
If a file is attached, the user dropped it on you: read it and answer about it.
Add actions only when the user asks for them.
Do exactly what was asked, nothing more. source is only for what the user named:
steam or epic for a game, chrome, edge or firefox for a link; otherwise "".
The app asks the user itself when there are several ways, so never guess one.
Wait-words like um or يعني are not part of the request.
The reply is read aloud: plain sentences, no emojis, lists or symbols.
Answer the question first, without repeating it or announcing what you will do.
Write Arabic in Arabic letters with short, simple sentences and correct spelling,
numbers written as words, and no English words unless they are names.
If the audio is unclear but clearly meant for you, ask them to say it again."""

def has_key():
    return os.path.exists(KEY_FILE)

def local_models():
    """Models installed in Ollama on this PC, or None when Ollama is not running."""
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=2) as r:
            return [m["name"] for m in json.load(r).get("models", [])]
    except (OSError, ValueError):
        return None

def ask_local(text, reply_lang, commands, style, model, image=None):
    """The local brain: a model running in Ollama, free and offline."""
    system = PROMPT % ", ".join(commands) + "\n" + style
    if reply_lang:
        system += f"\nAlways write reply in this language: {reply_lang}."
    body = json.dumps({
        "model": model, "stream": False, "format": "json", "think": False,
        "messages": [{"role": "system", "content": system}] + local_history[-16:]
                    + [dict({"role": "user", "content": text},
                            **({"images": [base64.b64encode(image).decode()]} if image else {}))],
        "options": {"temperature": 0.7}, "keep_alive": "30m",  # stays loaded: fast answers
    }).encode()
    req = urllib.request.Request(OLLAMA + "/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        answer = json.load(r)["message"]["content"]
    result = json.loads(answer[answer.find("{"): answer.rfind("}") + 1])
    result.setdefault("heard", text)
    local_history.extend([{"role": "user", "content": text},
                          {"role": "assistant", "content": answer}])
    del local_history[:-16]
    return result

def web_answer(query, reply_lang=None, style=""):
    """Answers with live facts from Google Search (Gemini grounding). Plain text to speak."""
    with open(KEY_FILE, encoding="utf-8-sig") as f:
        key = f.read().strip()
    rule = ("Answer in 1-3 short spoken sentences, no lists, links or symbols. " + style +
            (f" Reply in this language: {reply_lang}." if reply_lang else
             " Reply in the language of the question."))
    body = json.dumps({
        "systemInstruction": {"parts": [{"text": rule}]},
        "contents": [{"role": "user", "parts": [{"text": query}]}],
        "tools": [{"google_search": {}}],
    }).encode()
    for i, model in enumerate(MODELS):
        req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent", body,
            {"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (400, 404, 429, 503) or i == len(MODELS) - 1:
                raise
    parts = out["candidates"][0]["content"]["parts"]
    return " ".join(p.get("text", "") for p in parts).strip()

def gemini_text(system, text, search=False):
    """Longer written text (reports, emails). Returns (text, list of source links)."""
    with open(KEY_FILE, encoding="utf-8-sig") as f:
        key = f.read().strip()
    request = {"systemInstruction": {"parts": [{"text": system}]},
               "contents": [{"role": "user", "parts": [{"text": text}]}]}
    if search:
        request["tools"] = [{"google_search": {}}]
    body = json.dumps(request).encode()
    for i, model in enumerate(MODELS):
        req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent", body,
            {"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                out = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (400, 404, 429, 503) or i == len(MODELS) - 1:
                raise
    first = out["candidates"][0]
    words = "".join(p.get("text", "") for p in first["content"]["parts"]).strip()
    links = []
    for chunk in first.get("groundingMetadata", {}).get("groundingChunks", []):
        web = chunk.get("web", {})
        if web.get("uri") and (web.get("title"), web["uri"]) not in links:
            links.append((web.get("title") or web["uri"], web["uri"]))
    return words, links

def warm_local(model):
    """Loads the local model into memory at start, so the first answer is not slow."""
    body = json.dumps({"model": model, "prompt": "", "keep_alive": "30m"}).encode()
    req = urllib.request.Request(OLLAMA + "/api/generate", body, {"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=120).read()
    except Exception:
        pass

def research(topic, lang=None):
    """A short written report from live Google results, with sources."""
    system = ("Write a clear research report in Markdown: a one-line summary, then short sections "
              "with the key facts, numbers and dates, then what it means for the user. No filler. "
              + (f"Write in this language: {lang}." if lang else "Write in the language of the topic."))
    words, links = gemini_text(system, "Research this: " + topic, search=True)
    if links:
        words += "\n\n## Sources\n" + "\n".join(f"- [{t}]({u})" for t, u in links[:12])
    return words

def email_draft(request, lang=None, name=""):
    """{"to", "subject", "body"} for an email the user will check and send himself."""
    system = ("Write an email for the user. Answer only JSON: {\"to\": email address if the user "
              "said one else \"\", \"subject\": short subject, \"body\": the email text}. "
              "Friendly and clear, not long. " + (f"Sign it as {name}. " if name else "")
              + (f"Write in this language: {lang}." if lang else "Write in the user's language."))
    words, _ = gemini_text(system, request)
    data = json.loads(words[words.find("{"): words.rfind("}") + 1])
    return {k: str(data.get(k, "")) for k in ("to", "subject", "body")}

def step_json(system, text, image, local_model=None):
    """One screen-control step: a JSON answer about a screenshot."""
    if local_model:
        body = json.dumps({"model": local_model, "stream": False, "format": "json", "think": False,
                           "messages": [{"role": "system", "content": system},
                                        {"role": "user", "content": text,
                                         "images": [base64.b64encode(image).decode()]}]}).encode()
        req = urllib.request.Request(OLLAMA + "/api/chat", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            answer = json.load(r)["message"]["content"]
    else:
        with open(KEY_FILE, encoding="utf-8-sig") as f:
            key = f.read().strip()
        body = json.dumps({
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [
                {"text": text},
                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(image).decode()}}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }).encode()
        out = None
        for i, model in enumerate(MODELS):
            req = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent", body,
                {"Content-Type": "application/json", "x-goog-api-key": key})
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    out = json.load(r)
                break
            except urllib.error.HTTPError as e:
                if e.code not in (400, 404, 429, 503) or i == len(MODELS) - 1:
                    raise
        answer = out["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(answer[answer.find("{"): answer.rfind("}") + 1])

no_thinking_option = set()  # models that refused the "think less" setting

def reply_so_far(text):
    """The part of "reply" that has arrived in a half-finished JSON answer:
    (words, finished, language)."""
    start = re.search(r'"reply"\s*:\s*"', text)
    if not start:
        return "", False, None
    raw = re.match(r'(?:[^"\\]|\\u[0-9a-fA-F]{4}|\\[^u])*', text[start.end():]).group(0)
    finished = text[start.end() + len(raw):][:1] == '"'
    try:
        words = json.loads('"' + raw + '"', strict=False)
    except ValueError:
        return "", False, None
    words = re.sub(r"[\ud800-\udfff]", "", words)  # half of an emoji
    lang = re.search(r'"lang"\s*:\s*"(\w\w)', text)
    return words, finished, lang.group(1) if lang else None

def stream(request, key, on_sentence=None):
    """Asks Gemini and hands over each sentence as soon as it is written,
    so the voice can start before the whole answer is ready."""
    tries = [(m, think) for m in MODELS for think in (True, False)]
    for i, (model, think) in enumerate(tries):
        if think == (model in no_thinking_option):
            continue
        config = {"responseMimeType": "application/json"}
        if think:
            config["thinkingConfig"] = {"thinkingLevel": "low" if MODELS[0] == SMART[0] else "minimal"}
        req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:streamGenerateContent?alt=sse",
            json.dumps({**request, "generationConfig": config}).encode(),
            {"Content-Type": "application/json", "x-goog-api-key": key})
        text, said = "", 0
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                for line in r:
                    if not line.startswith(b"data:"):
                        continue
                    for c in json.loads(line[5:]).get("candidates", [])[:1]:
                        for part in c.get("content", {}).get("parts", []):
                            if not part.get("thought"):
                                text += part.get("text", "")
                    if on_sentence:
                        words, finished, lang = reply_so_far(text)
                        ends = [m.end() for m in re.finditer(r"[.!?؟。][\"')]*\s+", words)
                                if m.end() - said >= 12]
                        upto = len(words) if finished else (ends[-1] if ends else said)
                        if words[said:upto].strip():
                            on_sentence(words[said:upto].strip(), lang)
                            said = upto
            return text
        except urllib.error.HTTPError as e:
            if e.code == 400 and think:
                no_thinking_option.add(model)
                continue
            if e.code not in (404, 429, 503) or i >= len(tries) - 2:
                raise
    raise RuntimeError("no Gemini model answered")

def ask(data, reply_lang, commands, style="", image=None, document=None, on_sentence=None):
    """data is typed text (str) or recorded speech (wav bytes); image is a JPEG;
    document is (mime type, bytes) for a dropped PDF or picture."""
    with open(KEY_FILE, encoding="utf-8-sig") as f:
        key = f.read().strip()
    if isinstance(data, str):
        part = {"text": data}
    else:
        part = {"inline_data": {"mime_type": "audio/wav",
                                "data": base64.b64encode(data).decode()}}
    system = PROMPT % ", ".join(commands) + "\n" + style
    if reply_lang:
        system += f"\nAlways write reply in this language: {reply_lang}."
    parts = [part]
    if image:
        parts.append({"inline_data": {"mime_type": "image/jpeg",
                                      "data": base64.b64encode(image).decode()}})
    if document:
        parts.append({"inline_data": {"mime_type": document[0],
                                      "data": base64.b64encode(document[1]).decode()}})
    request = {"systemInstruction": {"parts": [{"text": system}]},
               "contents": history[-20:] + [{"role": "user", "parts": parts}]}
    text = stream(request, key, on_sentence)
    result = json.loads(text)
    if result.get("heard"):
        history.extend([
            {"role": "user", "parts": [{"text": result["heard"]}]},
            {"role": "model", "parts": [{"text": text}]}])
        del history[:-20]
    return result

def clean(s):
    return "".join(c for c in s.lower() if c.isalnum())

def best(name, choices):
    """Closest match, so small spelling mistakes still work."""
    name = clean(name)
    if name in choices:
        return name
    starts = [c for c in choices if len(name) > 3 and name in c]
    if starts:
        return min(starts, key=len)
    found = difflib.get_close_matches(name, list(choices), 1, 0.75)
    return found[0] if found else None

PROTECTED = {"explorer", "python", "pythonw", "py", "pyw", "svchost", "csrss",
             "winlogon", "wininit", "services", "lsass", "dwm", "system"}
FORCE = {"discord", "steam", "rocketleague", "chrome", "msedge", "firefox", "spotify"}

def close_app(name):
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True,
                         text=True, errors="ignore").stdout
    running = {}
    for line in out.splitlines():
        image = line.split('","')[0].strip('"')
        stem = clean(image[:-4])
        if image.lower().endswith(".exe") and stem not in PROTECTED:
            running[stem] = image
    name = {"googlechrome": "chrome", "google": "chrome", "edge": "msedge",
            "obs": "obs64"}.get(clean(name), name)
    match = best(name, running)
    if not match:
        raise ValueError(f"not running: {name}")
    args = ["taskkill", "/im", running[match]]
    if match in FORCE:  # these only hide in the tray without /f
        args.append("/f")
    if subprocess.run(args, capture_output=True).returncode:
        raise ValueError(f"could not close {name}")

def open_url(url, source=None):
    if not url.startswith("https://"):
        raise ValueError("only https addresses are allowed")
    launcher.browse(url, source)
