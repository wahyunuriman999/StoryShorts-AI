# Produksi StoryShorts

Gunakan [panduan produksi](skills/direct-story-shorts/SKILL.md) dan [workflow](skills/direct-story-shorts/references/workflow.md) saat diminta membuat rencana terstruktur, merender atau memperbaiki video. Untuk pertanyaan, ide, dialog dan analisis saja, jawab sesuai permintaan.

1. Pertahankan tujuan pengguna. Gunakan `plan` untuk rencana, `preview` untuk percobaan dan `delivery` untuk film jadi. Sertakan `--reference` saat pengguna menetapkan acuan sebagai standar minimum. Pertahankan lingkup adegan atau film. Jangan mengganti acuan atau menurunkan sasaran agar lolos.
2. Kerjakan proyek di `build/<nama-proyek>`. Pilih format dan buat rencana sesuai cerita. Jalankan `python3 skills/direct-story-shorts/scripts/workflow.py init` sekali. Jika proyek sudah ada, lanjutkan dengan `python3 skills/direct-story-shorts/scripts/workflow.py run build/<nama-proyek>`. Baca `status.json` dan lakukan tindakan berikutnya sendiri selama tersedia bukti dan aset. Patuhi kegagalan, revisi sumber, lalu uji ulang. Pertahankan versi lama.
3. Gunakan hanya catatan pengamatan yang benar-benar dilakukan. Periksa suara dan gambar secara terpisah, lalu bersama. Jangan mengisi suara penonton atau menyatakan izin tanpa dasar. Jangan masukkan video acuan, rekaman pribadi, proyek kerja atau jawaban panel ke repositori.
4. Jalankan ulang sebelum serah terima. Laporkan status, bukti bertanda waktu, versi file dan keterbatasan. Jangan menyatakan film sudah melampaui acuan berdasarkan kelulusan teknis. Jangan memublikasikan video otomatis.

Saat mengubah program, jalankan `python3 -m unittest discover -s tests -v`. Periksa contoh Dua Ongkos pada README jika mengubah aturan atau format rencana.
