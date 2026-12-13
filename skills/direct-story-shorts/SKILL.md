---
name: direct-story-shorts
description: Direct, improve, storyboard, assemble and review original short narrative videos, Indonesian vertical 3D animations, Reels, Shorts, TikToks, mini dramas and comedy. Use for bedah video referensi, bikin animasi pendek, prompt per shot, alur dan logika cerita, continuity, akting, dubbing, lip sync, subtitle, sound design, editing, render or QC. Produce original MP4s with a three-character C++ lantern stage or Blender, Indonesian Piper speech, phoneme animation, scoring and episode memory from a brief or an uploaded reference.
---

# StoryShorts AI

Sutradarai cerita pendek yang penontonnya bisa memahami sebab, merasakan perubahan sikap, dan menemukan sendiri jawabannya. Kerjakan sejauh keluaran yang diminta. Gunakan bahasa penonton dan pertahankan ragam tutur mereka.

## Tentukan pekerjaan

- **Bedah**. Periksa sumber dengan alat video dan dengarkan audionya. Ambil gambaran utuh lalu tinjau awal, peralihan, keputusan, dan akhir lebih rapat. Bedakan pengamatan bertanda waktu, tafsiran, dampak, dan usulan uji. Catat bagian yang tidak bisa diakses. Jangan menebak lensa, model, biaya, atau setelan proyek dari hasil kompresi.
- **Tulis atau rencanakan**. Buat cerita dan rancangan siap produksi. Jika pengguna hanya meminta ide, dialog, atau prompt, jawab sesuai lingkupnya.
- **Produksi**. Periksa alat dan aset yang tersedia. Buat klip, suara, rakitan, dan pemeriksaan bila didukung. Bila mesin video atau suara tidak tersedia, selesaikan bagian yang bisa dibuat, serahkan arahan dan daftar aset yang masih dibutuhkan. Bedakan rencana, animatik, potongan uji, dan film jadi.
- **Tingkatkan karya**. Pertahankan unsur yang terbukti efektif. Usulkan revisi yang dapat dibandingkan pada durasi dan volume dengar sepadan. Jangan menjanjikan kualitas unggul berdasarkan dokumen.

Gunakan batas dalam brief. Bila terbuka, pilih penonton ponsel, 9∶16, 1080 × 1920, 30 fps, 20–60 detik, satu masalah, satu perubahan dan satu akibat. Beri tahu asumsi yang memengaruhi hasil. Sesuaikan dengan genre. Jangan memaksakan twist. Ambil prinsip penceritaan dari contoh. Buat desain, suara, nama, dialog, peristiwa dan identitas visual orisinal. Gunakan aset dan suara dengan izin yang sesuai.

## Produksi MP4 dari satu ide

Untuk episode keluarga berdurasi beberapa menit, periksa [panggung dermaga](references/lantern.md) dan [Tiga Kedipan](assets/pulang.json) lebih dahulu. Jalankan `scripts/lantern.py` untuk tiga tokoh, lima lokasi senja, gerak bersendi, musik, efek dan dialog Indonesia pada 24 fps. Uji kepemilikan benda, posisi duduk dan pemulihan cahaya sebelum merekam suara. Ukur sinyal dari MP4 dengan `scripts/signals.py` hanya untuk contoh terkalibrasi. Jika contoh pengguna menjadi target minimum, samakan rentang durasi dan bandingkan akting, kejelasan plot tanpa suara, kontak tangan, tempo, intonasi dan campuran audio dengan bukti waktu. Nyatakan keterbatasan yang masih terlihat atau terdengar.

Untuk adegan dua pemeran di Blender, baca [Produksi 3D](references/studio.md) dan jalankan `scripts/studio.py` untuk adegan yang sesuai. Agen menulis rencana JSON dari ide pengguna. Kerjakan sampai ekspor dan tinjauan jika memungkinkan. Pilih [boneka di kedai](assets/kedai.json) atau [robot di peron](assets/separuh.json) sebagai titik awal. Susun kembali dialog, kamera, gerak, petunjuk dan durasi sesuai cerita baru. Gunakan panggung Blender untuk dua tokoh, model suara lokal atau rekaman berizin, gerak mulut, efek, musik, subtitle, pengukuran serta memori antar-episode. Jika brief membutuhkan tokoh, lokasi atau aksi lain, perluas panggung atau gunakan klip terpisah dengan alur di bawah. Hindari menjanjikan hasil setara studio berdasarkan tes teknis.

## Susun dan uji

1. Tulis pertanyaan utama, siapa yang menginginkan apa, mengapa sekarang, harga kegagalan, dan gambar terakhir. Rancang bukti akhir lebih dulu. Rantai setiap keputusan dengan sebab, tindakan, dan konsekuensi.
2. Baca [Penyutradaraan](references/directing.md) untuk logika, gerak dan gambar. Tuliskan informasi penonton dan setiap tokoh secara terpisah. Tanam petunjuk sebelum dipakai. Tandai ironi atau kebohongan dengan apa yang sungguh terjadi, apa yang dikatakan, dan alasan bedanya. Uji seolah penonton baru masuk serial hari ini.
3. Baca [Suara dan penyuntingan](references/sound.md) sebelum dialog, rekaman, mixing, atau subtitel. Baca naskah lantang. Kunci warna suara dan durasi take sebelum merinci mulut, tatapan, serta jeda. Rancang juga momen tanpa kata.
4. Untuk produksi bertempo, salin [drama keluarga 22 detik](assets/foto.json) atau [komedi laundry 15 detik](assets/laundry.json) ke proyek terpisah. Ganti seluruh isi cerita. Ikuti [format dan perintah](references/pipeline.md) untuk menjalankan `scripts/direct.py`. Perbaiki konflik sebelum membuat aset mahal. Gunakan keluaran `shots.md` sebagai arahan tiap klip dan `sound.csv` untuk rekaman. Simpan perubahan dalam JSON induk.
5. Uji satu shot paling rawan dahulu. Pakai referensi karakter dan ruang yang sama pada semua pengambilan. Periksa frame awal, kontak, ekspresi, dan akhir berdampingan dengan shot tetangga. Perbaiki hanya take yang gagal. Tulis teks penting dan angka dengan komposit yang terkontrol.
6. Jika semua take tersedia, gunakan `scripts/assemble.py` atau editor setara. Periksa ekspor dengan `scripts/inspect_cut.py` dan tonton potongan utuh. Ulangi sampai kriteria brief terpenuhi atau laporkan penghambat spesifik. Jangan menyamakan lolos cek waktu dengan lolos cerita.

## Tinjauan akhir

Gunakan [lembar penilaian](references/review.md). Laporkan bukti per waktu dan revisi terpenting lebih dulu. Tonton tanpa suara, dengarkan tanpa layar, lalu putar gabungan pada kecepatan normal. Jika salah satu uji tidak dilakukan, tulis statusnya. Sisakan nama versi, keluaran yang benar-benar ada, dan hal yang belum diverifikasi. Jangan sertakan media referensi dalam distribusi kecuali diminta dan diizinkan.
