import io
import unittest
from datetime import date

from openpyxl import load_workbook

from core.alerts import build_alerts
from core.constants import DAY_BAYRAM
from core.errors import ValidationError
from core.grid import person_cells
from core.holidays_tr import HolidayCalendar
from core.hours import day_hours
from core.leave_balance import annual_days_used, remaining
from core.models import Assignment, Leave
from core.multiday import plan_days
from core.overview import day_overview, whatsapp_text
from core.reporting import hours_table, schedule_matrix, ship_codes
from core.rules import evaluate
from core.settings import DEFAULT_RULES, Rules, rules_from_dict, validate_rules
from services.exports import hours_pdf, hours_xlsx, schedule_pdf, schedule_xlsx
from tests.helpers import day, make_ctx, person


def codes(ev):
    return {r.code for r in ev.reasons}


class SettingsTests(unittest.TestCase):
    def test_varsayilanlar_spesifikasyonla_ayni(self):
        r = DEFAULT_RULES
        self.assertEqual((r.shift_hours, r.max_weekly_shifts, r.monthly_capacity), (6, 3, 72))
        self.assertEqual((r.arefe_worked_hours, r.bayram_worked_hours, r.bayram_exit_hours), (10, 14, 6))

    def test_eksik_veya_bozuk_deger_varsayilana_duser(self):
        r = rules_from_dict({"monthly_capacity": "80", "max_weekly_shifts": "abc"})
        self.assertEqual(r.monthly_capacity, 80)
        self.assertEqual(r.max_weekly_shifts, 3)

    def test_gecersiz_ayar_reddedilir(self):
        with self.assertRaises(ValidationError):
            validate_rules(Rules(monthly_capacity=3))             # vardiya saatinden küçük
        with self.assertRaises(ValidationError):
            validate_rules(Rules(warn_hours=100))                  # kapasiteden büyük uyarı
        with self.assertRaises(ValidationError):
            validate_rules(Rules(max_weekly_shifts=0))

    def test_haftalik_sinir_ayardan_gelir(self):
        p = person(10, "YAĞCI BİR")
        base = dict(history={10: {1}}, assignments=[Assignment(10, 2, day(0)), Assignment(10, 2, day(4))])
        ev_default = evaluate(p, make_ctx([p], **base).ships[1], day(2), make_ctx([p], **base))
        self.assertNotIn("HAFTALIK_LIMIT", codes(ev_default))
        ctx2 = make_ctx([p], rules=Rules(max_weekly_shifts=2), **base)
        self.assertIn("HAFTALIK_LIMIT", codes(evaluate(p, ctx2.ships[1], day(2), ctx2)))

    def test_aylik_kapasite_ayardan_gelir(self):
        p = person(10, "YAĞCI BİR")
        asg = [Assignment(10, 2, day(i)) for i in (0, 2, 4)]  # 18 saat
        ctx = make_ctx([p], history={10: {1}}, assignments=asg, rules=Rules(monthly_capacity=20, warn_hours=10))
        self.assertIn("AYLIK_KAPASITE", codes(evaluate(p, ctx.ships[1], day(8), ctx)))

    def test_ozel_saatler(self):
        r = Rules(bayram_worked_hours=16, bayram_exit_hours=8, arefe_worked_hours=12)
        self.assertEqual(day_hours("arefe", True, False, r), (0, 12))
        self.assertEqual(day_hours(DAY_BAYRAM, True, False, r), (0, 16))
        self.assertEqual(day_hours(DAY_BAYRAM, False, True, r), (0, 8))

    def test_oneri_sayisi_ayardan_gelir(self):
        from core.suggest import suggest
        ppl = [person(100 + i, f"YAĞCI {chr(65 + i)}") for i in range(6)]
        ctx = make_ctx(ppl, history={p.id: {1} for p in ppl}, rules=Rules(suggestion_limit=2))
        self.assertEqual(len(suggest(1, day(2), ctx).candidates), 2)


class OverviewTests(unittest.TestCase):
    def setUp(self):
        self.capt = person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(2,))
        self.o = person(100, "YAĞCI BİR")

    def test_izinli_eksik_ve_atama(self):
        leave = [Leave(20, day(1), day(3))]
        ctx = make_ctx([self.capt, self.o], leaves=leave)
        ov = day_overview(day(2), ctx)
        ship_a = ov.ships[0]
        self.assertEqual([p.name for p in ship_a.absent], ["ÇARKÇI ALİ"])
        self.assertEqual(ship_a.missing, 1)
        self.assertEqual(ov.total_missing, 1)
        ctx2 = make_ctx([self.capt, self.o], leaves=leave, assignments=[Assignment(100, 1, day(2))])
        self.assertEqual(day_overview(day(2), ctx2).ships[0].missing, 0)

    def test_calisan_ve_cikis(self):
        ctx = make_ctx([self.capt, self.o], assignments=[Assignment(100, 2, day(2))])
        ov2 = day_overview(day(2), ctx)
        self.assertEqual([p.name for p, _ in ov2.ships[0].working], ["ÇARKÇI ALİ"])
        ov3 = day_overview(day(3), ctx)
        self.assertIn(("YAĞCI BİR", "GEMİ B"), [(p.name, s) for p, s in ov3.exits])
        self.assertIn("EKSİK", whatsapp_text(day_overview(day(2), make_ctx(
            [self.capt], leaves=[Leave(20, day(2), day(2))]))))


