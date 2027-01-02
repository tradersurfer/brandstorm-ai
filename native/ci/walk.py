#!/usr/bin/env python3
"""Walks the installed test app on an Android emulator, the way a person would.

Taps by the words on screen, checks what comes up, and saves a picture of each
stop. It runs one real check with a made-up name, so the last part needs the
live site. Usage: walk.py OUT_DIR
"""
import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

APP = "co.jecigroup.namesift"
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
ROOT = Path(__file__).resolve().parents[1]
CONTENT = json.loads((ROOT / "androidApp/src/main/assets/content.json").read_text())
fails, shots = [], 0


def adb(*a, data=None):
    return subprocess.run(["adb", *a], input=data, capture_output=True, timeout=60).stdout


def nodes():
    for _ in range(4):
        x = adb("exec-out", "uiautomator", "dump", "/dev/tty").decode("utf-8", "replace")
        i, j = x.find("<?xml"), x.rfind("</hierarchy>")
        if i >= 0 and j > i:
            out = []
            for n in ET.fromstring(x[i:j + 12]).iter("node"):
                b = [int(v) for v in re.findall(r"-?\d+", n.get("bounds", ""))]
                out.append((n.get("text") or "", n.get("content-desc") or "", b))
            return out
        time.sleep(1)
    return []


def find(words, exact=False):
    for t, d, b in nodes():
        for s in (t, d):
            if s and (s == words if exact else words.lower() in s.lower()) and len(b) == 4 and b[3] > b[1]:
                return b
    return None


def wait(words, secs=12, exact=False):
    end = time.time() + secs
    while True:
        b = find(words, exact)
        if b or time.time() > end:
            return b


def scroll(up=False):
    a, b = ("900", "1700") if up else ("1700", "900")
    adb("shell", "input", "swipe", "540", a, "540", b, "350")
    time.sleep(0.6)


def reach(words, exact=False, tries=9):
    for _ in range(tries):
        b = find(words, exact)
        # Clear of the bottom tabs.
        if b and b[3] < 2130:
            return b
        scroll()
    return None


