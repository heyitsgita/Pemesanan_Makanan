import json
import os
from abc import ABC, abstractmethod
from datetime import datetime

from fitur.pengelolaan_menu import (
    MenuRepository, garis, input_teks, input_ya_tidak, judul, rupiah
)
from fitur.pembuatan_pesanan import PesananRepository

PERSEN_DISKON = 0.10
BATAS_DISKON = 100_000
PERSEN_PAJAK = 0.10
PERSEN_BIAYA_QRIS = 0.007


# ----------------------------------------------------- DOMAIN: PEMBAYARAN

class Pembayaran(ABC):
    """Kerangka metode pembayaran (abstraction)."""

    nama_metode = ""

    @abstractmethod
    def hitung_biaya(self, total):
        """Biaya tambahan metode pembayaran."""

    @abstractmethod
    def proses(self, total):
        """Validasi dan proses pembayaran. Kembalikan dict hasil."""


class PembayaranTunai(Pembayaran):
    nama_metode = "TUNAI"

    def __init__(self, uang_diterima):
        self._uang_diterima = uang_diterima

    @property
    def uang_diterima(self):
        return self._uang_diterima

    def hitung_biaya(self, total):
        return 0

    def proses(self, total):
        if self._uang_diterima < total:
            kurang = total - self._uang_diterima
            raise ValueError(
                f"Uang yang diterima kurang {rupiah(kurang)}. "
                f"Total bayar {rupiah(total)}."
            )
        return {"biaya": 0, "total_dibayar": total,
                "kembalian": self._uang_diterima - total}


class PembayaranQRIS(Pembayaran):
    """Simulasi QRIS, tidak terhubung layanan pembayaran sesungguhnya."""

    nama_metode = "QRIS"

    def __init__(self, biaya_layanan=PERSEN_BIAYA_QRIS):
        self._biaya_layanan = biaya_layanan

    @property
    def biaya_layanan(self):
        return self._biaya_layanan

    def hitung_biaya(self, total):
        return round(total * self._biaya_layanan)

    def proses(self, total):
        biaya = self.hitung_biaya(total)
        return {"biaya": biaya, "total_dibayar": total + biaya,
                "kembalian": 0}


# ------------------------------------------------------- DOMAIN: TRANSAKSI

class Transaksi:
    def __init__(self, id_transaksi, id_pesanan, metode, total_bayar,
                 waktu_bayar=None):
        self._id_transaksi = id_transaksi
        self._id_pesanan = id_pesanan
        self._metode = metode
        self._total_bayar = total_bayar
        self._waktu_bayar = waktu_bayar or datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

    @property
    def id_transaksi(self):
        return self._id_transaksi

    @property
    def id_pesanan(self):
        return self._id_pesanan

    @property
    def metode(self):
        return self._metode

    @property
    def total_bayar(self):
        return self._total_bayar

    @property
    def waktu_bayar(self):
        return self._waktu_bayar

    def to_dict(self):
        return {
            "id_transaksi": self._id_transaksi,
            "id_pesanan": self._id_pesanan,
            "metode": self._metode,
            "total_bayar": self._total_bayar,
            "waktu_bayar": self._waktu_bayar,
        }

    @classmethod
    def dari_dict(cls, data):
        return cls(data["id_transaksi"], data["id_pesanan"], data["metode"],
                   data["total_bayar"], data["waktu_bayar"])


# ------------------------------------------------------------- REPOSITORY

class TransaksiRepository:
    """Baca/tulis transaksi.json.

    Catatan: pada class diagram, class ini turunan JsonRepository.
    Jika JsonRepository (baca/simpan) sudah ada di proyek, ganti
    class ini menjadi turunannya dan pakai self.baca()/self.simpan().
    """

    def __init__(self, path):
        self._path = path

    def ambil_semua(self):
        if not os.path.exists(self._path):
            return []
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                isi = json.load(f)
        except json.JSONDecodeError as error:
            raise ValueError(f"File transaksi rusak: {error}")
        return [Transaksi.dari_dict(d) for d in isi]

    def simpan_semua(self, daftar):
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump([t.to_dict() for t in daftar], f,
                      indent=2, ensure_ascii=False)

    def cari_by_id(self, id_transaksi):
        return next((t for t in self.ambil_semua()
                     if t.id_transaksi == id_transaksi), None)

    def buat_id_baru(self):
        nomor = [int(t.id_transaksi[3:]) for t in self.ambil_semua()
                 if t.id_transaksi[3:].isdigit()]
        return f"TRX{(max(nomor) + 1) if nomor else 1:03d}"


