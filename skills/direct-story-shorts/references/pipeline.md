# Format proyek dan perintah

Bekerjalah di folder proyek yang terpisah. Contoh perintah berikut dijalankan dari folder skill. Ganti `PROYEK` dengan lokasi proyek, dan `python3` dengan `py -3` bila memakai peluncur Python Windows. Gunakan Python 3.10+ tanpa dependensi pip. Assembly dan pengukuran perlu FFmpeg serta FFprobe di PATH. Build harus mendukung libx264, AAC, loudnorm, alimiter, blackdetect, freezedetect dan libass untuk `--burn`. Uji integrasi memakai FFmpeg 7.1.6. Gunakan berkas lokal tepercaya.

## 1 · Rencanakan

Pilih [drama keluarga](../assets/foto.json) atau [komedi laundry](../assets/laundry.json). Salin sebagai `PROYEK/film.json`. Kompilasi ulang setiap mengubah naskah, waktu atau status benda. Gunakan direktori keluaran khusus karena keempat berkas turunan diganti pada setiap kompilasi.

```sh
python3 scripts/direct.py PROYEK/film.json --out PROYEK/build --strict
```

- `title`, `question`, `style` berupa teks. `fps` bilangan bulat 12–60. `size` berupa [lebar, tinggi] genap, 64–8192. Posisi semua waktu dalam frame, mulai dari nol, akhir eksklusif. Shot 90 frame berisi f0 sampai f89.
- `cast` memetakan nama ke `look`, `voice` (ID konsisten atau null bila bisu) dan `direction` (warna, aksen, ritme, batas emosi). ID hanya penanda casting. Suara asli tetap harus disiapkan.
- `props` opsional memetakan nama benda ke petunjuk rupa yang konsisten. `story` dan `review` opsional menyimpan catatan kreatif di naskah induk. Pilih hanya bagian yang terlihat saat menyusun prompt.
- `initial` berisi seluruh fakta awal. Nilai teks, bilangan bulat, atau boolean. Pisahkan `pemilik_asli`, `budi_percaya`, `penonton_tahu`, `posisi_kunci`. Status tidak berubah kecuali ada `set`. Masukkan juga perubahan yang terjadi di luar layar beserta sebabnya dalam uraian aksi.
- `shots` merupakan daftar berurutan. Setiap objek memerlukan `id`, `frames`, `camera`, `action`, `check`. Tambahkan `cast` berisi nama yang tampak. `need` menguji fakta pada awal shot. `set` memperbarui fakta saat keluar. Pisahkan shot bila keputusan dan akibatnya butuh dua kondisi berbeda. `plant` membuka daftar ID petunjuk. `pay` menutup ID dari shot sebelumnya. Satu ID untuk setiap pasangan. Gunakan daftar atau objek kosong bila tak relevan.
- `cues` berisi `id`, `shot`, `start`, `end`, `kind`, `description`, `db` (gain relatif sumber dalam dB). `start` dan `end` relatif terhadap awal shot yang disebut. Awal harus di dalam shot. Akhir boleh melintasi cut hingga akhir film. Gunakan `fx`, `ambience`, `music`, `vo` atau `dialogue`. Dua jenis terakhir memerlukan `who` dan `text` polos. Satu frasa pendek per cue. Tanpa markup. Satu lajur ucapan, jadi dua suara bersamaan perlu ditata manual di editor. Gunakan `[]` untuk film bisu.
- ID shot, suara, dan cue diawali huruf Latin lalu huruf Latin, angka, garis bawah, atau tanda hubung. Maksimal 49 karakter. Gunakan nama aman di Windows. Hindari nama perangkat seperti CON dan NUL.

Struktur gagal berarti kode keluar 1. Opsi `--strict` memberi kode 2 pada peringatan. Tinjau alasan setiap peringatan. Jeda pendek atau dialog lintas cut kadang memang disengaja. Laporan sukses berarti fakta yang ditulis konsisten secara mekanis. AI tetap harus membaca cerita dan mencocokkannya dengan gambar.

## 2 · Siapkan take

- `build/shots.md` berisi instruksi per shot. Pakai bagian gaya, karakter yang terlihat, kamera, aksi, dan kondisi yang tampak untuk generator. Jangan bocorkan fakta rahasia dari data internal ke visual. Untuk foto atau teks yang harus sama, gunakan ulang aset terkunci di komposit.
- `build/sound.csv` memberi nama file, frame absolut, detik, gain, ucapan dan cara membawakannya. `build/captions.srt` berisi ucapan saja. Tambahkan label pembicara yang ambigu dan deskripsi audio penting di salinan aksesibel. `build/timeline.json` adalah jejak status dan cue absolut untuk inspeksi.
- Taruh MP4 satu per shot di `PROYEK/media/video/S01.mp4` dan seterusnya. Gunakan piksel persegi, rotasi sudah diterapkan, SDR, fps tetap dan rasio sesuai. Hindari sumber lebih kecil dari master. Mulai tepat pada frame yang akan dipakai. Bagian ekor berlebih dipotong. Audio bawaan klip diabaikan.
- Taruh WAV PCM satu per cue di `PROYEK/media/audio/v01.wav` dan seterusnya. Idealnya 48 kHz, level awal sudah diseimbangkan. Mulai aksi pada awal WAV. Rekaman dialog berlebih ditolak, jangan memotong akhir kata. Rekam ulang atau geser frame. Siapkan ambience dan musik sepanjang jendelanya. Beri ekor alami pada efek.

## 3 · Rakit dan ukur

```sh
python3 scripts/assemble.py PROYEK/film.json --media PROYEK/media --out PROYEK/review-v1.mp4 --burn
python3 scripts/inspect_cut.py PROYEK/review-v1.mp4 --plan PROYEK/film.json --out PROYEK/qc-v1.json --strict
```

Tanpa `--burn`, gunakan SRT terpisah. Opsi burn memakai bentuk netral. Periksa pembungkus baris dan posisi pada hasil nyata. Rakitan memakai potongan langsung, gain tetap per WAV, fade sangat pendek pada ujung, limiter sampel dan AAC stereo. Siapkan perubahan volume musik di WAV atau editor. Limiter tidak menjamin true peak setelah enkode. Uji ulang hasil distribusi. Hasil gambar dan bunyi tidak dibuat oleh skrip ini.

Inspeksi tanpa `--plan` dapat dipakai pada potongan lain. Periksa durasi, fps rata-rata, ukuran, loudness, puncak, interval hampir hitam ≥0,3 detik dan gambar nyaris diam ≥0,8 detik. Tinjau hanya stream utama. Daftar interval dapat mencakup jeda artistik. Opsi `--strict` mengembalikan 2 bila ada catatan. Ubah nama versi untuk hasil baru. Untuk proyek panjang, rakit per adegan karena banyak masukan serentak menggunakan memori.
