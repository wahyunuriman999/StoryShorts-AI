# StoryShorts AI 4.1 beta

Sutradarai animasi vertikal dari ide atau video acuan. Mulai dari apa yang harus dipahami penonton. Buat dan uji adegan paling sulit, lalu rakit episode dengan suara yang sudah dipilih.

<p align="center">
  <img src="docs/frames/jatah.jpg" alt="Aturan promo di dekat donat" width="30%">
  <img src="docs/frames/nina.jpg" alt="Nina memeriksa penyamaran" width="30%">
  <img src="docs/frames/kumis.jpg" alt="Kumis pelanggan terlepas sebelah" width="30%">
</p>

**[Panduan agen](skills/direct-story-shorts/SKILL.md) · [Cara produksi dan uji A/B](skills/direct-story-shorts/references/cutroom.md) · [Bedah acuan 4 menit dan hasil pengujian](docs/Jatah-Bapak.md)**

## Workflow produksi untuk AI

Gunakan [panduan workflow](skills/direct-story-shorts/references/workflow.md) dan [perintah untuk agen](AGENTS.md). Mulai dengan instruksi ini di percakapan yang menyertakan video acuan.

> Gunakan $direct-story-shorts untuk membuat satu episode orisinal dengan video terlampir sebagai standar minimum. Pertahankan cakupan dan durasinya. Jalankan workflow sampai seluruh pekerjaan yang bisa dilakukan selesai. Uji adegan tersulit dahulu. Perbaiki setiap kegagalan pada sumbernya dan periksa ulang ekspor terbaru. Tunjukkan bukti dengan waktu putar dan pisahkan hasil teknis dari penilaian penonton.

| Tahap | Bukti untuk melanjutkan |
|---|---|
| 1 · Brief | Sasaran, penonton, logika, tampilan dan suara. Bila ada acuan, catat lima momen beserta waktunya. |
| 2 · Rencana | Jadwal, kontinuitas, durasi, petunjuk dan respons yang masuk akal |
| 3 · Uji adegan | Klip bagian tersulit, dua pilihan arahan dan hasil pengamatan pada waktu tertentu |
| 4 · Produksi | Render atau MP4 dari editor, dengan sumber suara dan gambar yang dinyatakan |
| 5 · Pemeriksaan teknis | Kesesuaian rencana, fps, ukuran, durasi, layar hitam, gambar beku, celah dan tingkat audio |
| 6 · Tinjauan | Gambar tanpa suara, audio mono, putar gabungan 1×, delapan aspek kreatif dan izin |
| 7 · Panel | Tiga penonton independen untuk membandingkan hasil akhir dengan acuan |
| 8 · Penyerahan | Periksa lagi bahwa video, rencana dan bukti masih sesuai versi yang ditinjau |

### Coba dengan cerita 15 detik

Pada [Dua Ongkos](examples/workflow/plan.json), penumpang membayar dua ongkos saat seorang ibu menunduk mencari uang. Sopir menolak uang si ibu. Rencana enam shot melacak siapa yang menyaksikan pembayaran, kapan ibu tahu dan ke mana ketiga lembar uang berpindah.

Jalankan dari root repo dengan Python 3.12. Contoh rencana ini dapat diuji tanpa Blender atau model suara.

```sh
W=skills/direct-story-shorts/scripts/workflow.py
python3 "$W" init build/angkot --goal plan --plan examples/workflow/plan.json --brief examples/workflow/brief.json
python3 "$W" run build/angkot
```

Hasil yang diharapkan adalah `PLAN_READY` untuk 450 frame pada 30 fps. Lihat lokasi `folder` di `build/angkot/status.json` untuk membuka arahan gambar, jadwal suara, takarir dan perubahan keadaan. Ulangi perintah kedua saja saat meneruskan proyek.

### Baca hasil sebelum menyerahkan

Untuk film gunakan `--goal delivery`, untuk eksperimen gunakan `--goal preview`. Tambahkan `--reference acuan.mp4` jika acuan adalah standar minimum. [Lihat urutan perintah produksi](skills/direct-story-shorts/references/workflow.md). Perintah masing-masing mesin di bawah juga bisa digunakan untuk eksperimen dan menyiapkan aset.

