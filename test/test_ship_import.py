import unittest

from core.importer import parse_ship_rows
from services.imports import apply_ship_import, read_ship_xlsx, ship_template_xlsx


class FakeRepo:
    def __init__(self, ships=(), machines=()):
        self._ships = list(ships)
        self._machines = list(machines)
        self.links = {}
        self.next_id = 100

    def ships(self):
        return list(self._ships)

    def machine_types(self):
        return list(self._machines)

    def add_machine_type(self, name):
        self.next_id += 1
        row = {"id": self.next_id, "name": name.strip().upper()}
        self._machines.append(row)
        return row

    def add_ship(self, name, in_shipyard, decision_maker, required_oilers=None):
        self.next_id += 1
        row = {"id": self.next_id, "name": name.strip().upper()}
        self._ships.append(row)
        return row

    def set_ship_machines(self, ship_id, machine_ids):
        self.links[ship_id] = list(machine_ids)


class ShipImportTests(unittest.TestCase):
    def test_sablon_okunur(self):
        rows = read_ship_xlsx(ship_template_xlsx())
        self.assertEqual(rows[0], {"Gemi Adı": "GEMİ A", "Makine Tipi": "MAKİNE 1, MAKİNE 2"})
        self.assertEqual(len(rows), 2)

    def test_ayni_gemi_satirlari_birlesir(self):
        res = parse_ship_rows([
            {"Gemi Adı": "gemi a", "Makine Tipi": "makine 1"},
            {"Gemi Adı": "GEMİ A", "Makine Tipi": "makine 2, makine 1"},
            {"Gemi Adı": "GEMİ B", "Makine Tipi": ""},
        ])
        self.assertEqual(res.errors, [])
        self.assertEqual([(i.name, i.machines) for i in res.items],
                         [("GEMİ A", ["MAKİNE 1", "MAKİNE 2"]), ("GEMİ B", [])])

    def test_bos_gemi_adi_hatasi_satir_numarasiyla(self):
        res = parse_ship_rows([{"Gemi Adı": "", "Makine Tipi": "X"}])
        self.assertEqual(res.errors, ["Satır 2: Gemi adı boş."])

    def test_yeni_makine_otomatik_olusur_ve_gemi_eklenir(self):
        repo = FakeRepo(machines=[{"id": 1, "name": "MAKİNE 1"}])
        res = parse_ship_rows([{"Gemi Adı": "GEMİ A", "Makine Tipi": "MAKİNE 1, MAKİNE 2"}])
        stats = apply_ship_import(repo, res.items)
        self.assertEqual(stats, {"gemi_eklendi": 1, "gemi_guncellendi": 0, "makine_eklendi": 1})
        sid = repo.ships()[0]["id"]
        self.assertEqual(len(repo.links[sid]), 2)

    def test_mevcut_gemi_tekrar_eklenmez_makine_guncellenir(self):
        repo = FakeRepo(ships=[{"id": 7, "name": "GEMİ A"}], machines=[{"id": 1, "name": "MAKİNE 1"}])
        res = parse_ship_rows([{"Gemi Adı": "gemi a", "Makine Tipi": "MAKİNE 1"}])
        stats = apply_ship_import(repo, res.items)
        self.assertEqual(stats["gemi_eklendi"], 0)
        self.assertEqual(stats["gemi_guncellendi"], 1)
        self.assertEqual(len(repo.ships()), 1)
        self.assertEqual(repo.links[7], [1])

    def test_makine_bos_ise_mevcut_eslestirme_korunur(self):
        repo = FakeRepo(ships=[{"id": 7, "name": "GEMİ A"}])
        res = parse_ship_rows([{"Gemi Adı": "GEMİ A", "Makine Tipi": ""}])
        apply_ship_import(repo, res.items)
        self.assertNotIn(7, repo.links)


if __name__ == "__main__":
    unittest.main()
