# Transcription Only

Pipeline ke-5: transkripsi video/audio doang, tanpa proses edit apapun.
Cocok kalau tujuannya cuma butuh naskah, subtitle file, atau referensi
timestamp — bukan bikin video baru.

## Alur

1. **Transkrip** (reuse `video-tools/transcribe.py` — faster-whisper, jalan
   lokal, word-level timestamp):
   ```powershell
   py -3 video-tools/transcribe.py input.mp4 transcript.json --model small --lang id
   ```
   Model: `tiny`/`base`/`small`/`medium`/`large-v3`/`large-v3-turbo` (makin
   gede makin akurat, makin lambat). `--lang id` di-set eksplisit, jangan
   auto-detect (sering salah kalau banyak code-switch Indo-Inggris).

2. **Export ke format yang dibutuhin** (`transcription/export_transcript.py`):
   ```powershell
   py -3 transcription/export_transcript.py transcript.json --srt out.srt
   py -3 transcription/export_transcript.py transcript.json --txt out.txt
   py -3 transcription/export_transcript.py transcript.json --plain out_plain.txt
   ```
   - `--srt` — file subtitle standar (`.srt`, ada timestamp), siap di-burn
     atau di-import ke editor video mana pun.
   - `--txt` — naskah per baris dengan timestamp `[mm:ss]` di depan tiap
     baris, gampang di-scan manual buat nyari bagian tertentu.
   - `--plain` — 1 paragraf polos tanpa timestamp, buat disalin ke dokumen/
     caption/keperluan lain.
   Bisa gabung beberapa flag sekaligus dalam 1 run.

## Kapan pakai `transcript.json` mentahnya langsung

Pipeline lain (YOUTUBE CUT, CLIPPER VIDEO, BEDAH/COVER LAGU) makan
`transcript.json` mentah (bukan `.srt`/`.txt`) karena butuh `words[]`
(timestamp per kata) buat logic cut/sync-nya. Kalau tujuannya emang mau
lanjut ke salah satu pipeline itu, stop di step 1 — nggak perlu export.

## Catatan kualitas

Model `small` udah lumayan akurat buat percakapan/ngajar biasa, tapi ada
typo di istilah musik/asing (mis. "voicing" ke-transkrip aneh, nama chord
kebalik). Kalau hasil transkrip mau dipublish langsung (subtitle burn-in,
caption resmi), proofread dulu — jangan percaya mentah-mentah.