# ---------------------------------------------------------------- SERVICE

class PembayaranService:
    """Aturan bisnis pembayaran. Bergantung pada abstraksi Pembayaran."""

    def __init__(self, repo_pesanan, repo_transaksi):
        self._repo_pesanan = repo_pesanan
        self._repo_transaksi = repo_transaksi

    def daftar_siap_bayar(self):
        return [p for p in self._repo_pesanan.ambil_semua()
                if p.status == "SELESAI"]

    @staticmethod
    def _cari(daftar, id_pesanan):
        id_pesanan = id_pesanan.strip().upper()
        pesanan = next(
            (p for p in daftar if p.id_pesanan == id_pesanan), None
        )
        if pesanan is None:
            raise ValueError(f"ID pesanan '{id_pesanan}' tidak ditemukan.")
        return pesanan

    def ambil_pesanan(self, id_pesanan):
        return self._cari(self._repo_pesanan.ambil_semua(), id_pesanan)

    @staticmethod
    def hitung_total_akhir(pesanan):
        """Subtotal, diskon 10% (>= Rp100.000), pajak 10% setelah diskon."""
        subtotal = pesanan.hitung_total()
        diskon = round(subtotal * PERSEN_DISKON) \
            if subtotal >= BATAS_DISKON else 0
        setelah_diskon = subtotal - diskon
        pajak = round(setelah_diskon * PERSEN_PAJAK)
        return {"subtotal": subtotal, "diskon": diskon, "pajak": pajak,
                "total": setelah_diskon + pajak}

    def bayar(self, id_pesanan, pembayaran):
        """Proses pembayaran, buat Transaksi, ubah status jadi DIBAYAR."""
        daftar = self._repo_pesanan.ambil_semua()
        pesanan = self._cari(daftar, id_pesanan)
        if pesanan.status != "SELESAI":
            raise ValueError(
                f"Pesanan {pesanan.id_pesanan} berstatus {pesanan.status}; "
                "hanya pesanan SELESAI yang dapat dibayar."
            )

        rincian = self.hitung_total_akhir(pesanan)
        hasil = pembayaran.proses(rincian["total"])  # polymorphism

        transaksi = Transaksi(
            self._repo_transaksi.buat_id_baru(),
            pesanan.id_pesanan,
            pembayaran.nama_metode,
            hasil["total_dibayar"],
        )
        pesanan.ubah_status("DIBAYAR")

        # Transaksi disimpan lebih dulu, lalu status pesanan
        semua = self._repo_transaksi.ambil_semua()
        semua.append(transaksi)
        self._repo_transaksi.simpan_semua(semua)
        self._repo_pesanan.simpan_semua(daftar)
        return transaksi, rincian, hasil


# -------------------------------------------------------------------- CLI

