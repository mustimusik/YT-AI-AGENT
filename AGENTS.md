# Routing untuk satu chat

Saat pengguna meminta proses video tetapi belum menyebut jenisnya, tanya terlebih dahulu:

> Mau pilih **YOUTUBE CUT**, **ADS VIDEO**, **CLIPPER VIDEO**, **BEDAH/COVER LAGU**, atau **TRANSCRIPTION ONLY**?

Setelah pengguna memilih, gunakan hanya alur yang sesuai:

- **YOUTUBE CUT**: gunakan `video-tools/`. Tujuannya merapikan rekaman yang sudah ada dengan membuang dead air, filler, retake, dan menyamakan volume. Opsional: review konten (lihat section di bawah) untuk memangkas berdasarkan relevansi/pengulangan materi, bukan cuma mekanis.
- **ADS VIDEO**: gunakan `ad-editor/`. Tujuannya menghasilkan iklan dari talking-head, naskah, dan B-roll dengan caption, zoom, cutaway, slide, serta CTA.
- **CLIPPER VIDEO**: gunakan `clipper-video/`. Tujuannya membuat klip vertikal utuh dari percakapan atau workshop: pilih satu konteks, buang dead air dan perpindahan kamera, lalu beri subtitle dan framing yang rapi.
- **BEDAH/COVER LAGU**: gunakan `bedah-lagu/`. Tujuannya menggabungkan video HP (talking head) dengan video piano (dan opsional visual lagu) jadi satu video sinkron, dengan audio master (mp3 atau stem yang diisolasi) menggantikan audio asli.
- **TRANSCRIPTION ONLY**: gunakan `transcription/` (reuse `video-tools/transcribe.py`). Tujuannya cuma transkripsi video/audio jadi naskah/subtitle/teks polos, tanpa proses edit video apapun.

Jangan menjalankan beberapa alur pada satu video kecuali pengguna secara eksplisit meminta proses dua tahap. Tinjau file JSON cut/EDL/clipper plan sebelum render final bila tersedia.

## Catatan penting: `video-tools/transcribe.py` dan VAD

VAD filter default OFF (bukan default library-nya) — pernah kejadian VAD
buang speech ASLI di awal video (bukan cuma silence sungguhan), yang
berujung bagian itu kepotong oleh `cutplan.py` karena dianggap tidak ada
kata di situ. Efeknya: kalimat/awal video kepotong tanpa jejak, dan ini
dipakai di 4 dari 5 pipeline (YOUTUBE CUT, CLIPPER VIDEO, BEDAH/COVER LAGU,
TRANSCRIPTION ONLY) — jangan nyalain `--vad` kecuali ada bukti sebaliknya
(halusinasi teks parah di jeda panjang/musik) untuk video spesifik itu.
Kalau hasil cut2 kelihatan aneh di bagian awal kalimat/video (kata
terpotong, awal ga jelas), curigai dulu ke sini: cek transcript.json-nya
mulai dari kapan, bandingkan sama audio asli di titik itu.

## Bersih-bersih file sampah setelah ACC (berlaku untuk SEMUA pipeline)

Begitu pengguna sudah ACC hasil akhir suatu video (final export disetujui,
tidak ada revisi lagi), tawarkan untuk menghapus file perantara/scratch dari
proses itu — jangan hapus otomatis tanpa nanya, tapi juga jangan dibiarkan
menumpuk tanpa ditawarkan. Yang dimaksud "sampah": tiap draft/revisi
sebelum yang final (`draft_v1.mp4`, `hookA_titled3.mp4`, dst), potongan
per-segmen sebelum di-concat (`a_top.mp4`, `bottom_raw.mp4`, dst), file
`_tmp`/`_work`/`scratch` sementara, frame/PNG preview yang dipakai buat
ngecek crop, dan file title/overlay versi lama yang sudah diganti. Yang
DIPERTAHANKAN: file output final yang di-ACC, dan file sumber (source
video/audio asli dari pengguna) — jangan pernah hapus sumber asli. Kalau
ada file antara yang kemungkinan besar dipakai ulang (mis. `transcript.json`
yang mahal di-generate ulang, atau `.cuts.json` buat referensi/re-render),
tanyakan juga apakah mau disimpan sebelum ikut dihapus.

## Aturan YOUTUBE CUT — review konten (opsional, di luar cutplan.py mekanis)

`cutplan.py` cuma mekanis: dead air, filler, retake mirip-teks, pola
interaksi/QnA. Dia TIDAK bisa menilai "penjelasan ini diulang", "topik ini
bisa dipangkas", "bagian ini kepanjangan" — itu butuh pemahaman isi, bukan
pattern matching, jadi harus dilakukan Claude membaca transkrip langsung,
BUKAN ditambah sebagai aturan regex baru di `cutplan.py`.

