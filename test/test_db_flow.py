"""Sahte Supabase ile uçtan uca akış: kayıt -> bağlam -> öneri -> atama -> ertesi gün dışlama."""
import unittest
from datetime import date

from core.errors import AppError, ValidationError
from core.holidays_tr import HolidayCalendar
from core.suggest import suggest
from db.repo import Repo
from services.assign import assign_person
from services.context_builder import build_context
from tests.fake_supabase import FakeClient

D = date(2026, 6, 3)  # Çarşamba


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient())
        self.cal = HolidayCalendar()
        r = self.repo
        self.mt = r.add_machine_type("MAN 6L")["id"]
        self.a = r.add_ship("GEMİ A", False, "Kaptan")["id"]
        self.b = r.add_ship("GEMİ B", False, None)["id"]
        r.set_ship_machines(self.a, [self.mt]); r.set_ship_machines(self.b, [self.mt])
        self.capt = r.save_person({"full_name": "KAPTAN VELİ", "role": "Kaptan", "status": "Sabit",
                                   "shift_days": [1, 3], "weekly_off": 6, "ship_id": self.a,
                                   "yard_days": [], "yard_ship_id": None, "active": True})
        self.o1 = r.save_person({"full_name": "YAĞCI BİR", "role": "Yağcı", "status": "İzinci",
                                 "shift_days": [], "weekly_off": 6, "ship_id": None,
                                 "yard_days": [], "yard_ship_id": None, "active": True}, [self.b])
        self.o2 = r.save_person({"full_name": "YAĞCI İKİ", "role": "Yağcı", "status": "İzinci",
                                 "shift_days": [], "weekly_off": 6, "ship_id": None,
                                 "yard_days": [], "yard_ship_id": None, "active": True}, [self.a])
        r.save_opinion(self.capt, self.o1, 4, False, "iyi")
        r.save_opinion(self.capt, self.o2, 5, False, "")

    def test_oneri_siralama_ve_makine_iliskisi(self):
        ctx = build_context(self.repo, self.cal)
        res = suggest(self.a, D, ctx)
        self.assertEqual([c.person_id for c in res.candidates], [self.o2, self.o1])

    def test_atama_ve_ertesi_gun_cikis(self):
        exit_day = assign_person(self.repo, self.cal, self.o2, self.a, D)
        self.assertEqual(exit_day, date(2026, 6, 4))
        ctx = build_context(self.repo, self.cal)
        ids = [c.person_id for c in suggest(self.b, exit_day, ctx).candidates]
        self.assertNotIn(self.o2, ids)

    def test_ayni_gun_iki_kez_atanamaz(self):
        assign_person(self.repo, self.cal, self.o2, self.a, D)
        with self.assertRaises(AppError) as cm:
            assign_person(self.repo, self.cal, self.o2, self.b, D)
        self.assertEqual(cm.exception.code, "ERR-PLN-008")

    def test_kucuk_harf_isim_kaydedilmez(self):
        with self.assertRaises(ValidationError):
            self.repo.save_person({"full_name": "ali veli", "role": "Yağcı", "status": "İzinci"})

    def test_veritabani_hatasi_kodlu(self):
        class Broken:
            def table(self, *_):
                raise RuntimeError("bağlantı yok")
        with self.assertRaises(AppError) as cm:
            Repo(Broken()).ships()
        self.assertEqual(cm.exception.code, "ERR-PLN-002")


if __name__ == "__main__":
    unittest.main()
