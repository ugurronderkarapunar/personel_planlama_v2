import io
import unittest

from openpyxl import Workbook

from core.deviation import summarize
from core.digest import daily_digest
from core.errors import ValidationError
from core.importer import parse_days, parse_rows
from core.leave_impact import leave_impact
from core.models import Assignment, Leave, Opinion, Ship
from core.overview import day_overview
from core.reporting import overtime_table
from core.settings import Rules, validate_rules
from core.suggest import suggest
from core.swap import check_swap
from services.imports import read_xlsx, template_xlsx
from tests.helpers import day, make_ctx, person


# ---------- gemi başına gereken yağcı ----------
class RequiredOilersTests(unittest.TestCase):
    def test_gereken_sayi_tanimliysa_eksik_yagci_farkidir(self):
        o1 = person(1, "YAĞCI A", status="Sabit", ship_id=1, shift_days=(2,))
        ships = [Ship(1, "GEMİ A", required_oilers=2), Ship(2, "GEMİ B")]
        ctx = make_ctx([o1], ships=ships)
        sd = day_overview(day(2), ctx).ships[0]
        self.assertEqual((sd.required, sd.oilers_present, sd.missing), (2, 1, 1))
        o2 = person(2, "YAĞCI B")
        ctx2 = make_ctx([o1, o2], ships=ships, assignments=[Assignment(2, 1, day(2))])
        self.assertEqual(day_overview(day(2), ctx2).ships[0].missing, 0)

    def test_tanimsizsa_eski_mantik(self):
        capt = person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(2,))
        ctx = make_ctx([capt], leaves=[Leave(20, day(2), day(2))])
        self.assertEqual(day_overview(day(2), ctx).ships[0].missing, 1)

    def test_sadece_yagci_sayilir(self):
        capt = person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(2,))
        ctx = make_ctx([capt], ships=[Ship(1, "GEMİ A", required_oilers=1)])
        sd = day_overview(day(2), ctx).ships[0]
        self.assertEqual((sd.oilers_present, sd.missing), (0, 1))


# ---------- adil dağılım ----------
class FairTests(unittest.TestCase):
    def world(self, **kw):
        ppl = [person(100 + i, f"YAĞCI {chr(65 + i)}") for i in range(3)]
        # A bu ay 4 vardiya yapmış (24 saat), B 1 (6 saat), C hiç (0)
        asg = [Assignment(100, 2, day(i)) for i in (7, 9, 11, 14)] + [Assignment(101, 2, day(7))]
        ops = [Opinion(20, 100, 5), Opinion(20, 101, 4), Opinion(20, 102, 3)]
        capt = person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(0,))
        return make_ctx(ppl + [capt], history={p.id: {1} for p in ppl}, assignments=asg, opinions=ops, **kw)

    def test_kapali_modda_puan_onde(self):
        res = suggest(1, day(21), self.world(), fair=False)
        self.assertEqual([c.name for c in res.candidates], ["YAĞCI A", "YAĞCI B", "YAĞCI C"])

    def test_adil_modda_saati_az_onde(self):
        res = suggest(1, day(21), self.world(), fair=True)
        self.assertEqual([c.name for c in res.candidates], ["YAĞCI C", "YAĞCI B", "YAĞCI A"])
        self.assertEqual([c.month_hours for c in res.candidates], [0, 6, 24])
        self.assertIn("bu ay 0 saat", res.candidates[0].explain())

    def test_adil_modda_dusuk_puanli_sona(self):
        ctx = self.world(rules=Rules(fair_min_score=4))   # C puanı 3 < 4 -> sona
        res = suggest(1, day(21), ctx, fair=True)
        self.assertEqual(res.candidates[-1].name, "YAĞCI C")

    def test_ayardan_gelir(self):
        res = suggest(1, day(21), self.world(rules=Rules(fair_distribution=1)))
        self.assertTrue(res.fair)
        self.assertEqual(res.candidates[0].name, "YAĞCI C")


# ---------- izin etki analizi ----------
class LeaveImpactTests(unittest.TestCase):
    def setUp(self):
        self.capt = person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(0, 2, 4))
        self.o = person(100, "YAĞCI A")

    def test_aday_varsa_karsilanir(self):
        ctx = make_ctx([self.capt, self.o], history={100: {1}})
        imp = leave_impact(20, day(0), day(2), ctx)    # Pzt ve Çar vardiyası
        self.assertEqual([i.day for i in imp], [day(0), day(2)])
        self.assertTrue(all(i.shortfall == 0 for i in imp))   # A: Pzt, çıkış Sal, Çar

    def test_aday_yoksa_eksik_kalir(self):
        ctx = make_ctx([self.capt, self.o])    # yağcının geçmişi yok
        imp = leave_impact(20, day(0), day(0), ctx)
        self.assertEqual(imp[0].shortfall, 1)

    def test_vardiya_gunu_olmayan_izin_etki_yaratmaz(self):
        ctx = make_ctx([self.capt, self.o], history={100: {1}})
        self.assertEqual(leave_impact(20, day(1), day(1), ctx), [])   # Salı vardiya yok

    def test_izinci_icin_etki_yok_ve_gercek_veri_degismez(self):
        ctx = make_ctx([self.capt, self.o], history={100: {1}})
        self.assertEqual(leave_impact(100, day(0), day(3), ctx), [])
        leave_impact(20, day(0), day(2), ctx)
        self.assertEqual(ctx.leaves, [])