1. Tanya dulu ke pengguna kriteria pemangkasan yang diinginkan untuk video
   itu (mis. "buang tangent lebih dari 30 detik", "singkat bagian yang
   diulang", "fokus ke topik utama doang") — jangan mengasumsikan standar
   sendiri tanpa arahan, tiap pengguna/video bisa beda kriteria.
2. Baca `transcript.json` (teks penuh, bisa pakai `words[]` buat timestamp
   presisi) dan susun daftar usulan: tiap item punya `start`, `end`, dan
   `reason` singkat yang jelas (mis. "penjelasan sudah disebut di 2:10,
   pengulangan"). Sajikan daftar ini ke pengguna dan TUNGGU ACC per-item
   sebelum lanjut — jangan langsung render draft dari usulan sendiri.
3. Setelah disetujui (edit daftar sesuai feedback bila ada), simpan sebagai
   JSON `[{start, end, reason}, ...]` lalu render lewat
   `cutplan.py ... --content-kills daftar.json` (digabung dengan hasil
   mekanis dead-air/filler/retake seperti biasa).
4. Proses ini per-video — tidak ada "pembelajaran gaya" otomatis dari
   contoh editan lama; kriteria selalu datang dari instruksi pengguna saat
   itu.

## Aturan CLIPPER VIDEO

1. Bila pengguna memberi script yang sudah di-ACC, langsung ikuti script dan lanjutkan edit.
2. Bila belum ada script, transkripsikan video lalu ajukan draft berisi hook, konteks, kutipan bertimestamp, dan batas klip. Tunggu ACC eksplisit sebelum render.
3. Dalam Q&A, satu klip mengikuti satu penanya sampai semua bagian pertanyaannya terjawab. Jangan menghilangkan pertanyaan ABRSM, sertifikasi, atau subtopik lain dari penanya yang sama hanya demi durasi pendek. Pisahkan penanya berikutnya ke klip lain.
4. Pertahankan interaksi yang membangun konteks klip. Jangan memakai pola pemotongan Q&A otomatis dari `video-tools/cutplan.py` untuk flow ini.
5. Buang dead air konservatif dan seluruh footage saat kamera berpindah atau belum stabil. Jangan memotong di tengah kata; masuk kembali saat kamera sudah settle ke pembicara.
6. CLIPPER VIDEO memiliki dua format: **Clipper 1 Tingkat** memakai satu frame; **Clipper 2 Tingkat** memakai layar split ketika penanya berbicara—penjawab di atas dan penanya di bawah—kemudian kembali satu frame saat jawaban dimulai.
7. Untuk Clipper 2 Tingkat, tanya dahulu apakah user memiliki foto/video penjawab untuk panel atas. Jika tidak ada, gunakan cuplikan penjawab dari video sumber ketika kamera sudah settle dan penjawab diam/mendengar pertanyaan.
8. Ajukan judul sebelum render dan tunggu ACC judul. Tampilkan judul merah dengan teks putih selama penanya berbicara, lalu hilangkan saat jawaban dimulai. Semua format memakai subtitle kuning tebal per frasa, outline/shadow hitam, sekitar tengah frame, serta gradasi hitam tipis di tepi atas dan bawah.
9. Target durasi hasil vertikal Clipper 1 Tingkat dan Clipper 2 Tingkat adalah sekitar 60 detik. Jika pertanyaan atau jawaban terlalu panjang, ambil kalimat yang paling penting tanpa menghilangkan pokok pertanyaan atau jawaban yang dibutuhkan.
10. Sebelum final, lakukan visual QA pada hasil render. Tolak dan pilih ulang clip yang berisi kursi, ruangan kosong, layar, perpindahan kamera, atau wajah pembicara tidak terlihat.
11. Semua shot pembicara harus memakai crop yang menempatkan wajah dan tubuhnya di tengah frame. Untuk panel atas Clipper 2 Tingkat, gunakan video mute hanya bila penjawab terlihat sepanjang durasi; jangan memakai crop statis yang dapat membuat penjawab keluar frame.
12. Subtitle harus dicocokkan dengan audio asli pada setiap phrase. Jangan memakai teks hasil ASR yang belum diverifikasi atau mengubah maksud ucapan. Jika transkrip belum cukup jelas, perbaiki transkrip sebelum render.

## Aturan BEDAH/COVER LAGU

Detail lengkap + resep teknis ada di [bedah-lagu/README.md](bedah-lagu/README.md).

1. Bahan: video HP (talking head), video piano (rekaman piano terpisah —
   tidak harus dari YouTube), audio master (mp3 lagu atau stem hasil
   isolasi vocal+piano via `separate_stems.py`), dan opsional teks judul.
   Jika teks judul tidak diberikan, buat sendiri opsinya dan tunggu ACC
   sebelum digenerate — jangan asumsikan satu opsi langsung final.
2. Selalu tanya dulu ke pengguna DUA hal SEBELUM render (dan sebelum
   generate teks judul apapun — jangan generate dulu baru bilang "ini masih
   tebakan"): (a) layout **2 tingkat** (Dave + piano) atau **3 tingkat**
   (Dave + piano + visual lagu), dan (b) teks judul final apa (jika belum
   ada, tawarkan opsi dan tunggu jawaban sebelum generate overlay-nya).
3. Sinkronkan video HP ke video piano/audio master. `bedah-lagu/
   sync_audio.py` (cross-correlation envelope) cuma buat ESTIMASI AWAL —
   metode yang RELIABLE adalah mencocokkan transkrip kata-per-kata dari
   kedua video (`video-tools/transcribe.py` pada keduanya, cari kalimat
   yang identik muncul di dua transkrip, offset = selisih timestamp-nya,
   validasi silang pakai 2+ titik kalimat). Jangan percaya cross-correlation
   mentah walau confidence-nya terlihat tinggi — bisa cocok ke sinyal yang
   salah. **Jangan asumsikan offset konstan** sepanjang rekaman meski dari
   sesi yang sama: video HP bisa jadi sudah di-cut/di-trim (skip sebagian
   rekaman asli) sehingga offset melompat drastis antar segmen — sync ULANG
   tiap segmen secara independen. Untuk 3 tingkat, panel piano dan panel
   "visual lagu" berasal dari crop berbeda pada video piano YANG SAMA
   sehingga otomatis sinkron satu sama lain; hanya video HP yang perlu
   dicari offsetnya (per segmen).
4. Cari batas kalimat hook dari transkrip (`video-tools/transcribe.py`),
   jangan menebak timestamp secara manual.
5. Crop video piano seketat keyboard saja: buang UI/ikon/info di atas dan
   watermark/body piano di bawah. Verifikasi batas crop dengan mengekstrak
   frame dan memeriksa strip piksel di kandidat batas, jangan menebak dari
   satu frame penuh. Untuk panel "visual lagu" (3 tingkat) yang sumbernya
   video player (YouTube dkk) direkam via screen-share: crop juga harus
   membuang UI player (progress bar, tombol, judul video) — cek batas
   persis, bukan cuma area video secara umum.
6. Audio final segmen performance memakai audio master (mp3/stem), BUKAN
   audio asli video HP atau video piano. Audio hook (sebelum piano mulai
   dimainkan) memakai audio asli video HP. Samakan loudness (`video-tools/
   normalize_audio.py`) antara audio master dan audio hook supaya levelnya
   konsisten — ukur dulu levelnya, jangan pakai target LUFS default mentah.
7. Normalisasi frame rate semua sumber sebelum di-stack (`fps=30`) —
   perbedaan frame rate antar sumber menyebabkan ffmpeg salah menghitung
   durasi total saat vstack.
8. Layout **2 tingkat**: judul persisten dari awal sampai akhir video,
   ditempatkan menempel di bawah panel Dave (bukan di tengah dengan margin
   besar). Layout **3 tingkat**: panel HP di-crop TINGGI turun sampai
   langsung nempel ke panel piano (tanpa margin/gap hitam kosong di
   antaranya), dan judul jadi OVERLAY yang menempel di bagian bawah panel
   HP (bukan reserved black-space terpisah di tier piano — itu bikin gap
   hitam kelihatan pas judul disembunyikan). Judul HANYA muncul selama
   hook/intro — hilang begitu piano mulai dimainkan, menyisakan tiga panel
   video tanpa overlay. Jika panel "visual lagu" kehilangan kontennya di
   tengah durasi (mis. tab/window diganti saat rekaman), freeze di frame
   terakhir yang masih bagus untuk sisa durasi alih-alih menampilkan apa
   yang sebenarnya ada di sana (biasanya tampilan buruk: dialog UI, layar
   kosong).
9. Gaya judul memakai `bedah-lagu/title_overlay.py` versi final: tiap baris
   teks punya highlight merah sendiri mengikuti lebar baris tersebut (bukan
   satu kotak besar), teks putih dengan stroke hitam dan shadow tipis.
   Jangan kembali ke gaya kotak tunggal/glow tebal yang lebih lama.
10. Baik 2 maupun 3 tingkat sudah 2-tier/3-tier sejak detik pertama video
    (termasuk saat hook) — jangan membuat klip hook full-frame terpisah
    lalu baru berubah jadi split-screen di tengah video.

## Aturan TRANSCRIPTION ONLY

Detail lengkap ada di [transcription/README.md](transcription/README.md).

1. Transkrip pakai `video-tools/transcribe.py` (`--lang id` eksplisit,
   jangan auto-detect). Pilih model sesuai kebutuhan akurasi vs kecepatan
   (`small` cukup buat kebanyakan kasus, `large-v3`/`large-v3-turbo` kalau
   butuh presisi lebih dan ada waktu).
2. Tanya dulu ke pengguna format output yang dibutuhkan (`.srt` buat
   subtitle, `.txt` per baris dengan timestamp, atau teks polos satu
   paragraf) sebelum export — jangan asumsikan satu format kalau tidak
   disebutkan, `transcription/export_transcript.py` bisa hasilkan
   ketiganya sekaligus dalam satu run.
3. Kalau hasil transkrip akan dipakai buat subtitle burn-in atau publikasi
   resmi, ingatkan pengguna untuk proofread dulu — model kecil bisa salah
   di istilah musik/asing atau nama yang tidak umum.
4. Jangan lanjut ke proses edit video apapun di alur ini kecuali pengguna
   secara eksplisit meminta pindah ke pipeline lain.