- `WAITING` berarti bukti masih kurang. `REWORK` berarti ada kegagalan yang perlu diperbaiki. `ERROR` menunjukkan masukan atau proses gagal.
- `PLAN_READY` hanya untuk rencana. `PREVIEW_ONLY` hanya untuk pratinjau. `READY_FOR_DELIVERY` berarti pemeriksaan internal lulus tanpa pembandingan.
- `UNVERIFIED` berarti panel belum lengkap. `PANEL_PREFERRED_SCENE` atau `PANEL_PREFERRED_FILM` berlaku hanya untuk versi yang dipilih panel tersebut. Identitas penilai, kejujuran catatan dan izin aset tetap memerlukan verifikasi nyata.

[Empat hasil uji](examples/workflow/runs.json) menunjukkan mengapa hasil teknis perlu dibaca bersama tujuan. Rencana 16,8 detik ditolak sebagai episode untuk acuan 248,63 detik. Sebagai pratinjau, video yang sama berhenti di tinjauan karena lembar pengamatan sengaja dibiarkan kosong. Episode 240 detik lolos durasi, tetapi metadata suara demo menghalangi kelulusan produksi. Contoh angkot mencapai tujuan rencana tanpa membuat video.

## Pilih jenis produksi

| Kebutuhan | Rencana | Aset |
|---|---|---|
| Komedi pelanggan yang menyamar | [Jatah Bapak](skills/direct-story-shorts/assets/jatah.json) | Blender membuat tokoh, properti, tangan, ekspresi, lampu dan kamera. Contoh suara sintetis hanya untuk prototipe. |
| Tokoh dan lokasi bebas | [Tunggu Sebentar](skills/direct-story-shorts/assets/peron-hujan.json) atau [Sama-Sama Dua](examples/cutroom/struk.json) | Sediakan klip final per shot, WAV per dialog dan lapisan suara. Pilih pengambilan gambar lewat kolom `take`. |
| Keluarga dan sinyal cahaya | [Tiga Kedipan](skills/direct-story-shorts/assets/pulang.json) | Renderer C++ untuk tiga tokoh di dermaga. |
| Kedai atau peron dua tokoh | [Bayar Pakai Apa?](skills/direct-story-shorts/assets/kedai.json) | Panggung Blender dengan gerak yang diprogram per pose. |

> Gunakan $direct-story-shorts. Buat komedi 18 detik tentang dua struk tertukar. Penonton perlu membaca buktinya sebelum pegawai bicara. Uji dari layar ponsel tanpa suara, lalu dari suara saja. Tunjukkan revisi jika bukti terlambat atau reaksi mendahului penyebab.

Dari direktori repo di Linux atau WSL, siapkan Python 3.12 dalam lingkungan virtual, FFmpeg dengan x264, FFprobe dan Blender 4.3 untuk merender toko.

```sh
S=skills/direct-story-shorts
python3 -m pip install -r "$S/scripts/requirements.txt"
python3 "$S/scripts/cutroom.py" examples/cutroom/struk.json --backend clips --check --out build/struk
python3 "$S/scripts/cutroom.py" "$S/assets/jatah.json" --check --out build/cek
python3 "$S/scripts/demo_voice.py" --out models
python3 "$S/scripts/cutroom.py" "$S/assets/jatah.json" --model models/id_ID-news_tts-medium.onnx --out build/donat --boards
python3 "$S/scripts/cutroom.py" "$S/assets/jatah.json" --out build/donat --resume
```

Lihat `takes.md` dan `continuity.json` sebelum mengambil gambar. Untuk produksi gunakan suara dengan izin yang sesuai. Periksa [asal dan ketentuan demo suara](https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/MODEL_CARD). Untuk peredaman noise, pasang OIDN dan tambahkan `--denoise` pada kedua perintah render seperti di panduan.

## Tentukan apa yang perlu direvisi

```sh
python3 "$S/scripts/screening.py" prepare acuan.mp4 kandidat.mp4 --scope film --out build/panel
python3 "$S/scripts/screening.py" judge acuan.mp4 kandidat.mp4 --out build/panel --ballots vote-1.json vote-2.json vote-3.json
```

Gunakan `--scope scene` untuk dua cuplikan sebanding. `--prototype` menandai pengganti sementara. Kode keluar 2 berarti ada revisi atau penilaian yang tertunda. Tiga formulir HTML lokal menukar posisi A/B, mencocokkan isi berkas dan menyeimbangkan tingkat audio. Pada setiap aspek, penilai mencatat dua waktu dan alasan. Baca daftar revisi di `decision.json`. Hanya nyatakan preferensi panel pada versi dan lingkup yang benar-benar mereka tonton. Tes otomatis tidak membuktikan mutu artistik.

## Katalog episode