def tap(words, exact=False, far=False):
    b = reach(words, exact) if far else wait(words, exact=exact)
    if not b:
        fails.append("couldn't find “%s” to tap" % words)
        print("FAIL tap", words, flush=True)
        shot("missing")
        return False
    adb("shell", "input", "tap", str((b[0] + b[2]) // 2), str((b[1] + b[3]) // 2))
    time.sleep(0.9)
    return True


def see(words, secs=12, far=False):
    ok = bool(reach(words) if far else wait(words, secs))
    print("ok  " if ok else "FAIL", words, flush=True)
    if not ok:
        fails.append("didn't see “%s”" % words)
        shot("missing")


def not_see(words):
    ok = not find(words)
    print("ok   not" if ok else "FAIL still", words, flush=True)
    if not ok:
        fails.append("still shows “%s”" % words)


def write(text):
    adb("shell", "input", "text", text.replace(" ", "%s"))
    time.sleep(0.8)


def back():
    adb("shell", "input", "keyevent", "4")
    time.sleep(0.9)


def shot(name):
    global shots
    shots += 1
    (OUT / ("%02d-%s.png" % (shots, name))).write_bytes(adb("exec-out", "screencap", "-p"))


def seed():
    """Two saved checks and two ruled out names, all made up."""
    base = CONTENT["sample"]
    items = []
    for i, (name, verdict) in enumerate([("Larkfield Pantry", "clear"), ("Northfield Roasters", "caution")]):
        r = dict(base, name=name, compact=name.replace(" ", "").lower(), verdict=verdict, checked_at="2026-12-2%dT15:00:00+00:00" % (6 + i))
        items.append({"id": "s%d" % i, "result": r, "savedAt": 0})
    out = [
        {"key": "copperquill", "name": "Copperquill", "verdict": "conflict", "reasons": ["A live trademark uses this exact name."], "classes": [{"code": "043", "state": "exact", "exact": 1}], "checkedAt": "2026-12-28T15:00:00+00:00", "times": 2},
        {"key": "velvetanchor", "name": "Velvet Anchor", "verdict": "caution", "reasons": ["A similar trademark is live."], "classes": [{"code": "025", "state": "similar", "similar": 1}], "checkedAt": "2026-12-27T15:00:00+00:00"},
    ]
    x = "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
    for k, v in (("namesift.library.v1", {"items": items}), ("namesift.ruledout.v1", out)):
        x += '<string name="%s">%s</string>\n' % (k, escape(json.dumps(v)))
    adb("shell", "run-as %s sh -c 'mkdir -p shared_prefs && cat > shared_prefs/namesift.xml'" % APP, data=(x + "</map>\n").encode())


def start():
    adb("shell", "am", "start", "-W", "-n", APP + "/.android.MainActivity")


adb("shell", "settings", "put", "secure", "show_ime_with_hard_keyboard", "0")
seed()
start()

print("== check form")
see("Is the name free?", 40)
shot("check")
see("Pick up where you left off", far=True)
see("Northfield Roasters", far=True)
see("State registries", far=True)
shot("check-lower")

print("== menu")
scroll(up=True), scroll(up=True), scroll(up=True)
tap("Open menu")
see("Free plan")
see("Naming guides")
shot("menu")
tap("Industries")
see("What do you sell?")
see("Mobile apps, online software")
shot("industries")
tap("All 45 classes")
tap("Find a class")
write("25")
see("Class 25: Clothing")
not_see("Class 26")
back(), back()

print("== states, guides, sample")
tap("Open menu"), tap("State registries")
tap("We check it (6)")
see("Colorado")
not_see("Alabama")
shot("states")
back()
tap("Open menu"), tap("Naming guides")
tap("How to read your result")
see("The three calls")
shot("guide")
back(), back()
tap("Open menu"), tap("Sample report")
see("This name is made up")
see("For: Restaurants")
shot("sample")
tap("Needs a look", far=True)
see("Trademarks (USPTO)", far=True)
see("Read it for one industry", far=True)
shot("sample-filter")
back()

print("== search")
tap("Search the app")
write("carolina")
see("North Carolina")
see("South Carolina")
shot("search")
tap("North Carolina", exact=True)
see("You search it")
not_see("Alabama")
back()
tap("Clear"), tap("Names, guides")
write("refund")
tap("Can I get a refund?")
see("if you ask within 7 days")
back()
tap("Clear"), tap("Names, guides")
write("copperq")
tap("Copperquill")
see("Report not saved", far=True)
shot("ruledout-found")
back(), back()

print("== lists")
tap("Library", exact=True)
see("Save checks with Starter or Pro")  # free phones see the offer, not the paid tools
see("Find a saved name")
see("Larkfield Pantry")
tap("Hold", exact=True)
see("Northfield Roasters")
not_see("Larkfield Pantry")
shot("library")
tap("Ruled out", exact=True)
see("Velvet Anchor", far=True)
scroll(up=True), scroll(up=True)
tap("Any industry")
shot("ruledout-industries")
tap("Restaurants and catering", exact=True)
see("Copperquill", far=True)
not_see("Velvet Anchor")
shot("ruledout-filter")

print("== settings")
tap("Settings", exact=True)
see("Your checks")
tap("Not set: all kinds")
tap("Restaurants and catering", exact=True)
tap("Add a state")
tap("Find a state")
write("carolina")
tap("North Carolina", exact=True)
shot("states-picker")
tap("Done")
see("North Carolina")
shot("settings")
tap("Large text", far=True)
time.sleep(0.8)
shot("settings-large")
tap("Large text")
adb("shell", "am", "force-stop", APP)
start()
see("Is the name free?", 30)
see("Restaurants and catering")  # the industry stuck through a restart
see("North Carolina")

print("== a real check")
tap("Business or brand name")
write("Quillmoor Pantry")
back()
tap("CHECK IT", far=True)
shot("checking")
see("What to do next", 90)
see("For: Restaurants and catering", 5)
shot("result")
see("Quillmoor Pantry", 5)
tap("Trademarks", far=False)
see("Read it for one industry", far=True)
shot("result-trademarks")
back()
see("checks used this month", far=True)
shot("used")

print("== plans and prices")
adb("shell", "am", "force-stop", APP)
start()
see("Is the name free?", 30)
tap("Plans", exact=True)
see("$7.99 a month")
see("$14.99 a month", far=True)
not_see("$19")
not_see("$49")
shot("plans")
scroll(up=True), scroll(up=True)
tap("Yearly")
see("$79.90 a year")
see("$149.90 a year", far=True)
shot("plans-yearly")
# The button opens Stripe's checkout page. Nothing is typed or paid there.
scroll(up=True), scroll(up=True)
tap("GET STARTER")
time.sleep(4)
opened = "buy.stripe.com" in adb("shell", "dumpsys", "activity", "activities").decode("utf-8", "replace")
print("ok   checkout opened" if opened else "FAIL checkout didn't open", flush=True)
if not opened:
    fails.append("GET STARTER didn't open Stripe checkout")
shot("checkout")

log = adb("logcat", "-d", "-b", "crash").decode("utf-8", "replace")
if APP in log:
    fails.append("the app crashed")
    (OUT / "crash.txt").write_text(log)
summary = "all passed" if not fails else "FAILED:\n- " + "\n- ".join(fails)
(OUT / "result.txt").write_text(summary + "\n")
print(summary)
sys.exit(1 if fails else 0)
