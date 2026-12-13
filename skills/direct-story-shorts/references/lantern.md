# Episode di dermaga

Gunakan jalur ini bila cerita cocok dengan panggung senja, keluarga dan lentera. Di [Tiga Kedipan](../assets/pulang.json) sebuah janji, kerusakan, pengakuan, perpindahan tanggung jawab dan jawaban dari laut dihubungkan oleh satu benda. Pertahankan urutan sebab yang terlihat. Untuk cerita lain, ganti premis dan ujilah perubahan itu dengan pemain, lokasi serta aksi yang benar-benar tersedia.

## Produksi

Jalankan dari direktori yang berisi SKILL.md. Di Linux atau WSL siapkan Python 3.12 dalam lingkungan virtual, g++ dengan C++17, FFmpeg 7 dengan libass dan libx264, ffprobe, serta fon DejaVu Sans dan Serif. Renderer CPU ini menggunakan bentuk 3D bersendi di atas latar ilustrasi. Blender dipakai oleh [jalur dua pemeran](studio.md).

```sh
python3 -m pip install -r scripts/requirements.txt
python3 scripts/lantern.py assets/pulang.json --out build/kedip --check
python3 scripts/demo_voice.py --out models
python3 scripts/lantern.py assets/pulang.json --out build/kedip --prepare --model models/id_ID-news_tts-medium.onnx
python3 scripts/lantern.py assets/pulang.json --out build/kedip --resume --jobs 3 --direct-voice
python3 scripts/signals.py build/kedip/film.mp4 --out build/kedip/pulses.json
```

Periksa `audio/`, `align.json` dan `continuity.json` setelah `--prepare`. Gunakan `--resume` dengan naskah identik dan tanpa argumen model atau rekaman. Tahap ini memakai audio yang sudah ada dan merender kembali gambar. Untuk pratinjau gunakan `--width 360`, lalu jalankan kembali `--resume` pada lebar 1080. Salin dulu hasil yang hendak dibandingkan karena berkas ekspor akan ditimpa. Satu perintah tanpa `--prepare` dan `--resume` menjalankan seluruh produksi di folder kosong. Perubahan naskah memerlukan folder produksi baru.

## Menulis untuk panggung ini

Salin JSON contoh. Isi `title` maksimal 20 karakter, `cast` dengan tiga nama yang berawalan L, B, A, lalu `frames` dan `shots` sama panjang. Durasi 36–144 frame per shot pada 24 fps. Ikuti batas waktu aksi di `plan()`. Tiap baris `shots` berisi delapan string dalam urutan berikut.

| Urutan | Isi |
|---|---|
| 1 | Lokasi `bengkel`, `gang`, `pasar`, `dermaga` atau `kapal` |
| 2 | Pemain `LB`, `A` di kapal, `LAB` saat bertemu, atau string kosong untuk lentera yang ditinggal |
| 3 | Letak lentera pada awal shot, yakni `L`, `B`, `rail` di dermaga atau `shore` bila dilihat dari kapal |
| 4 | Kamera `wide`, `hands`, `lamp` atau inisial pemeran yang hadir |
| 5 | Aksi `signal nod look lift off lean shake sit on stand walk listen run pass distant reply place exit still greet`, pilih satu |
| 6 | Sikap `hope smile worry shock sad`, pilih satu |
| 7 | Inisial pembicara yang hadir atau string kosong |
| 8 | Satu ucapan, maksimal dua baris berisi 26 karakter per baris, atau string kosong bersama kolom 7 |

Laras mulai memegang lentera menyala. Sesudah `off`, pulihkan dengan `on` sebelum `signal`. Setelah `sit`, gunakan `stand` sebelum berjalan. `pass` memindahkan lentera dari L ke B dan `place` dari B ke `rail`. Beri waktu untuk tangan penerima menggenggam sebelum tangan pertama melepas. `distant` adalah pandangan dari kapal ke pantai, `reply` menampilkan jawaban kapal. Sisakan ruang hening sesudah aksi yang mengubah pengetahuan tokoh. Uji keterbacaan urutan pada ukuran ponsel.

Desain pemain, bentuk properti, lintasan gerak dan sudut kamera terbatas. Untuk aksi baru, perluas validasi di `scripts/lantern.py` dan animasi di `scripts/lantern.cpp` bersama-sama. Ubah `scripts/sets.py` untuk panggung baru. Bila tidak sesuai, gunakan [alur klip sendiri](pipeline.md). Jangan memaksa semua ide menjadi cerita lentera.

## Penyutradaraan suara

- Tetapkan `pitch` dan `pace` per tokoh di rentang 0,65–1,35. Gunakan `pronounce` dengan kunci ID shot seperti `s001` untuk membedakan pelafalan dari teks layar. Sediakan ruang untuk napas dan respons. Persingkat ucapan atau panjangkan shot bila durasi tidak cukup.
- Untuk akting yang lebih alami, rekam tiga orang dengan izin. Masukkan `--takes folder` pada tahap persiapan. Gunakan WAV PCM16 mono 48 kHz dengan nama sesuai nomor shot, misalnya `s001.wav`. Tambahkan `s001.json` opsional berisi pasangan seperti `[["a",4800],["k",6900]]` yang menyatakan fonem dan sampel akhir pada 48 kHz. Tanpa penanda, bukaan mulut mengikuti energi. Tanpa model, semua ucapan harus memiliki WAV.
- `--model` menerima satu ONNX atau direktori berisi `Laras.onnx`, `Bimo.onnx` dan `Ayah.onnx` dengan pasangan `.onnx.json` masing-masing. Gunakan model yang mendukung waktu fonem. WAV yang tersedia didahulukan. `--direct-voice` menerapkan olah nada Praat pada semua suara, termasuk rekaman. Matikan untuk menjaga intonasi pemeran asli.
- Contoh memakai satu model [Piper Indonesia](https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/MODEL_CARD) dengan pengolahan register, tempo dan kontur. [Data sumber](https://github.com/s-sakti/data_indsp_news_tts) memakai [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Batasi demo ini untuk evaluasi nonkomersial. Gunakan rekaman atau model dengan hak yang sesuai untuk monetisasi.

## Bukti sebelum menyatakan hasil

Baca `report.json` dan tonton `film.mp4`. Bila `review` terisi, periksa bagian yang ditandai. `signals.py` mengukur cahaya dari piksel pada empat potongan contoh dengan posisi dan ambang khusus. Ubah kalibrasi dan acuan waktunya untuk naskah atau kamera lain. Tambahkan uji negatif untuk kedipan ekstra, sinyal hilang atau tertutup. Periksa pula penyerahan benda, kontak kaki dan arah pandang secara visual.

Putar tanpa suara dan tutupi teks untuk menilai apakah pemilik benda, kerusakan, perbaikan dan balasan bisa dikenali. Putar audio saja untuk membedakan tokoh dan niat bicara. Bandingkan dengan referensi pada ukuran layar dan volume dengar sepadan. Catat waktu, bukti dan kekurangan per aspek. Tunda klaim setara sampai ada penilaian penonton independen terhadap kedua video.
