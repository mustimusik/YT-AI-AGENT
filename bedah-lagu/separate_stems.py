#!/usr/bin/env python3
"""
Isolasi vocal + piano dari audio video YouTube (buat konten "Bedah Lagu"),
pakai Demucs (htdemucs_6s — 6 stem: vocals, piano, guitar, bass, drums, other).

Usage:
    python separate_stems.py video_yt.mp4 --out stems/
    python separate_stems.py video_yt.mp4 --out stems/ --mix   # + vocals+piano digabung 1 file

Output:
    stems/htdemucs_6s/<nama>/vocals.wav
    stems/htdemucs_6s/<nama>/piano.wav
    stems/htdemucs_6s/<nama>/vocals_piano_mix.wav   (kalau --mix)

Butuh: demucs (`pip install demucs`), ffmpeg. Jalan di CPU (lebih lambat,
~beberapa menit per lagu 3-5 menit) kalau ga ada GPU CUDA.
"""
import argparse
import subprocess
import sys
from pathlib import Path


def run(cmd):
    print("+ " + " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)


def extract_audio(src, wav_path):
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(src), "-vn", "-ar", "44100", "-ac", "2", str(wav_path)])


def mix_stems(vocals, piano, out_path):
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(vocals), "-i", str(piano),
         "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=longest:normalize=0[a]",
         "-map", "[a]", str(out_path)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="video/audio sumber (mis. video YouTube)")
    ap.add_argument("--out", default="stems", help="folder output demucs")
    ap.add_argument("--model", default="htdemucs_6s",
                    help="model demucs (htdemucs_6s punya stem 'piano')")
    ap.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    ap.add_argument("--mix", action="store_true",
                    help="tambahin file gabungan vocals+piano")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.exists():
        sys.exit(f"File ga ketemu: {src}")
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # demucs bisa langsung makan video (dia extract audio sendiri via ffmpeg),
    # tapi lebih aman extract WAV eksplisit dulu biar ga gagal di container aneh.
    wav_path = out_dir / f"{src.stem}_src.wav"
    print("=== Extract audio dari video ===")
    extract_audio(src, wav_path)

    print(f"\n=== Separate stems ({args.model}, device={args.device}) ===")
    run([sys.executable, "-m", "demucs", "-n", args.model, "-d", args.device,
         "-o", str(out_dir), str(wav_path)])

    stem_dir = out_dir / args.model / wav_path.stem
    vocals = stem_dir / "vocals.wav"
    piano = stem_dir / "piano.wav"
    print(f"\nStem selesai di: {stem_dir}")
    print(f"  vocals: {vocals}")
    print(f"  piano : {piano}")

    if args.mix:
        mix_path = stem_dir / "vocals_piano_mix.wav"
        print("\n=== Gabung vocals + piano ===")
        mix_stems(vocals, piano, mix_path)
        print(f"  mix   : {mix_path}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"\nGagal: {e}")
