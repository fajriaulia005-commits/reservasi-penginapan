# Sistem Reservasi Penginapan (Versi Sederhana)

Aplikasi Python berbasis terminal (CLI) dengan login dua peran (ADMIN dan PENGGUNA) untuk mengelola tamu, reservasi kamar Standar/Deluxe, dan check-out/pembayaran. Proyek Akhir PBO, Studi Kasus 6, Kelas R002 - Kelompok 6.

## Kebutuhan
- Python 3.10 atau lebih baru
- Tidak memerlukan library tambahan

## Menjalankan aplikasi
Buka terminal pada folder proyek, lalu jalankan:

```bash
python main.py
```

Pada Windows, jika perintah `python` tidak tersedia, gunakan:

```bash
py main.py
```

## Menjalankan pengujian

```bash
python -m unittest -v uji_skenario.py
```

Pengujian berjalan pada folder data sementara sehingga data contoh tidak berubah. Seluruh 43 tes lulus, terdiri dari 19 skenario positif dan 22 kondisi tidak valid atau pembatasan hak: `UjiReservasi` (6), `UjiReservasiLanjutan` (7), `UjiValidasi` (13), `UjiAkun` (7), dan `UjiAkunLanjutan` (10). Pengujian memanggil service dan model secara langsung; alur input terminal di `main.py` diuji manual lewat sesi program.

## Login dan peran
Saat pertama dijalankan, akun admin dibuat otomatis bila belum ada admin: username `admin`, password `admin123` (ganti untuk penggunaan nyata).
Pengguna baru mendaftar lewat menu awal "Daftar sebagai pengguna" dan hanya menghasilkan akun PENGGUNA. Setiap pendaftaran juga membuat satu data tamu baru yang terhubung ke akun itu.
Password disimpan sebagai hash PBKDF2-SHA256 dengan salt acak per akun di `data/akun.json`, bukan teks biasa.

| Menu | ADMIN | PENGGUNA |
|---|---|---|
| Lihat daftar kamar | ya | ya |
| Cek ketersediaan kamar (validasi tanggal dan bentrok) | ya | ya |
| Tambah data tamu | ya | tidak |
| Buat reservasi (booking) | untuk tamu mana pun | untuk dirinya sendiri |
| Check-out dan pembayaran | ya | tidak |
| Lihat reservasi | semua | milik sendiri |

## Fitur
1. Login dan pendaftaran pengguna.
2. Melihat kamar Standar dan Deluxe.
3. Mendaftarkan tamu (admin).
4. Cek ketersediaan kamar: memvalidasi tanggal dan bentrok, lalu menampilkan estimasi biaya tanpa menyimpan apa pun.
5. Membuat reservasi berdasarkan tanggal, dengan biaya dihitung sesuai jenis kamar dan jumlah malam.
6. Check-out dan pencatatan metode pembayaran (admin).
7. Melihat riwayat reservasi.

## Aturan bisnis
- Check-in tidak boleh sebelum hari ini; check-out harus setelah check-in (minimal 1 malam). Format tanggal `YYYY-MM-DD`.
- ID tamu dan nomor kamar yang dipakai harus sudah terdaftar.
- Satu kamar tidak boleh memiliki dua reservasi berstatus DIPESAN dengan tanggal yang beririsan. Hari check-out boleh dipakai untuk check-in berikutnya.
- Tarif kamar Standar = tarif dasar x jumlah malam.
- Tarif kamar Deluxe = (tarif dasar + Rp50.000 sarapan) x jumlah malam.
- Nama tidak boleh kosong (tamu maupun akun), dan nomor telepon hanya boleh berisi angka.
- Username minimal 3 karakter (huruf, angka, atau garis bawah) dan unik tanpa membedakan huruf besar-kecil. Password minimal 6 karakter.
- Check-out hanya untuk reservasi berstatus DIPESAN, dengan metode pembayaran TUNAI, TRANSFER, atau KARTU. Setelah itu status menjadi SELESAI.
- ID dibuat otomatis: `TMU-001` (tamu), `RSV-001` (reservasi), `AKN-001` (akun), dan seterusnya.

## Penyimpanan
Data disimpan permanen dalam empat file JSON pada folder `data/`, dan tetap tersedia setelah aplikasi ditutup dan dibuka kembali. Bila file belum ada, file dibuat dengan isi `[]`.

| File | Isi |
|---|---|
| `kamar.json` | nomor, tipe (Standar/Deluxe), tarif. Diisi lewat file, bukan menu. |
| `tamu.json` | id_tamu, nama, no_telepon |
| `reservasi.json` | id_reservasi, id_tamu, nomor_kamar, tgl_checkin, tgl_checkout, total_biaya, status, metode_pembayaran |
| `akun.json` | id_akun, nama, username, peran, id_tamu, salt, hash_sandi (dibuat otomatis saat pertama dijalankan) |

