import hashlib
import json
import os
import secrets


class Pengguna:
    """Mewakili akun pengguna aplikasi."""

    ROLE_VALID = ("admin", "kasir")

    def __init__(self, username, salt, password_hash, role):
        username = username.strip()
        if not username:
            raise ValueError("Username tidak boleh kosong.")
        if role not in self.ROLE_VALID:
            raise ValueError("Role harus admin atau kasir.")
        self._username = username
        self._salt = salt
        self._password_hash = password_hash
        self._role = role

    @property
    def username(self):
        return self._username

    @property
    def role(self):
        return self._role

    @staticmethod
    def _hash_password(password, salt):
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000
        ).hex()

    @classmethod
    def buat(cls, username, password, role):
        if len(password) < 6:
            raise ValueError("Password minimal 6 karakter.")
        salt = secrets.token_hex(16)
        password_hash = cls._hash_password(password, salt)
        return cls(username, salt, password_hash, role)

    def verifikasi_password(self, password):
        hasil = self._hash_password(password, self._salt)
        return secrets.compare_digest(hasil, self._password_hash)

    def to_dict(self):
        return {
            "username": self._username,
            "salt": self._salt,
            "password_hash": self._password_hash,
            "role": self._role,
        }


class PenggunaRepository:
    """Penyimpanan akun pengguna menggunakan JSON."""

    def __init__(self, path):
        self._path = path

    def ambil_semua(self):
        if not os.path.exists(self._path):
            return []
        with open(self._path, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            raise ValueError("Format users.json tidak valid.")
        return [Pengguna(**item) for item in data]

    def simpan_semua(self, daftar):
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        sementara = self._path + ".tmp"
        with open(sementara, "w", encoding="utf-8") as file:
            json.dump([p.to_dict() for p in daftar], file, indent=4)
        os.replace(sementara, self._path)

    def cari(self, username):
        username = username.strip().lower()
        return next((p for p in self.ambil_semua() if p.username.lower() == username), None)


class AutentikasiService:
    def __init__(self, repo_pengguna):
        self._repo = repo_pengguna
        self._siapkan_akun_awal()

    def _siapkan_akun_awal(self):
        daftar = self._repo.ambil_semua()
        if daftar:
            return
        daftar = [
            Pengguna.buat("admin", "admin123", "admin"),
            Pengguna.buat("kasir", "kasir123", "kasir"),
        ]
        self._repo.simpan_semua(daftar)

    def login(self, username, password):
        pengguna = self._repo.cari(username)
        if pengguna is None or not pengguna.verifikasi_password(password):
            raise ValueError("Username atau password salah.")
        return pengguna

    def tambah_pengguna(self, username, password, role):
        username = username.strip()
        if role not in Pengguna.ROLE_VALID:
            raise ValueError("Role harus admin atau kasir.")
        daftar = self._repo.ambil_semua()
        if any(p.username.lower() == username.lower() for p in daftar):
            raise ValueError("Username sudah digunakan.")
        daftar.append(Pengguna.buat(username, password, role))
        self._repo.simpan_semua(daftar)

    def hapus_pengguna(self, username, pengguna_login):
        if username.strip().lower() == pengguna_login.username.lower():
            raise ValueError("Akun yang sedang digunakan tidak dapat dihapus.")
        daftar = self._repo.ambil_semua()
        baru = [p for p in daftar if p.username.lower() != username.strip().lower()]
        if len(baru) == len(daftar):
            raise ValueError("Username tidak ditemukan.")
        if not any(p.role == "admin" for p in baru):
            raise ValueError("Minimal harus ada satu akun admin.")
        self._repo.simpan_semua(baru)
        
    def daftar_pengguna(self):
        return self._repo.ambil_semua()
