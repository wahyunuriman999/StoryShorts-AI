# Produksi 3D lokal dari ide hingga MP4

Terjemahkan ide pengguna ke dalam rencana JSON sendiri. Pengguna cukup memberi ide kepada agen. CLI membaca JSON. Pilih versi orisinal yang sesuai dengan batas dua pemeran dan aksi yang tersedia. Jangan mengklaim program memahami instruksi kamera dalam prosa. Program menjalankan angka dalam `stage`.

## Pilih proyek dan alat

- Untuk komedi di kedai dengan dua boneka manusia, salin [kedai.json](../assets/kedai.json). Untuk peron malam, hujan, dua robot dan transfer daya, salin [separuh.json](../assets/separuh.json). Tulis ulang pertanyaan, dialog, momen, status dan petunjuk sesuai ide. Jangan mendistribusikan frame referensi.
- Jika perlu set lain, buat geometri dan gerak tambahan sesuai brief atau pakai klip yang disediakan dengan [alur media](pipeline.md). Hindari menjanjikan manusia fotorealistis, aksi bebas atau ekspresi setingkat aktor dari dua panggung ini.
- Gunakan Python 3.12, Blender 4.3 dengan Cycles CPU, FFmpeg dan FFprobe dengan libx264, AAC dan loudnorm. Contoh shell dari direktori skill. Pakai lingkungan Python terpisah, lokasi kerja di luar direktori skill, satu folder kosong per versi. Untuk Windows ganti `python3` dengan `py -3.12`. Jika font tidak ditemukan, pasang `--font` dengan path TTF tebal.
- Cari rekaman dan model lokal yang berizin dahulu. Untuk uji nonkomersial gunakan contoh di bawah. [Kartu suara](https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/MODEL_CARD) menandai dataset [data_indsp_news_tts](https://github.com/s-sakti/data_indsp_news_tts) dengan [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Pertahankan kredit dan jelaskan perubahan nada/tempo. Untuk monetisasi pilih suara dengan hak yang sesuai. Model tidak disertakan. Pengunduh hanya mengambil model dan konfigurasinya dari alamat tetap serta memeriksa SHA-256.

```sh
python3 -m pip install -r scripts/requirements.txt
python3 scripts/demo_voice.py --out PROYEK/models
python3 scripts/studio.py assets/kedai.json --out PROYEK/v1 --model PROYEK/models/id_ID-news_tts-medium.onnx --strict --samples 16
```

Untuk gaya stop motion gunakan `--step 2` sehingga satu pose bertahan dua frame dan awal setiap shot selalu dirender. Default `--step 1`. Demo Linux x86_64 memakai `python3 -m pip install oidn==0.2.1` dan `--denoise --samples 5 --step 2`. Di sistem lain gunakan lebih banyak sampel. `--clean` menonaktifkan judul dan subtitle bakar. SRT tetap dibuat.

## Tulis peristiwa dan pose

Pertahankan [aturan timeline](pipeline.md). Frame lokal mulai di nol. Arah kamera dalam teks menjadi catatan kru. Setiap shot memerlukan `stage`.

- `studio` menyimpan `series` berupa ID, `episode` mulai 1, `set` berupa `platform` atau `cafe`, `seed` untuk tata kota, `floor` heksadesimal, `rain` antara 0 dan 2, `title_frames`, `fade` dalam frame dan `socket` titik pertemuan tangan [x,y,z]. Hilangkan hujan di interior. Pastikan judul tidak bersamaan dengan dialog di atas.
- `actors` memakai tepat dua nama yang sama dengan `cast`. `side` bernilai −1 dan 1. `scale` 0.5–1.5, `shell`, `accent`, `led` berupa RRGGBB. Pilih `kind` robot dengan `crest` leaf/orb atau doll dengan bun/crop dan `skin`, `hair`. `pitch` 0.65–1.45 dan `pace` 0.6–1.6. Nilai pace lebih tinggi memperpanjang ucapan. Untuk suara berbeda berikan direktori `--model` dengan pasangan `<voice>.onnx` dan `<voice>.onnx.json` tiap aktor. Satu file memakai model bersama, opsional indeks `speaker` untuk model multisuara.
- `cam` wajib dan `to` opsional, masing-masing [target X, Y, Z, jarak dari depan, offset X, tinggi relatif, panjang fokus mm, f-stop, offset fokus]. Geser kamera menuju lawan bicara agar wajah tetap terbaca. Contoh wide [0,0,1.4,8,0,0.3,48,1.4,-0.2]. `focus` melacak target seperti `Nia.eyes`, `Dito.hand`, `Piko.gauge`. Hand menunjuk tangan dalam. Gauge hanya untuk robot.
- `pose` memetakan nama tokoh ke kanal gerak. Angka tunggal langsung berlaku. Deretan `[[frame,nilai],...]` menginterpolasi lembut dari pose akhir sebelumnya. Nilai tanpa instruksi bertahan. Pakai `x,y,z` posisi, `lean,bank,turn` rotasi badan dan `nod,tilt,yaw` kepala dalam derajat. `look` dan `smile` memakai −1 sampai 1. `awake,surprise,wave,reach,boost` memakai 0 sampai 1. Wave mengangkat tangan luar, reach tangan dalam, boost untuk robot. Hindari memindahkan kaki boneka saat tampak di layar.
- `touch` untuk kedua tangan dan `pulse` untuk sinar kontak ada langsung di `stage`. Aktifkan setelah mendekat, turunkan sebelum berpisah. `energy` 0–4 mengubah indikator robot. Nyatakan `Nama.power` di initial dan set supaya nilai akhir diperiksa otomatis.
- Dialog menerima `say` sebagai pengucapan alternatif dan `length` sebagai pengali lama bicara. Gunakan `baseline` 0.14 di atas atau 0.85 di bawah. Mulut bereaksi pada fonem dialog, diam pada VO. Untuk rekaman, beri `--takes FOLDER` dengan `ID.wav` PCM16 mono dan opsional `ID.json` berisi pasangan [fonem IPA, akhir dalam sampel absolut 48 kHz]. Tanpa data fonem, pergerakan mulut mengikuti energi suara. Audio lokal menggantikan sintesis berdasarkan ID.
- `sound` untuk musik dapat memakai musicbox atau waltz. Untuk efek gunakan click, whoosh, alarm, powerdown, charge atau chime. Ambience dapat memakai rain atau hum. `pan` memakai −1 sampai 1. Gunakan WAV sendiri untuk bunyi khusus.

## Ekspor dan tinjau

Gunakan `--plan-only` untuk memvalidasi pose dan kesinambungan tanpa suara atau render. Pilih folder baru untuk produksi. Gunakan `--prepare-only` untuk memeriksa campuran, ucapan, dan pose dahulu. Lanjutkan dengan `--resume` di folder yang sama dengan JSON dan opsi sampling sama. Hasil antara dikunci, sehingga mengubah model memerlukan folder versi baru. Jika ucapan terlalu panjang, beri ruang pada timeline atau pendekkan dialog. Jangan potong audio. Periksa `speech.json`, `soundtrack.json`, `job.json` dan WAV per lapisan.

Periksa `picture.json` untuk frame kosong, berkas rusak dan titik yang keluar batas. Mesin mencoba sekali lagi, memperlebar pembingkaian shot bila perlu. Periksa `qc.json` dan putar `film.mp4`. Mode strict mengembalikan status 2 pada temuan ekspor. Tinjau ekspresi, oklusi tangan, kontinuitas benda dan keterbacaan dengan mata. Beri episode berikutnya `--previous PROYEK/v1/memory.json`, naikkan episode dan bawa semua fakta akhir ke initial. Perubahan sengaja harus diceritakan dalam shot.
