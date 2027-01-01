"""Screen takeover: looks at the screen, does one step (click, type, scroll),
looks again, until the task is done. Like a person using your mouse.

Safety: it only starts after you say yes; say "stop" (or its name) to take the
wheel back, or throw the mouse into a screen corner; it never types passwords,
never pays, buys, sends, posts or deletes anything, and stops after 25 steps."""
import io, time

PROMPT = """You control a Windows PC to do the user's task, one step at a time, by looking at
a screenshot. Answer only JSON: {"say": short words to speak (or ""), "action": one of
"click", "double_click", "right_click", "type", "key", "scroll", "wait", "done", "stop",
"x": 0-1000, "y": 0-1000 (position on the screenshot, 0,0 top left, for clicks),
"text": text to type (for type), "key": key or combo like "enter", "ctrl+l" (for key),
"amount": scroll steps, negative is down (for scroll)}.
Rules: never type passwords, codes or card numbers; never press buy, pay, order, send,
post, publish, delete or confirm payment: stop and ask the user instead ("stop"). If a
sign in, captcha or anything risky appears, choose "stop" and say why. Say "done" when
the task is finished. Keep "say" very short."""

stop_now = False
BLOCKED = ("password", "card number", "cvv")

def screen_jpeg():
    from PIL import ImageGrab
    shot = ImageGrab.grab()
    small = shot.copy()
    small.thumbnail((1400, 1400))
    out = io.BytesIO()
    small.convert("RGB").save(out, "JPEG", quality=70)
    return out.getvalue(), shot.size

def run(task, ask_step, say, log, max_steps=25):
    """ask_step(system, text, image) returns the step dict from the brain."""
    global stop_now
    import pyautogui
    pyautogui.FAILSAFE = True  # mouse into a corner stops it
    stop_now = False
    done = []
    for number in range(1, max_steps + 1):
        if stop_now:
            return say("You've taken the wheel, sir.")
        image, (width, height) = screen_jpeg()
        note = f"Task: {task}\nSteps done so far: {'; '.join(done[-8:]) or 'none'}"
        step = ask_step(PROMPT, note, image)
        act = str(step.get("action", "stop")).lower()
        if step.get("say"):
            say(step["say"])
        log(f"Screen step {number}: {act} {step.get('text') or step.get('key') or ''}".strip())
        if act in ("done", "stop"):
            return
        if stop_now:
            return say("You've taken the wheel, sir.")
        x = int(float(step.get("x", 500)) / 1000 * width)
        y = int(float(step.get("y", 500)) / 1000 * height)
        try:
            if act == "click":
                pyautogui.click(x, y)
            elif act == "double_click":
                pyautogui.doubleClick(x, y)
            elif act == "right_click":
                pyautogui.rightClick(x, y)
            elif act == "type":
                text = str(step.get("text", ""))
                if any(b in task.lower() + text.lower() for b in BLOCKED):
                    return say("I won't type that one, sir. It's yours to enter.")
                pyautogui.write(text, interval=0.02) if text.isascii() else _paste(text)
            elif act == "key":
                pyautogui.hotkey(*str(step.get("key", "enter")).lower().replace(" ", "").split("+"))
            elif act == "scroll":
                pyautogui.scroll(int(step.get("amount", -5)) * 120, x, y)
            elif act == "wait":
                time.sleep(2)
        except pyautogui.FailSafeException:
            return say("Stopped: you moved the mouse to the corner.")
        done.append(f"{act} {step.get('text') or step.get('key') or ''}".strip())
        time.sleep(0.8)  # let the screen update
    say("That's as far as I go in one run, sir. Tell me to continue if you like.")

def _paste(text):
    """Arabic and other non-English text: through the clipboard."""
    import subprocess, pyautogui
    subprocess.run(["clip"], input=text.encode("utf-16-le"), check=False)
    pyautogui.hotkey("ctrl", "v")
