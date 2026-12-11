import unittest
from datetime import date

from core.constants import DAY_AREFE, DAY_BAYRAM, DAY_NORMAL
from core.holidays_tr import HolidayCalendar
from core.hours import day_hours, month_summary
from core.models import Assignment
from tests.helpers import make_ctx, person


class DayHoursTests(unittest.TestCase):
    def test_arefe_calisilirsa_10(self):
        self.assertEqual(day_hours(DAY_AREFE, worked=True, exit_day=False), (0, 10))

    def test_arefe_cikisi_saat_yazmaz(self):
        self.assertEqual(day_hours(DAY_AREFE, worked=False, exit_day=True), (0, 0))

    def test_kabul_ornegi_bayram_calisti_14(self):
        self.assertEqual(day_hours(DAY_BAYRAM, worked=True, exit_day=False), (0, 14))

    def test_kabul_ornegi_bayram_cikis_6(self):
        self.assertEqual(day_hours(DAY_BAYRAM, worked=False, exit_day=True), (0, 6))

    def test_arefe_cikis_yoksa_0(self):
        self.assertEqual(day_hours(DAY_AREFE, worked=False, exit_day=False), (0, 0))

    def test_normal_gun(self):
        self.assertEqual(day_hours(DAY_NORMAL, True, False), (6, 0))
        self.assertEqual(day_hours(DAY_NORMAL, False, True), (0, 0))


class CalendarTests(unittest.TestCase):
    def test_arefe_oncelikli(self):
        d = date(2026, 6, 2)
        cal = HolidayCalendar({d: "bayram"})
        cal._entries[d].add("arefe")
        self.assertEqual(cal.day_type(d), DAY_AREFE)

    def test_resmi_tatil_bayram_gibi(self):
        cal = HolidayCalendar({date(2026, 6, 2): "resmi_tatil"})
        self.assertEqual(cal.day_type(date(2026, 6, 2)), DAY_BAYRAM)

    def test_gercek_dosya_okunur(self):
        cal = HolidayCalendar.from_file()
        self.assertEqual(cal.day_type(date(2026, 3, 19)), DAY_AREFE)
        self.assertEqual(cal.day_type(date(2026, 3, 20)), DAY_BAYRAM)
        self.assertEqual(cal.day_type(date(2026, 3, 18)), DAY_NORMAL)


class MonthSummaryTests(unittest.TestCase):
    def setUp(self):
        # Pazar çalışıldı -> Pzt arefe(çıkış) ; Salı bayram çalıştı ; Çarşamba bayram çıkış
        self.cal = HolidayCalendar({
            date(2026, 6, 1): "arefe", date(2026, 6, 2): "bayram", date(2026, 6, 3): "bayram"})
        self.p = person(1, "ALİ VELİ")

    def test_bayram_arefe_saatleri_ayri_kalem(self):
        ctx = make_ctx([self.p], calendar=self.cal, assignments=[
            Assignment(1, 1, date(2026, 5, 31)),   # Pazar normal vardiya -> 6 normal
            Assignment(1, 1, date(2026, 6, 2)),    # Salı bayram çalıştı -> 14 bayram
        ])
        s = month_summary(self.p, 2026, 6, ctx)
        self.assertEqual(s["holiday_hours"], 14 + 6)  # arefe çıkışı 0 + bayram 14 + bayram çıkış 6
        self.assertEqual(s["normal_hours"], 0)             # Mayıs'taki 6 saat Mayıs'a ait
        self.assertEqual(s["shift_count"], 1)

    def test_normal_saat_72_kapasiteye_bayram_sayilmaz(self):
        ctx = make_ctx([self.p], calendar=self.cal, assignments=[Assignment(1, 1, date(2026, 6, 2))])
        s = month_summary(self.p, 2026, 6, ctx)
        self.assertEqual(s["normal_hours"], 0)
        self.assertEqual(s["holiday_hours"], 14 + 6)

    def test_8_5_gunleri_saate_sayilmaz(self):
        p = person(2, "MEHMET KAYA", status="Tersane 8-5", yard_days=(0, 1, 2, 3, 4))
        ctx = make_ctx([p], assignments=[Assignment(2, 1, date(2026, 6, 10))])
        s = month_summary(p, 2026, 6, ctx)
        self.assertEqual((s["shift_count"], s["normal_hours"]), (1, 6))  # yalnızca 8-5 dışı gün x 6


if __name__ == "__main__":
    unittest.main()