Keterkaitan data dinyatakan lewat ID: `reservasi.id_tamu` ke `tamu.id_tamu`, `reservasi.nomor_kamar` ke `kamar.nomor`, dan `akun.id_tamu` ke `tamu.id_tamu` (hanya akun PENGGUNA; pada ADMIN nilainya kosong).

## Struktur folder
- `models/`: Kamar (abstract), KamarStandar, KamarDeluxe, Tamu, Reservasi, serta Akun (abstract), AkunAdmin, AkunPengguna.
- `services/`: `reservasi_service.py` (proses bisnis reservasi) dan `auth_service.py` (pendaftaran dan login).
- `utils/`: `penyimpanan.py` (PenyimpananJSON, satu-satunya tempat membaca dan menulis JSON).
- `data/`: file JSON data.
- `main.py`: menu terminal, login, dan titik awal aplikasi.
- `uji_skenario.py`: pengujian otomatis (unittest).

## Penerapan OOP
- Encapsulation: atribut berawalan `_` diakses lewat property; status reservasi hanya berubah lewat `selesaikan()`; password hanya diperiksa lewat `cocok()`.
- Abstraction: `Kamar` dan `Akun` adalah abstract class (`tipe`, `hitung_biaya()`, `peran`, `hak` ditandai `@abstractmethod`).
- Inheritance: `KamarStandar` dan `KamarDeluxe` mewarisi `Kamar`; `AkunAdmin` dan `AkunPengguna` mewarisi `Akun`.
- Polymorphism: `hitung_biaya()` menghasilkan biaya berbeda menurut jenis kamar, dan `akun.boleh(aksi)` menghasilkan menu berbeda menurut peran.
- Dependency injection: `ReservasiService` dan `AuthService` menerima `PenyimpananJSON` lewat konstruktor; objeknya dirakit di `buat_aplikasi()` pada `main.py`.

## Class Diagram (Mermaid)
Versi lengkap dengan notasi UML ada pada Gambar 2.1 di laporan (Bab II, 2.2). Diagram berikut adalah ringkasannya dan dapat dirender langsung oleh GitHub atau editor yang mendukung Mermaid.

```mermaid
classDiagram
    class Kamar {
        <<abstract>>
        -nomor
        -tarif
        +tipe*
        +hitung_biaya(jumlah_malam)*
    }
    class KamarStandar {
        +hitung_biaya(jumlah_malam)
    }
    class KamarDeluxe {
        +hitung_biaya(jumlah_malam)
    }
    class Tamu {
        -id_tamu
        -nama
        -no_telepon
    }
    class Reservasi {
        -id_reservasi
        -id_tamu
        -nomor_kamar
        -total_biaya
        -status
        -metode_pembayaran
        +selesaikan(metode)
    }
    class Akun {
        <<abstract>>
        -id_akun
        -nama
        -username
        -id_tamu
        +peran*
        +hak*
        +boleh(aksi)
        +pastikan(aksi)
        +cocok(password)
        +baru(...)$
    }
    class AkunAdmin {
        +peran
        +hak
    }
    class AkunPengguna {
        +peran
        +hak
    }
    class ReservasiService {
        +tambah_tamu()
        +cek_ketersediaan()
        +buat_reservasi()
        +check_out()
        +riwayat_reservasi()
        +riwayat_tamu()
    }
    class AuthService {
        +daftar_pengguna()
        +login()
    }
    class PenyimpananJSON {
        +baca(jenis)
        +simpan(jenis, data)
    }
    Kamar <|-- KamarStandar
    Kamar <|-- KamarDeluxe
    Akun <|-- AkunAdmin
    Akun <|-- AkunPengguna
    ReservasiService --> PenyimpananJSON : penyimpanan
    AuthService --> PenyimpananJSON : penyimpanan
    AuthService --> ReservasiService : reservasi_service
    AuthService ..> Akun : create
    ReservasiService ..> Tamu : create
    ReservasiService ..> Kamar : create
    ReservasiService ..> Reservasi : create
    Reservasi --> Tamu : id_tamu
    Reservasi --> Kamar : nomor_kamar
    AkunPengguna --> Tamu : id_tamu
```

Catatan: bila kode berubah, diagram ini perlu disesuaikan kembali.

## Batasan
- Berbasis CLI, tanpa GUI dan tanpa antarmuka web; penyimpanan berupa file JSON lokal, bukan basis data.
- Hanya dua jenis kamar; kamar baru ditambah dengan mengedit `kamar.json`.
- Status reservasi hanya DIPESAN dan SELESAI; belum ada check-in terpisah, pembatalan, atau perubahan jadwal. Check-out tidak memeriksa tanggal.
- Login sederhana: akun admin awal memakai password bawaan yang tidak dapat diubah lewat menu; belum ada ubah password, batas percobaan login, penambahan admin lewat menu, atau penghapusan akun.
- ID dibuat dari jumlah data (`len(data) + 1`), aman selama belum ada fitur hapus.
- Tidak ada penguncian file: dua program yang berjalan bersamaan pada folder data yang sama dapat saling menimpa data.
- Angka rupiah ditampilkan dengan pemisah koma (misalnya Rp900,000).
