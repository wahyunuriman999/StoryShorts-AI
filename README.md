# StoryShorts AI

Sutradara AI untuk cerita pendek berbahasa Indonesia. Mulai dari satu fakta yang disembunyikan tokoh, rancang bukti visual, arahkan pengisi suara, susun klip, lalu periksa hasil ekspor.

**[Panduan AI](skills/direct-story-shorts/SKILL.md) · [Bedah video referensi](docs/Bedah-Video.md) · [Contoh naskah](skills/direct-story-shorts/assets/foto.json) · [Format proyek](skills/direct-story-shorts/references/pipeline.md)**

## Coba sebagai pengguna

Panggil `$direct-story-shorts` di agen yang sudah memasang skill ini. Untuk agen lain, muat folder `skills/direct-story-shorts` beserta isinya dan arahkan agen untuk mengikuti `SKILL.md`.

> Gunakan $direct-story-shorts untuk membuat komedi 3D vertikal 35 detik tentang kasir dan pembeli terakhir saat toko tutup. Tokoh punya informasi yang berbeda. Buat satu bukti yang bisa dilihat tanpa suara, dialog Indonesia natural, blocking tangan, cue bunyi, subtitle, dan akhir yang mengubah arti adegan pertama. Buat JSON, jalankan pemeriksa, dan serahkan berkas siap produksi. Jika tersedia alat video dan pengisi suara, lanjutkan sampai potongan tinjau dan laporkan apa yang sudah diuji.

Untuk menganalisis video yang sudah ada, lampirkan videonya dan sebut keluaran yang diinginkan.

> Bedah video ini per perubahan adegan. Tandai waktu saat penonton menerima informasi yang belum diketahui tokoh, bukti yang tertutup subtitle, perbedaan benda, serta dialog yang kalah oleh musik. Prioritaskan tiga revisi dengan cara mengujinya. Bedakan hasil ukur dari penafsiran.

## Cara kerjanya

| Lapisan | Keputusan kreatif | Pemeriksaan |
|---|---|---|
| Cerita | Pisahkan fakta, keyakinan tokoh dan informasi penonton | Fakta awal, syarat tiap shot, petunjuk terbuka dan terbayar |
| Visual | Kunci identitas, ruang, posisi benda, kontak tangan, kamera, pencahayaan dan tatapan | Jejak status per shot untuk dibandingkan dengan frame hasil |
| Suara | Tetapkan casting, napas, tekanan, bunyi kontak, ruang, musik dan jeda | Slot frame, durasi WAV, kecepatan baca dan konflik ucapan |
| Editing | Susun shot, dialog, efek, ambience serta musik pada waktu yang sama | Durasi, rasio, jumlah frame dan subtitle |
| Ekspor | Tinjau hasil enkode dan putar ulang versi distribusi | LUFS, dBTP, LRA, bagian gelap, gambar nyaris diam dan daftar uji manusia |

**Batas kemampuan** — Python mengompilasi arahan dan merakit media yang disediakan. Pembuatan animasi dan rekaman suara memerlukan generator, animator atau pengisi suara yang tersedia di lingkungan agen. Pemeriksa memahami kondisi yang ditulis eksplisit. Manusia atau agen multimodal tetap perlu menilai gambar, akting dan keterbacaan.

## Jalankan dari direktori utama

Gunakan Python 3.10 atau lebih baru. Tidak perlu paket pip. Contoh memakai perintah Windows PowerShell. Pada Linux dan macOS, ganti `py -3` dengan `python3`.

```powershell
py -3 skills/direct-story-shorts/scripts/direct.py skills/direct-story-shorts/assets/foto.json --out build --strict
```

Contoh **Tiga Orang di Bingkai** menghasilkan 7 shot, 14 cue, 6 subtitle dan 660 frame selama 22 detik. Tiga foto keluarga lama tak pernah memuat Ayah. Nara menemukan cara agar ia bisa ikut masuk bingkai. Perhatikan bagaimana suara hitungan yang terputus dibayar kembali menjelang foto terakhir.

Versi kedua, [Coba Balik, Mas](skills/direct-story-shorts/assets/laundry.json), memakai salah paham di laundry. Enam shot dan empat baris dialog memberi ruang untuk penemuan tanpa kata pada detik 9,5. Jalankan perintah yang sama dengan `laundry.json` dan direktori keluaran berbeda.

Lihat hasil kompilasi tanpa memasang Python — [arahan enam shot](examples/laundry/shots.md) · [tabel suara](examples/laundry/sound.csv) · [subtitle](examples/laundry/captions.srt) · [timeline](examples/laundry/timeline.json).

| Keluaran | Pakai untuk |
|---|---|
| `build/shots.md` | Instruksi visual dan akting per klip |
| `build/sound.csv` | Pembagian suara, teks, rentang waktu dan nama aset |
| `build/captions.srt` | Subtitle terpisah |
| `build/timeline.json` | Status masuk dan keluar, waktu absolut dan peringatan |

Untuk merakit, siapkan FFmpeg dan FFprobe serta media yang cocok dengan rencana. Misalnya `media/video/S01.mp4` untuk shot awal dan `media/audio/v01.wav` untuk ucapan pertama. Gunakan nama seluruh WAV dari CSV. Setiap klip harus mulai pada frame yang akan dipakai. Gunakan suara yang berizin. Rincian filter dan pengecekan tersedia di [alur produksi](skills/direct-story-shorts/references/pipeline.md).

```powershell
py -3 skills/direct-story-shorts/scripts/assemble.py skills/direct-story-shorts/assets/foto.json --media media --out review.mp4 --burn
py -3 skills/direct-story-shorts/scripts/inspect_cut.py review.mp4 --plan skills/direct-story-shorts/assets/foto.json --out qc.json --strict
```

Untuk memeriksa video lain, cukup jalankan `py -3 skills/direct-story-shorts/scripts/inspect_cut.py video.mp4`. Profil kerja awal memakai −16 ±2 LUFS dan batas −1 dBTP. Sesuaikan dengan tujuan distribusi.

## Pengujian

```powershell
py -3 -m unittest discover -s tests -v
```

Uji integrasi membuat gambar uji dan nada sintetis sementara. Uji mencakup waktu ekspor 660 frame, keterlambatan bunyi terhadap frame sasaran, cue tumpang tindih, kondisi properti yang mustahil, dialog terlalu panjang dan hilangnya audio. Jika FFmpeg atau FFprobe tidak tersedia, bagian media dilewati.

## Panduan kreatif

- [Penyutradaraan, kamera dan kontinuitas](skills/direct-story-shorts/references/directing.md)
- [Dialog, desain suara, lip sync dan subtitle](skills/direct-story-shorts/references/sound.md)
- [Kriteria tinjauan dan perbandingan versi](skills/direct-story-shorts/references/review.md)

Repo ini berisi kode, contoh orisinal dan analisis tertulis. Video, frame, rekaman suara, musik serta identitas grafis karya referensi tidak disertakan.
