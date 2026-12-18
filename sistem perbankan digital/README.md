# Bankaselole — Sistem Perbankan Digital

Aplikasi web Flask berbahasa Indonesia untuk dua peran:

- **Admin/staff:** ringkasan nasabah, rekening aktif, total saldo, transaksi terbaru, dan pinjaman.
- **Pengelolaan admin:** tambah nasabah, buka rekening, tinjau pendaftaran dan catatan verifikasi dokumen, suspend/blokir rekening, ubah kontak setelah verifikasi, dan reset kata sandi dengan sandi sementara.
- **Audit log:** catat login, transfer, perubahan data/rekening, pemeriksaan dokumen, keputusan pendaftaran, dan reset akses.
- **Nasabah:** saldo dan rekening sendiri, riwayat transaksi, informasi pinjaman, serta transfer antar rekening aktif.
- **Pendaftaran nasabah:** menyimpan permohonan tertunda. Admin harus menandai KTP dan seluruh dokumen yang dicatat sebagai valid sebelum mengaktifkan akun dan membuka rekening reguler.

Transfer hanya dapat dilakukan dari rekening milik nasabah yang sedang masuk. Saldo minimum diperiksa dan saldo, transaksi, transfer, serta mutasi dicatat dalam satu transaksi MySQL. Aplikasi menggunakan query berparameter, pembatasan peran, session cookie, dan perlindungan CSRF.

Rekening yang dibuka admin dimulai dengan saldo Rp0. Saldo awal Rp50.000 pada pendaftaran online yang disetujui adalah nilai demo yang dicatat di database, bukan setoran atau bukti dana nyata.

Pendaftaran publik hanya mencatat jenis dokumen yang akan diperiksa; **file KTP/dokumen tidak diunggah atau disimpan**. Admin harus memeriksa dokumen asli secara terpisah. Audit log tidak mencatat kata sandi atau nilai field kontak; catatan verifikasi yang ditulis admin tetap disimpan, jadi jangan masukkan NIK, nomor rekening lengkap, atau detail sensitif ke catatan tersebut. Audit log aplikasi ini membantu penelusuran, tetapi bukan penyimpanan audit yang tahan manipulasi dan bukan pengganti kontrol dual-approval.

## Struktur kode Python

Kode aplikasi dipisah ke folder `banking/` supaya bagian yang dipelajari atau diubah lebih mudah ditemukan:

- `app.py` — titik masuk aplikasi; membuat Flask app dan menjalankan server lokal.
- `banking/__init__.py` — menyusun aplikasi: mengaktifkan CSRF, mendaftarkan halaman dan perintah CLI.
- `banking/config.py` — pengaturan session dan variabel lingkungan.
- `banking/database.py` — koneksi MySQL dan fungsi query bersama.
- `banking/audit.py` — pencatatan aksi ke audit log.
- `banking/auth.py` — login, logout, pengarahan beranda, dan pembatasan akses berdasar peran.
- `banking/admin.py` — data dan halaman dashboard admin.
- `banking/customers.py` — dashboard nasabah dan proses transfer.
- `banking/formatting.py` — format Rupiah/tanggal untuk halaman HTML.
- `banking/commands.py` — perintah terminal untuk mengganti password akun.
- `templates/` dan `static/` — halaman HTML dan CSS.

Untuk menjalankan dan mengatur password, perintah tetap sama seperti di bawah: `flask --app app ...`.

## 1. Siapkan database

1. Jalankan MySQL 8.x.
2. Buat database bernama `sistem_perbankan_digital`.
3. Import `sistem_perbankan_digital.sql` ke database tersebut melalui phpMyAdmin atau MySQL.

Jika database sudah ada, jalankan `admin_features_migration.sql` **satu kali** pada database `sistem_perbankan_digital` untuk menambahkan status verifikasi, catatan dokumen, dan audit log. Jangan jalankan ulang migration ini; kolom yang ditambahkan tidak menggunakan `IF NOT EXISTS`.

Untuk database lama yang belum mempunyai index unik, pastikan index NIK, email, dan nomor rekening tersedia. Jalankan perintah berikut hanya jika index dengan nama tersebut belum ada:

```sql
ALTER TABLE nasabah
  ADD UNIQUE KEY uq_nasabah_nik (nik),
  ADD UNIQUE KEY uq_nasabah_email (email);

ALTER TABLE rekening
  ADD UNIQUE KEY uq_rekening_nomer (nomer_rekening);
```

Jalankan perintah tersebut hanya jika index dengan nama-nama itu belum ada. Dump SQL yang baru sudah menyertakan index tersebut.

Dump SQL ini sudah berisi data contoh, termasuk akun `staff` dan `andi`. Password awal tidak disediakan di dokumentasi; atur password sendiri menggunakan perintah reset di bawah.

## 2. Pasang dan jalankan aplikasi

Di PowerShell pada folder proyek:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DB_HOST = "localhost"
$env:DB_PORT = "3306"
$env:DB_USER = "root"
$env:DB_PASSWORD = "password-MySQL-Anda"
$env:DB_NAME = "sistem_perbankan_digital"
$env:SECRET_KEY = "ganti-dengan-kunci-rahasia-panjang"
```

Jika PowerShell menolak aktivasi virtual environment, jalankan perintah `pip` menggunakan `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` lalu jalankan Flask memakai `.\.venv\Scripts\python.exe -m flask`.

Atur password untuk akun yang ada. Perintah ini meminta password secara tersembunyi dan memverifikasi ulang:

```powershell
flask --app app reset-password
```

Masukkan `staff` untuk akun administrator atau `andi` untuk akun contoh nasabah. Untuk akun nasabah lain, gunakan username yang ada pada tabel `akun_login`.

Jalankan server pengembangan:

```powershell
flask --app app run --debug
```

Buka `http://127.0.0.1:5000`. Matikan mode debug untuk penggunaan selain lokal. Untuk deployment, gunakan server WSGI, HTTPS, `SECRET_KEY` permanen yang kuat, dan `COOKIE_SECURE=1`.

Di menu **Pengelolaan**, admin dapat meninjau permohonan. Setiap dokumen yang dicatat harus ditandai valid sebelum pendaftaran disetujui. Pendaftaran yang disetujui membuka rekening reguler demo dengan saldo tercatat Rp50.000. Nasabah yang dibuat admin mendapat kata sandi sementara yang wajib diganti saat login pertama. Reset akses menampilkan kata sandi sementara acak satu kali; sampaikan hanya melalui kanal yang sudah diverifikasi.

## Konfigurasi database

Variabel lingkungan: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`. Nilai default memakai MySQL lokal dan database `sistem_perbankan_digital`. `SECRET_KEY` harus disetel ke nilai rahasia yang stabil agar session tetap berlaku setelah aplikasi dimulai ulang.

## Catatan

Proyek ini merupakan fondasi/demo aplikasi, bukan sistem siap produksi. Sebelum digunakan untuk layanan keuangan sungguhan, diperlukan audit keamanan independen, logging dan rekonsiliasi, pembatasan percobaan login, prosedur otorisasi transaksi, backup, serta infrastruktur dan pemantauan yang sesuai.
