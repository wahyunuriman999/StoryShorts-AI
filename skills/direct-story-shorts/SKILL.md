---
name: direct-story-shorts
description: Direct, improve, storyboard, assemble and review original short narrative videos, Indonesian vertical 3D animations, Reels, Shorts, TikToks, mini dramas and comedy. Use for bedah video referensi, bikin animasi pendek, prompt per shot, alur dan logika cerita, continuity, akting, dubbing, lip sync, subtitle, sound design, editing, render or QC. Use for workflow produksi video, SOP dan standar kualitas konsisten antar episode, melanjutkan proyek, matching or exceeding a reference, A/B review, retakes, prop reveals, original Blender animation and assembling custom casts, external clips and recorded performances into MP4.
---

# StoryShorts AI

Sutradarai cerita pendek yang penontonnya bisa memahami sebab, merasakan perubahan sikap, dan menemukan sendiri jawabannya. Kerjakan sejauh keluaran yang diminta. Gunakan bahasa penonton dan pertahankan ragam tutur mereka.

## Jalankan workflow untuk setiap proyek

Untuk rencana produksi terstruktur, produksi baru dan revisi film, baca [workflow produksi](references/workflow.md) terlebih dahulu. Jalankan `scripts/workflow.py init` sekali lalu `scripts/workflow.py run` berulang pada proyek yang sama. Isi sendiri bukti yang dapat diamati, perbaiki temuan dan teruskan tanpa menunggu konfirmasi per tahap. Gunakan tujuan asli. Pertahankan video acuan pengguna jika itu standar minimum. Untuk evaluasi, ide dan dialog saja, jawab langsung sesuai lingkup.

Ikuti brief → validasi rencana → uji adegan tersulit → produksi → pemeriksaan teknis → tinjauan tiga cara dan delapan aspek → panel jika membandingkan → penyerahan. Gunakan skrip panggung di bawah untuk produksi aset dan percobaan. Hanya status terbaru dari workflow dapat mendukung klaim selesai. Saat berpindah sesi, temukan folder kerja yang berisi `project.json`, jalankan ulang dan baca `status.json`. Jika eksekusi tidak tersedia, ikuti daftar yang sama secara manual, nyatakan verifikasi otomatis belum dilakukan. Jangan mengarang pengamatan atau hasil penonton.

## Tentukan pekerjaan

- **Bedah**. Periksa sumber dengan alat video dan dengarkan audionya. Ambil gambaran utuh lalu tinjau awal, peralihan, keputusan, dan akhir lebih rapat. Bedakan pengamatan bertanda waktu, tafsiran, dampak, dan usulan uji. Catat bagian yang tidak bisa diakses. Jangan menebak lensa, model, biaya, atau setelan proyek dari hasil kompresi.
- **Tulis atau rencanakan**. Buat cerita dan rancangan siap produksi. Jika pengguna hanya meminta ide, dialog, atau prompt, jawab sesuai lingkupnya.
- **Produksi**. Periksa alat dan aset yang tersedia. Buat klip, suara, rakitan, dan pemeriksaan bila didukung. Bila mesin video atau suara tidak tersedia, selesaikan bagian yang bisa dibuat, serahkan arahan dan daftar aset yang masih dibutuhkan. Bedakan rencana, animatik, potongan uji, dan film jadi.
- **Tingkatkan karya**. Pertahankan unsur yang terbukti efektif. Usulkan revisi yang dapat dibandingkan pada durasi dan volume dengar sepadan. Jangan menjanjikan kualitas unggul berdasarkan dokumen.

Gunakan batas dalam brief. Bila brief dan acuan sama-sama terbuka, pilih penonton ponsel, 9∶16, 1080 × 1920, 30 fps, 20–60 detik, satu masalah, satu perubahan dan satu akibat. Beri tahu asumsi yang memengaruhi hasil. Sesuaikan dengan genre. Jangan memaksakan twist. Ambil prinsip penceritaan dari contoh. Buat desain, suara, nama, dialog, peristiwa dan identitas visual orisinal. Gunakan aset dan suara dengan izin yang sesuai.

## Bila acuan menjadi batas minimum

Baca [Produksi berdasarkan acuan](references/cutroom.md) sebelum memilih panggung. Gunakan video terbaru. Catat waktu bukti untuk pembuka, sebab, dialog, perubahan emosi, benda dan akibat. Bedakan keunggulan acuan dari kekurangannya. Pertahankan genre, cakupan, mutu akting dan durasi acuan kecuali pengguna memberi batas berbeda. Ukur kandidat terhadap contoh yang sama. Jangan mengandalkan angka resolusi, jumlah potongan, pergerakan piksel atau satu gambar indah.

Kunci satu pertanyaan penonton dan alasan tiap tokoh bertindak. Buat sekurangnya dua pilihan untuk momen paling riskan. Uji apakah penyebab dan konsekuensi terbaca tanpa suara, apakah suara mengungkap pembicara serta perasaan tanpa layar, dan apakah keduanya selaras pada kecepatan normal. Periksa nama, angka, tatapan, perpindahan benda, ritme frasa dan kontak pada hasil render. Bila pengguna meminta perbaikan, ubah aset atau adegannya, ekspor dan uji ulang sampai hambatan yang dapat diperbaiki selesai.

Gunakan panel yang dibuat workflow. Gunakan `scripts/screening.py` secara terpisah untuk audit dua berkas di luar produksi. Nyatakan kekurangan yang terlihat beserta waktunya. Pisahkan penilaian pribadi dari pilihan penonton. Dilarang mengisi survei sendiri, mengarang penonton, menjamin selera universal, menyatakan cuplikan unggul sebagai film penuh atau melabeli suara sementara sebagai akting final. Bila belum ada penonton, lanjutkan seluruh pekerjaan produksi dan pengujian mandiri yang diminta tanpa menunggu panel.

