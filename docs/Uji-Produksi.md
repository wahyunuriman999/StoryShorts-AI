# Uji produksi StoryShorts AI 2.0

Dua film orisinal dibuat dari rencana tertulis, geometri Blender, sintesis suara Indonesia, musik dan efek prosedural. Gambar di halaman depan diambil dari hasil animasi. Repo menyimpan rencana, pemeriksaan dan cuplikan gambar. Video referensi, bobot model dan berkas audio demo tidak ikut didistribusikan di sini.

## Apa yang sudah terlihat

| Bagian | Bukti dan penilaian |
|---|---|
| Pembuka | Pada 0–1,58 detik *Separuh Jalan*, bar merah dan bunyi pendek memberi tanda sebelum Piko menjelaskan masalahnya. Bar merah berkedip sehingga jumlahnya perlu dinilai sambil diputar. |
| Sebab dan akibat | Pada 4,46–7,08 detik, Piko kehabisan sisa daya sementara Nara masih punya empat bar. Setelah kedua tangan bertemu di sekitar 10,29 detik, indikator berubah menjadi dua dan dua. Gerak mengangkat tangan dan kilatan punya waktu yang berbeda. |
| Identitas visual | Dua warna tubuh, bentuk antena, kedudukan kiri dan kanan serta bentuk indikator tetap sama saat kamera berpindah. Sorotan saat transfer menutupi tepi magnet sesaat. Periksa frame sebelum kilatan untuk menilai kontak. |
| Suara | Dialog dibentuk dari satu suara dasar yang diubah nada dan temponya. Mulut memakai waktu fonem dan tingkat bunyi. Musik turun hingga sekitar 6,38 dB selama ucapan. Aktingnya masih terdengar sintetis, terutama saat Nara terkejut di akhir. |
| Komedi | *Bayar Pakai Apa?* menggunakan dua barista, dua cangkir, dan empat shot. Komplimen Dito pada 2,25–5,67 detik menjadi bahan jawaban Nia. Reaksi Dito ditahan sesudah kata terakhir. |
| Serial | [Rencana kedua](../examples/langit/episode-2.json) membawa kondisi akhir kedua robot. Empat shot dan 276 pose diperiksa terhadap memori. Audio dan video episode lanjutan belum diproduksi. |

## Perbandingan dengan contoh pengguna

Referensi *Level Nol Batal Lagi* berdurasi sekitar 4 menit 9 detik. Film tersebut menunda informasi lewat sepatu pada detik 12–22, perubahan waktu di layar ponsel dan keputusan meninggalkan payung di halte sekitar 3 menit 31 detik. Penonton menyusun motivasi selama beberapa malam dan beberapa lokasi. Demonstrasi ini membuktikan hubungan sebab-akibat singkat dan perubahan yang dapat diperiksa pada objek. Belum ada uji tanding setara durasi, akting vokal, rangkaian lokasi, atau penilaian penonton independen. Tidak ada dasar untuk mengklaim keunggulan menyeluruh.

## Cara membaca hasil teknis

- [Uji peron](../examples/langit/episode-1-qc.json) memakai 432 × 768, 24 fps, 620 frame dan 314 pose unik menurut jadwal render dua frame per pose, dimulai ulang pada setiap potongan. [Uji kedai](../examples/kedai/qc.json) memakai 360 × 640, 24 fps dan 269 pose terjadwal.
- Blender 4.3.2 dengan Cycles CPU, lima sampel, denoising OIDN 0.2.1 di Linux x86_64. Keluaran uji berupa H.264 dan AAC stereo 48 kHz. Film kedai terakhir memakai ulang WAV dan penanda fonem dari sintesis pertama. Waktu perekaman ulang dapat berubah.
- Ekspor awal memiliki lompatan waktu paket audio walau durasi video benar. Ekspor akhir menghitung kembali jam dari jumlah sampel, menyamakan panjang dengan video, lalu memeriksa selisih antar-paket. Tes regresi menggunakan kasus lompatan 3.200 sampel.
- Pemeriksaan otomatis mencakup durasi, kecerahan, proyeksi titik perhatian, teks, paket audio, loudness, dan kondisi eksplisit. Pengujian ulang otomatis dengan simulasi frame bermasalah tersedia di [test_studio.py](../tests/test_studio.py). Ini tidak membuktikan bahwa setiap tangan bebas penetrasi atau setiap ekspresi tepat.
- Tinjauan manual memakai sampel gambar, suara dan bagian gabungan. Belum ada uji pemutaran pada beberapa model ponsel, pengisi suara manusia atau pemirsa independen.

## Kredit suara dan batas penggunaan

Demo memakai [Piper id_ID news_tts medium](https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/MODEL_CARD). Kartu model menyebut [data_indsp_news_tts](https://github.com/s-sakti/data_indsp_news_tts) dan [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Teks dialog dibuat untuk demonstrasi ini. Suara disintesis, nada dan tempo diubah per peran, lalu dicampur dengan musik dan efek baru. Gunakan hasil bersuara ini untuk demo nonkomersial. Jika perlu monetisasi, ganti seluruh dialog dengan rekaman atau model yang sesuai.
