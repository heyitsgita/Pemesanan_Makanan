import os
from datetime import datetime

from fitur.pengelolaan_menu import (
    JsonRepository, MenuRepository, garis, input_angka,
    input_teks, input_ya_tidak, judul, rupiah
)


class DetailPesanan:
    """Satu baris item pesanan (komposisi di dalam Pesanan)."""

    def __init__(self, menu, jumlah, harga_satuan=None):
        self._menu = menu
        self.jumlah = jumlah 
        self._harga_satuan = (
            menu.hitung_harga() if harga_satuan is None
            else harga_satuan
        )

    @property
    def menu(self):
        return self._menu

    @property
    def jumlah(self):
        return self._jumlah

    @jumlah.setter
    def jumlah(self, nilai):
        if type(nilai) is not int or nilai <= 0:
            raise ValueError("Jumlah harus bilangan bulat positif.")
        self._jumlah = nilai

    @property
    def harga_satuan(self):
        return self._harga_satuan

    def hitung_subtotal(self):
        return self._harga_satuan * self._jumlah

    def to_dict(self):
        return {
            "id_menu": self.menu.id_menu,
            "jumlah": self.jumlah,
            "harga_satuan": self.harga_satuan
        }


class Pesanan:
    ALUR_STATUS = {
        "DIPROSES": ("SELESAI", "DIBATALKAN"),
        "SELESAI": ("DIBAYAR", "DIBATALKAN"),
        "DIBAYAR": (),
        "DIBATALKAN": ()
    }

    def __init__(self, id_pesanan, nama_pelanggan,
                 status="DIPROSES", waktu_pesan=None):
        if not isinstance(nama_pelanggan, str) or not nama_pelanggan.strip():
            raise ValueError("Nama pelanggan tidak boleh kosong.")
        if status not in self.ALUR_STATUS:
            raise ValueError(f"Status '{status}' tidak dikenal.")

        self._id_pesanan = id_pesanan
        self._nama_pelanggan = nama_pelanggan.strip()
        self._status = status
        self._waktu_pesan = (
            waktu_pesan or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        self._daftar_detail = []

    @property
    def id_pesanan(self):
        return self._id_pesanan

    @property
    def nama_pelanggan(self):
        return self._nama_pelanggan

    @property
    def status(self):
        return self._status

    @property
    def waktu_pesan(self):
        return self._waktu_pesan

    @property
    def daftar_detail(self):
        return tuple(self._daftar_detail)

    def tambah_detail(self, detail):
        """Menambah DetailPesanan; jika menu sama, jumlahnya digabung."""
        if not isinstance(detail, DetailPesanan):
            raise ValueError("Detail harus berupa objek DetailPesanan.")
        for ada in self._daftar_detail:
            if ada.menu.id_menu == detail.menu.id_menu:
                ada.jumlah += detail.jumlah
                return
        self._daftar_detail.append(detail)

    def tambah_item(self, menu, jumlah):
        self.tambah_detail(DetailPesanan(menu, jumlah))

    def hitung_total(self):
        return sum(d.hitung_subtotal() for d in self._daftar_detail)

    def ubah_status(self, status_baru):
        if status_baru not in self.ALUR_STATUS[self._status]:
            raise ValueError(
                f"Status {self._status} tidak bisa diubah ke {status_baru}."
            )
        self._status = status_baru

    def to_dict(self):
        return {
            "id_pesanan": self.id_pesanan,
            "nama_pelanggan": self.nama_pelanggan,
            "status": self.status,
            "waktu_pesan": self.waktu_pesan,
            "detail": [d.to_dict() for d in self._daftar_detail]
        }


class PesananRepository(JsonRepository):
    """Mengubah data pesanan.json menjadi objek Pesanan dan sebaliknya."""

    def __init__(self, path, repo_menu):
        super().__init__(path)
        self._repo_menu = repo_menu

    def ambil_semua(self):
        menu = {m.id_menu: m for m in self._repo_menu.ambil_semua()}
        hasil = []
        try:
            for data in self.baca():
                pesanan = Pesanan(
                    data["id_pesanan"], data["nama_pelanggan"],
                    data["status"], data["waktu_pesan"]
                )
                for d in data["detail"]:
                    pesanan.tambah_detail(
                        DetailPesanan(
                            menu[d["id_menu"]],
                            d["jumlah"],
                            d["harga_satuan"]
                        )
                    )
                hasil.append(pesanan)
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError(
                f"Format data pesanan tidak sesuai: {error}"
            ) from error
        return hasil

    def simpan_semua(self, daftar):
        self.simpan([p.to_dict() for p in daftar])

    def cari_by_id(self, id_pesanan):
        id_pesanan = id_pesanan.strip().upper()
        return next(
            (p for p in self.ambil_semua() if p.id_pesanan == id_pesanan),
            None
        )


class PesananService:
    """Aturan bisnis pembuatan pesanan. Satu-satunya pintu bagi CLI."""

    def __init__(self, repo_menu, repo_pesanan):
        self._repo_menu = repo_menu
        self._repo_pesanan = repo_pesanan

    def daftar_menu(self):
        return self._repo_menu.ambil_semua()

    def ada_menu_tersedia(self):
        return any(m.stok > 0 for m in self.daftar_menu())

    def cek_item(self, id_menu, jumlah, sudah_dipilih=0):
        menu = self._repo_menu.cari_by_id(id_menu)
        if menu is None:
            raise ValueError(f"ID menu '{id_menu}' tidak ditemukan.")
        if type(jumlah) is not int or jumlah <= 0:
            raise ValueError("Jumlah harus bilangan bulat positif.")

        sisa = menu.stok - sudah_dipilih
        if jumlah > sisa:
            raise ValueError(
                f"Stok {menu.nama} tidak cukup "
                f"(bisa dipesan: {max(sisa, 0)})."
            )
        return menu

    def buat_pesanan(self, nama_pelanggan, daftar_item):
        if not daftar_item:
            raise ValueError("Pesanan harus berisi minimal satu item.")

        daftar_menu = self._repo_menu.ambil_semua()
        menu = {m.id_menu: m for m in daftar_menu}
        daftar_pesanan = self._repo_pesanan.ambil_semua()

        pesanan = Pesanan(self._buat_id(daftar_pesanan), nama_pelanggan)

        for id_menu, jumlah in daftar_item:
            item = menu.get(id_menu.strip().upper())
            if item is None:
                raise ValueError(f"ID menu '{id_menu}' tidak ditemukan.")
            item.kurangi_stok(jumlah)
            pesanan.tambah_item(item, jumlah)

        # Simpan stok dulu; jika pesanan gagal tersimpan, stok dikembalikan
        stok_lama = self._repo_menu.baca()
        self._repo_menu.simpan_semua(daftar_menu)
        try:
            self._repo_pesanan.simpan_semua(daftar_pesanan + [pesanan])
        except OSError:
            self._repo_menu.simpan(stok_lama)
            raise

        return pesanan

    @staticmethod
    def _buat_id(daftar):
        nomor = [
            int(p.id_pesanan[3:])
            for p in daftar if p.id_pesanan[3:].isdigit()
        ]
        return f"PSN{max(nomor, default=0) + 1:03d}"


def tampilkan_menu_tersedia(daftar_menu):
    judul("DAFTAR MENU MAKANAN")
    print(f"{'ID':<7}{'Nama Makanan':<26}{'Porsi':<10}{'Harga':>12}{'Stok':>7}")
    garis()
    for m in daftar_menu:
        stok = m.stok if m.stok > 0 else "Habis"
        print(f"{m.id_menu:<7}{m.nama:<26}{m.porsi:<10}"
              f"{rupiah(m.hitung_harga()):>12}{stok:>7}")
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
        print(
            f"{d.menu.nama:<26}{d.menu.porsi:<10}"
            f"{rupiah(d.harga_satuan):>11}{d.jumlah:>4}"
            f"{rupiah(d.hitung_subtotal()):>12}"
        )
    garis()
    print(f"{'TOTAL PESANAN':<51}{rupiah(pesanan.hitung_total()):>12}")
    garis()


def jalankan_pembuatan_pesanan(service):
    judul("FITUR 2 - PEMBUATAN PESANAN")

    if not service.ada_menu_tersedia():
        print("Tidak ada menu yang tersedia untuk dipesan.")
        return

    nama = input_teks(
        "Nama pelanggan (kosong = batal): ", maks=30, boleh_kosong=True
    )
    if not nama:
        return

    keranjang = {}
    total = 0

    while True:
        tampilkan_menu_tersedia(service.daftar_menu())
        print("Ketik 'selesai' atau 'batal'.")

        id_menu = input_teks("Pilih ID menu : ").upper()

        if id_menu == "BATAL":
            print("Pesanan dibatalkan. Stok tidak berubah.")
            return

        if id_menu == "SELESAI":
            if keranjang:
                break
            print("[GAGAL] Belum ada item yang dipesan.")
            continue

        try:
            sudah = keranjang.get(id_menu, 0)
            service.cek_item(id_menu, 1, sudah)

            while True:
                jumlah = input_angka("Jumlah        : ", minimal=1)
                try:
                    menu = service.cek_item(id_menu, jumlah, sudah)
                    break
                except ValueError as error:
                    print(f"[GAGAL] {error}")
        except ValueError as error:
            print(f"[GAGAL] {error}")
            continue

        keranjang[id_menu] = sudah + jumlah
        subtotal = menu.hitung_harga() * jumlah
        total += subtotal

        print(f"[+] {menu.nama} x{jumlah} = {rupiah(subtotal)}")
        print(f"    Total sementara: {rupiah(total)}")

    if not input_ya_tidak("Simpan pesanan ini? (y/t): "):
        print("Pesanan dibatalkan. Stok tidak berubah.")
        return

    pesanan = service.buat_pesanan(nama, list(keranjang.items()))
    tampilkan_detail_pesanan(pesanan)
    print("[BERHASIL] Pesanan disimpan dan stok menu sudah dikurangi.")


if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

    repo_menu = MenuRepository(os.path.join(folder, "menu.json"))
    repo_pesanan = PesananRepository(
        os.path.join(folder, "pesanan.json"), repo_menu
    )
    service = PesananService(repo_menu, repo_pesanan)

    try:
        while True:
            try:
                jalankan_pembuatan_pesanan(service)
            except (ValueError, OSError) as error:
                # Error satu pesanan tidak menghentikan aplikasi
                print(f"[ERROR] {error}")
            if not input_ya_tidak("Buat pesanan lagi? (y/t): "):
                break
    except (KeyboardInterrupt, EOFError):
        print()
