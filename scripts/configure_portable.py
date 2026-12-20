#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Patch a Handy **portable** install's settings_store.json for the recommended setup.

What it sets (all verified on Windows 11, AMD iGPU, no CUDA):
  * transcribe shortcut : alt+shift    (modifier-only; Handy does not accept two plain
                                        keys such as "space+v")
  * cancel shortcut     : escape
  * accelerator         : cpu          (CPU was ~5x faster than the Vulkan iGPU
                                        on SenseVoiceSmall Q8_0)
  * model               : Qwen3-ASR-0.6B Q8_0 (most accurate practical zh+en model
                          tested on CPU; see README §4.2)
  * language            : zh, chinese_script=simplified
  * paste               : ctrl_v (Ctrl+V into the focused window), auto_submit=false
  * custom_words        : GitHub / Claude Code / readme / skill ... (helps mixed zh+en)
  * always_on_microphone + lazy_stream_close : keep the mic stream open so recording
                          starts in ~4 ms instead of 0.7-1.4 s, and no speech is cut off
  * extra_recording_buffer_ms : 400 (capture trailing audio after the stop tap)
  * model_unload_timeout : never (no model reload latency between recordings)
  * autostart_enabled    : true (Handy writes HKCU\\...\\Run itself on launch)
  * start_hidden         : true + show_tray_icon: true (boot silently into the tray)

A portable Handy stores everything under <portable-dir>/Data/.
Run Handy once first (e.g. `handy.exe --list-devices`) so Data/settings_store.json exists.

Usage:
  python -X utf8 configure_portable.py --portable-dir D:/path/to/handy-portable
  python -X utf8 configure_portable.py --portable-dir D:/path/to/handy-portable \
      --model-id handy-computer/Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf \
      --model-filename Qwen3-ASR-0.6B-Q8_0.gguf
"""
from __future__ import annotations

import argparse
import json
import os
import sys

DEFAULT_MODEL_ID = "handy-computer/Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf"
DEFAULT_MODEL_FILENAME = "Qwen3-ASR-0.6B-Q8_0.gguf"
DEFAULT_CUSTOM_WORDS = ["GitHub", "Claude Code", "readme", "skill", "CLI"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--portable-dir", required=True, help="directory containing handy.exe and Data/")
    ap.add_argument("--model-id", default=DEFAULT_MODEL_ID,
                    help="Handy model id (repo/filename) to select; see `handy --list-models`")
    ap.add_argument("--model-filename", default=DEFAULT_MODEL_FILENAME,
                    help="model filename under Data/models/")
    ap.add_argument("--shortcut", default="alt+shift",
                    help="transcribe hotkey, e.g. alt+shift, ctrl+alt+space")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--custom-words", default=",".join(DEFAULT_CUSTOM_WORDS),
                    help="comma separated custom words (vocabulary hints)")
    ap.add_argument("--no-always-on", action="store_true",
                    help="do not set always_on_microphone (default: on)")
    args = ap.parse_args()

    store_path = os.path.join(args.portable_dir, "Data", "settings_store.json")
    if not os.path.exists(store_path):
        print(f"[error] not found: {store_path}\n"
              f"        Run `handy.exe --list-devices` in {args.portable_dir} once to create Data/, then re-run.")
        return 2

    with open(store_path, "r", encoding="utf-8") as f:
        store = json.load(f)
    s = store.setdefault("settings", {})

    bindings = s.setdefault("bindings", {})
    bindings.setdefault("transcribe", {"id": "transcribe", "name": "Transcribe",
                                       "description": "Converts your speech into text.",
                                       "default_binding": "ctrl+space"})
    bindings["transcribe"]["current_binding"] = args.shortcut
    bindings.setdefault("cancel", {"id": "cancel", "name": "Cancel",
                                   "description": "Cancels the current recording.",
                                   "default_binding": "escape"})
    bindings["cancel"]["current_binding"] = "escape"

    model_path = os.path.join(args.portable_dir, "Data", "models", args.model_filename)
    custom_words = [w.strip() for w in args.custom_words.split(",") if w.strip()]

    s.update({
        "selected_model": args.model_id,
        "onboarding_completed": True,
        "transcribe_accelerator": "cpu",
        "transcribe_gpu_device": None,
        "selected_language": args.language,
        "chinese_script": "simplified",
        "shortcut_activation": "hold_or_toggle",
        "hold_threshold_ms": 300,
        "paste_method": "ctrl_v",
        "auto_submit": False,
        "auto_submit_key": "enter",
        "clipboard_handling": "dont_modify",
        "autostart_enabled": True,
        "start_hidden": True,
        "show_tray_icon": True,
        "audio_feedback": False,
        "vad_enabled": True,
        "overlay_style": "live",
        "long_form_chunking": True,
        "model_unload_timeout": "never",
        "extra_recording_buffer_ms": 400,
        "custom_words": custom_words,
    })
    if not args.no_always_on:
        s["always_on_microphone"] = True
        s["lazy_stream_close"] = True
    else:
        s["always_on_microphone"] = False

    with open(store_path, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)

    print(f"[ok] patched {store_path}")
    print(f"     transcribe shortcut = {s['bindings']['transcribe']['current_binding']}")
    print(f"     accelerator         = {s['transcribe_accelerator']}  model = {s['selected_model']}")
    print(f"     autostart={s['autostart_enabled']} start_hidden={s['start_hidden']} tray={s['show_tray_icon']}")
    print(f"     always_on_microphone={s.get('always_on_microphone')} lazy_stream_close={s.get('lazy_stream_close')} "
          f"unload={s.get('model_unload_timeout')} buffer_ms={s.get('extra_recording_buffer_ms')}")
    if not os.path.exists(model_path):
        print(f"[warn] model file not found yet: {model_path}\n"
              f"       Download it first (see README / scripts/download_model.py).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
