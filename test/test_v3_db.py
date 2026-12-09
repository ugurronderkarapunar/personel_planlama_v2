import json
import unittest
from datetime import date
from unittest import mock

from core.errors import AppError
from core.holidays_tr import HolidayCalendar
from db.repo import Repo
from scripts import daily_report
from services.assign import assign_person, log_choice
from services.context_builder import build_context
from services.swap import apply_swap, preview_swap
from core.suggest import Candidate
from tests.fake_supabase import FakeClient

D = date(2026, 6, 3)


def base(repo):
    repo.add_machine_type("MAN")
    a = repo.add_ship("GEMİ A", False, None)["id"]
    b = repo.add_ship("GEMİ B", False, None)["id"]
    mk = lambda n: repo.save_person({"full_name": n, "role": "Yağcı", "status": "İzinci", "shift_days": [],
                                      "weekly_off": 6, "ship_id": None, "yard_days": [], "yard_ship_id": None,
                                      "active": True}, [a, b])
    return a, b, mk("YAĞCI A"), mk("YAĞCI B")


class SoftDeleteTests(unittest.TestCase):
    def test_sil_geri_getir(self):
        repo = Repo(FakeClient())
        a, b, p1, p2 = base(repo)
        self.assertTrue(repo.delete_person(p1))                       # yumuşak silme
        self.assertEqual([r["full_name"] for r in repo.personnel()], ["YAĞCI B"])
        self.assertEqual([r["full_name"] for r in repo.deleted_personnel()], ["YAĞCI A"])
        repo.restore_person(p1)
        self.assertEqual(len(repo.personnel()), 2)
        self.assertEqual(repo.deleted_personnel(), [])
        actions = [r["summary"] for r in repo.audit_log()]
        self.assertTrue(any("Geri getirildi" in t for t in actions))

    def test_silinenin_atamasi_ve_izni_korunur(self):
        repo = Repo(FakeClient())
        a, b, p1, p2 = base(repo)
        repo.add_assignment(p1, a, D)
        repo.delete_person(p1)
        ctx = build_context(repo, HolidayCalendar())      # silinen kişi bağlamda yok, hata da yok
        self.assertNotIn(p1, ctx.people)
        repo.restore_person(p1)
        self.assertEqual(len(build_context(repo, HolidayCalendar()).assignments), 1)

    def test_sutun_yoksa_kalici_silinir(self):
        class NoCol(FakeClient):
            def table(self, name):
                q = super().table(name)
                if name == "personnel":
                    orig = q.update
                    def update(row):
                        if "deleted_at" in row:
                            raise RuntimeError("column deleted_at does not exist")
                        return orig(row)
                    q.update = update
                return q
        repo = Repo(NoCol())
        a, b, p1, p2 = base(repo)
        self.assertFalse(repo.delete_person(p1))
        self.assertEqual(len(repo.personnel()), 1)
        self.assertEqual(repo.deleted_personnel(), [])


class ShipAndLogTests(unittest.TestCase):
    def test_gereken_yagci_kaydi(self):
        repo = Repo(FakeClient())
        sid = repo.add_ship("GEMİ A", False, None, required_oilers=2)["id"]
        self.assertEqual(repo.ships()[0]["required_oilers"], 2)
        repo.update_ship(sid, "GEMİ A", False, None, required_oilers=None)
        self.assertIsNone(repo.ships()[0]["required_oilers"])
        ctx = build_context(repo, HolidayCalendar())
        self.assertIsNone(ctx.ships[sid].required_oilers)

    def test_secim_gunlugu(self):
        repo = Repo(FakeClient())
        a, b, p1, p2 = base(repo)
        ctx = build_context(repo, HolidayCalendar())
        cands = [Candidate(p1, "YAĞCI A", 5.0, True, 2), Candidate(p2, "YAĞCI B", 4.0, True, 2)]
        log_choice(repo, ctx.ships[a], D, cands, 1, "  A yorgun  ")
        row = repo.suggestion_logs()[0]
        self.assertEqual((row["chosen_rank"], row["top_person"], row["chosen_person"]), (2, "YAĞCI A", "YAĞCI B"))
        self.assertEqual(row["reason"], "A yorgun")

    def test_gunluk_tablo_yoksa_hata_vermez(self):
        class NoLog(FakeClient):
            def table(self, name):
                if name == "suggestion_log":
                    raise RuntimeError("relation does not exist")
                return super().table(name)
        repo = Repo(NoLog())
        a, b, p1, p2 = base(repo)
        ctx = build_context(repo, HolidayCalendar())
        log_choice(repo, ctx.ships[a], D, [Candidate(p1, "YAĞCI A", None, True, 2)], 0)   # sessizce geçer


class SwapServiceTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient())
        self.cal = HolidayCalendar()
        self.a, self.b, self.p1, self.p2 = base(self.repo)

    def ids(self):
        return [r["id"] for r in self.repo.assignments()]

    def test_ayni_gun_gemi_takasi_uygulanir(self):
        assign_person(self.repo, self.cal, self.p1, self.a, D)
        assign_person(self.repo, self.cal, self.p2, self.b, D)
        i1, i2 = self.ids()
        self.assertTrue(preview_swap(self.repo, self.cal, i1, i2).ok)
        apply_swap(self.repo, self.cal, i1, i2)
        rows = {r["personnel_id"]: r["ship_id"] for r in self.repo.assignments()}
        self.assertEqual(rows, {self.p1: self.b, self.p2: self.a})
        self.assertTrue(any(r["action"] == "Takas" for r in self.repo.audit_log()))

    def test_farkli_gun_takasi_kisileri_degistirir(self):
        assign_person(self.repo, self.cal, self.p1, self.a, date(2026, 6, 3))
        assign_person(self.repo, self.cal, self.p2, self.b, date(2026, 6, 5))
        i1, i2 = self.ids()
        apply_swap(self.repo, self.cal, i1, i2)
        by_day = {str(r["work_date"]): r["personnel_id"] for r in self.repo.assignments()}
        self.assertEqual(by_day, {"2026-06-03": self.p2, "2026-06-05": self.p1})

    def test_kural_ihlalinde_uygulanmaz(self):
        assign_person(self.repo, self.cal, self.p1, self.a, date(2026, 6, 3))
        assign_person(self.repo, self.cal, self.p2, self.b, date(2026, 6, 8))
        self.repo.add_leave(self.p2, "Yıllık", date(2026, 6, 3), date(2026, 6, 3), date(2026, 6, 4))
        i1, i2 = self.ids()
        with self.assertRaises(AppError) as cm:
            apply_swap(self.repo, self.cal, i1, i2)
        self.assertEqual(cm.exception.code, "ERR-PLN-008")
        self.assertEqual({r["personnel_id"] for r in self.repo.assignments()}, {self.p1, self.p2})  # değişmedi


class DailyReportTests(unittest.TestCase):
    def test_parcalama_satir_sinirinda(self):
        text = "\n".join(f"satır {i} " + "x" * 50 for i in range(200))
        parts = daily_report.chunks(text, limit=500)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= 500 for p in parts))
        self.assertEqual("".join(parts).replace("\n", ""), text.replace("\n", ""))

    def test_telegram_istegi(self):
        class Resp:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *a): return False
        with mock.patch("urllib.request.urlopen", return_value=Resp()) as m:
            daily_report.send_telegram("TOKEN", "123", "merhaba")
        req = m.call_args[0][0]
        self.assertIn("botTOKEN/sendMessage", req.full_url)
        self.assertEqual(json.loads(req.data)["chat_id"], "123")

    def test_dry_run_mesaj_icerigini_yazmaz(self):
        fake = FakeClient()
        with mock.patch.dict("os.environ", {"SUPABASE_URL": "u", "SUPABASE_KEY": "k"}), \
             mock.patch.object(daily_report, "make_client", return_value=fake), \
             mock.patch("builtins.print") as pr:
            code = daily_report.main(["--dry-run"])
        self.assertEqual(code, 0)
        printed = " ".join(str(a) for c in pr.call_args_list for a in c.args)
        self.assertIn("karakterlik", printed)

    def test_eksik_ortam_degiskeni(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(daily_report.main([]), 1)


class WorkflowFileTests(unittest.TestCase):
    def test_ci_testleri_calistiriyor(self):
        from pathlib import Path
        txt = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "tests.yml").read_text()
        self.assertIn("unittest discover", txt)
        self.assertIn("smoke_pages", txt)
        self.assertIn("push:", txt)


if __name__ == "__main__":
    unittest.main()
