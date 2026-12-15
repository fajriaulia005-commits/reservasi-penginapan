from models.akun import Akun, AkunAdmin, AkunPengguna, akun_dari_dict


class AuthService:
    """Mengatur pendaftaran pengguna dan login."""

    ADMIN_AWAL = ("admin", "admin123")

    def __init__(self, penyimpanan, reservasi_service):
        self.penyimpanan = penyimpanan
        self.reservasi_service = reservasi_service
        self._pastikan_admin_awal()

    def daftar_akun(self):
        return [akun_dari_dict(item) for item in self.penyimpanan.baca("akun")]

    def _id_baru(self, data):
        return f"AKN-{len(data) + 1:03d}"

    def _pastikan_admin_awal(self):
        data = self.penyimpanan.baca("akun")
        if any(item["peran"] == "ADMIN" for item in data):
            return
        username, password = self.ADMIN_AWAL
        admin = AkunAdmin.baru(
            self._id_baru(data), "Administrator", username, password
        )
        data.append(admin.ke_dict())
        self.penyimpanan.simpan("akun", data)

    def daftar_pengguna(self, nama, no_telepon, username, password):
        username = Akun.periksa_kredensial(username, password)
        if any(a.username == username for a in self.daftar_akun()):
            raise ValueError("Username sudah dipakai.")

        # Nama dan telepon divalidasi oleh Tamu sebelum ada yang disimpan.
        tamu = self.reservasi_service.tambah_tamu(nama, no_telepon)

        data = self.penyimpanan.baca("akun")
        akun = AkunPengguna.baru(
            self._id_baru(data), nama, username, password, tamu.id_tamu
        )
        data.append(akun.ke_dict())
        self.penyimpanan.simpan("akun", data)
        return akun

    def login(self, username, password):
        username = username.strip().lower()
        for akun in self.daftar_akun():
            if akun.username == username and akun.cocok(password):
                return akun
        raise ValueError("Username atau password salah.")
