# Bedah Lagu (IG/reels)

Konten "bedah lagu": gabungan **video HP** (Dave, direkam sendiri) + **video
YouTube** (cover piano yang udah dipublish) jadi 1 video, dipotong ngikutin
naskah, dikasih caption + hook. Audio final = **vocal + piano hasil isolasi
dari video YouTube** (bukan audio asli video HP — itu cuma dipake visualnya).

## Alur

1. **Isolasi stem** dari audio video YouTube — pisahin vocal & piano dari
   instrumen lain (drum/bass/dll) pakai Demucs.
   ```powershell
   py -3 bedah-lagu/separate_stems.py video_yt.mp4 --out stems --mix
   ```
   Hasil: `stems/htdemucs_6s/video_yt_src/vocals.wav`, `piano.wav`, dan
   (kalau `--mix`) `vocals_piano_mix.wav` — ini yang jadi bahan audio final.

2. **Sync video HP ke timeline video YouTube** — cari offset waktu:
   ```powershell
   py -3 bedah-lagu/sync_audio.py video_hp.mp4 video_yt.mp4
   ```
   Kerja based on cross-correlation audio (asumsi video HP kerekam sambil
   video YouTube muter, jadi ada bleed suara yang sama buat dicocokin).
   Ke-tes akurat (offset buatan 7.000s -> kedeteksi 7.000s).

3. **Cut sesuai naskah** — *belum ada tool otomatis, nunggu contoh naskah
   asli dari editor* buat nentuin formatnya (per baris = 1 segmen? ada
   referensi ke video mana + timestamp?). Begitu ada contoh, dibikin
   `plan.json` (mirip `clipper-video/`) + script buat render-nya.

4. **Caption + hook** — nyusul setelah format naskah di atas jelas (kemungkinan
   reuse cara bikin PNG overlay kayak `make_subtitle_png.py` di riwayat
   editing Dave, atau drawtext kalau ffmpeg di mesin ini dukung — dicek
   ffmpeg 8.1.2 full build DUKUNG drawtext/libass, beda dari mesin Dave yang lama).

## Keputusan yang udah di-ACC

- Audio final = **murni vocal+piano dari YouTube** (hasil isolasi). Suara asli
  video HP dibuang total — semua penjelasan lewat caption teks, bukan narasi.
- Judul/hook: **selalu tanya dulu** ke Dave ada teks judul yang mau dipake
  atau belum; kalau belum, tawarin opsi, tunggu ACC baru generate overlay-nya.
  Font/ukuran/warna ngikutin referensi visual yang udah dikasih (merah bold
  rounded-box, teks putih bold all-caps, mirip contoh "COVER WEDDING MARCH
  YANG MANIS").

## Belum ada / nunggu

- Contoh naskah asli (format cut list).
- Tool cut-by-script + compositor vertikal (stack HP atas / YouTube-visual
  bawah) + caption otomatis.
