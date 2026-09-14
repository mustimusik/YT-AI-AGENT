#!/usr/bin/env python3
"""
Cari offset waktu antara 2 file (video HP, video piano, ATAU audio master
mp3 — bisa kombinasi apa aja, ffmpeg yang extract audionya) berdasarkan
cross-correlation ENVELOPE (RMS tiap 50ms), bukan raw waveform.

Kenapa envelope, bukan raw waveform: raw waveform cross-correlation antar 2
rekaman beda mic/device kualitasnya jelek (normalized-corr cuma ~0.1-0.15,
gampang salah match). Envelope (kontur volume/ritme) jauh lebih robust lintas
device — di tes nyata (video HP vs video piano vs mp3 lagu yang sama) kasih
normalized-corr 0.5-0.65, konsisten & akurat.

Usage:
    python sync_audio.py video_hp.mp4 video_yt.mp4
    python sync_audio.py video_hp.mov wedding_march.mp3 --search-start 0 --search-window 60

Output: offset dalam detik. POSITIF artinya file KEDUA (b) harus dimulai
`offset` detik SETELAH awal file PERTAMA (a) buat sejajar — dengan kata lain,
posisi t=0 di file b berpadanan dengan t=offset di file a.
Kalau b lebih pendek dari rentang pencarian (mis. mp3 20s vs video 60s),
`offset` = titik di file PERTAMA (a) yang paling cocok sama AWAL file KEDUA (b).

Contoh pakai hasilnya:
    ffmpeg -ss <offset> -i video_a.mp4 ...   # video_a mulai dari titik yang match

Butuh: ffmpeg, numpy, scipy.
"""
import argparse
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import correlate

SR = 8000       # sample rate rendah cukup buat sync, cepet & hemat memori
HOP_SEC = 0.05  # resolusi envelope (50ms) — cukup presisi buat sync klip musik


def extract_mono_wav(src, out_wav, sr=SR, start=None, duration=None):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    if start is not None:
        cmd += ["-ss", str(start)]
    cmd += ["-i", str(src)]
    if duration is not None:
        cmd += ["-t", str(duration)]
    cmd += ["-ac", "1", "-ar", str(sr), "-c:a", "pcm_s16le", str(out_wav)]
    subprocess.run(cmd, check=True)


def load_wav(path):
    with wave.open(str(path), "rb") as w:
        n = w.getnframes()
        data = w.readframes(n)
    return np.frombuffer(data, dtype=np.int16).astype(np.float32)


def envelope(x, sr=SR, hop_sec=HOP_SEC):
    hop = int(hop_sec * sr)
    n = len(x) // hop
    if n == 0:
        return np.array([0.0])
    x = x[: n * hop].reshape(n, hop)
    return np.sqrt((x.astype(np.float64) ** 2).mean(axis=1))


def find_offset_envelope(a, b, hop_sec=HOP_SEC):
    """a, b: raw sample arrays (SR Hz). Return (offset_sec, confidence 0-1).
    offset_sec = posisi di `a` (detik) yang paling match sama AWAL `b`.
    Kalau b lebih panjang dari a, argumen ditukar otomatis & hasil dinegasikan."""
    swapped = False
    if len(b) > len(a):
        a, b = b, a
        swapped = True

    env_a = envelope(a, hop_sec=hop_sec)
    env_b = envelope(b, hop_sec=hop_sec)
    env_a = env_a - env_a.mean()
    env_b = env_b - env_b.mean()

    if len(env_a) < len(env_b):
        return 0.0, 0.0

    corr = correlate(env_a, env_b, mode="valid")  # len(env_a)-len(env_b)+1
    win = len(env_b)
    sq = np.cumsum(np.insert(env_a ** 2, 0, 0))
    local_energy = sq[win:] - sq[:-win]
    local_norm = np.sqrt(local_energy) + 1e-9
    b_norm = np.linalg.norm(env_b) + 1e-9
    ncc = corr / (local_norm * b_norm)

    best = int(np.argmax(ncc))
    offset = best * hop_sec
    confidence = float(ncc[best])

    if swapped:
        offset = -offset
    return offset, confidence


def sync_files(path_a, path_b, search_start=None, search_window=None):
    """Cari offset waktu antara 2 file media (video/audio apa aja yang ffmpeg
    bisa baca). Return (offset_sec, confidence). Lihat find_offset_envelope
    buat arti offset."""
    with tempfile.TemporaryDirectory() as td:
        wav_a, wav_b = Path(td) / "a.wav", Path(td) / "b.wav"
        extract_mono_wav(path_a, wav_a, start=search_start, duration=search_window)
        extract_mono_wav(path_b, wav_b, start=search_start, duration=search_window)
        a, b = load_wav(wav_a), load_wav(wav_b)
    offset, confidence = find_offset_envelope(a, b)
    if search_start:
        # offset yang dilaporin harus tetep relatif ke awal file ASLI (bukan
        # ke titik search_start), jadi nggak perlu dikoreksi -- extract_mono_wav
        # udah motong dari search_start, dan offset hasil correlate itu udah
        # dalam kerangka waktu window yang dipotong ini. Caller yang mau
        # global offset tinggal tambah search_start sendiri kalau perlu.
        pass
    return offset, confidence


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file_a")
    ap.add_argument("file_b")
    ap.add_argument("--search-start", type=float, default=None,
                    help="mulai analisa dari detik ke berapa di KEDUA file "
                         "(opsional, buat lompat ke bagian yang relevan di file panjang)")
    ap.add_argument("--search-window", type=float, default=None,
                    help="durasi window yang dianalisa dari search-start (detik). "
                         "Kosongkan = baca semua sampe abis (lambat buat file panjang!)")
    args = ap.parse_args()

    for p in (args.file_a, args.file_b):
        if not Path(p).exists():
            sys.exit(f"File ga ketemu: {p}")

    print("Extract audio buat sync (8kHz mono, envelope 50ms)...")
    offset, confidence = sync_files(
        args.file_a, args.file_b, args.search_start, args.search_window
    )

    base_a = args.search_start or 0.0
    print(f"\nOffset: {offset:+.3f} detik  |  confidence (ncc): {confidence:.3f}")
    if confidence < 0.25:
        print("[!] Confidence rendah — kemungkinan match SALAH. Coba perlebar "
              "--search-window, atau cek apakah 2 file ini emang punya audio "
              "yang overlap/mirip.")
    print(f"-> t={base_a + max(offset, 0):.3f}s di '{args.file_a}' berpadanan "
          f"dengan t={base_a + max(-offset, 0):.3f}s di '{args.file_b}'")


if __name__ == "__main__":
    main()
