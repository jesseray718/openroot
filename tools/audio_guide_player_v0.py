#!/usr/bin/env python3
"""audio_guide_player_v0.py - Speak build instructions aloud for zero-literacy use.

TTS backend priority: termux-tts-speak > espeak-ng > espeak > pyttsx3 > visual fallback.
Reads steps from docs/visual_guides/*.json guide files via benefit_extractor catalog.

Usage:
    python3 audio_guide_player_v0.py --list              Show guides
    python3 audio_guide_player_v0.py shelter-f1          Play all steps aloud
    python3 audio_guide_player_v0.py shelter-f1 --step 3 Play single step
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

GUIDES_DIR = Path(__file__).resolve().parent.parent / "docs" / "visual_guides"


def detect_backend():
    if shutil.which("termux-tts-speak"):
        return ("termux", "termux-tts-speak")
    for name in ("espeak-ng", "espeak"):
        if shutil.which(name):
            return (name, name)
    try:
        import pyttsx3  # noqa: F401
        return ("pyttsx3", None)
    except ImportError:
        pass
    return ("visual-only", None)


def speak(text, backend, cmd):
    if backend == "termux":
        subprocess.run([cmd, "-s", text], timeout=120, check=False)
        return True
    if backend in ("espeak-ng", "espeak"):
        subprocess.run([cmd, "-s", "130", text], timeout=120, check=False)
        return True
    if backend == "pyttsx3":
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", 130)
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception:
            pass
    print("[VISUAL MODE] No TTS backend available.")
    print("Install one of: pkg install espeak-ng | pip install pyttsx3")
    print(text)
    return False


def load_kit(gid):
    cat_path = GUIDES_DIR / "catalog.json"
    if not cat_path.exists():
        return None
    with open(cat_path) as f:
        cat = json.load(f)
    entry = cat.get("guides", {}).get(gid)
    if not entry:
        return None
    gpath = GUIDES_DIR / entry.get("file", "")
    if not gpath.exists():
        return None
    with open(gpath) as f:
        return json.load(f)


def list_kits():
    cat_path = GUIDES_DIR / "catalog.json"
    if not cat_path.exists():
        print("No catalog found.")
        return
    with open(cat_path) as f:
        cat = json.load(f)
    print("Audio-capable guides:")
    for gid in sorted(cat.get("guides", {})):
        print("  " + gid)


def play(gid, only_step=None):
    spec = load_kit(gid)
    if spec is None:
        print("Unknown guide: " + gid)
        return 1

    backend, cmd = detect_backend()
    title = spec.get("title", gid)
    steps = spec.get("steps", [])

    print("PLAYING: " + title)
    print("Backend: " + backend)
    print("")

    ok = speak(title + ". " + str(len(steps)) + " steps.", backend, cmd)

    for st in steps:
        n = st.get("n", "?")
        if only_step is not None and int(n) != only_step:
            continue
        text = st.get("text", "")
        print("--- Step " + str(n) + " ---")
        speak(text, backend, cmd)
        if only_step is None:
            reply = input("[Enter=next / q=quit] ")
            if reply.strip().lower() == "q":
                break

    print("")
    print("Playback complete.")
    return 0 if ok else 0


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("--help", "-h"):
        print(__doc__)
        return 0
    if args[0] == "--list":
        list_kits()
        return 0

    gid = args[0]
    only_step = None
    if "--step" in args:
        idx = args.index("--step")
        if idx + 1 < len(args):
            try:
                only_step = int(args[idx + 1])
            except ValueError:
                pass
    return play(gid, only_step)


if __name__ == "__main__":
    sys.exit(main())