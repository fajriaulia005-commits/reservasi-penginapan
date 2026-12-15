from datetime import date
from models.kamar import kamar_dari_dict
from models.tamu import Tamu
from models.reservasi import Reservasi


class ReservasiService:
    """Mengatur proses bisnis dan menghubungkan model dengan JSON."""

    def __init__(self, penyimpanan):
        self.penyimpanan = penyimpanan

    def daftar_kamar(self):
        return [
            kamar_dari_dict(item)
            for item in self.penyimpanan.baca("kamar")
        ]

    def daftar_tamu(self):
        return [
            Tamu(**item)
            for item in self.penyimpanan.baca("tamu")
        ]

    def riwayat_reservasi(self):
        return [
            Reservasi(**item)
            for item in self.penyimpanan.baca("reservasi")
        ]

    def tambah_tamu(self, nama, no_telepon):
        data = self.penyimpanan.baca("tamu")
        nomor_baru = len(data) + 1
        tamu = Tamu(f"TMU-{nomor_baru:03d}", nama, no_telepon)
        data.append(tamu.ke_dict())
        self.penyimpanan.simpan("tamu", data)
        return tamu

    def riwayat_tamu(self, id_tamu):
        return [r for r in self.riwayat_reservasi() if r.id_tamu == id_tamu]

    def _cari_kamar(self, nomor_kamar):
        kamar = next(
            (k for k in self.daftar_kamar() if k.nomor == nomor_kamar),
            None
        )
        if kamar is None:
            raise ValueError("Nomor kamar tidak ditemukan.")
        return kamar

    def _validasi_tanggal(self, tgl_masuk, tgl_keluar):
        try:
            masuk = date.fromisoformat(tgl_masuk)
            keluar = date.fromisoformat(tgl_keluar)
        except ValueError:
            raise ValueError("Tanggal harus menggunakan format YYYY-MM-DD.")

        if masuk < date.today():
            raise ValueError("Tanggal check-in tidak boleh sebelum hari ini.")
        if keluar <= masuk:
            raise ValueError("Tanggal check-out harus setelah check-in.")
        return masuk, keluar

    def _cek_bentrok(self, nomor_kamar, masuk, keluar):
        # Dua rentang tanggal bertabrakan jika awal rentang baru
        # sebelum akhir lama DAN akhir baru setelah awal lama.
        for lama in self.riwayat_reservasi():
            if lama.nomor_kamar == nomor_kamar and lama.status == "DIPESAN":
                awal_lama = date.fromisoformat(lama.tgl_checkin)
                akhir_lama = date.fromisoformat(lama.tgl_checkout)
                if masuk < akhir_lama and keluar > awal_lama:
                    raise ValueError(
                        "Kamar sudah dipesan pada rentang tanggal tersebut."
                    )

    def cek_ketersediaan(self, nomor_kamar, tgl_masuk, tgl_keluar):
        """Memeriksa kamar dan tanggal tanpa menyimpan apa pun.
        Mengembalikan estimasi total biaya bila valid dan tersedia."""
        kamar = self._cari_kamar(nomor_kamar)
        masuk, keluar = self._validasi_tanggal(tgl_masuk, tgl_keluar)
        self._cek_bentrok(nomor_kamar, masuk, keluar)
        return kamar.hitung_biaya((keluar - masuk).days)

    def buat_reservasi(self, id_tamu, nomor_kamar, tgl_masuk, tgl_keluar):
        if not any(t.id_tamu == id_tamu for t in self.daftar_tamu()):
            raise ValueError("ID tamu tidak ditemukan.")

        total = self.cek_ketersediaan(nomor_kamar, tgl_masuk, tgl_keluar)

        data = self.penyimpanan.baca("reservasi")
        id_baru = f"RSV-{len(data) + 1:03d}"
        reservasi = Reservasi(
            id_baru, id_tamu, nomor_kamar, tgl_masuk, tgl_keluar, total
        )
        data.append(reservasi.ke_dict())
        self.penyimpanan.simpan("reservasi", data)
        return reservasi

    def check_out(self, id_reservasi, metode):
        data = self.penyimpanan.baca("reservasi")
        for index, item in enumerate(data):
            if item["id_reservasi"] == id_reservasi:
                reservasi = Reservasi(**item)
                reservasi.selesaikan(metode)
                data[index] = reservasi.ke_dict()
                self.penyimpanan.simpan("reservasi", data)
                return reservasi
        raise ValueError("ID reservasi tidak ditemukan.")
