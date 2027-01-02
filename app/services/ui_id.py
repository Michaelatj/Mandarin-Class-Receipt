"""Indonesian wording, keyed by the English text. Anything not listed stays in English."""
_PAIRS = """Classes=Kelas|Students=Murid|Receipts=Kwitansi|Insights=Ringkasan|Quiz=Kuis|Quizzes=Kuis|Slides=Slide|Bonus Courses=Materi Bonus|Settings=Pengaturan|Progress=Progres|Profile=Profil|Logout=Keluar|Log out=Keluar|Menu=Menu
Student Dashboard=Dasbor Murid|Teacher Dashboard=Dasbor Guru|Sign In=Masuk|Register=Daftar|Username=Nama pengguna|Password=Kata sandi|your username=nama penggunamu|your password=kata sandimu|Don't have an account?=Belum punya akun?|Back to Login=Kembali ke halaman masuk
Save=Simpan|Cancel=Batal|Delete=Hapus|Edit=Ubah|Add=Tambah|Close=Tutup|Open=Buka|Start=Mulai|Next=Lanjut|Back=Kembali|Search=Cari|Print=Cetak|Duplicate=Duplikat|Done=Selesai|Send=Kirim|Submit=Kumpulkan|Reset=Atur ulang|Copy=Salin|Upload=Unggah|Download=Unduh
Schedule a Class=Jadwalkan Kelas|Title=Judul|Date & Time=Tanggal & Waktu|Class Type=Jenis Kelas|Online=Daring|Offline=Tatap muka|Upcoming=Akan datang|Ended=Selesai|Attendance=Kehadiran|Attend=Hadir|Add Attendance Manually=Catat Kehadiran Manual|Select Student=Pilih Murid|Note (optional)=Catatan (opsional)|Add Attendance=Tambah Kehadiran|Select All=Pilih Semua
All=Semua|Unlocked=Terbuka|Locked=Terkunci|Game high scores=Skor tertinggi game|Word list=Daftar kata|Flashcards=Kartu hafalan|Games=Permainan|Not mastered only=Hanya yang belum hafal|Back to themes=Kembali ke tema|Back to dashboard=Kembali ke dasbor|Search in this theme=Cari di tema ini|Font size=Ukuran huruf|Normal=Normal|Mastered=Sudah hafal|New quiz=Kuis baru|New slides=Slide baru|No quizzes yet=Belum ada kuis|No slides yet=Belum ada slide
All Receipts=Semua Kwitansi|Receipt Details=Rincian Kwitansi|Total Amount=Total|← Back to themes=← Kembali ke tema|← Back to dashboard=← Kembali ke dasbor|Schedule and manage your class sessions=Jadwalkan dan kelola sesi kelasmu|Upcoming sessions scheduled by your teacher=Sesi mendatang yang dijadwalkan gurumu|Receipts=Kwitansi|PAID=LUNAS|UNPAID=BELUM BAYAR|Paid=Lunas|Unpaid=Belum bayar|Record upfront payment=Catat bayar di muka|Announce to students=Umumkan ke murid|Preview badges=Lihat lencana|Joined=Bergabung|Sessions=Sesi|Billing=Tagihan|Actions=Aksi|No students yet=Belum ada murid|This Cycle=Siklus ini|Total Sessions=Total sesi|Language=Bahasa|Theme=Tema
Monday=Senin|Tuesday=Selasa|Wednesday=Rabu|Thursday=Kamis|Friday=Jumat|Saturday=Sabtu|Sunday=Minggu|January=Januari|February=Februari|March=Maret|May=Mei|June=Juni|July=Juli|August=Agustus|October=Oktober|December=Desember"""
ID = dict(p.split("=", 1) for p in _PAIRS.replace("\n", "|").split("|"))

ID.update(dict(l.split("=", 1) for l in """No upcoming classes=Belum ada kelas mendatang
Your teacher hasn't scheduled any classes yet. Check back soon.=Gurumu belum menjadwalkan kelas. Cek lagi nanti.
Your name=Namamu
Current password=Kata sandi saat ini
Repeat new password=Ulangi kata sandi baru
Quizzes from your teacher=Kuis dari gurumu
Pick a quiz and answer the questions. You see your score right away.=Pilih kuis dan jawab soalnya. Nilaimu langsung terlihat.
When your teacher gives you a quiz, it will show up here.=Kuis dari gurumu akan muncul di sini.
Extra study material for your Mandarin class. Your teacher unlocks the levels for you.=Materi tambahan untuk kelas Mandarinmu. Gurumu yang membuka levelnya.
Locked, ask your teacher=Terkunci, minta ke gurumu
Memory=Memori
Speed=Cepat
Ladder=Tangga
Match=Cocokkan
Fill=Isi
Riddle=Teka-teki
Race=Balapan
Story=Cerita
No score yet. Be the first!=Belum ada skor. Jadilah yang pertama!
Open the flashcard page and practise all 300 words.=Buka kartu hafalan dan latih semua 300 kata.
Draw the lines · Fill the blank · Riddle · Memory · Speed · Ladder=Tarik garis · Isi titik-titik · Teka-teki · Memori · Cepat · Tangga
Speaking · Taiwan=Percakapan · Taiwan
5 real-life situations with a Taiwan accent: dialogues, audio, Taiwan vs Beijing words.=5 situasi nyata beraksen Taiwan: dialog, audio, dan beda kata Taiwan vs Beijing.
Family=Keluarga
Transport=Transportasi
Question & pointing words=Kata tanya & kata tunjuk
Your “mastered” marks are saved in this browser.=Tanda “sudah hafal” tersimpan di browser ini.
Search a word: 爱, ài, or a meaning=Cari kata: 爱, ài, atau artinya
← Bonus Courses=← Materi Bonus
← Back to HSK 1=← Kembali ke HSK 1
Back to HSK 1=Kembali ke HSK 1
🃏 Flashcards=🃏 Kartu hafalan
Hanzi → Meaning=Hanzi → Arti
Meaning → Hanzi=Arti → Hanzi
Tap to flip=Ketuk untuk membalik
Not yet=Belum
previous / next card ·=kartu sebelumnya / berikutnya ·
Space=Spasi
HSK 1 Games=Permainan HSK 1
Play with the words of this level. A great score plays your badge's celebration.=Main dengan kata-kata level ini. Skor tinggi memunculkan perayaan lencanamu.
Words to play with=Kata yang dimainkan
Only words I have not mastered=Hanya kata yang belum aku hafal
Sound=Suara
Pick your game=Pilih permainan
Not played yet=Belum dimainkan
Easy · Normal · Hard=Mudah · Sedang · Sulit
Racing=Balapan
Relaxed=Santai
Draw the lines=Tarik garis
Fill the blank=Isi titik-titik
Riddles=Teka-teki
🏆 Leaderboard=🏆 Papan skor
Nobody has played this one yet. Be the first!=Belum ada yang memainkan ini. Jadilah yang pertama!""".split("\n")))
