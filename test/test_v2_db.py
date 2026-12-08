import unittest
from datetime import date

from core.errors import AppError
from core.settings import rules_from_dict
from db.repo import Repo
from services.context_builder import build_context, holidays_file_entries, load_calendar, load_rules
from tests.fake_supabase import FakeClient


class RepoV2Tests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient())

    def test_onbellek_yazmada_temizlenir(self):
        self.assertEqual(self.repo.ships(), [])
        self.repo.add_ship("GEMİ A", False, None)
        self.assertEqual(len(self.repo.ships()), 1)  # eski (boş) sonuç dönmemeli

    def test_onbellek_kopya_dondurur(self):
        self.repo.add_ship("GEMİ A", False, None)
        a = self.repo.ships(); a[0]["name"] = "BOZULDU"
        self.assertEqual(self.repo.ships()[0]["name"], "GEMİ A")

    def test_ayarlar_kaydedilir_ve_yuklenir(self):
        self.repo.save_settings({"monthly_capacity": 80, "max_weekly_shifts": 2})
        r = load_rules(self.repo)
        self.assertEqual((r.monthly_capacity, r.max_weekly_shifts, r.shift_hours), (80, 2, 6))

    def test_ayar_yoksa_varsayilan(self):
        self.assertEqual(load_rules(self.repo).monthly_capacity, 72)

    def test_takvim_dosyadan_sonra_veritabanindan(self):
        cal_file = load_calendar(self.repo)                       # DB boş -> dosya
        self.assertEqual(cal_file.day_type(date(2026, 3, 19)), "arefe")
        self.repo.save_holiday(date(2026, 6, 2), "arefe", "Deneme")
        cal_db = load_calendar(self.repo)                         # DB dolu -> yalnızca DB
        self.assertEqual(cal_db.day_type(date(2026, 6, 2)), "arefe")
        self.assertEqual(cal_db.day_type(date(2026, 3, 19)), "normal")

    def test_dosyadan_ice_aktar_ve_tekrar_cakisma_yok(self):
        entries = holidays_file_entries()
        self.repo.import_holidays(entries)
        self.repo.import_holidays(entries)  # ikinci kez: aynı tarihler güncellenir, çoğalmaz
        self.assertEqual(len(self.repo.holidays()), len(entries))

    def test_izin_hakki_upsert(self):
        self.repo.save_balance(1, 2026, 14)
        self.repo.save_balance(1, 2026, 20)
        rows = self.repo.balances()
        self.assertEqual([(r["year"], r["entitlement"]) for r in rows], [(2026, 20)])

    def test_gecmis_kaydi(self):
        s = self.repo.add_ship("GEMİ A", False, None)["id"]
        p = self.repo.save_person({"full_name": "ALİ VELİ", "role": "Yağcı", "status": "İzinci"})
        self.repo.add_assignment(p, s, date(2026, 6, 3))
        aid = self.repo.assignments()[0]["id"]
        self.repo.delete_assignment(aid)
        log = self.repo.audit_log()
        actions = [r["action"] for r in log]
        self.assertIn("Atama", actions)
        self.assertIn("Atama geri alındı", actions)
        atama = next(r for r in log if r["action"] == "Atama")
        self.assertIn("ALİ VELİ", atama["summary"])
        self.assertIn("GEMİ A", atama["summary"])
        self.assertIn("03.06.2026", atama["summary"])

    def test_yeni_tablolar_yoksa_uygulama_calismaya_devam_eder(self):
        class NoNewTables(FakeClient):
            def table(self, name):
                if name in Repo.NEW_TABLES:
                    raise RuntimeError(f'relation "{name}" does not exist')
                return super().table(name)
        repo = Repo(NoNewTables())
        self.assertEqual(repo.settings(), {})
        self.assertEqual(repo.holidays(), [])
        self.assertFalse(repo.table_exists("settings"))
        self.assertEqual(load_rules(repo).monthly_capacity, 72)
        repo.add_ship("GEMİ A", False, None)   # geçmiş yazılamasa da asıl işlem başarılı
        self.assertEqual(len(repo.ships()), 1)

    def test_yedek_yeni_tablolari_da_icerir(self):
        data = self.repo.export_all()
        for t in ("settings", "holidays", "leave_balances", "audit_log", "assignments"):
            self.assertIn(t, data)


if __name__ == "__main__":
    unittest.main()
