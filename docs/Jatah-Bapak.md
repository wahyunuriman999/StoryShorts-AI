# Jatah Bapak · Uji adegan komedi 3D

**Hasil sementara** — Uji ini menunjukkan bahwa gambar bisa menyampaikan kebohongan kecil sebelum penjual menyebut nama pelanggan. Durasi 16,8 detik dan suara sementara belum cukup untuk menilai mutu satu episode sepanjang 4 menit 9 detik. Sistem mengembalikan `REWORK`.

## Pelajaran dari acuan

| Waktu putar | Yang terlihat dan terdengar | Keputusan produksi |
|---|---|---|
| 00:00–00:06 | Kurir berjas hujan kuning makan di atas motor saat hujan. Sudut dekat memperlihatkan mangkuk. Narasi orang pertama memberi konteks. | Mulai dengan aturan yang segera bisa dilanggar. Sediakan waktu untuk membaca papan. |
| 01:48–02:00 | Amplop, uang merah dan pesan permintaan maaf menerangkan dua tujuan uang. Penjual bereaksi dan menyebut jumlahnya. | Tunjukkan benda yang membuktikan dugaan. Periksa siapa yang melihatnya dan kapan ia sempat memahami artinya. |
| 02:35–02:51 | Detail meja, pandangan dari balik bahu dan sudut balasan mengiringi percakapan tentang tukang sate. Suara kedua pemeran bisa dibedakan. Terdengar burung di sela percakapan. | Biarkan suara melintasi perpindahan kamera. Tampilkan pendengar saat kata penting terdengar dan jaga suara lingkungan selama jeda. |
| 03:54–04:07 | Bagian untuk kurir kembali dibahas. Tulisan “Kerupuk Raka” pada catatan dan gambar dua tokoh menutup rangkaian. | Kembalikan detail dari awal dengan arti berbeda. Akhiri sesudah reaksi terbaca. |

### Mengapa animasi lama masih terasa berbeda

Pada 01:25–01:37 di *Tiga Kedipan*, kamera berulang kali memperlihatkan tokoh dari depan dengan ukuran berbeda. Penonton perlu melihat objek dan siapa yang memperhatikannya. Menambah gerak kepala belum menyelesaikan masalah sudut pandang itu.

| Hasil ukur | Acuan | Tiga Kedipan | Jatah Bapak |
|---|---:|---:|---:|
| Durasi video (detik) | 248,63 | 240 | 16,80 |
| Loudness terpadu (LUFS) | −14,21 | −15,97 | −16,04 |
| Puncak audio (dBTP) | −1,34 | −3,79 | −2,57 |
| Rentang loudness (LU) | 4,4 | 10,8 | 3,4 |

[Pengukuran dua episode](../examples/cutroom/baseline.json) pada enam sampel per detik menghasilkan median perubahan kecerahan tengah gambar 1,596 untuk acuan dan 6,473 untuk *Tiga Kedipan*. Proporsi sampel hampir diam masing-masing 36,8% dan 1,5%. Angka ini membantu memilih jeda yang perlu diputar ulang. Potongan kamera dan perubahan cahaya juga ikut terhitung. Rentang suara cuplikan pendek pun sulit dibandingkan langsung dengan episode utuh.

## Apa yang berubah di layar

<p align="center">
  <img src="frames/jatah.jpg" width="30%" alt="Teks promo satu donat per orang">
  <img src="frames/nina.jpg" width="30%" alt="Nina melirik ke arah tangan pelanggan">
  <img src="frames/kumis.jpg" width="30%" alt="Kumis palsu merosot pada satu sisi">
</p>

1. **00:00–00:03** — Nina menjelaskan promo. Pelanggan sudah memegang donat merah muda saat mengucapkan terima kasih. Penonton tahu jatahnya sudah habis.
2. **00:03–00:07,6** — Ia menghilang di bawah meja dan kembali berkumis. Suaranya diberatkan saat mengaku sebagai bapak si pelanggan. Nina terus mengikuti geraknya.
3. **00:07,6–00:11,4** — Kamera mengikuti perhatian Nina ke donat yang sama. Kumis turun sebelah. Tangan membetulkannya sebelum pelanggan menjawab. Putar tanpa suara untuk memeriksa arah mata, posisi donat dan kontak tangan.
4. **00:11,4–00:16,8** — Ucapan terima kasih terdengar lagi dengan suara awal. Nina menyebut nama Dito. Takarir menyimpan nama itu sampai pengungkapan. Beri ruang untuk melihat Dito kembali sembunyi.

[Data adegan](../skills/direct-story-shorts/assets/jatah.json) mengatur 11 shot, 7 dialog dan 504 frame pada 30 fps. Blender merender geometri, properti, cahaya dan gerak dari sudut kamera yang berbeda. Latar dan gerak kumis ini khusus toko donat. Untuk cerita lain, buat aset sesuai lokasi atau gunakan [jalur klip dan rekaman](../skills/direct-story-shorts/references/cutroom.md). [Sama-Sama Dua](../examples/cutroom/struk.json) menyediakan contoh rencana tiga pemeran dengan bukti di struk. Contoh itu sudah diperiksa waktunya dan belum difilmkan.

## Hasil dan kekurangan

- [Pemeriksaan MP4](../examples/cutroom/report.json) pada 432 × 768 dan audio stereo 48 kHz tidak menemukan jeda audio, layar hitam, gambar beku atau selisih durasi frame. Berkas contoh bernama `Jatah-Bapak.mp4` memiliki SHA-256 yang sama dengan `film.mp4` pada laporan.
- Seluruh 54 uji otomatis lulus, termasuk perakitan klip, durasi, urutan kejadian, suara, penolakan klip pendek dan pemeriksaan hasil panel. Logika lembar A/B diuji di Node dengan simulasi halaman. Pemutaran interaktif di peramban masih perlu diuji langsung.
- [Keputusan atas dua video aktual](../examples/cutroom/decision.json) mencatat nol penonton. Durasi berbeda lebih dari 10% dan suara masih sementara. Belum ada kemenangan yang bisa diklaim.
- Uji berikutnya memerlukan episode orisinal berdurasi sebanding, suara pemeran yang sesuai dan sedikitnya tiga penonton independen. Setiap aspek harus dipilih lebih baik oleh mayoritas tanpa suara yang menilainya lebih buruk. Periksa visual, akting, cerita, tempo, suara pemeran, tata suara, keterbacaan dan penutup secara terpisah. Revisi shot yang dicatat, buat pasangan baru dan ulangi uji.

### Suara contoh

Kedua peran memakai satu model demo Piper [id_ID-news_tts-medium](https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/MODEL_CARD) dari data *data_indsp_news_tts* dengan perubahan nada dan tempo. Data memakai [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Gunakan contoh untuk evaluasi nonkomersial. Untuk rilis komersial, ganti dengan rekaman berizin dan periksa sinkronisasi mulut serta emosi tiap pemeran.