<p align="center">
  <img src="docs/frames/serah.jpg" alt="Laras menyerahkan lentera kepada Bimo" width="30%">
  <img src="docs/frames/ayah.jpg" alt="Ayah mengamati dermaga dari kapal" width="30%">
  <img src="docs/frames/kapal.jpg" alt="Balasan kode dari kapal" width="30%">
</p>

**[Tiga Kedipan](docs/Tiga-Kedipan.md) · [Panduan agen](skills/direct-story-shorts/SKILL.md) · [Naskah lengkap](skills/direct-story-shorts/assets/pulang.json) · [Hasil ukur](examples/kedipan/report.json) · [Pola cahaya](examples/kedipan/pulses.json)**

## Episode empat menit

Dalam *Tiga Kedipan*, dua saudara membawa lentera ke dermaga untuk menjemput ayah mereka. Identitas keluarga dibuktikan lewat pola cahaya yang harus terlihat dari dua arah. Episode ini memuat 70 shot, 56 ucapan, tiga tokoh dan lima lokasi pada 1080 × 1920, 24 fps. Tokoh 3D bersendi bergerak di atas latar ilustrasi. Model suara demo yang sama diolah untuk ketiga peran.

> Gunakan $direct-story-shorts. Arahkan episode empat menit tentang dua saudara yang ingin dikenali Ayah dari kapal. Tunjukkan kerusakan, perbaikan dan perpindahan lentera dengan jelas tanpa dialog. Periksa pola cahaya pada hasil MP4 dan bandingkan akting serta suara dengan video acuan.

Jalankan dari direktori utama di Linux atau WSL. Siapkan Python 3.12 dalam lingkungan virtual, g++ dengan C++17, FFmpeg 7 dengan libass dan libx264, FFprobe dan fon DejaVu Sans serta Serif. Model demo untuk evaluasi nonkomersial. Unduhan model memerlukan jaringan.

```sh
python3 -m pip install -r skills/direct-story-shorts/scripts/requirements.txt
python3 skills/direct-story-shorts/scripts/lantern.py skills/direct-story-shorts/assets/pulang.json --out build/kedip --check
python3 skills/direct-story-shorts/scripts/demo_voice.py --out models
python3 skills/direct-story-shorts/scripts/lantern.py skills/direct-story-shorts/assets/pulang.json --out build/kedip --model models/id_ID-news_tts-medium.onnx --direct-voice --jobs 3
python3 skills/direct-story-shorts/scripts/signals.py build/kedip/film.mp4 --out build/kedip/pulses.json
```

Buka `build/kedip/film.mp4` dan bandingkan dengan `report.json`, `continuity.json` serta `pulses.json`. Pemeriksaan cahaya menggunakan posisi kamera dan waktu contoh ini. Jika cerita berubah, sesuaikan pengukurannya. [Panduan episode](skills/direct-story-shorts/references/lantern.md) menjelaskan cara memakai rekaman sendiri, menyiapkan audio sebelum render dan menyunting naskah. Tokoh, lokasi dan gerakan baru perlu dibuat di renderer atau disediakan melalui klip terpisah. Untuk monetisasi, siapkan suara dengan izin yang sesuai.

## Film pendek dua tokoh dengan Blender

Pilih jalur ini untuk membuat adegan di kedai atau peron. Blender merender panggung, Piper mengisi dialog, lalu FFmpeg mengekspor film vertikal dengan musik, efek suara dan subtitle.

<p align="center">
  <img src="docs/frames/peron.jpg" alt="Piko kehabisan daya saat hujan" width="30%">
  <img src="docs/frames/kontak.jpg" alt="Dua tangan magnet bertemu di peron" width="30%">
  <img src="docs/frames/kedai.jpg" alt="Dito dan Nia di kedai" width="30%">
</p>

**[Panduan agen](skills/direct-story-shorts/SKILL.md) · [Produksi 3D](skills/direct-story-shorts/references/studio.md) · [Hasil uji](docs/Uji-Produksi.md) · [Bedah referensi](docs/Bedah-Video.md)**

### Mulai dari satu ide

> Gunakan $direct-story-shorts. Buat animasi vertikal orisinal 15 detik tentang dua barista yang sama-sama mengaku sudah mengunci kedai. Kunci ternyata ada di meja. Tunjukkan bukti sebelum dialog terakhir, gunakan dua karakter suara Indonesia dan ekspor MP4. Laporkan pemeriksaan dan bagian yang belum teruji.

Panggil skill ini di agen yang mendukungnya. Agen menulis JSON, memeriksa kesinambungan dan menjalankan produksi. Untuk agen lain, muat direktori `skills/direct-story-shorts` beserta isinya. CLI Python dapat langsung menjalankan rencana yang sudah ditulis.

