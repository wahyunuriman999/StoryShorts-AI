# Menyutradarai berdasarkan acuan

Saat pengguna menetapkan satu video sebagai batas minimum, pertahankan durasi dan jenis cerita untuk penilaian penuh. Salin media kerja hanya bila diperlukan untuk produksi. Semua waktu berikut memakai posisi putar, dari awal media. Pastikan nama dan durasi berkas sesuai dengan lampiran terbaru.

## Sebelum membuat aset

1. Amati film sampai akhir, periksa suara dan gambar pada titik yang sama. Ambil contoh pembuka, informasi yang mengubah tujuan, pertukaran dialog, bukti benda, jeda, konsekuensi dan gambar terakhir. Catat hal yang berhasil secara spesifik, kelemahan yang bisa diperbaiki dan cara menguji perbaikannya.
2. Tulis tiga versi pembuka serta dua versi konsekuensi yang berbeda. Pilih pasangan yang membangkitkan pertanyaan meski suara mati. Hapus satu baris penjelas di setiap titik penting. Bila alasan tindakan ikut hilang, tambahkan bukti atau pulihkan baris itu.
3. Pisahkan kebenaran, yang dipercayai setiap pemeran, yang diucapkan, dan pengetahuan penonton. Tulis perubahan kepemilikan, posisi tangan, uang masuk dan keluar, waktu tempuh serta siapa yang melihat perubahan itu. Untuk pembayaran, uji jumlah per transaksi termasuk tips dan kembalian. Untuk salah paham, tunjukkan mengapa tokoh percaya. Pertahankan kebohongan sengaja bila penonton dapat mengenalinya.
4. Kunci suara, jeda dan napas. Rekam versi ditahan dan versi spontan. Dengarkan dengan mata tertutup sebelum mengatur mulut. Bawa perubahan niat ke tekanan satu kata atau napas yang terputus. Hindari menyuarakan semua perasaan yang sudah tampak. Biarkan suara ruang tetap ada saat musik berhenti.
5. Buat denah, garis pandang, ketinggian mata, tangan aktif, siluet dan arah cahaya. Ambil satu master ruang, pasangan sudut lawan bicara yang menjaga sumbu, satu insert bukti dan satu reaksi. Gunakan hanya yang mengubah pengertian penonton. Pada 30 fps, mulai dari mata yang bergerak 2–4 frame sebelum kepala, lalu bahu dan tangan. Coba jeda 6–14 frame sesudah kontak. Sesuaikan saat diputar utuh. Hilangkan gerak berulang yang tak punya tujuan.
6. Produksi dulu rangkaian paling sulit dalam durasi aslinya. Tonton masuk dan keluar dari rangkaian. Jika tokoh berganti identitas, jari tidak menyentuh, atau sebab tak terlihat, perbaiki sebelum memperbanyak shot. Setelah bukti berhasil, lanjutkan produksi seluruh durasi yang diminta. Simpan versi sebelum dan sesudah perubahan yang dapat dibandingkan. Bila kondisi yang menghalangi tersisa, sebutkan dengan tepat.

## Dua jalur produksi baru

Jalankan dari direktori skill, tulis keluaran di direktori kerja terpisah. Gunakan Python 3.12, dependensi `scripts/requirements.txt`, FFmpeg dengan x264, FFprobe dan fon tebal. Semua waktu adalah frame absolut mulai nol, batas akhir eksklusif. Gunakan folder keluaran kosong untuk setiap versi.

### Blender 4.3, properti dan gerakan sudah dibuat

[Jatah Bapak](../assets/jatah.json) memperlihatkan satu pelanggan, satu penjual dan satu penyamaran di toko donat. Kamera perspektif, lampu, ruang, tangan, suara, teks dan ekspresi dikendalikan dalam satu berkas. Jalur ini khusus panggung tersebut. Ganti geometri dan aksi di `scripts/bakery.py` untuk benda baru, atau pilih jalur klip.

```sh
python3 scripts/cutroom.py assets/jatah.json --check --out build/cek
python3 scripts/demo_voice.py --out models
python3 -m pip install oidn==0.2.1
python3 scripts/cutroom.py assets/jatah.json --out build/toko --model models/id_ID-news_tts-medium.onnx --boards --denoise
python3 scripts/cutroom.py assets/jatah.json --out build/toko --resume --denoise
```

