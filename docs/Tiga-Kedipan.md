# Tiga Kedipan · Catatan produksi

Laras dan Bimo menjemput Ayah di dermaga. Di antara lampu kota, keluarga itu harus bisa mengenali satu sama lain. Saat saklar rusak, Bimo tahu cara menyalakannya kembali. Alasan ia tahu menjadi penutup cerita.

<p align="center">
  <img src="frames/tombol.jpg" alt="Laras menahan bagian bawah lentera" width="30%">
  <img src="frames/kapal.jpg" alt="Cahaya balasan dari kapal" width="30%">
  <img src="frames/pulang.jpg" alt="Bimo bersama Ayah di dermaga" width="30%">
</p>

## Apa yang bisa diperiksa

[Film dalam 70 shot](../skills/direct-story-shorts/assets/pulang.json) · [Cara merender](../skills/direct-story-shorts/references/lantern.md) · [Laporan ekspor dan SHA-256](../examples/kedipan/report.json) · [Pengukuran sinyal](../examples/kedipan/pulses.json)

| Waktu | Keputusan penyutradaraan | Yang perlu terlihat atau terdengar |
|---|---|---|
| 00:00–00:05 | Mulai dari tindakan | Dua kedipan pendek dan satu panjang memperkenalkan kode keluarga |
| 00:25,58–00:28,46 | Putuskan pola | Lentera padam di tangan Laras |
| 00:49,62–00:53,46 | Beri ruang untuk bukti | Laras menekan bagian bawah lentera mengikuti petunjuk Bimo. Lampu kembali menyala tanpa dialog |
| 02:02,42–02:07,42 | Pindahkan tanggung jawab | Dua tangan bertemu saat duduk. Bimo memegang lentera sesudahnya |
| 02:52,50–02:57,50 | Kirim sinyal | Bimo mengulang kode yang diperkenalkan Laras |
| 03:07,46–03:12,46 | Tunjukkan apa yang diketahui Ayah | Dari kapal, kode tampak di pantai sebelum Ayah mengenali anak-anaknya |
| 03:18,79–03:23,79 | Tunggu balasan | Cahaya dari kapal menjawab, baru kemudian Bimo bereaksi |
| 03:35,71–03:49,33 | Tahan kamera pada benda | Bimo menaruh lentera di dermaga. Keduanya pergi, kemudian lampu tetap menyala sendirian selama 3,63 detik |
| 03:49,33–04:00 | Kembalikan pengakuan awal | Jawaban singkat Bimo mengingatkan penonton pada pengakuannya tentang saklar |

Waktu dibulatkan dari nomor frame ke seperseratus detik. Musik dan efek dibuat secara prosedural. Waktu fonem dan energi rekaman menggerakkan mulut. Ketika dialog masuk, level musik turun. Ketiga peran memakai satu model Indonesia dengan tempo, register dan kontur nada yang diolah. Versi ekspor memakai kembali sebagian rekaman sintesis dari tahap sebelumnya. Sintesis baru dapat menghasilkan sedikit perbedaan durasi dan intonasi.

## Perbandingan dengan target pengguna

Acuan kedua adalah salinan *Level Nol Batal Lagi* dari Kacaurus, sekitar 4 menit 8 detik, 360 × 640 pada 30 fps. [Bedah episode awal](Bedah-Video.md) membahas karya yang berbeda. Ukuran salinan referensi tidak menunjukkan resolusi master aslinya.

Pada sekitar 03:27–03:37, percakapan telepon dan keraguan tokoh diikuti gerakan berdiri dan berjalan. Kamera memberi waktu untuk melihat payung tertinggal dekat bangku di tengah hujan. *Tiga Kedipan* memakai prinsip serupa pada 03:35,71–03:49,33. Di sini tokoh sengaja meninggalkan cahaya sebagai penunjuk jalan. Perbedaan niat harus terbaca melalui tangan, tatapan dan lamanya kamera bertahan.

| Aspek | Bukti dari film ini | Batas penilaian |
|---|---|---|
| Durasi dan gerak | 04:00, 5.760 frame, 1080 × 1920, 24 fps. Bengkel, gang, pasar, dermaga dan kapal | Gerak bersendi di atas latar ilustrasi. Langkah dan perpindahan berat badan masih berulang. Kamera dan ruang gerak terbatas |
| Kontinuitas | Laras menyerahkan lampu kepada Bimo. Setelah diletakkan, lampu tetap di dermaga | Aturan kepemilikan tidak mendeteksi semua jari yang bertumpuk atau arah mata yang meleset |
| Cerita visual | Empat tampilan kode dikenali dari hasil enkode. Dua nyala awal masing-masing 9 frame, lalu 72 frame untuk lampu dekat atau 40 frame untuk sinyal jauh | Kalibrasi khusus kamera dan adegan ini. Memahami hubungan keluarga dan lelucon akhir masih terbantu dialog |
| Akting suara | 56 ucapan dengan waktu fonem, termasuk perubahan tempo dan jeda sesuai suasana | Suara masih sintetis, khususnya nada Ayah. Tiga pemeran independen belum direkam |
| Master audio | AAC stereo 48 kHz, −15,97 LUFS, −3,79 dBTP, LRA 10,8 LU. Tidak terdeteksi jeda paket audio, gambar hitam atau beku | Kejelasan di speaker ponsel dan preferensi penonton belum diuji |

## Cara mengecek ulang

Jalankan `python3 -m unittest discover -s tests -v` dari akar repo. Pada lingkungan uji Linux, 38 tes lulus termasuk render sinyal pertama dari WAV uji, deteksi kedipan tambahan dan penolakan adegan yang melanggar kesinambungan. Jalankan pemeriksa piksel secara terpisah pada hasil render lengkap sesuai [petunjuk produksi](../skills/direct-story-shorts/references/lantern.md). Tes otomatis memeriksa batas teknis.

Untuk menilai target artistik, acak urutan pemutaran kedua karya pada ponsel yang sama dengan volume sepadan. Catat jawaban penonton baru tanpa membocorkan konteks.

1. Matikan suara dan tutup teks. Siapa yang mengubah keadaan benda, mengapa ia berpindah dan apa akibatnya?
2. Dengarkan tanpa gambar. Kapan pembicara berganti dan di bagian mana emosinya berubah?
3. Putar utuh. Minta penonton menandai waktu ketika mereka kehilangan konteks, sulit mendengar ucapan atau melihat gerakan yang janggal.
4. Bandingkan kejelasan, akting dan daya tarik akhir secara terpisah. Revisi momen yang membingungkan lalu uji dengan penonton baru.

Belum ada uji independen yang menunjukkan kesetaraan atau keunggulan terhadap acuan.

## Kredit suara

Piper [id_ID-news_tts-medium](https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/MODEL_CARD), data [Indonesian Speech Database for TTS](https://github.com/s-sakti/data_indsp_news_tts), [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Perubahan berupa sintesis dialog baru, penyesuaian durasi, pengolahan intonasi, filter dan pencampuran stereo. Gunakan demo ini untuk evaluasi nonkomersial. Ganti dengan suara berizin sesuai penggunaan sebelum monetisasi. Repo tidak memuat video acuan, bobot suara atau rekaman pengguna.
