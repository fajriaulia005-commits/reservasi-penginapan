from getpass import getpass

from services.auth_service import AuthService
from services.reservasi_service import ReservasiService
from utils.penyimpanan import PenyimpananJSON


def buat_aplikasi():
    penyimpanan = PenyimpananJSON("data")
    service = ReservasiService(penyimpanan)
    auth = AuthService(penyimpanan, service)
    return service, auth


# ---------- Aksi menu ----------

def lihat_kamar(service, akun):
    for kamar in service.daftar_kamar():
        print(f"{kamar.nomor} | {kamar.tipe} | Rp{kamar.tarif:,}/malam")


def cek_ketersediaan(service, akun):
    nomor = input("Nomor kamar: ").strip()
    masuk = input("Tanggal check-in (YYYY-MM-DD): ").strip()
    keluar = input("Tanggal check-out (YYYY-MM-DD): ").strip()
    total = service.cek_ketersediaan(nomor, masuk, keluar)
    print(f"Kamar {nomor} tersedia. Estimasi total biaya: Rp{total:,}")


def tambah_tamu(service, akun):
    nama = input("Nama tamu: ").strip()
    telepon = input("Nomor telepon: ").strip()
    tamu = service.tambah_tamu(nama, telepon)
    print(f"Tamu berhasil ditambahkan. ID: {tamu.id_tamu}")


def booking(service, akun):
    if akun.id_tamu:
        id_tamu = akun.id_tamu  # pengguna memesan untuk dirinya sendiri
    else:
        print("\nDaftar tamu:")
        for tamu in service.daftar_tamu():
            print(f"{tamu.id_tamu} - {tamu.nama}")
        id_tamu = input("ID tamu: ").strip()

    print("\nDaftar kamar:")
    for kamar in service.daftar_kamar():
        print(f"{kamar.nomor} - {kamar.tipe} - Rp{kamar.tarif:,}")

    nomor = input("Nomor kamar: ").strip()
    masuk = input("Tanggal check-in (YYYY-MM-DD): ").strip()
    keluar = input("Tanggal check-out (YYYY-MM-DD): ").strip()
    reservasi = service.buat_reservasi(id_tamu, nomor, masuk, keluar)
    print(
        f"Reservasi berhasil: {reservasi.id_reservasi}. "
        f"Total biaya: Rp{reservasi.total_biaya:,}"
    )


def check_out(service, akun):
    id_reservasi = input("ID reservasi: ").strip()
    metode = input("Metode pembayaran (TUNAI/TRANSFER/KARTU): ").strip()
    reservasi = service.check_out(id_reservasi, metode)
    print(
        f"Check-out berhasil. Total Rp{reservasi.total_biaya:,}; "
        f"metode: {reservasi.metode_pembayaran}"
    )


def riwayat(service, akun):
    if akun.boleh("riwayat_semua"):
        daftar = service.riwayat_reservasi()
    else:
        daftar = service.riwayat_tamu(akun.id_tamu)

    if not daftar:
        print("Belum ada reservasi.")
    for item in daftar:
        print(
            f"{item.id_reservasi} | Tamu: {item.id_tamu} | "
            f"Kamar: {item.nomor_kamar} | "
            f"{item.tgl_checkin} s.d. {item.tgl_checkout} | "
            f"Rp{item.total_biaya:,} | {item.status}"
        )


# (kunci hak, label menu, fungsi)
SEMUA_MENU = [
    ("lihat_kamar", "Lihat daftar kamar", lihat_kamar),
    ("cek_ketersediaan", "Cek ketersediaan kamar", cek_ketersediaan),
    ("tambah_tamu", "Tambah data tamu", tambah_tamu),
    ("booking", "Buat reservasi (booking)", booking),
    ("check_out", "Check-out dan pembayaran", check_out),
    ("riwayat_semua", "Lihat semua reservasi", riwayat),
    ("riwayat_sendiri", "Lihat reservasi saya", riwayat),
]


def menu_untuk(akun):
    """Hanya menu yang diizinkan untuk peran akun tersebut."""
    return [m for m in SEMUA_MENU if akun.boleh(m[0])]


def sesi(service, akun):
    menu = menu_untuk(akun)
    while True:
        print(f"\n=== MENU {akun.peran} - {akun.nama} ===")
        for nomor, (_, label, _) in enumerate(menu, start=1):
            print(f"{nomor}. {label}")
        print("0. Logout")
        pilihan = input("Pilih menu: ").strip()

        if pilihan == "0":
            print("Anda telah logout.")
            return
        if not (pilihan.isdigit() and 1 <= int(pilihan) <= len(menu)):
            print("Pilihan menu tidak tersedia.")
            continue

        kunci, _, aksi = menu[int(pilihan) - 1]
        try:
            akun.pastikan(kunci)
            aksi(service, akun)
        except (ValueError, KeyError) as error:
            print(f"Terjadi kesalahan: {error}")


# ---------- Menu awal ----------

def main():
    service, auth = buat_aplikasi()

    while True:
        print("\n=== SISTEM RESERVASI PENGINAPAN ===")
        print("1. Login")
        print("2. Daftar sebagai pengguna")
        print("0. Keluar")
        pilihan = input("Pilih menu: ").strip()

        try:
            if pilihan == "1":
                username = input("Username: ").strip()
                password = getpass("Password: ")
                akun = auth.login(username, password)
                print(f"Login berhasil. Selamat datang, {akun.nama}.")
                sesi(service, akun)

            elif pilihan == "2":
                nama = input("Nama lengkap: ").strip()
                telepon = input("Nomor telepon: ").strip()
                username = input("Username: ").strip()
                password = getpass("Password (min. 6 karakter): ")
                akun = auth.daftar_pengguna(nama, telepon, username, password)
                print(f"Pendaftaran berhasil. Silakan login sebagai {akun.username}.")

            elif pilihan == "0":
                print("Terima kasih. Program selesai.")
                break
            else:
                print("Pilihan menu tidak tersedia.")

        except (ValueError, KeyError) as error:
            print(f"Terjadi kesalahan: {error}")


if __name__ == "__main__":
    main()
