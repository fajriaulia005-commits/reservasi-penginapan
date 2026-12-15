import hashlib
import hmac
import os
from abc import ABC, abstractmethod


class Akun(ABC):
    """Class abstrak akun login. Hak akses ditentukan oleh subclass."""

    ITERASI = 100_000

    def __init__(self, id_akun, nama, username, salt, hash_sandi, id_tamu=""):
        nama = str(nama).strip()
        if not nama:
            raise ValueError("Nama tidak boleh kosong.")

        self._id_akun = str(id_akun)
        self._nama = nama
        self._username = str(username).strip().lower()
        self._salt = str(salt)
        self._hash_sandi = str(hash_sandi)
        self._id_tamu = str(id_tamu)

    @property
    def id_akun(self):
        return self._id_akun

    @property
    def nama(self):
        return self._nama

    @property
    def username(self):
        return self._username

    @property
    def id_tamu(self):
        return self._id_tamu

    @property
    @abstractmethod
    def peran(self):
        pass

    @property
    @abstractmethod
    def hak(self):
        pass

    def boleh(self, aksi):
        return aksi in self.hak

    def pastikan(self, aksi):
        if not self.boleh(aksi):
            raise ValueError("Anda tidak memiliki hak untuk menu ini.")

    @staticmethod
    def hitung_hash(password, salt):
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"),
            bytes.fromhex(salt), Akun.ITERASI
        ).hex()

    def cocok(self, password):
        return hmac.compare_digest(
            self._hash_sandi, self.hitung_hash(password, self._salt)
        )

    @staticmethod
    def periksa_kredensial(username, password):
        username = str(username).strip().lower()
        if len(username) < 3 or not username.replace("_", "").isalnum():
            raise ValueError(
                "Username minimal 3 karakter (huruf, angka, atau garis bawah)."
            )
        if len(password) < 6:
            raise ValueError("Password minimal 6 karakter.")
        return username

    @classmethod
    def baru(cls, id_akun, nama, username, password, id_tamu=""):
        username = cls.periksa_kredensial(username, password)
        salt = os.urandom(16).hex()
        return cls(
            id_akun, nama, username, salt,
            cls.hitung_hash(password, salt), id_tamu
        )

    def ke_dict(self):
        return {
            "id_akun": self.id_akun,
            "nama": self.nama,
            "username": self.username,
            "peran": self.peran,
            "id_tamu": self.id_tamu,
            "salt": self._salt,
            "hash_sandi": self._hash_sandi
        }


class AkunAdmin(Akun):
    @property
    def peran(self):
        return "ADMIN"

    @property
    def hak(self):
        return frozenset({
            "lihat_kamar", "cek_ketersediaan", "tambah_tamu",
            "booking", "check_out", "riwayat_semua"
        })


class AkunPengguna(Akun):
    @property
    def peran(self):
        return "PENGGUNA"

    @property
    def hak(self):
        return frozenset({
            "lihat_kamar", "cek_ketersediaan",
            "booking", "riwayat_sendiri"
        })


def akun_dari_dict(data):
    """Membentuk objek akun dari data JSON."""
    kelas = {"ADMIN": AkunAdmin, "PENGGUNA": AkunPengguna}.get(data["peran"])
    if kelas is None:
        raise ValueError(f"Peran tidak dikenal: {data['peran']}")
    return kelas(
        data["id_akun"], data["nama"], data["username"],
        data["salt"], data["hash_sandi"], data.get("id_tamu", "")
    )
