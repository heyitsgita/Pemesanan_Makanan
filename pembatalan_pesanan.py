import json
import os


class PembatalanService:
    """Mengelola pembatalan pesanan dan pengembalian stok."""

    def __init__(self, folder_data):
        self._folder_data = folder_data
        self._path_menu = os.path.join(folder_data, "menu.json")
        self._path_pesanan = os.path.join(folder_data, "pesanan.json")

    @staticmethod
    def _baca(path):
        if not os.path.exists(path):
            return []
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            raise ValueError(f"Format file {os.path.basename(path)} tidak valid.")
        return data

    @staticmethod
    def _simpan(path, data):
        sementara = path + ".tmp"
        with open(sementara, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
        os.replace(sementara, path)

    def batalkan_pesanan(self, id_pesanan):
        id_pesanan = id_pesanan.strip().upper()
        menu = self._baca(self._path_menu)
        pesanan = self._baca(self._path_pesanan)

        target = next((p for p in pesanan if p["id_pesanan"] == id_pesanan), None)
        if target is None:
            raise ValueError("ID pesanan tidak ditemukan.")
        if target["status"] in ("DIBAYAR", "DIBATALKAN"):
            raise ValueError(f"Pesanan berstatus {target['status']} dan tidak dapat dibatalkan.")

        for detail in target["detail"]:
            item = next((m for m in menu if m["id_menu"] == detail["id_menu"]), None)
            if item is None:
                raise ValueError(f"Menu {detail['id_menu']} tidak ditemukan; stok tidak dapat dikembalikan.")
            item["stok"] += detail["jumlah"]

        target["status"] = "DIBATALKAN"
        self._simpan(self._path_menu, menu)
        self._simpan(self._path_pesanan, pesanan)
        print("[BERHASIL] Pesanan dibatalkan dan stok berhasil dikembalikan.")
