import os

from akun.pengguna import AutentikasiService, PenggunaRepository
from fitur.pengelolaan_menu import (
    MenuRepository, input_teks, input_ya_tidak, judul,
    jalankan_pengelolaan_menu,
)
from fitur.pembuatan_pesanan import (
    PesananRepository, PesananService, jalankan_pembuatan_pesanan,
)
from fitur.pembaruan_status import PembaruanStatusService, jalankan_pembaruan_status
from fitur.pembayaran import AplikasiCLI, PembayaranService, TransaksiRepository
from fitur.pembatalan_pesanan import PembatalanService
from fitur.riwayat_transaksi import RiwayatTransaksiService

FOLDER_PROYEK = os.path.dirname(os.path.abspath(__file__))
FOLDER_DATA = os.path.join(FOLDER_PROYEK, "data")


class AplikasiUtama:
    """Menghubungkan login, hak akses, dan enam fitur aplikasi."""

    def __init__(self, folder_data):
        os.makedirs(folder_data, exist_ok=True)
        self._repo_pengguna = PenggunaRepository(os.path.join(folder_data, "users.json"))
        self._autentikasi = AutentikasiService(self._repo_pengguna)

        self._repo_menu = MenuRepository(os.path.join(folder_data, "menu.json"))
        repo_pesanan = PesananRepository(
            os.path.join(folder_data, "pesanan.json"), self._repo_menu
        )
        repo_transaksi = TransaksiRepository(os.path.join(folder_data, "transaksi.json"))

        self._pembuatan = PesananService(self._repo_menu, repo_pesanan)
        self._pembaruan = PembaruanStatusService(repo_pesanan)
        self._pembayaran = AplikasiCLI(PembayaranService(repo_pesanan, repo_transaksi))
        self._pembatalan = PembatalanService(folder_data)
        self._riwayat = RiwayatTransaksiService(folder_data)

    def _kelola_pengguna(self):
        while True:
            judul("PENGELOLAAN PENGGUNA")
            print("1. Lihat pengguna")
            print("2. Tambah pengguna")
            print("3. Hapus pengguna")
            print("0. Kembali")
            pilihan = input("Pilih [0-3]: ").strip()
            try:
                if pilihan == "1":
                    print(f"{'USERNAME':<24}ROLE")
                    print("-" * 36)
                    for p in self._autentikasi.daftar_pengguna():
                        print(f"{p.username:<24}{p.role.upper()}")
                elif pilihan == "2":
                    username = input_teks("Username baru: ", maks=30)
                    password = input_teks("Password baru (min. 6 karakter): ")
                    role = input("Role [admin/kasir]: ").strip().lower()
                    self._autentikasi.tambah_pengguna(username, password, role)
                    print("[BERHASIL] Pengguna berhasil ditambahkan.")
                elif pilihan == "3":
                    username = input_teks("Username yang dihapus: ")
                    self._autentikasi.hapus_pengguna(username, self._pengguna_login)
                    print("[BERHASIL] Pengguna berhasil dihapus.")
                elif pilihan == "0":
                    return
                else:
                    print("[GAGAL] Pilihan tidak tersedia.")
            except (ValueError, OSError) as error:
                print(f"[ERROR] {error}")

    def _pembuatan_pesanan(self):
        while True:
            jalankan_pembuatan_pesanan(self._pembuatan)
            if not self._pembuatan.ada_menu_tersedia():
                return
            if not input_ya_tidak("Buat pesanan lagi? (y/t): "):
                return

    def _pembatalan_pesanan(self):
        judul("FITUR 5 - PEMBATALAN PESANAN")
        id_pesanan = input_teks("Masukkan ID Pesanan (kosong = batal): ", boleh_kosong=True).upper()
        if not id_pesanan:
            return
        if input_ya_tidak(f"Yakin membatalkan {id_pesanan}? (y/t): "):
            self._pembatalan.batalkan_pesanan(id_pesanan)
        else:
            print("Pembatalan tidak dilanjutkan.")

    def _menu_pengguna(self, pengguna):
        self._pengguna_login = pengguna
        daftar_fitur = {
            "2": ("Pembuatan Pesanan", self._pembuatan_pesanan),
            "3": ("Pembaruan Status Pesanan", lambda: jalankan_pembaruan_status(self._pembaruan)),
            "4": ("Pembayaran dan Transaksi", self._pembayaran.jalankan),
            "5": ("Pembatalan Pesanan", self._pembatalan_pesanan),
            "6": ("Riwayat Transaksi", self._riwayat.tampilkan_riwayat),
        }
        if pengguna.role == "admin":
            daftar_fitur["1"] = ("Pengelolaan Menu", lambda: jalankan_pengelolaan_menu(self._repo_menu))
            daftar_fitur["7"] = ("Pengelolaan Pengguna", self._kelola_pengguna)

        while True:
            judul(f"APLIKASI PEMESANAN MAKANAN - {pengguna.role.upper()}")
            for nomor in sorted(daftar_fitur, key=int):
                print(f"{nomor}. {daftar_fitur[nomor][0]}")
            print("8. Logout")
            pilihan = input("Pilih menu: ").strip()
            if pilihan == "8":
                print("Logout berhasil.\n")
                return
            if pilihan not in daftar_fitur:
                print("[GAGAL] Pilihan tidak tersedia atau akses ditolak.")
                continue
            try:
                daftar_fitur[pilihan][1]()
            except (ValueError, OSError, KeyError, TypeError) as error:
                print(f"[ERROR] {error}")

    def jalankan(self):
        while True:
            judul("LOGIN APLIKASI PEMESANAN MAKANAN")
            username = input_teks("Username (kosong untuk keluar): ", boleh_kosong=True)
            if not username:
                print("Terima kasih!")
                return
            password = input_teks("Password: ")
            try:
                pengguna = self._autentikasi.login(username, password)
                print(f"\nLogin berhasil. Selamat datang, {pengguna.username} ({pengguna.role.upper()}).")
                self._menu_pengguna(pengguna)
            except ValueError as error:
                print(f"[LOGIN GAGAL] {error}")


if __name__ == "__main__":
    try:
        AplikasiUtama(FOLDER_DATA).jalankan()
    except (KeyboardInterrupt, EOFError):
        print("\nAplikasi dihentikan.")