class AplikasiCLI:
    """Antarmuka terminal Fitur 4. Hanya memanggil service.

    Jika AplikasiCLI utama sudah ada, salin method-method ini ke sana.
    """

    def __init__(self, service):
        self._service = service

    @staticmethod
    def _tabel(daftar, service):
        print(f"{'ID':<8}{'Pelanggan':<22}{'Status':<12}{'Total':>14}")
        garis()
        for p in daftar:
            total = service.hitung_total_akhir(p)["total"]
            print(f"{p.id_pesanan:<8}{p.nama_pelanggan:<22}{p.status:<12}"
                  f"{rupiah(total):>14}")
        garis()
        print("(Total sudah termasuk diskon dan pajak)")

    @staticmethod
    def _rincian(rincian):
        print(f"{'Subtotal':<30}{rupiah(rincian['subtotal']):>16}")
        print(f"{'Diskon':<30}{'-' + rupiah(rincian['diskon']):>16}")
        print(f"{'Pajak 10%':<30}{rupiah(rincian['pajak']):>16}")
        garis()
        print(f"{'TOTAL BAYAR':<30}{rupiah(rincian['total']):>16}")
        garis()

    @staticmethod
    def _input_angka(pesan):
        teks = input(pesan).strip().replace(".", "")
        if not teks.isdigit():
            raise ValueError("Nominal harus berupa angka bulat positif.")
        return int(teks)

    def _pilih_pembayaran(self):
        print("Metode pembayaran:")
        print("1. Tunai")
        print("2. QRIS (biaya layanan 0,7%)")
        pilihan = input("Pilih [1-2]: ").strip()
        if pilihan == "1":
            return PembayaranTunai(self._input_angka("Uang diterima: Rp"))
        if pilihan == "2":
            return PembayaranQRIS()
        raise ValueError("Metode pembayaran tidak tersedia.")

    def _bayar_pesanan(self):
        judul("PEMBAYARAN PESANAN")
        daftar = self._service.daftar_siap_bayar()
        if not daftar:
            print("Tidak ada pesanan berstatus SELESAI yang siap dibayar.")
            return
        self._tabel(daftar, self._service)

        id_pesanan = input_teks(
            "ID pesanan yang dibayar (kosong = batal): ", boleh_kosong=True
        )
        if not id_pesanan:
            return

        pesanan = self._service.ambil_pesanan(id_pesanan)
        rincian = self._service.hitung_total_akhir(pesanan)
        self._rincian(rincian)

        pembayaran = self._pilih_pembayaran()
        if not input_ya_tidak("Proses pembayaran? (y/t): "):
            print("Pembayaran dibatalkan.")
            return

        transaksi, rincian, hasil = self._service.bayar(id_pesanan, pembayaran)
        judul("STRUK PEMBAYARAN")
        print(f"ID Transaksi : {transaksi.id_transaksi}")
        print(f"ID Pesanan   : {transaksi.id_pesanan}")
        print(f"Metode       : {transaksi.metode}")
        print(f"Waktu        : {transaksi.waktu_bayar}")
        garis()
        self._rincian(rincian)
        if hasil["biaya"]:
            print(f"{'Biaya layanan QRIS':<30}{rupiah(hasil['biaya']):>16}")
        print(f"{'TOTAL DIBAYAR':<30}{rupiah(hasil['total_dibayar']):>16}")
        if transaksi.metode == "TUNAI":
            print(f"{'Kembalian':<30}{rupiah(hasil['kembalian']):>16}")
        garis()
        print(f"[BERHASIL] Pesanan {transaksi.id_pesanan} berstatus DIBAYAR.")

    def tampilkan_menu(self):
        judul("FITUR 4 - PEMBAYARAN DAN TRANSAKSI")
        print("1. Lihat pesanan SELESAI siap dibayar")
        print("2. Bayar pesanan")
        print("0. Kembali")

    def jalankan(self):
        while True:
            self.tampilkan_menu()
            pilihan = input("Pilih [0-2]: ").strip()
            try:
                if pilihan == "1":
                    judul("PESANAN SIAP DIBAYAR")
                    daftar = self._service.daftar_siap_bayar()
                    if daftar:
                        self._tabel(daftar, self._service)
                    else:
                        print("Tidak ada pesanan SELESAI.")
                elif pilihan == "2":
                    self._bayar_pesanan()
                elif pilihan == "0":
                    return
                else:
                    print("[GAGAL] Pilihan tidak tersedia.")
            except (ValueError, OSError) as error:
                print(f"[ERROR] {error}")


# Jalankan langsung: python fitur_pembayaran.py
if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

    repo_menu = MenuRepository(os.path.join(folder, "menu.json"))
    repo_pesanan = PesananRepository(
        os.path.join(folder, "pesanan.json"), repo_menu
    )
    repo_transaksi = TransaksiRepository(
        os.path.join(folder, "transaksi.json")
    )

    try:
        AplikasiCLI(
            PembayaranService(repo_pesanan, repo_transaksi)
        ).jalankan()
    except (KeyboardInterrupt, EOFError):
        print()
