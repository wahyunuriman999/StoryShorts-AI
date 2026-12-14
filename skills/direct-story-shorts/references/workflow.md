# Workflow produksi StoryShorts

Jalankan sendiri semua tahap yang dapat dikerjakan. Gunakan satu folder terpisah per tujuan. Pilih satu dari tiga sasaran di bawah. Gunakan `delivery` untuk permintaan film jadi. Jangan menurunkan sasaran agar memperoleh status lulus. Jika hanya diminta ide, analisis atau dialog, jawab langsung sesuai permintaan.

| Tujuan | Boleh selesai saat | Batas klaim |
|---|---|---|
| `plan` | Rencana terstruktur dan konsisten | Rencana, belum ada penilaian gambar dan suara |
| `preview` | Pilot, ekspor dan pemeriksaan internal selesai | Pratinjau, termasuk saat suara sementara digunakan |
| `delivery` | Materi produksi dan seluruh pemeriksaan sesuai tugas | Tanpa acuan tidak ada klaim perbandingan. Dengan acuan perlu hasil panel pada lingkup yang sama |

## Mulai atau teruskan

Gunakan Python 3.12, dependensi `scripts/requirements.txt`, FFmpeg dan FFprobe. Jalankan dari direktori skill dengan lokasi proyek di luar skill. Untuk tugas baru, tulis rencana JSON yang sesuai cerita memakai salah satu format di SKILL.md. Atur judul, tokoh, aksi, durasi, gambar dan suara. Pilih ukuran produksi antara lain 1080 × 1920. Perintah ini memperlihatkan produksi film utuh dengan acuan.

```sh
W=scripts/workflow.py
P=/lokasi/proyek
python3 "$W" init "$P" --plan /lokasi/episode.json --goal delivery --scope film --reference /lokasi/acuan.mp4
python3 "$W" run "$P"
```

- Gunakan `--brief /lokasi/brief.json` jika sudah mempunyai brief terisi dari acuan yang sama atau brief tanpa acuan. Tanpa acuan hilangkan `--reference`. Untuk membandingkan adegan, potong dua bagian dengan tugas dramatis setara dan pilih `--scope scene`. Jangan membandingkan adegan dengan episode penuh. Pertahankan format, genre, penonton dan durasi ketika diminta menyamai atau melampaui acuan. Bila brief meminta format lain, jelaskan batas perbandingannya.
- Gunakan `--width 432` untuk contoh toko pada lebar itu. Untuk format dengan ukuran terkunci gunakan `size` dalam rencana. Untuk serial studio sesudah episode satu, sertakan `--previous /lokasi/memory.json` dari episode sebelumnya saat init.
- Saat meneruskan, gunakan `run` pada proyek yang sama. Baca `status.json` setiap kali. Kerjakan `actions`, jalankan ulang, lanjutkan sampai tujuan selesai atau tinggal kendala nyata. Kode 2 meminta bukti atau revisi, kode 1 menunjukkan kesalahan, kode 0 harus dibaca bersama `status` dan `goal`. Jangan mempercayai status lama sesudah masukan berubah.
- Simpan versi lama. Edit `plan.json` atau `brief.json` dalam proyek jika perlu perbaikan. Setiap perubahan isi keduanya memisahkan hasil dan mewajibkan pilot ulang. Perubahan acuan, tujuan, ukuran atau lingkup memerlukan proyek baru. Simpan file, lembar penilaian dan riwayat kerja secara privat.

## Urutan kerja

