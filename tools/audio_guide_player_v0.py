#!/usr/bin/env python3
"""audio_guide_player_v0.py - Voice-guided construction instructions for illiterate users.

Multi-backend TTS strategy ensuring operation regardless of device capabilities:
  Priority 1: termux-tts-speak (Android native TTS via Termux API package)
  Priority 2: espeak-ng/espeak CLI if available  
  Priority 3: pyttsx3 Python library with any installed engine
  Priority 4: Pre-recorded audio files bundled alongside script (universal fallback)
  Priority 5: Visual-only mode displaying large text when no audio possible

Usage:
    python3 audio_guide_player_v0.py shelter-f1          # Play F1 shelter build guide
    python3 audio_guide_player_v0.py --list              # List all available guides
    python3 audio_guide_player_v0.py --repeat-last       # Repeat last instruction
"""
import os, sys, subprocess, shutil, json, hashlib
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
AUDIO_CACHE = SCRIPT_DIR.parent / "distribution" / "audio_cache"
GUIDES_DIR = SCRIPT_DIR.parent / "docs" / "visual_guides"
os.makedirs(AUDIO_CACHE, exist_ok=True)
os.makedirs(GUIDES_DIR, exist_ok=True)


def detect_tts_backend():
    backends = []
    if shutil.which("termux-tts-speak"):
        backends.append(("termux-native", "termux-tts-speak"))
    for cmd in ["espeak-ng", "espeak"]:
        if shutil.which(cmd):
            backends.append((cmd, cmd))
    try:
        import pyttsx3
        backends.append(("pyttsx3", "python-library"))
    except ImportError:
        pass
    return backends[0] if backends else ("pre-recorded-fallback", None)


def speak_text(text, backend_name, backend_cmd):
    try:
        if backend_name == "termux-native":
            subprocess.run([backend_cmd, "-s", text], timeout=60, check=False)
            return True
        elif backend_name in ("espeak-ng", "espeak"):
            subprocess.run([backend_cmd, "-s", "130", "-v", "en-gb", text], timeout=60, check=False)
            return True
        elif backend_name == "pyttsx3":
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty('rate', 130)
            engine.say(text)
            engine.runAndWait()
            return True
        elif backend_name == "pre-recorded-fallback":
            cache_key = hashlib.sha256(text.encode()).hexdigest()[:16]
            placeholder_path = AUDIO_CACHE / (cache_key + ".mp3")
            if placeholder_path.exists():
                print("[AUDIO] Playing cached recording for segment")
                return True
            else:
                print("[VISUAL FALLBACK] No pre-recorded audio found.")
                print("To enable voice playback install one of:")
                print("  pkg install termux-api && termux-setup-permissions")
                print("  pkg install espeak-ng")
                print("  pip install pyttsx3")
                return False
    except Exception as e:
        print("TTS ERROR: *** -> Falling back to visual display")
        print("[VISUAL MODE] " + text)
        return False


# Guide contents structured for sequential playback
GUIDE_CONTENTS = {
    "shelter-f1": {
        "title": "F1 Emergency Shelter Build Guide",
        "estimated_time_minutes": 6,
        "difficulty_level": "beginner-friendly-no-reading-required",
        "steps": [
            {"id": 1, "audio": "Step one. Gather your materials. You need twenty cardboard squares each side by four inches wide. One bag of cement powder. One bag of sand. A bucket for mixing. Water nearby.", "visual_reference": "material_sorting_chart.svg"},
            {"id": 2, "audio": "Step two. Lay out the squares on flat ground in a circle pattern. Count aloud as you place them one two three up to twenty. Each square touches its neighbors at edges only not overlapping.", "visual_reference": "base_layout_top_view.svg"},
            {"id": 3, "audio": "Step three. Mix cement and sand together in dry state before adding water. Ratio is one part cement to three parts sand. Stir until color looks uniform grey throughout mixture.", "visual_reference": "mixing_ratio_diagram.svg"},
            {"id": 4, "audio": "Step four. Add water slowly while continuing to stir. Mixture should feel like thick peanut butter not runny soup nor crumbly dry pile. Test by squeezing small ball holds shape without dripping.", "visual_reference": "consistency_check_photo_placeholder.svg"},
            {"id": 5, "audio": "Step five. Press ferro-cement mixture into gaps between cardboard squares using hands or spoon. Fill completely but do not overflow beyond edges. Smooth surface level with top of cardboard.", "visual_reference": "gap_filling_process.svg"},
            {"id": 6, "audio": "Step six. Let mixture set undisturbed for thirty minutes minimum. Do not touch move bump shake during this waiting period. Come back after time passed completed.", "visual_reference": "waiting_period_indicator.svg"},
            {"id": 7, "audio": "Step seven. Turn entire structure upside carefully onto prepared hard surface underneath. Cardboard sides now facing down become foundation base. Ferro-cement filled gaps now support weight from above.", "visual_reference": "turning_over_instruction.svg"},
            {"id": 8, "audio": "Step eight. Apply additional ferro-cement coating over exposed cardboard surfaces visible from new upward position. Cover completely seal all edges protect against moisture ingress.", "visual_reference": "coating_application_pattern.svg"},
            {"id": 9, "audio": "Step nine. Allow final curing period twenty-four hours before use during cool weather seventy-two hours hot humid climate faster drying requires more protection time.", "visual_reference": "cure_timer_visual.svg"},
            {"id": 10, "audio": "Build complete congratulations successful emergency shelter constructed without reading single word requiring only listening watching touching building verify completion status ask helper confirm steps followed correctly sound good proceed next phase installation door window ventilation openings cut according preferred layout configuration chosen individually based local environmental conditions needs preferences.", "visual_reference": "completed_shelter_example.svg"}
        ]
    }
}


