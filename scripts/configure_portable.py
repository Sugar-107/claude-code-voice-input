#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Patch a Handy **portable** install's settings_store.json for the recommended setup.

What it sets (all four were verified on Windows 11, AMD iGPU, no CUDA):
  * transcribe shortcut : alt+shift       (modifier-only; Handy does not accept two
                                           plain keys such as "space+v")
  * cancel shortcut     : escape
  * accelerator         : cpu             (CPU was ~5x faster than the Vulkan iGPU
                                           on SenseVoiceSmall Q8_0)
  * model               : handy-computer/SenseVoiceSmall-gguf/SenseVoiceSmall-Q8_0.gguf
  * language            : zh, chinese_script=simplified
  * paste               : ctrl_v (Ctrl+V into the focused window), auto_submit=false
  * autostart_enabled   : true            (Handy writes HKCU\\...\\Run itself on launch)
  * start_hidden        : true + show_tray_icon: true  (boot silently into the tray)

A portable Handy stores everything under <portable-dir>/Data/.
Run Handy once first (e.g. `handy.exe --list-devices`) so Data/settings_store.json exists.

Usage:
  python -X utf8 configure_portable.py --portable-dir D:/path/to/handy-portable [--model-id ID] [--shortcut alt+shift]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

DEFAULT_MODEL_ID = "handy-computer/SenseVoiceSmall-gguf/SenseVoiceSmall-Q8_0.gguf"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--portable-dir", required=True, help="directory containing handy.exe and Data/")
    ap.add_argument("--model-id", default=DEFAULT_MODEL_ID,
                    help="Handy model id (repo/filename) to select; see `handy --list-models`")
    ap.add_argument("--model-filename", default="SenseVoiceSmall-Q8_0.gguf",
                    help="model filename under Data/models/")
    ap.add_argument("--shortcut", default="alt+shift",
                    help="transcribe hotkey, e.g. alt+shift, ctrl+alt+space")
    ap.add_argument("--language", default="zh")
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
    })

    with open(store_path, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)

    print(f"[ok] patched {store_path}")
    print(f"     transcribe shortcut = {s['bindings']['transcribe']['current_binding']}")
    print(f"     accelerator         = {s['transcribe_accelerator']}  model = {s['selected_model']}")
    print(f"     autostart={s['autostart_enabled']} start_hidden={s['start_hidden']} tray={s['show_tray_icon']}")
    if not os.path.exists(model_path):
        print(f"[warn] model file not found yet: {model_path}\n"
              f"       Download it first (see README / scripts/download_model.py).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
