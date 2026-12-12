"""Excel içe aktarma: Grupçu personel, Gün-Gemi Planı sütunuyla."""
import unittest

from core.importer import HEADERS, parse_rows

SHIPS = {"GEMİ A": 1, "GEMİ B": 2}


def row(**kw):
    base = {"Ad Soyad": "ALİ YAĞCI", "Rol": "Yağcı", "Durum": "Grupçu", "Gemi": "GEMİ A",
            "Vardiya günleri": "Pazartesi, Çarşamba, Cuma", "Haftalık izin": "Pazar",
            "Tersane günleri": "", "Nöbet gemisi": "", "Geçmiş gemiler": "",
            "Gün-Gemi Planı": "Pazartesi=GEMİ A; Çarşamba=GEMİ A; Cuma=GEMİ B"}
    base.update(kw)
    return base


class GrupcuImportTests(unittest.TestCase):
    def test_sutun_sablonda_var(self):
        self.assertIn("Gün-Gemi Planı", HEADERS)

    def test_gecerli_grupcu_satiri_gun_gemileriyle_gelir(self):
        res = parse_rows([row()], SHIPS, [])
        self.assertEqual(res.errors, [])
        item = res.valid[0]
        self.assertEqual(item.data["status"], "Grupçu")
        self.assertEqual(item.data["ship_id"], 1)
        self.assertEqual(sorted(item.data["weekday_ships"], key=lambda x: x["weekday"]),
                         [{"weekday": 0, "ship_id": 1}, {"weekday": 2, "ship_id": 1},
                          {"weekday": 4, "ship_id": 2}])

    def test_plan_eksik_gun_hatasi(self):
        res = parse_rows([row(**{"Gün-Gemi Planı": "Pazartesi=GEMİ A; Cuma=GEMİ B"})], SHIPS, [])
        self.assertEqual(len(res.errors), 1)
        self.assertIn("Çarşamba", res.errors[0][1])

    def test_plan_yoksa_hata(self):
        res = parse_rows([row(**{"Gün-Gemi Planı": ""})], SHIPS, [])
        self.assertEqual(len(res.errors), 1)

    def test_bilinmeyen_gemi_hatasi(self):
        res = parse_rows([row(**{"Gün-Gemi Planı": "Pazartesi=GEMİ X; Çarşamba=GEMİ A; Cuma=GEMİ B"})], SHIPS, [])
        self.assertEqual(len(res.errors), 1)
        self.assertIn("GEMİ X", res.errors[0][1])

    def test_bozuk_plan_bicimi_hatasi(self):
        res = parse_rows([row(**{"Gün-Gemi Planı": "Pazartesi GEMİ A"})], SHIPS, [])
        self.assertEqual(len(res.errors), 1)

    def test_yagci_olmayan_grupcu_reddedilir(self):
        res = parse_rows([row(Rol="Çarkçı")], SHIPS, [])
        self.assertEqual(len(res.errors), 1)

    def test_sabit_personelde_plan_sutunu_yok_sayilir(self):
        res = parse_rows([row(Durum="Sabit", **{"Gün-Gemi Planı": "Pazartesi=GEMİ B"})], SHIPS, [])
        self.assertEqual(res.errors, [])
        self.assertEqual(res.valid[0].data.get("weekday_ships", []), [])


if __name__ == "__main__":
    unittest.main()