# ---------- takas ----------
class SwapTests(unittest.TestCase):
    def world(self, **kw):
        a, b = person(100, "YAĞCI A"), person(101, "YAĞCI B")
        return a, b, make_ctx([a, b], history={100: {1, 2}, 101: {1, 2}}, **kw)

    def test_ayni_gun_gemi_takasi(self):
        a1, a2 = Assignment(100, 1, day(2)), Assignment(101, 2, day(2))
        a, b, ctx = self.world(assignments=[a1, a2])
        self.assertTrue(check_swap(a1, a2, ctx).ok)

    def test_farkli_gun_takasi_uygunsa_ok(self):
        a1, a2 = Assignment(100, 1, day(1)), Assignment(101, 2, day(4))
        a, b, ctx = self.world(assignments=[a1, a2])
        self.assertTrue(check_swap(a1, a2, ctx).ok)

    def test_kural_ihlali_engellenir(self):
        a1, a2 = Assignment(100, 1, day(2)), Assignment(101, 2, day(5))
        a, b, ctx = self.world(assignments=[a1, a2], leaves=[Leave(101, day(2), day(2))])
        chk = check_swap(a1, a2, ctx)
        self.assertFalse(chk.ok)
        self.assertTrue(any("izinli" in p.lower() for p in chk.problems))

    def test_gecmis_yoksa_engellenir(self):
        a1, a2 = Assignment(100, 1, day(2)), Assignment(101, 2, day(5))
        a, b = person(100, "YAĞCI A"), person(101, "YAĞCI B")
        ctx = make_ctx([a, b], history={100: {1}, 101: {2}}, assignments=[a1, a2])
        chk = check_swap(a1, a2, ctx)   # B gemi 1'de, A gemi 2'de çalışmamış
        self.assertFalse(chk.ok)
        self.assertEqual(len(chk.problems), 2)

    def test_ayni_kisi_veya_ayni_vardiya(self):
        a, b, ctx = self.world()
        self.assertFalse(check_swap(Assignment(100, 1, day(1)), Assignment(100, 2, day(2)), ctx).ok)
        self.assertFalse(check_swap(Assignment(100, 1, day(1)), Assignment(101, 1, day(1)), ctx).ok)