`--boards` membuat audio dan dua pose per shot. Periksa gambar di `raw` serta `takes.md`. Saat melanjutkan, pertahankan lebar, sampling, langkah, opsi rekaman, denoise, fon, rencana dan kode. Suara terkunci. Bila mengubah arahan buat versi baru. OIDN bersifat opsional pada Linux x86_64. Jika tidak tersedia, hapus `--denoise` dan naikkan `--samples` untuk mengurangi noise. Lebar 432 menguji komposisi. Produksi pada `--width 1080 --samples 32 --step 1` bila kapasitas memadai. Langkah 2 atau 3 hanya untuk pratinjau.

- `camera` berisi dua posisi, masing-masing `[x,y,z, tx,ty,tz, mm, fokusMeter, fStop]`. Satuan meter, Z ke atas, sensor horizontal 24 mm. Letak pelanggan dekat x −0,82 dan penjual +0,82. Meja z 1. Bidik bukti lalu cek titik fokus saat kepala maju. Potong pada perpindahan fokus bila kamera tak perlu bergerak.
- `keys` per pemeran berisi `[frame, turunMeter, arahDerajat, miringDerajat, tundukDerajat, lirikX, lirikBawah, alis, senyum, jangkau, majuMeter]`. Rentang awal −1 sampai 1 untuk mimik, 0 sampai 1 untuk jangkauan. Arah nol menghadap −Y. `blink` menempatkan kedipan. `disguise` menentukan kapan kumis dipasang, lepas sebelah, dan kembali lurus. Pastikan tangan sudah sampai pada titik perbaikan. Pemeriksaan angka tidak melihat piksel.
- Contoh memakai satu model demo Indonesia dari data CC BY-NC-SA 4.0. Perlakukan sebagai prototipe nonkomersial. Jangan menganggap dua pengaturan nada sebagai dua pengisi suara. Gunakan rekaman berizin untuk akting atau model berbeda yang berizin sesuai tujuan.

### Lokasi, aktor atau cerita lain

Mulai dari [Tunggu Sebentar](../assets/peron-hujan.json). Tulis ulang sesuai brief. Dapatkan gambar dari animasi sendiri, kamera, renderer lain atau generator video yang tersedia. Jangan mengganti konsep pengguna dengan latar contoh. Kunci desain dan arah cahaya lintas take. Gunakan bahan pemeran dan suara dengan izin. Bila sumber tambahan tidak ada, buat aset yang mampu diproduksi sendiri dan sebutkan batasnya.

```sh
python3 scripts/cutroom.py assets/peron-hujan.json --backend clips --check --out build/rencana
python3 scripts/cutroom.py assets/peron-hujan.json --backend clips --clips gambar --recorded --takes suara --width 1080 --out build/rakit
```

- `--check` menulis instruksi A/B per shot dan keadaan cerita di `continuity.json`. `facts` memuat fakta awal dengan daftar saksi. `needs` per shot memetakan pemeran ke fakta yang sudah diperoleh sebelumnya. `show` memetakan fakta ke saksi setelah shot. `viewer` mewakili penonton. Pisah shot bila pengetahuan berubah di tengah adegan dan dipakai di adegan itu juga. Untuk mengunci waktu respons, tambahkan `"evidence":[{"fact":"slips","ready":342,"cue":"oops"}]` dalam shot yang memperlihatkan bukti. Frame absolut `ready` adalah saat bukti sudah terbaca dan pemeran harus terdaftar sebagai saksi. `take_b` menambahkan arahan alternatif per shot. Deklarasi perlu dibandingkan dengan video nyata.
- Siapkan `gambar/<id>.mp4` vertikal 9∶16 dengan piksel persegi sesuai `--width`. Untuk pilihan kedua, set `"take": "gateB", "trim": 6` pada shot. Ini memilih `gateB.mp4` dan membuang enam frame setelah konversi ke 30 fps. Ambil panjang tepat `stop−start`. Klip pendek harus diganti. Suara bawaan klip diabaikan. Selaraskan mulut dengan dialog di sumber sebelum merakit.
- `cues` dapat melintasi batas kamera. Untuk J-cut mulai suara sebelum wajah tampak. Untuk L-cut biarkan suara berlanjut ketika memotong ke pendengar. Dialog tidak bertumpuk. `first` dan `stop` membatasi slot. Ubah naskah atau tambah ruang bila rekaman terlalu panjang. `say` hanya mengganti pelafalan. `label` dapat menyembunyikan identitas pembicara sampai terungkap. `phrases` harus menyusun teks yang sama. Jaga tiap frasa cukup lama untuk dibaca. Pakai `baseline` antara 0,12 dan 0,83 bila bukti tertutup.
- `suara/<id-cue>.wav` berupa PCM16, idealnya mono 48 kHz. Untuk beberapa frasa, sediakan `breaks` berupa daftar offset frame dari awal ucapan sebagai awal setiap frasa setelah frasa pertama. Contoh dua frasa memakai `[24]`. Untuk gerak bibir Blender sediakan juga `suara/<id-cue>.json` berupa `[["m",2400],["a",7200]]` dengan akhir fonem dalam sampel 48 kHz. Tanpa data ini gerak mulut rekaman mengikuti energi. Piper menggunakan penanda fonem. `prosody` berupa frekuensi acuan dan daftar perubahan semiton, khusus sintetis. `--model` menerima satu model atau folder berisi `<voice>.onnx` dan konfigurasinya per pemeran.
- Masukkan `room.wav`, `foley.wav` atau `music.wav` stereo PCM16 48 kHz sepanjang film ke folder rekaman untuk mengganti lapisan sintetis. Sesuaikan ruang dengan lokasi. `fx` memuat pasangan frame dan bunyi `bell`, `cloth`, `pop`, `tape` atau `tick`. `score` berisi frame, nada MIDI, durasi dalam frame dan amplitudo 0–0,2. Musik merendah selama ucapan. `--recorded` meminta semua berkas dialog, tanpa pengganti otomatis. Verifikasi pemeran, hak dan perbedaan suara dengan mendengar langsung.

