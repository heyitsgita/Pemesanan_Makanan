import json
import os
from abc import ABC, abstractmethod

LEBAR = 63


def garis(karakter="-"):
    print(karakter * LEBAR)


def judul(teks):
    print()
    garis("=")
    print(teks.center(LEBAR))
    garis("=")


def rupiah(angka):
    return "Rp" + f"{angka:,}".replace(",", ".")


def input_teks(pesan, maks=None, boleh_kosong=False):
    while True:
        teks = input(pesan).strip()
        if not teks and not boleh_kosong:
            print("[GAGAL] Input tidak boleh kosong.")
        elif maks and len(teks) > maks:
            print(f"[GAGAL] Maksimal {maks} karakter.")
        else:
            return teks


def input_angka(pesan, minimal=0, boleh_kosong=False):
    """Hanya menerima digit, contoh: 15000 (tanpa titik atau 'Rp')."""
    while True:
        teks = input(pesan).strip()
        if not teks and boleh_kosong:
            return None
        if not (teks.isascii() and teks.isdigit()) or len(teks) > 9:
            print("[GAGAL] Masukkan angka bulat (maks. 9 digit), contoh: 15000")
        elif int(teks) < minimal:
            print(f"[GAGAL] Angka minimal {minimal}.")
        else:
            return int(teks)


def input_ya_tidak(pesan):
    while True:
        jawaban = input(pesan).strip().lower()
        if jawaban in ("y", "t"):
            return jawaban == "y"
        print("[GAGAL] Ketik y atau t.")