# ---------- toplu yükleme ----------
class ImportTests(unittest.TestCase):
    SHIPS = {"GEMİ A": 1, "gemi b": 2}

    def row(self, **kw):
        base = {"Ad Soyad": "ali veli", "Rol": "yağcı", "Durum": "izinci", "Gemi": "", "Vardiya günleri": "",
                "Haftalık izin": "Pazar", "Tersane günleri": "", "Nöbet gemisi": "", "Geçmiş gemiler": "gemi a, GEMİ B"}
        base.update(kw)
        return base

    def test_gecerli_satir_buyuk_harf_ve_gecmis(self):
        res = parse_rows([self.row()], self.SHIPS, [])
        item = res.valid[0]
        self.assertEqual(item.data["full_name"], "ALİ VELİ")
        self.assertEqual(item.data["weekly_off"], 6)
        self.assertEqual(item.history_ship_ids, [1, 2])

    def test_sabit_kurallari(self):
        ok = self.row(**{"Ad Soyad": "veli can", "Rol": "Çarkçı", "Durum": "Sabit", "Gemi": "GEMİ A",
                         "Vardiya günleri": "Pzt, Çar, Cum", "Geçmiş gemiler": ""})
        self.assertEqual(parse_rows([ok], self.SHIPS, []).valid[0].data["shift_days"], [0, 2, 4])
        bad = self.row(**{"Ad Soyad": "veli can", "Rol": "Çarkçı", "Durum": "Sabit", "Gemi": "GEMİ A",
                          "Vardiya günleri": "Pazartesi, Salı"})
        self.assertIn("Ardışık", parse_rows([bad], self.SHIPS, []).errors[0][1])

    def test_hatalar_satir_numarasiyla(self):
        rows = [self.row(), self.row(**{"Ad Soyad": "x"}), self.row(**{"Ad Soyad": "ayşe can", "Rol": "Müdür"}),
                self.row(**{"Ad Soyad": "fatma su", "Geçmiş gemiler": "YOK GEMİ"})]
        res = parse_rows(rows, self.SHIPS, [])
        self.assertEqual([r for r, _ in res.errors], [3, 4, 5])
        self.assertEqual(len(res.valid), 1)

    def test_mevcut_ve_tekrar_atlanir(self):
        res = parse_rows([self.row(), self.row()], self.SHIPS, [])
        self.assertEqual((len(res.valid), len(res.skipped)), (1, 1))
        res2 = parse_rows([self.row()], self.SHIPS, ["ALİ VELİ"])
        self.assertEqual((len(res2.valid), len(res2.skipped)), (0, 1))

    def test_cark_kaptan_sadece_sabit(self):
        res = parse_rows([self.row(**{"Rol": "Kaptan", "Durum": "İzinci"})], self.SHIPS, [])
        self.assertTrue(res.errors)

    def test_bilinmeyen_gun(self):
        with self.assertRaises(ValidationError):
            parse_days("Pazartesi, Fooday")

    def test_sablon_geri_okunur(self):
        rows = read_xlsx(template_xlsx())
        self.assertEqual([r["Ad Soyad"] for r in rows], ["AHMET YILMAZ", "MEHMET KAYA", "ALİ YAĞCI"])  # şablon grupçu örneği içerir
        res = parse_rows(rows, {"GEMİ A": 1, "GEMİ B": 2}, [])
        self.assertEqual((len(res.valid), len(res.errors)), (3, 0))  # 3 örnek, hepsi geçerli

    def test_excel_basliksiz_dosya_reddedilir(self):
        wb = Workbook(); wb.active.append(["a", "b"]); buf = io.BytesIO(); wb.save(buf)
        with self.assertRaises(ValidationError):
            read_xlsx(buf.getvalue())


# ---------- özet, fazla mesai, sapma ----------
class DigestOvertimeDeviationTests(unittest.TestCase):
    def test_gunluk_ozet(self):
        capt = person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(2,))
        ctx = make_ctx([capt], leaves=[Leave(20, day(2), day(2))])
        text = daily_digest(ctx, day(2))
        self.assertIn("EKSİK TOPLAM: 1", text)
        self.assertIn("GEMİ A", text)
        self.assertIn("Eksik yok", daily_digest(make_ctx([capt]), day(2)))

    def test_fazla_mesai(self):
        from core.holidays_tr import HolidayCalendar
        p = person(10, "YAĞCI A")
        # 13 vardiya (78 saat) + bayramda çalışma
        days = [day(i) for i in (0, 2, 4, 7, 9, 11, 14, 16, 18, 21, 23, 25, 28)]
        cal = HolidayCalendar({day(1): "bayram"})
        ctx = make_ctx([p], assignments=[Assignment(10, 1, d) for d in days] + [Assignment(10, 1, day(1))],
                       calendar=cal)
        rows, details = overtime_table(ctx, 2026, 6)
        r = rows[0]
        self.assertEqual(r["Normal saat"], 78)
        self.assertEqual(r["Kapasite üstü saat"], 6)
        # 2 Haziran bayram: çalıştı (14) + 1 Haziran vardiyasının çıkışı bayrama denk geldi (6)
        self.assertEqual(r["Bayram/arefe saati"], 14 + 6)
        self.assertTrue(details)

    def test_sapma_ozeti(self):
        rows = [
            {"chosen_rank": 1, "chosen_person": "A", "top_person": "A", "chosen_score": 5, "top_score": 5, "work_date": "2026-06-01", "reason": ""},
            {"chosen_rank": 2, "chosen_person": "B", "top_person": "A", "chosen_score": 4, "top_score": 5, "work_date": "2026-06-02", "reason": "A yorgun"},
            {"chosen_rank": 3, "chosen_person": "C", "top_person": "A", "chosen_score": None, "top_score": 5, "work_date": "2026-06-03", "reason": ""},
        ]
        s = summarize(rows)
        self.assertEqual((s["total"], s["followed"], s["deviated"]), (3, 1, 2))
        self.assertAlmostEqual(s["follow_rate"], 1 / 3)
        self.assertEqual(s["by_rank"], {1: 1, 2: 1, 3: 1})
        self.assertEqual(s["skipped_top"][0], ("A", 2))
        self.assertEqual(s["avg_score_gap"], 1.0)
        self.assertEqual(len(s["reasons"]), 1)
        self.assertIsNone(summarize([])["follow_rate"])

    def test_yeni_ayarlar_dogrulanir(self):
        with self.assertRaises(ValidationError):
            validate_rules(Rules(fair_min_score=9))


if __name__ == "__main__":
    unittest.main()