| Contoh | Hasil | Bukti |
|---|---|---|
| [Separuh Jalan](skills/direct-story-shorts/assets/separuh.json) | Robot, peron hujan, 11 shot, 25,83 detik | [Laporan ekspor](examples/langit/episode-1-qc.json) |
| [Bayar Pakai Apa?](skills/direct-story-shorts/assets/kedai.json) | Dua barista, 4 shot, 11,21 detik | [Laporan ekspor](examples/kedai/qc.json) |
| [Tungguin, Ya?](examples/langit/episode-2.json) | Rencana lanjutan, 4 shot, 11,5 detik | [Validasi pose dan memori](examples/langit/episode-2-check.json) |

### Render dua tokoh dari direktori utama

Siapkan Python 3.12, Blender 4.3, FFmpeg dan FFprobe di PATH. Gunakan virtual environment. Perintah berikut untuk Linux atau WSL. Di PowerShell, ganti `python3` dengan `py -3.12`. Model demo dipakai untuk uji nonkomersial. Untuk materi komersial gunakan rekaman atau model yang hak pakainya sesuai.

```sh
python3 -m pip install -r skills/direct-story-shorts/scripts/requirements.txt
python3 skills/direct-story-shorts/scripts/demo_voice.py --out models
python3 skills/direct-story-shorts/scripts/studio.py skills/direct-story-shorts/assets/kedai.json --model models/id_ID-news_tts-medium.onnx --out build/kedai --strict
```

Buka `build/kedai/film.mp4`, `qc.json`, `memory.json` dan `captions.srt`. Gunakan folder baru setiap kali merevisi cerita. Hasil sintesis dan durasi bisa sedikit berbeda antar-take. Jika ada baris terlalu panjang, beri lebih banyak waktu pada cue dan shot terkait.

- **Suara**. Untuk WAV sendiri gunakan `--takes folder-audio` dan beri nama setiap rekaman sesuai ID cue. Rekaman lengkap bisa digunakan tanpa model. Satu model ONNX bersama membedakan nada dan tempo tiap peran. Direktori model mendukung satu model per ID suara.
- **Kualitas**. Untuk Linux x86_64, pasang `python3 -m pip install oidn==0.2.1` lalu tambahkan `--denoise --samples 5` untuk setelan contoh. Setiap pose dirender penuh secara default. `--step 2` memberi ritme animasi dua frame per pose.
- **Pemulihan**. `--prepare-only` menyimpan audio dan pose. Tambahkan `--resume` dengan setelan sama untuk meneruskan render yang terhenti setelah tahap ini. `--clean` membuat salinan tanpa teks bakar saat produksi di folder baru.
- **Ruang lingkup**. Dua pemeran, dua panggung bawaan, ekspresi dan gerak yang terprogram. Geometri dan gerak baru memerlukan pengembangan panggung atau klip dari luar. Evaluasi artistik, kealamian akting, kontak dan pengucapan terakhir tetap membutuhkan penonton.

Cek episode lanjutan tanpa sintesis atau render. Contoh memakai keadaan akhir yang dihasilkan episode pertama.

```sh
python3 skills/direct-story-shorts/scripts/studio.py examples/langit/episode-2.json --previous examples/langit/episode-1-memory.json --plan-only --strict --out build/cek-e02
```

## Bedah referensi dan produksi dari klip sendiri

Untuk menganalisis video yang sudah ada, lampirkan videonya dan sebut keluaran yang diinginkan.

> Bedah video ini per perubahan adegan. Tandai waktu saat penonton menerima informasi yang belum diketahui tokoh, bukti yang tertutup subtitle, perbedaan benda, serta dialog yang kalah oleh musik. Prioritaskan tiga revisi dengan cara mengujinya. Bedakan hasil ukur dari penafsiran.

## Cara kerjanya

| Lapisan | Keputusan kreatif | Pemeriksaan |
|---|---|---|
| Cerita | Pisahkan fakta, keyakinan tokoh dan informasi penonton | Fakta awal, syarat tiap shot, petunjuk terbuka dan terbayar |
| Visual | Kunci identitas, ruang, posisi benda, kontak tangan, kamera, pencahayaan dan tatapan | Jejak status per shot untuk dibandingkan dengan frame hasil |
| Suara | Tetapkan casting, napas, tekanan, bunyi kontak, ruang, musik dan jeda | Slot frame, durasi WAV, kecepatan baca dan konflik ucapan |
| Editing | Susun shot, dialog, efek, ambience serta musik pada waktu yang sama | Durasi, rasio, jumlah frame dan subtitle |
| Ekspor | Tinjau hasil enkode dan putar ulang versi distribusi | LUFS, dBTP, LRA, bagian gelap, gambar nyaris diam dan daftar uji manusia |

