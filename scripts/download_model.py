#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download a (large) model file with parallel HTTP Range requests and verify SHA256.

Why this exists: GitHub / Hugging Face downloads can be very slow or unreachable
from some networks, and a plain single-stream download has no integrity check.
This script splits the file into N ranges, downloads them concurrently, and
refuses to finish unless the whole file matches the expected SHA256.

Usage:
  python -X utf8 download_model.py --url URL --out FILE --sha256 HEX [--threads 16]

Example (SenseVoiceSmall Q8_0, 241 MB, as used by Handy):
  python -X utf8 download_model.py \
    --url https://hf-mirror.com/handy-computer/SenseVoiceSmall-gguf/resolve/4a08b8e900b38a977e32eb08d5d0697d6e72ba04/SenseVoiceSmall-Q8_0.gguf \
    --out ./SenseVoiceSmall-Q8_0.gguf \
    --sha256 6c759ee4c9748c9b3f7a5a60ca74f0f7e685fb9d45d1378fce7cfd62f59adf29 \
    --threads 16
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import threading
import time
import urllib.request

USER_AGENT = "curl/8"


def head_size(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        total = int(r.headers["Content-Length"])
    return total


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for buf in iter(lambda: f.read(1024 * 1024), b""):
            h.update(buf)
    return h.hexdigest()


def download(url: str, out_path: str, expect_sha: str, threads: int) -> int:
    total = head_size(url)
    if os.path.exists(out_path) and os.path.getsize(out_path) == total:
        if sha256_file(out_path) == expect_sha:
            print("[done] already downloaded and sha256 matched")
            return 0

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    parts_dir = out_path + ".parts"
    os.makedirs(parts_dir, exist_ok=True)

    chunk = (total + threads - 1) // threads
    errors: list[str] = []
    done_bytes = [0]
    lock = threading.Lock()

    def worker(idx: int, start: int, end: int) -> None:
        part_path = os.path.join(parts_dir, f"{idx:03d}.part")
        want = end - start + 1
        for attempt in range(1, 7):
            have = os.path.getsize(part_path) if os.path.exists(part_path) else 0
            if have == want:
                with lock:
                    done_bytes[0] += have
                return
            if have > want:
                os.remove(part_path)
                have = 0
            try:
                rng = f"bytes={start + have}-{end}"
                req = urllib.request.Request(url, headers={"Range": rng, "User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=40) as resp, open(part_path, "ab") as f:
                    while True:
                        buf = resp.read(65536)
                        if not buf:
                            break
                        f.write(buf)
                        with lock:
                            done_bytes[0] += len(buf)
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] part {idx} attempt {attempt} failed: {exc}", flush=True)
                time.sleep(1.5 * attempt)
        errors.append(f"part {idx} incomplete")

    ts: list[threading.Thread] = []
    for i in range(threads):
        start = i * chunk
        end = min(total - 1, start + chunk - 1)
        if start > end:
            break
        t = threading.Thread(target=worker, args=(i, start, end), daemon=True)
        t.start()
        ts.append(t)

    while any(t.is_alive() for t in ts):
        time.sleep(2)
        print(f"[progress] {done_bytes[0] / total * 100:.1f}% ({done_bytes[0]}/{total})", flush=True)
    for t in ts:
        t.join()

    if errors:
        print("[FAIL]", errors)
        return 1

    with open(out_path, "wb") as out:
        for i in range(threads):
            p = os.path.join(parts_dir, f"{i:03d}.part")
            if not os.path.exists(p):
                continue
            with open(p, "rb") as f:
                while True:
                    buf = f.read(1024 * 1024)
                    if not buf:
                        break
                    out.write(buf)

    got = sha256_file(out_path)
    print(f"[sha256] got={got} expect={expect_sha} match={got == expect_sha}")
    print(f"[done] size={os.path.getsize(out_path)}")
    return 0 if got == expect_sha else 2


def main() -> int:
    ap = argparse.ArgumentParser(description="Parallel-range download with SHA256 verification")
    ap.add_argument("--url", required=True, help="direct download URL (must support Range + Content-Length)")
    ap.add_argument("--out", required=True, help="output file path")
    ap.add_argument("--sha256", required=True, help="expected SHA256 hex digest")
    ap.add_argument("--threads", type=int, default=8, help="parallel range workers (default 8)")
    args = ap.parse_args()
    return download(args.url, args.out, args.sha256.lower(), args.threads)


if __name__ == "__main__":
    sys.exit(main())
