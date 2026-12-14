import json
import os


class RiwayatTransaksiService:
    """Menampilkan transaksi yang tersimpan pada transaksi.json."""

    def __init__(self, folder_data):
        self._path = os.path.join(folder_data, "transaksi.json")

    def tampilkan_riwayat(self):
        if not os.path.exists(self._path):
            transaksi = []
        else:
            with open(self._path, "r", encoding="utf-8") as file:
                transaksi = json.load(file)

        if not isinstance(transaksi, list):
            raise ValueError("Format transaksi.json tidak valid.")

        print("\n===== RIWAYAT TRANSAKSI =====")
        if not transaksi:
            print("Belum ada transaksi.")
            return

        total_pendapatan = 0
        for item in transaksi:
            print("ID Transaksi:", item["id_transaksi"])
            print("ID Pesanan :", item["id_pesanan"])
            print("Metode     :", item["metode"])
            print("Total Bayar: Rp", f"{item['total_bayar']:,}".replace(",", "."))
            print("----------------------------")
            total_pendapatan += item["total_bayar"]

        print("Total Pendapatan: Rp", f"{total_pendapatan:,}".replace(",", "."))