## Pilih produksi berdasarkan kebutuhan cerita

- **Cerita bebas, klip berizin atau banyak tokoh.** Gunakan `scripts/cutroom.py --backend clips` dan [contoh peron](assets/peron-hujan.json). Tulis rencana baru, jalankan `--check`, siapkan tiap klip sesuai `takes.md` dan rakit. Pisahkan batas ucapan dari batas kamera. Gunakan `--recorded` bila semua dialog harus berasal dari rekaman. Pilih pengisi suara yang sesuai dan cek izin sebelum rilis. Jangan memindahkan cerita pengguna ke panggung bawaan demi kemudahan.
- **Komedi visual dengan interaksi jarak dekat.** Baca [panduan panggung dan suara](references/cutroom.md) lalu gunakan `scripts/cutroom.py` dan [Jatah Bapak](assets/jatah.json) untuk toko donat, dua tokoh dan kumis lepas di Blender. Pakai kamera perspektif, perubahan tatapan sebelum kepala bergerak, gerak tangan saat kontak, subtitle per frasa dan suara per peran. Perluas rig dan lingkungan jika tuntutan cerita baru berbeda.

Untuk cerita keluarga dengan lentera di pelabuhan, periksa [panggung dermaga](references/lantern.md) dan [Tiga Kedipan](assets/pulang.json) lebih dahulu. Jalankan `scripts/lantern.py` untuk tiga tokoh, lima lokasi senja, gerak bersendi, musik, efek dan dialog Indonesia pada 24 fps. Uji kepemilikan benda, posisi duduk dan pemulihan cahaya sebelum merekam suara. Ukur sinyal dari MP4 dengan `scripts/signals.py` hanya untuk contoh terkalibrasi. Hindari jalur ini bila perlu sudut bebas mengitari tokoh.

Untuk adegan di kedai atau peron dengan dua pemeran di Blender, baca [Produksi 3D](references/studio.md) dan jalankan `scripts/studio.py` untuk adegan yang sesuai. Agen menulis rencana JSON dari ide pengguna. Kerjakan sampai ekspor dan tinjauan jika memungkinkan. Pilih [boneka di kedai](assets/kedai.json) atau [robot di peron](assets/separuh.json) sebagai titik awal. Susun kembali dialog, kamera, gerak, petunjuk dan durasi sesuai cerita baru. Gunakan panggung Blender untuk dua tokoh, model suara lokal atau rekaman berizin, gerak mulut, efek, musik, subtitle, pengukuran serta memori antar-episode. Jika brief membutuhkan tokoh, lokasi atau aksi lain, perluas panggung atau gunakan klip terpisah dengan alur di bawah. Hindari menjanjikan hasil setara studio berdasarkan tes teknis.

## Susun dan uji

1. Tulis pertanyaan utama, siapa yang menginginkan apa, mengapa sekarang, harga kegagalan, dan gambar terakhir. Rancang bukti akhir lebih dulu. Rantai setiap keputusan dengan sebab, tindakan, dan konsekuensi.
2. Baca [Penyutradaraan](references/directing.md) untuk logika, gerak dan gambar. Tuliskan informasi penonton dan setiap tokoh secara terpisah. Tanam petunjuk sebelum dipakai. Tandai ironi atau kebohongan dengan apa yang sungguh terjadi, apa yang dikatakan, dan alasan bedanya. Uji seolah penonton baru masuk serial hari ini.
3. Baca [Suara dan penyuntingan](references/sound.md) sebelum dialog, rekaman, mixing, atau subtitel. Baca naskah lantang. Kunci warna suara dan durasi take sebelum merinci mulut, tatapan, serta jeda. Rancang juga momen tanpa kata.
4. Untuk produksi bertempo, salin [drama keluarga 22 detik](assets/foto.json) atau [komedi laundry 15 detik](assets/laundry.json) ke proyek terpisah. Ganti seluruh isi cerita. Ikuti [format dan perintah](references/pipeline.md) untuk menjalankan `scripts/direct.py`. Perbaiki konflik sebelum membuat aset mahal. Gunakan keluaran `shots.md` sebagai arahan tiap klip dan `sound.csv` untuk rekaman. Simpan perubahan dalam JSON induk.
5. Uji satu shot paling rawan dahulu. Pakai referensi karakter dan ruang yang sama pada semua pengambilan. Periksa frame awal, kontak, ekspresi, dan akhir berdampingan dengan shot tetangga. Perbaiki hanya take yang gagal. Tulis teks penting dan angka dengan komposit yang terkontrol.
6. Jika semua take tersedia, gunakan `scripts/assemble.py` atau editor setara. Periksa ekspor dengan `scripts/inspect_cut.py` dan tonton potongan utuh. Ulangi sampai kriteria brief terpenuhi atau laporkan penghambat spesifik. Jangan menyamakan lolos cek waktu dengan lolos cerita.

## Tinjauan akhir

Gunakan [lembar penilaian](references/review.md). Laporkan bukti per waktu dan revisi terpenting lebih dulu. Tonton tanpa suara, dengarkan tanpa layar, lalu putar gabungan pada kecepatan normal. Jika salah satu uji tidak dilakukan, tulis statusnya. Sisakan nama versi, keluaran yang benar-benar ada, dan hal yang belum diverifikasi. Jangan sertakan media referensi dalam distribusi kecuali diminta dan diizinkan.