## Alur ringan untuk naskah dan media yang tersedia

Gunakan Python 3.10 atau lebih baru. Tidak perlu paket pip. Contoh memakai perintah Windows PowerShell. Pada Linux dan macOS, ganti `py -3` dengan `python3`.

```powershell
py -3 skills/direct-story-shorts/scripts/direct.py skills/direct-story-shorts/assets/foto.json --out build --strict
```

Contoh **Tiga Orang di Bingkai** menghasilkan 7 shot, 14 cue, 6 subtitle dan 660 frame selama 22 detik. Tiga foto keluarga lama tak pernah memuat Ayah. Nara menemukan cara agar ia bisa ikut masuk bingkai. Perhatikan bagaimana suara hitungan yang terputus dibayar kembali menjelang foto terakhir.

Versi kedua, [Coba Balik, Mas](skills/direct-story-shorts/assets/laundry.json), memakai salah paham di laundry. Enam shot dan empat baris dialog memberi ruang untuk penemuan tanpa kata pada detik 9,5. Jalankan perintah yang sama dengan `laundry.json` dan direktori keluaran berbeda.

Lihat hasil kompilasi tanpa memasang Python — [arahan enam shot](examples/laundry/shots.md) · [tabel suara](examples/laundry/sound.csv) · [subtitle](examples/laundry/captions.srt) · [timeline](examples/laundry/timeline.json).

| Keluaran | Pakai untuk |
|---|---|
| `build/shots.md` | Instruksi visual dan akting per klip |
| `build/sound.csv` | Pembagian suara, teks, rentang waktu dan nama aset |
| `build/captions.srt` | Subtitle terpisah |
| `build/timeline.json` | Status masuk dan keluar, waktu absolut dan peringatan |

Untuk merakit, siapkan FFmpeg dan FFprobe serta media yang cocok dengan rencana. Misalnya `media/video/S01.mp4` untuk shot awal dan `media/audio/v01.wav` untuk ucapan pertama. Gunakan nama seluruh WAV dari CSV. Setiap klip harus mulai pada frame yang akan dipakai. Gunakan suara yang berizin. Rincian filter dan pengecekan tersedia di [alur produksi](skills/direct-story-shorts/references/pipeline.md).

```powershell
py -3 skills/direct-story-shorts/scripts/assemble.py skills/direct-story-shorts/assets/foto.json --media media --out review.mp4 --burn
py -3 skills/direct-story-shorts/scripts/inspect_cut.py review.mp4 --plan skills/direct-story-shorts/assets/foto.json --out qc.json --strict
```

Untuk memeriksa video lain, cukup jalankan `py -3 skills/direct-story-shorts/scripts/inspect_cut.py video.mp4`. Profil kerja awal memakai −16 ±2 LUFS dan batas −1 dBTP. Sesuaikan dengan tujuan distribusi.

## Pengujian

```powershell
py -3 -m unittest discover -s tests -v
```

Untuk menjalankan seluruh tes di Linux atau WSL, gunakan perintah yang sama dengan `python3` sebagai pengganti `py -3` dan pasang dependensi studio, g++ serta FFmpeg. Pengujian episode mencakup gerak duduk dan berdiri, pergantian pemegang lentera, ekspor percobaan dan deteksi kedipan yang keliru. Uji integrasi membuat gambar uji dan nada sintetis sementara. Uji tambahan mencakup pewarisan status, pose, waktu fonem, subtitle, musik otomatis, render ulang dan kesinambungan paket audio. Uji mencakup waktu ekspor 660 frame, keterlambatan bunyi terhadap frame sasaran, cue tumpang tindih, kondisi properti yang mustahil, dialog terlalu panjang dan hilangnya audio. Jika FFmpeg atau FFprobe tidak tersedia, bagian media dilewati.

## Panduan kreatif

- [Penyutradaraan, kamera dan kontinuitas](skills/direct-story-shorts/references/directing.md)
- [Dialog, desain suara, lip sync dan subtitle](skills/direct-story-shorts/references/sound.md)
- [Kriteria tinjauan dan perbandingan versi](skills/direct-story-shorts/references/review.md)

Repo ini berisi kode, contoh orisinal dan analisis tertulis. Video, frame, rekaman suara, musik serta identitas grafis karya referensi tidak disertakan.
