"""Pengujian: skenario reservasi (UjiReservasi) dan akun/peran (UjiAkun)."""

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from utils.penyimpanan import PenyimpananJSON
from services.reservasi_service import ReservasiService
from services.auth_service import AuthService
from models.akun import Akun, AkunAdmin, AkunPengguna, akun_dari_dict
from models.kamar import Kamar, KamarStandar, KamarDeluxe, kamar_dari_dict
from main import menu_untuk


def tgl(hari):
    """Tanggal relatif dari hari ini agar pengujian tidak kedaluwarsa."""
    return (date.today() + timedelta(days=hari)).isoformat()


class UjiReservasi(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = PenyimpananJSON(self.folder.name)
        # Data kamar awal untuk pengujian terisolasi.
        self.store.simpan("kamar", [
            {"nomor": "101", "tipe": "Standar", "tarif": 250000},
            {"nomor": "201", "tipe": "Deluxe", "tarif": 400000}
        ])
        self.service = ReservasiService(self.store)

    def tearDown(self):
        self.folder.cleanup()

    def siapkan_tamu_dan_reservasi(self):
        tamu = self.service.tambah_tamu("Budi", "081234567890")
        reservasi = self.service.buat_reservasi(
            tamu.id_tamu, "101", tgl(10), tgl(12)
        )
        return tamu, reservasi

    def test_1_tambah_tamu(self):
        tamu = self.service.tambah_tamu("Budi", "081234567890")
        self.assertEqual(tamu.nama, "Budi")
        self.assertEqual(len(self.store.baca("tamu")), 1)

    def test_2_reservasi_kamar_standar(self):
        tamu = self.service.tambah_tamu("Budi", "081234567890")
        reservasi = self.service.buat_reservasi(
            tamu.id_tamu, "101", tgl(10), tgl(12)
        )
        self.assertEqual(reservasi.total_biaya, 500000)
        self.assertEqual(reservasi.status, "DIPESAN")

    def test_3_reservasi_kamar_deluxe(self):
        tamu = self.service.tambah_tamu("Siti", "081234567891")
        reservasi = self.service.buat_reservasi(
            tamu.id_tamu, "201", tgl(10), tgl(12)
        )
        self.assertEqual(reservasi.total_biaya, 900000)

    def test_4_check_out_dan_pembayaran(self):
        _, reservasi = self.siapkan_tamu_dan_reservasi()
        selesai = self.service.check_out(reservasi.id_reservasi, "TUNAI")
        self.assertEqual(selesai.status, "SELESAI")
        self.assertEqual(selesai.metode_pembayaran, "TUNAI")

    def test_5_data_tetap_tersimpan_setelah_service_dibuat_ulang(self):
        tamu, reservasi = self.siapkan_tamu_dan_reservasi()
        service_baru = ReservasiService(PenyimpananJSON(self.folder.name))
        self.assertEqual(service_baru.daftar_tamu()[0].nama, "Budi")
        self.assertEqual(
            service_baru.riwayat_reservasi()[0].id_reservasi,
            reservasi.id_reservasi
        )

    def test_input_tidak_valid_ditolak(self):
        with self.assertRaises(ValueError):
            self.service.tambah_tamu(" ", "08AB")


class UjiAkun(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = PenyimpananJSON(self.folder.name)
        self.store.simpan("kamar", [
            {"nomor": "101", "tipe": "Standar", "tarif": 250000}
        ])
        self.service = ReservasiService(self.store)
        self.auth = AuthService(self.store, self.service)

    def tearDown(self):
        self.folder.cleanup()

    def test_admin_awal_dibuat_dan_bisa_login(self):
        akun = self.auth.login("admin", "admin123")
        self.assertIsInstance(akun, AkunAdmin)

    def test_daftar_pengguna_lalu_login(self):
        self.auth.daftar_pengguna("Budi", "081234567890", "budi", "rahasia1")
        akun = self.auth.login("budi", "rahasia1")
        self.assertIsInstance(akun, AkunPengguna)
        self.assertEqual(akun.id_tamu, "TMU-001")

    def test_login_salah_ditolak(self):
        self.auth.daftar_pengguna("Budi", "081234567890", "budi", "rahasia1")
        with self.assertRaises(ValueError):
            self.auth.login("budi", "salah")

    def test_nama_kosong_ditolak_saat_daftar(self):
        with self.assertRaises(ValueError):
            self.auth.daftar_pengguna("   ", "081234567890", "kosong", "rahasia1")
        self.assertEqual(len(self.store.baca("tamu")), 0)
        self.assertEqual(len(self.store.baca("akun")), 1)  # hanya admin

    def test_hak_akses_per_peran(self):
        admin = self.auth.login("admin", "admin123")
        self.auth.daftar_pengguna("Budi", "081234567890", "budi", "rahasia1")
        pengguna = self.auth.login("budi", "rahasia1")
        self.assertTrue(admin.boleh("check_out"))
        self.assertFalse(pengguna.boleh("check_out"))
        self.assertTrue(pengguna.boleh("booking"))
        with self.assertRaises(ValueError):
            pengguna.pastikan("check_out")

    def test_cek_ketersediaan_dan_bentrok(self):
        self.auth.daftar_pengguna("Budi", "081234567890", "budi", "rahasia1")
        self.assertEqual(self.service.cek_ketersediaan("101", tgl(10), tgl(12)), 500000)
        self.service.buat_reservasi("TMU-001", "101", tgl(10), tgl(12))
        with self.assertRaises(ValueError):
            self.service.cek_ketersediaan("101", tgl(11), tgl(13))
        # hari check-out boleh dipakai check-in berikutnya
        self.assertEqual(self.service.cek_ketersediaan("101", tgl(12), tgl(13)), 250000)

    def test_akun_tetap_tersimpan_setelah_dibuka_ulang(self):
        self.auth.daftar_pengguna("Budi", "081234567890", "budi", "rahasia1")
        auth_baru = AuthService(PenyimpananJSON(self.folder.name), self.service)
        self.assertEqual(auth_baru.login("budi", "rahasia1").nama, "Budi")


class DasarUji(unittest.TestCase):
    """Menyiapkan folder data sementara berisi dua kamar."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = PenyimpananJSON(self.folder.name)
        self.store.simpan("kamar", [
            {"nomor": "101", "tipe": "Standar", "tarif": 250000},
            {"nomor": "201", "tipe": "Deluxe", "tarif": 400000}
        ])
        self.service = ReservasiService(self.store)
        self.auth = AuthService(self.store, self.service)

    def tearDown(self):
        self.folder.cleanup()


class UjiReservasiLanjutan(DasarUji):
    """Skenario positif tambahan pada proses reservasi."""

    def test_cek_ketersediaan_tidak_menyimpan_data(self):
        self.service.cek_ketersediaan("201", tgl(10), tgl(13))
        self.assertEqual(self.store.baca("reservasi"), [])

    def test_biaya_deluxe_tiga_malam(self):
        total = self.service.cek_ketersediaan("201", tgl(10), tgl(13))
        self.assertEqual(total, 1350000)  # (400000 + 50000) x 3

    def test_kamar_berbeda_pada_tanggal_sama_tidak_bentrok(self):
        tamu = self.service.tambah_tamu("Budi", "081234567890")
        self.service.buat_reservasi(tamu.id_tamu, "101", tgl(10), tgl(12))
        reservasi = self.service.buat_reservasi(tamu.id_tamu, "201", tgl(10), tgl(12))
        self.assertEqual(reservasi.id_reservasi, "RSV-002")

    def test_id_otomatis_berurutan(self):
        t1 = self.service.tambah_tamu("Budi", "081234567890")
        t2 = self.service.tambah_tamu("Siti", "081234567891")
        r1 = self.service.buat_reservasi(t1.id_tamu, "101", tgl(10), tgl(12))
        r2 = self.service.buat_reservasi(t2.id_tamu, "201", tgl(10), tgl(12))
        self.assertEqual((t1.id_tamu, t2.id_tamu), ("TMU-001", "TMU-002"))
        self.assertEqual((r1.id_reservasi, r2.id_reservasi), ("RSV-001", "RSV-002"))

    def test_riwayat_tamu_hanya_milik_tamu_itu(self):
        t1 = self.service.tambah_tamu("Budi", "081234567890")
        t2 = self.service.tambah_tamu("Siti", "081234567891")
        self.service.buat_reservasi(t1.id_tamu, "101", tgl(10), tgl(12))
        self.service.buat_reservasi(t2.id_tamu, "201", tgl(10), tgl(12))
        self.assertEqual(len(self.service.riwayat_reservasi()), 2)
        milik_budi = self.service.riwayat_tamu(t1.id_tamu)
        self.assertEqual([r.id_tamu for r in milik_budi], [t1.id_tamu])

    def test_pemanggilan_sama_biaya_berbeda_menurut_jenis_kamar(self):
        standar, deluxe = KamarStandar("101", 250000), KamarDeluxe("201", 400000)
        self.assertEqual(standar.hitung_biaya(2), 500000)
        self.assertEqual(deluxe.hitung_biaya(2), 900000)

    def test_file_json_dibuat_otomatis_berisi_daftar_kosong(self):
        with tempfile.TemporaryDirectory() as baru:
            toko = PenyimpananJSON(baru + "/data_baru")
            for jenis in ("kamar", "tamu", "reservasi", "akun"):
                self.assertEqual(toko.baca(jenis), [])


class UjiValidasi(DasarUji):
    """Kondisi tidak valid: semua harus ditolak dengan ValueError."""

    def siapkan_reservasi(self):
        tamu = self.service.tambah_tamu("Budi", "081234567890")
        return tamu, self.service.buat_reservasi(tamu.id_tamu, "101", tgl(10), tgl(12))

    def test_telepon_berisi_huruf_ditolak(self):
        with self.assertRaisesRegex(ValueError, "hanya boleh berisi angka"):
            self.service.tambah_tamu("Budi", "08AB")

    def test_check_out_dua_kali_ditolak(self):
        _, reservasi = self.siapkan_reservasi()
        self.service.check_out(reservasi.id_reservasi, "TUNAI")
        with self.assertRaisesRegex(ValueError, "Hanya reservasi DIPESAN"):
            self.service.check_out(reservasi.id_reservasi, "TUNAI")

    def test_metode_pembayaran_tidak_valid_ditolak(self):
        _, reservasi = self.siapkan_reservasi()
        with self.assertRaisesRegex(ValueError, "TUNAI, TRANSFER, atau KARTU"):
            self.service.check_out(reservasi.id_reservasi, "BITCOIN")

    def test_check_out_id_reservasi_tidak_ada_ditolak(self):
        with self.assertRaisesRegex(ValueError, "ID reservasi tidak ditemukan"):
            self.service.check_out("RSV-999", "TUNAI")

    def test_reservasi_tamu_tidak_terdaftar_ditolak(self):
        with self.assertRaisesRegex(ValueError, "ID tamu tidak ditemukan"):
            self.service.buat_reservasi("TMU-999", "101", tgl(10), tgl(12))

    def test_reservasi_kamar_tidak_terdaftar_ditolak(self):
        tamu = self.service.tambah_tamu("Budi", "081234567890")
        with self.assertRaisesRegex(ValueError, "Nomor kamar tidak ditemukan"):
            self.service.buat_reservasi(tamu.id_tamu, "999", tgl(10), tgl(12))

    def test_reservasi_bentrok_ditolak(self):
        tamu, _ = self.siapkan_reservasi()
        with self.assertRaisesRegex(ValueError, "sudah dipesan"):
            self.service.buat_reservasi(tamu.id_tamu, "101", tgl(11), tgl(13))

    def test_checkout_sebelum_checkin_ditolak(self):
        with self.assertRaisesRegex(ValueError, "check-out harus setelah check-in"):
            self.service.cek_ketersediaan("101", tgl(5), tgl(3))

    def test_checkin_tanggal_lampau_ditolak(self):
        with self.assertRaisesRegex(ValueError, "tidak boleh sebelum hari ini"):
            self.service.cek_ketersediaan("101", tgl(-1), tgl(2))

    def test_format_tanggal_tidak_ada_di_kalender_ditolak(self):
        with self.assertRaisesRegex(ValueError, "format YYYY-MM-DD"):
            self.service.cek_ketersediaan("101", tgl(5), "2027-02-30")

    def test_tarif_kamar_nol_ditolak(self):
        with self.assertRaisesRegex(ValueError, "Tarif kamar"):
            KamarStandar("101", 0)

    def test_kamar_abstrak_tidak_dapat_dibuat(self):
        with self.assertRaises(TypeError):
            Kamar("101", 250000)

    def test_jenis_kamar_tidak_dikenal_ditolak(self):
        with self.assertRaisesRegex(ValueError, "Jenis kamar tidak dikenal"):
            kamar_dari_dict({"nomor": "301", "tipe": "Suite", "tarif": 900000})


class UjiAkunLanjutan(DasarUji):
    """Skenario tambahan untuk akun, login, dan peran."""

    def daftar(self, nama, username, telepon="081234567890"):
        return self.auth.daftar_pengguna(nama, telepon, username, "rahasia1")

    def test_login_tidak_membedakan_huruf_besar_kecil_pada_username(self):
        self.daftar("Budi", "Budi")
        self.assertEqual(self.auth.login("BUDI", "rahasia1").username, "budi")

    def test_username_ganda_ditolak(self):
        self.daftar("Budi", "budi")
        with self.assertRaisesRegex(ValueError, "Username sudah dipakai"):
            self.daftar("Budi Lain", "BUDI", "081234567891")
        self.assertEqual(len(self.store.baca("tamu")), 1)

    def test_password_terlalu_pendek_ditolak_dan_tidak_menyimpan_tamu(self):
        with self.assertRaisesRegex(ValueError, "Password minimal 6"):
            self.auth.daftar_pengguna("Budi", "081234567890", "budi", "abc")
        self.assertEqual(self.store.baca("tamu"), [])

    def test_username_terlalu_pendek_ditolak(self):
        with self.assertRaisesRegex(ValueError, "Username minimal 3"):
            self.auth.daftar_pengguna("Budi", "081234567890", "bu", "rahasia1")

    def test_nama_kosong_pada_akun_ditolak(self):
        with self.assertRaisesRegex(ValueError, "Nama tidak boleh kosong"):
            AkunPengguna.baru("AKN-009", "   ", "budi", "rahasia1", "TMU-001")

    def test_password_tidak_disimpan_sebagai_teks_biasa(self):
        self.daftar("Budi", "budi")
        isi = (Path(self.folder.name) / "akun.json").read_text(encoding="utf-8")
        self.assertNotIn("rahasia1", isi)
        self.assertNotIn("admin123", isi)

    def test_dua_pengguna_hanya_melihat_reservasi_sendiri(self):
        budi, siti = self.daftar("Budi", "budi"), self.daftar("Siti", "siti", "081234567891")
        self.service.buat_reservasi(budi.id_tamu, "101", tgl(10), tgl(12))
        self.service.buat_reservasi(siti.id_tamu, "201", tgl(10), tgl(12))
        self.assertEqual(len(self.service.riwayat_tamu(budi.id_tamu)), 1)
        self.assertEqual(len(self.service.riwayat_reservasi()), 2)  # dilihat admin

    def test_akun_admin_tidak_terhubung_ke_tamu(self):
        self.assertEqual(self.auth.login("admin", "admin123").id_tamu, "")

    def test_jumlah_menu_per_peran(self):
        self.daftar("Budi", "budi")
        admin = self.auth.login("admin", "admin123")
        pengguna = self.auth.login("budi", "rahasia1")
        label_admin = [m[1] for m in menu_untuk(admin)]
        label_pengguna = [m[1] for m in menu_untuk(pengguna)]
        self.assertEqual((len(label_admin), len(label_pengguna)), (6, 4))
        self.assertIn("Check-out dan pembayaran", label_admin)
        self.assertNotIn("Check-out dan pembayaran", label_pengguna)
        self.assertNotIn("Tambah data tamu", label_pengguna)

    def test_peran_tidak_dikenal_ditolak(self):
        with self.assertRaisesRegex(ValueError, "Peran tidak dikenal"):
            akun_dari_dict({"id_akun": "AKN-009", "nama": "X", "username": "xxx",
                            "peran": "TAMU", "salt": "00", "hash_sandi": "00"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