1. **BRIEF** — Isi `brief.json` sendiri. Tentukan penonton, pertanyaan, sebab, akibat, bahasa gambar dan ciri suara. Bila ada acuan, dengarkan dan tinjau lima momen. Isi `second` dalam detik desimal sejak awal, `observed` dengan kejadian spesifik, `target` dengan hasil yang perlu terlihat atau terdengar. Pertahankan sidik berkas. Jika acuan yang diminta tidak tersedia, lanjutkan kerja mandiri dan nyatakan perbandingan belum dapat dilakukan.
2. **PLAN** — Baca `schedule.json` serta `continuity.json` di lokasi `folder`. Periksa tujuan, batas pengetahuan, perjalanan benda, waktu bukti sebelum respons, durasi dialog, tatapan, jeda dan momen akhir. Gunakan `takes.md` atau `shots.md` bila tersedia. Lacak jumlah atau transaksi secara terpisah. Rancang dua opsi untuk kejadian paling sulit. Ubah rencana yang keliru dahulu. Pada mode plan, beri alasan spesifik di `warnings.json` untuk setiap peringatan yang disengaja. Periksa kembali naskah dan akting pada hasil produksi.
3. **PILOT** — Buat klip asli bagian tersulit dengan tahap manual atau alat panggung. Boleh memakai potongan dari draf yang sudah ada. Periksa pada layar kecil, lalu perlambat sekitar kontak. Jalankan `run "$P" --pilot /lokasi/uji.mp4`. Isi lembar `pilot-*.json` yang disebut dalam `actions`. Cantumkan ID shot, dua arahan berbeda, pilihan A atau B, detik **lokal klip**, pengamatan dan `pass` atau `fail`. Bedakan opsi yang hanya dirancang dari take yang benar-benar difilmkan. Jika gagal, revisi lalu pasang klip baru.
4. **RENDER** — Kunci suara tiap tokoh serta ruang dan musik sebelum seluruh gambar. Gunakan salah satu perintah di bawah. Untuk akhir, sediakan WAV berizin setiap dialog. Gunakan dua suara yang dapat dibedakan bila dua peran menuntutnya. Pastikan kamera menunjukkan pembicara atau akibat ucapannya. Jangan mengganti rekaman yang hilang dengan model sementara.
5. **QC** — Baca `qc.json` di `evidence`. Periksa ukuran, fps, durasi, celah audio, layar hitam, jeda beku, −16 ±2 LUFS dan puncak maksimal −1 dBTP. Untuk perbandingan penuh, selisih durasi maksimal 10%. Koreksi temuan. Bila ada jeda artistik sengaja yang tetap ditandai, laporkan untuk tinjauan dan jangan memalsukan kelulusan.
6. **REVIEW** — Tinjau hasil MP4, isi `review.json` di `evidence`. Catat sebagai AI bila meninjau sendiri. Periksa dasar izin tiap kelompok aset dan rekaman. Gunakan dua salinan yang otomatis dibuat di folder yang sama. Tonton `silent.mp4` tanpa suara pada lebar 360 px, dengarkan `audio_mono.wav` tanpa gambar, lalu putar MP4 asli lengkap 1×. Takarir yang tercetak pada video masih terlihat di salinan tanpa suara. Periksa pula frame bersih tanpa takarir bila tersedia. Isi tiga pengamatan berbeda dan delapan aspek dengan detik dari awal **video kandidat**. Gunakan `pass` hanya ketika ada bukti, `fail` untuk masalah dan `pending` jika belum diperiksa. Gunakan setidaknya 12 karakter bermakna per pengamatan, dasar izin, catatan brief, arahan dan jawaban peringatan. Jawab setiap peringatan. Tinjau petunjuk di bawah. Lihat `retakes.json` saat gagal.
7. **PANEL** — Untuk delivery dengan acuan, gunakan tiga lembar HTML terpisah di `evidence/panel`. Simpan jawaban JSON asli dari peserta berbeda di `panel/ballots`, lalu jalankan ulang. Jangan mengisi suara penonton, menghapus jawaban yang tidak menguntungkan atau membagikan file tanpa izin. Tanpa panel, serahkan draf yang dapat diperiksa sebagai `UNVERIFIED`. Mayoritas harus memilih kandidat pada setiap aspek tanpa suara yang lebih buruk. Tinjau `panel/decision.json` dan ambil ulang bagian yang gagal.
8. **DELIVERY** — Jalankan ulang tepat sebelum menyerahkan file. Gunakan hanya video yang sama dengan `candidate.sha256`. Laporkan tujuan, versi, status, waktu bukti, revisi yang benar-benar dibuat dan kendala. `READY_FOR_DELIVERY` hanya menunjukkan standar internal. `PANEL_PREFERRED_SCENE` atau `PANEL_PREFERRED_FILM` hanya mewakili pilihan panel itu. Proses tidak menerbitkan video.

