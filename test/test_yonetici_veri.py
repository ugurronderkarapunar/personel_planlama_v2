import unittest

from db.repo import Repo
from tests.fake_supabase import FakeClient


class YoneticiVeriTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient(), cache_ttl=0)

    def test_puan_kisi_basina_tek_kayit_ve_guncellenir(self):
        self.repo.set_manager_scores(1, "tevfik", {"uyum": 3, "is_bilgisi": 3})
        self.repo.set_manager_scores(1, "tevfik", {"uyum": 5, "is_bilgisi": 4})
        rows = [r for r in self.repo.manager_scores() if r["person_id"] == 1]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["uyum"], 5)

    def test_sorun_uyarisi_eklenir_ve_kapatilir(self):
        self.repo.add_person_flag(1, 20, "tevfik", "vardiyada tartışma")
        flags = self.repo.person_flags()
        self.assertEqual(len(flags), 1)
        self.assertTrue(flags[0]["active"])
        self.assertEqual(flags[0]["flagger_username"], "tevfik")
        self.repo.resolve_person_flag(flags[0]["id"])
        self.assertFalse(self.repo.person_flags()[0]["active"])

    def test_baglam_puani_ve_uyariyi_okur(self):
        from services.context_builder import build_context
        from tests.smoke_pages import seeded_repo
        repo = seeded_repo()
        pid = repo.personnel()[0]["id"]
        repo.set_manager_scores(pid, "tevfik", {"uyum": 4, "is_bilgisi": 4})
        repo.add_person_flag(pid, None, "tevfik", "")
        from core.holidays_tr import HolidayCalendar
        ctx = build_context(repo, HolidayCalendar())
        self.assertEqual(ctx.person_scores[pid]["uyum"], 4)
        self.assertEqual([f.person_id for f in ctx.person_flags], [pid])


if __name__ == "__main__":
    unittest.main()


class VetoVeriTests(unittest.TestCase):
    def test_veto_koyulur_kaldirilir_ve_baglama_gecer(self):
        from core.holidays_tr import HolidayCalendar
        from services.context_builder import build_context
        from tests.smoke_pages import seeded_repo
        repo = seeded_repo()
        pid = repo.personnel()[0]["id"]
        repo.set_veto(pid, "tevfik", True)
        self.assertIn(pid, build_context(repo, HolidayCalendar()).vetoed_ids)
        repo.set_veto(pid, "tevfik", False)
        self.assertNotIn(pid, build_context(repo, HolidayCalendar()).vetoed_ids)

    def test_gecersiz_kriter_puani_reddedilir(self):
        from db.repo import Repo
        from tests.fake_supabase import FakeClient
        with self.assertRaises(ValueError):
            Repo(FakeClient(), cache_ttl=0).set_manager_scores(1, "tevfik", {"uyum": 9})
