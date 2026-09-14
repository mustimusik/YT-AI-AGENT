# Bedah/Cover Lagu (IG/reels)

Konten "bedah lagu": gabungan **video HP** (Dave, direkam sendiri) + **video
piano** (rekaman piano terpisah — bisa video HP kedua atau screen-recording
sesi les, TIDAK harus dari YouTube) jadi 1 video 2-tingkat (atas: Dave,
bawah: piano), disinkronin ke 1 **audio master** (mp3 lagu / stem hasil
isolasi), dikasih judul overlay.

Divalidasi end-to-end di 1 kasus nyata ("Cover Wedding March") — resepnya
ada di bagian [Alur terverifikasi](#alur-terverifikasi-contoh-wedding-march)
di bawah.

## Tools

### `sync_audio.py` — cari offset waktu antar 2 file
```powershell
py -3 sync_audio.py video_hp.mov video_piano.mp4
py -3 sync_audio.py video_hp.mov wedding_march.mp3 --search-start 3600 --search-window 150
```
Kerja pake **cross-correlation envelope** (RMS tiap 50ms), bukan raw
waveform — jauh lebih akurat lintas device/mic (tervalidasi: ncc 0.5-0.65
buat kasus nyata, vs ~0.15 kalau pake raw waveform). Terima kombinasi apa
aja: video-vs-video, video-vs-mp3, dll — ffmpeg yang extract audionya.
`--search-start`/`--search-window` buat mempercepat pencarian di file yang
panjang (jangan analisa semua kalau videonya 1 jam, potong ke rentang yang
relevan dulu). Cek angka `confidence (ncc)` di output — di bawah ~0.25
kemungkinan match salah, jangan dipercaya mentah-mentah.

### `separate_stems.py` — isolasi vocal+piano dari audio
```powershell
py -3 separate_stems.py video_atau_audio.mp4 --out stems --mix
```
Wraps Demucs (`htdemucs_6s`, satu-satunya model demucs yang punya stem
"piano" terpisah). Dipake kalau audio masternya harus DIPERAS dulu dari
video (mis. audio asli video piano ada vocal+instrumen lain campur) —
kalau udah ada mp3 bersih siap pakai (kayak kasus Wedding March), skip step
ini.

### `title_overlay.py` — generate PNG judul
```powershell
py -3 title_overlay.py "COVER WEDDING MARCH" "YANG MANIS" -o title.png --center-y 1057
```
Style FINAL yang udah di-ACC (JANGAN diubah balik ke versi lama): tiap baris
teks punya highlight merah SENDIRI yang ngikutin lebar teks baris itu (bukan
1 box gede buat semua baris), teks putih **stroke hitam** + **shadow tipis**,
font Arial Black (`C:/Windows/Fonts/ariblk.ttf` — Montserrat/Poppins ga ada
di mesin ini, ganti `FONT_PATH` di source kalau ada mesin lain yang punya).

## Alur terverifikasi (contoh Wedding March)

1. **Sync** video HP & video piano ke mp3 master:
   ```powershell
   py -3 sync_audio.py video_hp.mov wedding_march.mp3
   py -3 sync_audio.py video_piano.mp4 wedding_march.mp3 --search-start 3600 --search-window 150
   ```
   Confidence harus >0.4-an biar bisa dipercaya. Kalau video HP & video
   piano adalah 2 rekaman kontinyu dari sesi yang sama (real-time bareng),
   **offset di antara mereka KONSTAN** — jadi begitu tau titik sync buat
   bagian performance, titik sync buat bagian HOOK (sebelum main piano
   dimulai) tinggal digeser mundur sejumlah yang sama, ga perlu sync ulang.

2. **Cari batas kalimat hook dari transkrip**, jangan tebak detik:
   ```powershell
   py -3 ../video-tools/transcribe.py video_hp.mov hp_transcript.json --model small --lang id
   ```
   Baca `segments[].start/end` buat nemuin kalimat hook persis (kasus nyata:
   estimasi manual meleset 0.1-0.3 detik dari batas kalimat asli).

3. **Crop video piano SEKETAT tuts doang** — buang: (a) UI/ikon/info di atas
   keyboard, (b) body piano/watermark di bawah tuts. Cara nemuin batasnya:
   extract 1 frame, crop strip tipis di kandidat batas (`PIL Image.crop` +
   `resize` biar keliatan jelas) sebelum nentuin angka final — jangan nebak
   dari 1 frame utuh.

4. **Susun 2-tingkat + judul**, semua di-`fps=30` dulu sebelum `vstack`
   (BUG NYATA kalau kelewat: HP 30fps vs piano 25fps di-stack tanpa
   normalize fps bikin ffmpeg salah hitung durasi total, contoh: harusnya
   20s kebaca 110s). Posisi grup judul+piano di tier bawah: **nempel ke
   bawah panel Dave** (gap kecil ~20px), BUKAN di-center — sisa ruang kosong
   (karena piano-strip biasanya tipis) numpuk di bawah.

5. **Normalize loudness mp3** ke level yang sama kayak audio hook (HP asli):
   ```powershell
   py -3 ../video-tools/normalize_audio.py wedding_march.mp3 -o mp3_norm.mp4 --target-lufs -11
   ```
   Ukur dulu (`ffmpeg -af volumedetect`) level hook vs mp3 buat nentuin
   target LUFS yang pas — jangan pake -16 default mentah-mentah, sesuaikan
   ke sumber.

6. **Assembly**: hook (2-tier, audio asli HP) + performance (2-tier, audio
   mp3 yang udah di-normalize) → concat → overlay judul (persisten dari
   awal sampe akhir, di tier bawah).

## Varian layout: 2 tingkat vs 3 tingkat

**2 tingkat** (Dave + piano only — lihat [Alur terverifikasi](#alur-terverifikasi-contoh-wedding-march)
di atas, udah divalidasi end-to-end):
- Atas: video HP. Bawah: video piano (crop keyboard) + judul.
- Judul **persisten dari awal sampe akhir video**.

**3 tingkat** (Dave + piano + visual lagu — didesain, BELUM dieksekusi):
- Atas: video HP.
- Tengah: video piano (crop keyboard, sama teknik kayak 2-tier) + **judul
  ditaruh di atas panel piano ini**.
- Bawah: "visual lagu" — di-crop dari **region LAIN di frame video piano
  yang SAMA** (bukan file terpisah). Contoh: kalau sumbernya screen-recording
  sesi les yang punya beberapa sub-window (kayak kasus Wedding March), ambil
  salah satu sub-window itu (mis. POV piano dari sudut lain / suasana
  ruangan) sebagai crop terpisah.
- **Sync**: panel tengah & bawah = 2 crop berbeda dari 1 video piano yang
  sama → otomatis sinkron satu sama lain, ga perlu `sync_audio.py` di
  antara mereka. Cuma video HP yang tetep perlu dicari offset-nya ke video
  piano.
- **Judul beda aturan dari 2-tier**: muncul cuma pas hook/intro, **HILANG
  begitu piano mulai dimainkan** (nyisa 3 panel video polos tanpa overlay).
  Bukan persisten kayak di 2-tier — timing judul emang beda per layout.

## Keputusan yang udah di-ACC

- Audio final performance = **murni vocal+piano** (mp3 / stem hasil isolasi).
  Audio asli video piano dibuang total. Hook pakai audio asli HP (suara
  ngomong Dave).
- Layout dari detik 0 udah 2-tingkat (Dave + piano) — ga ada hook full-frame
  terpisah.
- Judul: selalu tanya dulu ke Dave ada teks siap pakai atau belum sebelum
  generate; posisi nempel bawah panel Dave, persisten sampe akhir video.