## Render dan revisi

Pilih satu baris sesuai mesin di status. Berikan jalur absolut jika berpindah direktori.

```sh
python3 "$W" run "$P" --render --clips /lokasi/klip --takes /lokasi/suara
python3 "$W" run "$P" --render --takes /lokasi/suara
python3 "$W" run "$P" --render --clips /lokasi/media
python3 "$W" run "$P" --candidate /lokasi/film.mp4 --source production
python3 "$W" run "$P"
```

Baris pertama untuk mesin clips, kedua untuk bakery, studio atau lantern, ketiga untuk assemble dengan subfolder video dan audio. Baris keempat untuk hasil editor eksternal, hasil pemulihan render atau versi revisi. Tandai suara sementara dengan `--source prototype`. Untuk pratinjau dapat memakai `--model /lokasi/model.onnx` sebagai pengganti rekaman. Baris terakhir memeriksa ulang tanpa merender ulang. Jalankan satu proses per proyek.

Saat ada masalah, tentukan shot, penyebab, perubahan dan cara mengujinya. Ubah sumber lalu ekspor ke file baru, daftarkan ulang, dan ulangi pemeriksaan. Revisi MP4 membutuhkan tinjauan baru. Jangan mengganti jawaban gagal dengan lulus untuk file yang sama. Baca `history.jsonl` untuk melihat perjalanan proyek. Jika hambatan eksternal tersisa, serahkan pekerjaan yang tersedia dengan status sebenarnya dan daftar kebutuhan yang spesifik.

## Patokan kreatif

| Aspek | Bukti yang harus dicari | Jika gagal |
|---|---|---|
| Visual | Terbaca jelas di ponsel, satu pusat perhatian, cahaya konsisten dan sudut kamera menyampaikan informasi baru | Pindah sudut agar benda kunci terlihat, periksa siluet dan fokus |
| Akting | Tatapan mengawali gerak, tangan menyentuh benda, pendengar menanggapi sesudah melihat atau mendengar | Tinjau tiga frame sebelum dan sesudah kontak lalu rekam ulang |
| Cerita | Penonton tahu motivasi, siapa tahu apa dan alasan tindakan berikutnya | Perlihatkan bukti atau perbaiki urutan keputusan |
| Tempo | Ada waktu membaca bukti, bernapas dan memproses perubahan sikap | Geser titik potong, uji reaksi dengan dua jeda berbeda |
| Suara pemeran | Identitas, maksud, angka dan nama dapat dikenali tanpa layar | Ambil ulang tekanan kata dan respons lawan bicara |
| Tata suara | Dialog jelas pada mono, bunyi ruang terjaga, efek mengikuti kontak dan musik memberi ruang | Cek tiap lapisan lalu seimbangkan ulang |
| Keterbacaan | Teks dapat dibaca sekali tanpa menutupi bukti atau membocorkan jawaban | Pecah frasa, geser atau tunda takarir |
| Penutup | Tindakan terakhir menjawab pertanyaan atau mengubah makna pembuka | Tahan konsekuensi, potong kalimat penjelas terakhir |

Catatan dan izin adalah pernyataan peninjau. Program memeriksa struktur, waktu dan identitas berkas. Program tidak mengetahui kebenaran catatan, pemilik lisensi, identitas penonton atau asal suara eksternal tanpa metadata. Jangan menjamin semua penonton akan menyukai hasilnya.
