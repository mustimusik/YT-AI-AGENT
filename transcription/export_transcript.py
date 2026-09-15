#!/usr/bin/env python3
"""
Ubah transcript.json (hasil video-tools/transcribe.py) jadi format siap
pakai: .srt (subtitle), .txt (naskah polos per baris), atau .txt gabungan
(1 paragraf, tanpa timestamp).

Usage:
    python export_transcript.py transcript.json --srt out.srt
    python export_transcript.py transcript.json --txt out.txt
    python export_transcript.py transcript.json --plain out_plain.txt
    python export_transcript.py transcript.json --srt out.srt --txt out.txt

Bisa gabung beberapa flag output sekaligus dalam 1 run.
"""
import argparse
import json
from pathlib import Path


def fmt_srt_time(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments, out_path):
    lines = []
    for i, seg in enumerate(segments, 1):
        text = seg["text"].strip()
        if not text:
            continue
        lines.append(str(i))
        lines.append(f"{fmt_srt_time(seg['start'])} --> {fmt_srt_time(seg['end'])}")
        lines.append(text)
        lines.append("")
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def write_txt(segments, out_path):
    lines = []
    for seg in segments:
        text = seg["text"].strip()
        if not text:
            continue
        start = seg["start"]
        m, s = int(start // 60), int(start % 60)
        lines.append(f"[{m:02d}:{s:02d}] {text}")
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def write_plain(segments, out_path):
    text = " ".join(seg["text"].strip() for seg in segments if seg["text"].strip())
    Path(out_path).write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript", help="transcript.json dari video-tools/transcribe.py")
    ap.add_argument("--srt", help="output file .srt (subtitle, ada timestamp)")
    ap.add_argument("--txt", help="output file .txt (per baris, ada timestamp [mm:ss])")
    ap.add_argument("--plain", help="output file .txt (1 paragraf polos, tanpa timestamp)")
    args = ap.parse_args()

    if not (args.srt or args.txt or args.plain):
        raise SystemExit("Pilih minimal 1 output: --srt, --txt, atau --plain")

    data = json.load(open(args.transcript, encoding="utf-8"))
    segments = data["segments"]

    if args.srt:
        write_srt(segments, args.srt)
        print(f"Saved: {args.srt}")
    if args.txt:
        write_txt(segments, args.txt)
        print(f"Saved: {args.txt}")
    if args.plain:
        write_plain(segments, args.plain)
        print(f"Saved: {args.plain}")


if __name__ == "__main__":
    main()