class GridTests(unittest.TestCase):
    def test_hucre_turleri(self):
        p = person(10, "YAĞCI BİR", weekly_off=6)
        ctx = make_ctx([p], leaves=[Leave(10, day(4), day(4))],
                       assignments=[Assignment(10, 2, day(1))])
        days = [day(i) for i in range(7)]
        got = [c.code for c in person_cells(p, days, ctx)]
        self.assertEqual(got, ["free", "assigned", "exit", "free", "leave", "free", "off"])

    def test_sabit_ve_8_5(self):
        s = person(1, "SABİT KİŞİ", status="Sabit", ship_id=1, shift_days=(0, 2), weekly_off=6)
        y = person(2, "TERSANE KİŞİ", status="Tersane 8-5", yard_days=(1,), weekly_off=6)
        ctx = make_ctx([s, y])
        days = [day(i) for i in range(4)]
        self.assertEqual([c.code for c in person_cells(s, days, ctx)], ["shift", "exit", "shift", "exit"])
        self.assertEqual([c.code for c in person_cells(y, days, ctx)], ["free", "yard", "free", "free"])


class LeaveBalanceTests(unittest.TestCase):
    def test_yil_sinirini_asan_izin_bolunur(self):
        leaves = [Leave(1, date(2026, 12, 29), date(2027, 1, 2), "Yıllık"),
                  Leave(1, date(2026, 6, 1), date(2026, 6, 3), "Mazeret")]
        self.assertEqual(annual_days_used(leaves, 1, 2026), 3)   # 29, 30, 31 Aralık
        self.assertEqual(annual_days_used(leaves, 1, 2027), 2)   # 1, 2 Ocak
        self.assertEqual(remaining(14, 3), 11)


class AlertTests(unittest.TestCase):
    def mk(self, n):
        p = person(10, "YAĞCI BİR")
        # haftada <=3 ve ardışık olmayan günlerden n vardiya (Haziran 2026)
        order = (0, 2, 4, 7, 9, 11, 14, 16, 18, 21, 23, 25)
        ctx = make_ctx([p], assignments=[Assignment(10, 2, day(i)) for i in order[:n]])
        return ctx

    def test_yaklasiyor_ve_dolu(self):
        self.assertTrue(any("yaklaşıyor" in a.text for a in build_alerts(self.mk(10), day(26))))   # 60 saat
        crit = [a for a in build_alerts(self.mk(12), day(26)) if a.level == "kritik"]
        self.assertTrue(crit and "doldu" in crit[0].text)

    def test_haftalik_sinir(self):
        al = build_alerts(self.mk(3), day(2))
        self.assertTrue(any("Haftalık" in a.text for a in al))

    def test_sabit_personel_uyari_uretmez(self):
        s = person(1, "SABİT KİŞİ", status="Sabit", ship_id=1, shift_days=(0, 2, 4))
        self.assertEqual(build_alerts(make_ctx([s]), day(2)), [])


class MultiDayTests(unittest.TestCase):
    def test_gunler_arasi_cikis_kurali(self):
        ppl = [person(100, "YAĞCI A"), person(101, "YAĞCI B")]
        ctx = make_ctx(ppl, history={100: {1}, 101: {1}})
        plans = plan_days(1, [day(0), day(1), day(2)], ctx)
        self.assertEqual([p.picks[0].name for p in plans], ["YAĞCI A", "YAĞCI B", "YAĞCI A"])
        self.assertEqual(ctx.assignments, [])  # gerçek veri değişmez

    def test_aday_yoksa_eksik_raporlanir(self):
        ctx = make_ctx([person(100, "YAĞCI A")], history={100: {1}})
        plans = plan_days(1, [day(0), day(1)], ctx)
        self.assertEqual([p.shortfall for p in plans], [0, 1])  # ertesi gün vardiya çıkışı

    def test_birden_cok_kisi(self):
        ppl = [person(100 + i, f"YAĞCI {chr(65 + i)}") for i in range(3)]
        ctx = make_ctx(ppl, history={p.id: {1} for p in ppl})
        plans = plan_days(1, [day(0)], ctx, need=2)
        self.assertEqual(len(plans[0].picks), 2)
        self.assertEqual(len({c.person_id for c in plans[0].picks}), 2)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.p = person(10, "İSMAİL ÇELİK")
        cal = HolidayCalendar({date(2026, 6, 2): "bayram"})
        self.ctx = make_ctx([self.p], assignments=[Assignment(10, 1, date(2026, 6, 2)),
                                                   Assignment(10, 1, date(2026, 6, 10))], calendar=cal)

    def test_saat_tablosu(self):
        row = hours_table(self.ctx, 2026, 6)[0]
        self.assertEqual((row["Vardiya sayısı"], row["Normal saat"], row["Bayram/arefe saati"]), (2, 6, 14))  # 3 Haziran bayram değil: çıkış günü 0 saat

    def test_xlsx_icerik(self):
        rows = hours_table(self.ctx, 2026, 6)
        wb = load_workbook(io.BytesIO(hours_xlsx(rows, 2026, 6, 72)))
        ws = wb.active
        self.assertIn("Haziran 2026", ws["A1"].value)
        self.assertEqual(ws["A5"].value, "İSMAİL ÇELİK")
        m = schedule_matrix(self.ctx, 2026, 6)
        wb2 = load_workbook(io.BytesIO(schedule_xlsx(m, 2026, 6)))
        self.assertIn(wb2.active["B4"].value, ("", None))            # 1 Haziran boş
        self.assertEqual(wb2.active["C4"].value, ship_codes(self.ctx)[1])  # 2 Haziran gemi kodu

    def test_pdf_uretilir_ve_turkce_font_gomulur(self):
        rows = hours_table(self.ctx, 2026, 6)
        for pdf in (hours_pdf(rows, 2026, 6, 72), schedule_pdf(schedule_matrix(self.ctx, 2026, 6), 2026, 6)):
            self.assertTrue(pdf.startswith(b"%PDF"))
            self.assertIn(b"DejaVu", pdf)
            self.assertGreater(len(pdf), 2000)


if __name__ == "__main__":
    unittest.main()