class MenuItem(ABC):
    """Kerangka umum semua menu (abstraction)."""

    def __init__(self, id_menu, nama, harga, stok):
        self._id_menu = id_menu
        self.nama = nama          
        self.harga = harga
        self.stok = stok

    @property
    def id_menu(self):
        return self._id_menu

    @property
    def nama(self):
        return self._nama

    @nama.setter
    def nama(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Nama menu tidak boleh kosong.")
        self._nama = nilai.strip()

    @property
    def harga(self):
        return self._harga

    @harga.setter
    def harga(self, nilai):
        if type(nilai) is not int or nilai <= 0:
            raise ValueError("Harga harus bilangan bulat lebih dari 0.")
        self._harga = nilai

    @property
    def stok(self):
        return self._stok

    @stok.setter
    def stok(self, nilai):
        if type(nilai) is not int or nilai < 0:
            raise ValueError("Stok harus bilangan bulat dan tidak boleh negatif.")
        self._stok = nilai

    def kurangi_stok(self, jumlah):
        if type(jumlah) is not int or jumlah <= 0:
            raise ValueError("Jumlah harus bilangan bulat positif.")
        if jumlah > self._stok:
            raise ValueError(
                f"Stok {self._nama} tidak cukup (tersisa {self._stok})."
            )
        self._stok -= jumlah

    def tambah_stok(self, jumlah):
        if type(jumlah) is not int or jumlah <= 0:
            raise ValueError("Jumlah harus bilangan bulat positif.")
        self._stok += jumlah

    @abstractmethod
    def hitung_harga(self):
        """Harga satuan menu. Wajib diisi oleh class turunan."""


class Makanan(MenuItem):
    """Menu bertipe makanan (inheritance dari MenuItem)."""

    def __init__(self, id_menu, nama, harga, stok, porsi):
        super().__init__(id_menu, nama, harga, stok)
        self.porsi = porsi

    @property
    def porsi(self):
        return self._porsi

    @porsi.setter
    def porsi(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Porsi tidak boleh kosong.")
        self._porsi = nilai.strip()

    def hitung_harga(self):  # polymorphism
        return self.harga

    def to_dict(self):
        return {
            "id_menu": self.id_menu,
            "nama": self.nama,
            "kategori": "makanan",
            "harga": self.harga,
            "stok": self.stok,
            "porsi": self.porsi,
        }



class JsonRepository:
    """Class dasar untuk membaca dan menulis file JSON."""

    def __init__(self, path):
        self._path = path

    def baca(self):
        if not os.path.exists(self._path):
            return []
        try:
            with open(self._path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError(f"File {self._path} rusak: {error}") from error
        if not isinstance(data, list):
            raise ValueError(f"Isi file {self._path} harus berupa list.")
        return data

    def simpan(self, data):
        folder = os.path.dirname(self._path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        # Tulis ke file sementara dulu agar file asli tidak rusak jika gagal
        path_sementara = self._path + ".tmp"
        with open(path_sementara, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
        os.replace(path_sementara, self._path)


class MenuRepository(JsonRepository):
    """Mengubah data menu.json menjadi objek Makanan dan sebaliknya."""

    def ambil_semua(self):
        try:
            return [
                Makanan(d["id_menu"], d["nama"], d["harga"],
                        d["stok"], d["porsi"])
                for d in self.baca()
            ]
        except (KeyError, TypeError) as error:
            raise ValueError(f"Format data menu tidak sesuai: {error}") from error

    def simpan_semua(self, daftar_menu):
        self.simpan([menu.to_dict() for menu in daftar_menu])

    def cari_by_id(self, id_menu):
        id_menu = id_menu.strip().upper()
        for menu in self.ambil_semua():
            if menu.id_menu == id_menu:
                return menu
        return None

def tampilkan_daftar_makanan(repo_menu):
    judul("DAFTAR MENU MAKANAN")
    daftar = repo_menu.ambil_semua()
    if not daftar:
        print("Belum ada menu makanan.")
        return
    print(f"{'ID':<7}{'Nama Makanan':<26}{'Porsi':<10}{'Harga':>12}{'Stok':>7}")
    garis()
    for menu in daftar:
        stok = menu.stok if menu.stok > 0 else "Habis"
        print(f"{menu.id_menu:<7}{menu.nama:<26}{menu.porsi:<10}"
              f"{rupiah(menu.hitung_harga()):>12}{stok:>7}")
    garis()


def _buat_id_menu(daftar):
    """ID unik otomatis: MK001, MK002, dst."""
    nomor = [int(m.id_menu[2:]) for m in daftar if m.id_menu[2:].isdigit()]
    return f"MK{max(nomor, default=0) + 1:03d}"


def _nama_sudah_ada(daftar, nama, porsi, kecuali_id=None):
    return any(
        m.nama.lower() == nama.lower()
        and m.porsi.lower() == porsi.lower()
        and m.id_menu != kecuali_id
        for m in daftar
    )


def tambah_menu(repo_menu):
    judul("TAMBAH MENU MAKANAN")
    print("(Kosongkan nama untuk batal)")
    nama = input_teks("Nama makanan   : ", maks=24, boleh_kosong=True)
    if not nama:
        print("Penambahan menu dibatalkan.")
        return
    porsi = input_teks("Porsi          : ", maks=9)
    daftar = repo_menu.ambil_semua()
    if _nama_sudah_ada(daftar, nama, porsi):
        print(f"[GAGAL] Menu '{nama}' porsi '{porsi}' sudah ada.")
        return
    harga = input_angka("Harga (Rp)     : ", minimal=1)
    stok = input_angka("Stok           : ", minimal=0)

    menu = Makanan(_buat_id_menu(daftar), nama, harga, stok, porsi)
    daftar.append(menu)
    repo_menu.simpan_semua(daftar)
    print(f"[BERHASIL] {menu.nama} ditambahkan dengan ID {menu.id_menu}.")


def ubah_menu(repo_menu):
    tampilkan_daftar_makanan(repo_menu)
    daftar = repo_menu.ambil_semua()
    if not daftar:
        return
    id_menu = input_teks("ID menu yang diubah (kosong = batal): ",
                         boleh_kosong=True).upper()
    if not id_menu:
        return
    menu = next((m for m in daftar if m.id_menu == id_menu), None)
    if menu is None:
        print(f"[GAGAL] ID menu '{id_menu}' tidak ditemukan.")
        return

    print("Tekan Enter jika data tidak ingin diubah.")
    nama = input_teks(f"Nama  [{menu.nama}]: ", maks=24, boleh_kosong=True)
    porsi = input_teks(f"Porsi [{menu.porsi}]: ", maks=9, boleh_kosong=True)
    harga = input_angka(f"Harga [{menu.harga}]: ", minimal=1, boleh_kosong=True)
    stok = input_angka(f"Stok  [{menu.stok}]: ", minimal=0, boleh_kosong=True)

    if _nama_sudah_ada(daftar, nama or menu.nama, porsi or menu.porsi, id_menu):
        print("[GAGAL] Menu dengan nama dan porsi tersebut sudah ada.")
        return

    if nama:
        menu.nama = nama
    if porsi:
        menu.porsi = porsi
    if harga is not None:
        menu.harga = harga
    if stok is not None:
        selisih = stok - menu.stok
        if selisih > 0:
            menu.tambah_stok(selisih)
        elif selisih < 0:
            menu.kurangi_stok(-selisih)

    repo_menu.simpan_semua(daftar)
    print(f"[BERHASIL] Menu {menu.id_menu} sudah diperbarui.")


def jalankan_pengelolaan_menu(repo_menu):
    while True:
        judul("FITUR 1 - PENGELOLAAN MENU")
        print("1. Tampilkan menu")
        print("2. Tambah menu")
        print("3. Ubah menu")
        print("0. Kembali")
        pilihan = input("Pilih [0-3]: ").strip()
        try:
            if pilihan == "1":
                tampilkan_daftar_makanan(repo_menu)
            elif pilihan == "2":
                tambah_menu(repo_menu)
            elif pilihan == "3":
                ubah_menu(repo_menu)
            elif pilihan == "0":
                return
            else:
                print("[GAGAL] Pilihan tidak tersedia.")
        except (ValueError, OSError) as error:
            print(f"[ERROR] {error}")


# Agar file ini bisa dijalankan langsung: python fitur_pengelolaan_menu.py
if __name__ == "__main__":
    path_menu = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "data", "menu.json")
    try:
        jalankan_pengelolaan_menu(MenuRepository(path_menu))
    except (KeyboardInterrupt, EOFError):
        print()
