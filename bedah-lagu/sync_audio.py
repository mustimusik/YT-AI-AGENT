#!/usr/bin/env python3
"""
Cari offset waktu antara 2 video (video HP vs video YouTube) berdasarkan
audio-nya, pakai cross-correlation. Buat kasus "Bedah Lagu": video HP
(biasa direkam sambil video YouTube muter / ada bleed suara yang sama)
perlu disejajarkan ke timeline video YouTube.

Usage:
    python sync_audio.py video_hp.mp4 video_yt.mp4
    python sync_audio.py video_hp.mp4 video_yt.mp4 --max-offset 120

Output: offset dalam detik. POSITIF artinya video_hp harus digeser MAJU
(dipotong bagian depannya / mulai lebih telat) sejumlah itu detik biar
sejajar sama video_yt. NEGATIF artinya video_hp harus dimulai lebih awal
(tambahin jeda/hitam di depan) sejumlah itu detik.

Cara pakai hasilnya di ffmpeg (kalau offset positif, video_hp mulai
duluan dibanding video_yt sejauh `offset` detik):
    ffmpeg -ss <offset> -i video_hp.mp4 ...   # buang <offset> detik pertama

Butuh: ffmpeg, numpy, scipy.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.signal import correlate, resample


SR = 8000  # sample rate rendah cukup buat sync, cepet & hemat memori


def extract_mono_wav(src, out_wav, sr=SR):
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
         "-ac", "1", "-ar", str(sr), "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
    )


def load_wav(path):
    import wave
    with wave.open(str(path), "rb") as w:
        n = w.getnframes()
        data = w.readframes(n)
    return np.frombuffer(data, dtype=np.int16).astype(np.float32)


def find_offset(a, b, sr):
    """Return lag (detik) sehingga a[t] paling mirip b[t + lag].
    lag positif -> a harus digeser maju (a mulai lebih telat dari b)."""
    a = a - a.mean()
    b = b - b.mean()
    corr = correlate(b, a, mode="full")
    lags = np.arange(-len(a) + 1, len(b))
    best = lags[np.argmax(corr)]
    return best / sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video_hp")
    ap.add_argument("video_yt")
    ap.add_argument("--max-offset", type=float, default=None,
                    help="batasin pencarian offset ke +/- N detik (opsional, "
                         "buat mempercepat & menghindari false-match)")
    args = ap.parse_args()

    hp, yt = Path(args.video_hp), Path(args.video_yt)
    for p in (hp, yt):
        if not p.exists():
            sys.exit(f"File ga ketemu: {p}")

    with tempfile.TemporaryDirectory() as td:
        wav_hp, wav_yt = Path(td) / "hp.wav", Path(td) / "yt.wav"
        print("Extract audio buat sync (8kHz mono)...")
        extract_mono_wav(hp, wav_hp)
        extract_mono_wav(yt, wav_yt)

        a = load_wav(wav_hp)
        b = load_wav(wav_yt)

        if args.max_offset:
            pad = int(args.max_offset * SR)
            # crop biar cross-correlation ga nyasar ke match di luar rentang wajar
            a = a[: min(len(a), pad * 2 + int(30 * SR))]
            b = b[: min(len(b), pad * 2 + int(30 * SR))]

        print(f"Cross-correlating ({len(a)/SR:.1f}s vs {len(b)/SR:.1f}s)...")
        offset = find_offset(a, b, SR)

    print(f"\nOffset: {offset:+.3f} detik")
    if offset > 0:
        print(f"-> video_hp mulai LEBIH TELAT {offset:.3f}s dibanding video_yt.")
        print(f"   Buat sejajarin: potong {offset:.3f}s pertama dari video_yt,")
        print(f"   ATAU tambahin {offset:.3f}s hitam/jeda di depan video_hp.")
        print(f"   ffmpeg -ss {offset:.3f} -i video_yt.mp4 ...")
    elif offset < 0:
        print(f"-> video_hp mulai LEBIH CEPAT {-offset:.3f}s dibanding video_yt.")
        print(f"   ffmpeg -ss {-offset:.3f} -i video_hp.mp4 ...")
    else:
        print("-> udah sejajar, ga perlu digeser.")


if __name__ == "__main__":
    main()
