# -*- coding: utf-8 -*-
"""Minimal GUI paste target, used to verify "global hotkey -> transcribe -> paste into focused input".

It opens a Tk window with a Text box.  Handy pastes the transcript via Ctrl+V when the
window is in the foreground; every change of the text box is appended to ui-target-log.txt.

Usage:
  python -X utf8 ui_test_target.py            (window title: "Handy Paste Target")
  python -X utf8 ui_test_target.py --out some/log.txt
"""
import argparse
import os
import sys
import time

import tkinter as tk

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui-target-log.txt"))
ap.add_argument("--title", default="Handy Paste Target")
args = ap.parse_args()
OUT = args.out

root = tk.Tk()
root.title(args.title)
root.geometry("720x260+60+60")
root.attributes("-topmost", True)

log_label = tk.Label(root, text="Pasted text will be logged to " + OUT, anchor="w")
log_label.pack(fill="x", padx=8, pady=4)

txt = tk.Text(root, height=8, width=70)
txt.pack(fill="both", expand=True, padx=8, pady=4)
txt.focus_set()

last_seen = {"v": ""}


def poll():
    cur = txt.get("1.0", "end-1c")
    if cur != last_seen["v"]:
        last_seen["v"] = cur
        with open(OUT, "a", encoding="utf-8") as f:
            f.write(cur + "\n---\n")
        log_label.config(text="Captured %d chars" % len(cur))
    root.after(200, poll)


with open(OUT, "w", encoding="utf-8") as f:
    f.write("target started %s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
poll()
root.after(1000, lambda: txt.focus_force())
root.mainloop()