## Pengujian dan pengambilan ulang

```sh
python3 scripts/screening.py prepare acuan.mp4 kandidat.mp4 --out tinjau --scope film
python3 scripts/screening.py judge acuan.mp4 kandidat.mp4 --out tinjau --ballots vote-1.json vote-2.json vote-3.json
```

Untuk dua cuplikan setara gunakan `--scope scene`. Tandai `--prototype` jika gambar atau suara pengganti dipakai. `report.json` yang cocok dengan hash kandidat dapat menandai prototipe otomatis. Pilih dua film lengkap atau dua adegan dengan tugas dramatis dan durasi sebanding. Batas selisih waktu bawaan 10%. Durasi pendek tidak membuktikan kekuatan episode panjang.

Periksa `pair.json`. Perubahan luminans di pusat gambar pada 6 sampel per detik hanya menunjukkan waktu untuk inspeksi manual. Kilat, gerak dan transisi bisa mirip pergantian shot. Lihat hasil audio dan bekukan gambar tepat di kontak. Jalankan `judge` tanpa surat suara bila panel belum tersedia. Jangan isi survei atas nama orang lain.

Untuk tiap penonton independen gunakan satu `screen-N.html` berbeda pada peramban desktop yang mendukung SHA-256 lokal. Pilih dua file lokal sekaligus. Hash mengikat urutan A/B tiap lembar ke file yang sama. Volume diturunkan ke tingkat sebanding. Merek dan gaya mungkin tetap dikenali. Jangan sebarkan video tanpa izin. Pastikan pemutar benar-benar memutar kedua video. Catat pilihan, detik dan alasan. Pengakuan menonton dan identitas penilai merupakan pernyataan penonton, tidak terautentikasi.

`judge` menerima `--plan` opsional untuk menelusuri catatan ke ID shot rencana 30 fps. Baca `decision.json` dan perbaiki `retakes` pada titik lemah. Saat video berubah, siapkan pasangan baru dan uji lagi. Kode keluar 2 menandakan revisi atau verifikasi tertunda. Kode 1 menunjukkan masukan atau proses gagal. Kode 0 hanya untuk hasil pilihan panel yang lengkap.

- `REWORK` berlaku untuk prototipe, masalah teknis, ketidaksetaraan durasi atau bentuk, masalah kritis yang dicatat penonton atau suara panel lengkap yang belum memenuhi batas. Tinjau temuan teknis dalam konteks. Diam yang disengaja juga bisa ditandai.
- `UNVERIFIED` berarti panel belum lengkap dan belum ada penghalang teknis. Tetap berikan evaluasi sendiri dengan bukti serta revisi nyata dalam lingkup yang diminta.
- `PANEL_PREFERRED_SCENE` atau `PANEL_PREFERRED_FILM` mensyaratkan mayoritas memilih kandidat di setiap aspek dan tak ada penilaian lebih buruk. Minimum tiga penilai. Hasil hanya menggambarkan sampel penonton, dua file dan lingkup yang diuji. Hak, kejujuran panel dan ketepatan isi tetap perlu diperiksa. Jika pengguna meminta kriteria lain, laporkan terpisah.
