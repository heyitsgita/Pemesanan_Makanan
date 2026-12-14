import os
from fitur.pengelolaan_menu import (
    MenuRepository, garis, input_teks, input_ya_tidak, judul, rupiah
)
from fitur.pembuatan_pesanan import PesananRepository


class PembaruanStatusService:
    """Aturan bisnis pembaruan status: DIPROSES -> SELESAI."""

    def __init__(self, repo_pesanan):
        self._repo_pesanan = repo_pesanan

    def daftar_pesanan(self, status=None):
        daftar = self._repo_pesanan.ambil_semua()
        return [p for p in daftar if status is None or p.status == status]

    def ambil_pesanan(self, id_pesanan):
        id_pesanan = id_pesanan.strip().upper()
        pesanan = next(
            (p for p in self._repo_pesanan.ambil_semua()
             if p.id_pesanan == id_pesanan),
            None
        )
        if pesanan is None:
            raise ValueError(f"ID pesanan '{id_pesanan}' tidak ditemukan.")
        return pesanan

    def selesaikan_pesanan(self, id_pesanan):
        id_pesanan = id_pesanan.strip().upper()
        daftar = self._repo_pesanan.ambil_semua()
        pesanan = next((p for p in daftar if p.id_pesanan == id_pesanan), None)
        if pesanan is None:
            raise ValueError(f"ID pesanan '{id_pesanan}' tidak ditemukan.")
        if pesanan.status != "DIPROSES":
            raise ValueError(
                f"Pesanan {pesanan.id_pesanan} berstatus {pesanan.status}; "
                "hanya pesanan DIPROSES yang dapat ditandai SELESAI."
            )
        pesanan.ubah_status("SELESAI")  
        self._repo_pesanan.simpan_semua(daftar)
        return pesanan

def tampilkan_tabel_pesanan(daftar):
    print(f"{'ID':<8}{'Pelanggan':<22}{'Status':<12}{'Total':>14}")
    garis()
    for p in daftar:
        print(f"{p.id_pesanan:<8}{p.nama_pelanggan:<22}{p.status:<12}"
              f"{rupiah(p.hitung_total()):>14}")
    garis()


def tampilkan_detail_pesanan(pesanan):
    judul("DETAIL PESANAN")
    print(f"ID Pesanan     : {pesanan.id_pesanan}")
    print(f"Nama Pelanggan : {pesanan.nama_pelanggan}")
    print(f"Waktu Pesan    : {pesanan.waktu_pesan}")
    print(f"Status         : {pesanan.status}")
    garis()
    print(f"{'Nama Makanan':<26}{'Porsi':<10}{'Harga':>11}{'Jml':>4}{'Subtotal':>12}")
    garis()
    for d in pesanan.daftar_detail:
        print(f"{d.menu.nama:<26}{d.menu.porsi:<10}"
              f"{rupiah(d.harga_satuan):>11}{d.jumlah:>4}"
              f"{rupiah(d.hitung_subtotal()):>12}")
    garis()
    print(f"{'TOTAL PESANAN':<51}{rupiah(pesanan.hitung_total()):>12}")
    garis()


def lihat_semua_pesanan(service):
    judul("DAFTAR SEMUA PESANAN")
    daftar = service.daftar_pesanan()
    if not daftar:
        print("Belum ada pesanan.")
        return
    tampilkan_tabel_pesanan(daftar)


def tandai_selesai(service):
    judul("TANDAI PESANAN SELESAI")
    daftar = service.daftar_pesanan("DIPROSES")
    if not daftar:
        print("Tidak ada pesanan berstatus DIPROSES.")
        return
    tampilkan_tabel_pesanan(daftar)

    id_pesanan = input_teks(
        "ID pesanan yang sudah siap (kosong = batal): ", boleh_kosong=True
    )
    if not id_pesanan:
        return

    tampilkan_detail_pesanan(service.ambil_pesanan(id_pesanan))
    if not input_ya_tidak("Tandai pesanan ini SELESAI? (y/t): "):
        print("Pembaruan status dibatalkan.")
        return

    pesanan = service.selesaikan_pesanan(id_pesanan)
    print(f"[BERHASIL] Pesanan {pesanan.id_pesanan} sekarang berstatus "
          f"{pesanan.status}.")


def jalankan_pembaruan_status(service):
    while True:
        judul("FITUR 3 - PEMBARUAN STATUS PESANAN")
        print("1. Lihat semua pesanan dan statusnya")
        print("2. Tandai pesanan SELESAI")
        print("0. Kembali")
        pilihan = input("Pilih [0-2]: ").strip()
        try:
            if pilihan == "1":
                lihat_semua_pesanan(service)
            elif pilihan == "2":
                tandai_selesai(service)
            elif pilihan == "0":
                return
            else:
                print("[GAGAL] Pilihan tidak tersedia.")
        except (ValueError, OSError) as error:
            # Error satu proses tidak menghentikan aplikasi
            print(f"[ERROR] {error}")

if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

    repo_menu = MenuRepository(os.path.join(folder, "menu.json"))
    repo_pesanan = PesananRepository(
        os.path.join(folder, "pesanan.json"), repo_menu
    )

    try:
        jalankan_pembaruan_status(PembaruanStatusService(repo_pesanan))
    except (KeyboardInterrupt, EOFError):
        print()
