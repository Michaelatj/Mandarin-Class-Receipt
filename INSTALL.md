# Update HSK 4 (Bonus Courses)
Pakai paket gabungan ini, lalu deploy. Tidak ada tabel baru dan tidak perlu migrasi.
Setelah deploy, buka dashboard guru > Bonus Courses access: kolom HSK 4 muncul, default terkunci untuk semua murid sampai dibuka.

File baru: `app/data/hsk4.json` (1000 kata), `app/data/riddles4.json` (278 riddle), `app/static/js/hsk-stories4.js` (3 story).
File diubah: `app/routes/hsk.py` (level 4 + 16 tema), `app/routes/teacher.py` (izinkan level 4), `app/templates/teacher/dashboard.html` (kolom HSK 4),
`app/static/css/main.css` (grid matriks akses jadi 4 kolom), komentar di `hsk-games.js` dan `bonus-access.js`.
Sumber kosakata: silabus HSK 3.0 revisi (November 2025), 1.000 kata baru HSK 4 (kumulatif 2.000).

# Update v26
Ganti paket sebelumnya (v25 dst). Timpa folder `app/` dengan isi zip ini, lalu deploy.
Tidak ada tabel baru selain `notification` (v24). Jika belum, jalankan `python migrate_new_tables.py` (lokal).

Isi (v26b: semua file baru ikut, termasuk templates/hsk/games.html): tombol back game kembali ke menu Games; semua game dalam satu kotak layar; kartu memory dibatasi ukurannya;
menu game berwarna; Racing punya level Easy/Normal/Hard; game cerita HSK 1 (Story time); tombol "Announce to students" (halaman Students guru) -> notifikasi lonceng murid.