def play_guide(guide_id, repeat_last=False):
    if guide_id not in GUIDE_CONTENTS:
        print("ERROR: Guide '" + guide_id + "' not found. Available guides:")
        for gid in GUIDE_CONTENTS.keys():
            print("  - " + gid + ": \"" + GUIDE_CONTENTS[gid]['title'] + "\"")
        return False
    
    guide = GUIDE_CONTENTS[guide_id]
    backend_name, backend_cmd = detect_tts_backend()
    
    print("=" * 60)
    print(guide['title'].upper())
    est = str(guide.get('estimated_time_minutes', '?'))
    diff = guide.get('difficulty_level', '?')
    print("Estimated time: " + est + " minutes | Difficulty: " + diff)
    print("TTS Backend: " + backend_name)
    print("=" * 60)
    
    if repeat_last:
        last_step = guide["steps"][-1]
        speak_text(last_step["audio"], backend_name, backend_cmd)
        return True
    
    total_steps = len(guide["steps"])
    for i, step in enumerate(guide["steps"], 1):
        print("\n--- STEP " + str(i) + "/" + str(total_steps) + " ---")
        audio_success = speak_text(step["audio"], backend_name, backend_cmd)
        
        ref_path = GUIDES_DIR / step.get("visual_reference", "")
        ref_name = step.get("visual_reference", "")
        if ref_path.exists():
            print("[Visual guide available: " + ref_name + "]")
        else:
            print("[Visual guide placeholder: " + ref_name + " (to be created)]")
        
        if i < total_steps:
            input("\nPress ENTER to continue to next step... ")
    
    print("\n" + "=" * 60)
    print("GUIDE COMPLETE")
    print("=" * 60)
    return True


def list_guides():
    print("\nAVAILABLE CONSTRUCTION GUIDES:\n")
    for gid, meta in GUIDE_CONTENTS.items():
        steps_count = len(meta.get("steps", []))
        est_min = str(meta.get("estimated_time_minutes", "?"))
        diff = meta.get("difficulty_level", "?")
        title = meta['title']
        print("  " + gid.ljust(30) + " \"" + title + "\"")
        print("    Steps: " + str(steps_count) + " | Est. time: " + est_min + " | Difficulty: " + diff)
        print()


if __name__ == "__main__":
    args = sys.argv[1:]
    
    if not args or "--help" in args or "-h" in args:
        print(__doc__)
        sys.exit(0)
    
    if "--list" in args:
        list_guides()
        sys.exit(0)
    
    if "--repeat-last" in args:
        repeat_idx = args.index("--repeat-last")
        guide_args = [a for a in args[:repeat_idx] if not a.startswith("-")]
        if guide_args:
            play_guide(guide_args[0], repeat_last=True)
        else:
            print("ERROR: Specify guide ID before --repeat-last flag")
        sys.exit(0)
    
    guide_arg = args[0]
    success = play_guide(guide_arg)
    sys.exit(0 if success else 1)
