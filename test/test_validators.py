import unittest
from datetime import date

from core.errors import ValidationError
from core.validators import (leave_day_count, upper_tr, validate_leave, validate_name,
                             validate_shift_days, validate_weekly_off, validate_yard_days)


class NameTests(unittest.TestCase):
    def test_buyuk_harf_turkce(self):
        self.assertEqual(upper_tr("ismail ışık"), "İSMAİL IŞIK")
        self.assertEqual(validate_name("  hasan   çelik "), "HASAN ÇELİK")

    def test_ad_soyad_zorunlu(self):
        with self.assertRaises(ValidationError):
            validate_name("hasan")

    def test_rakam_kabul_edilmez(self):
        with self.assertRaises(ValidationError):
            validate_name("hasan 3 çelik")


class ShiftDayTests(unittest.TestCase):
    def test_en_fazla_3(self):
        with self.assertRaises(ValidationError):
            validate_shift_days([0, 2, 4, 6][:4])

    def test_ardisik_olamaz(self):
        with self.assertRaises(ValidationError):
            validate_shift_days([1, 2])

    def test_pazar_pazartesi_ardisik(self):
        with self.assertRaises(ValidationError):
            validate_shift_days([6, 0])

    def test_gecerli(self):
        self.assertEqual(validate_shift_days([4, 0, 2]), (0, 2, 4))

    def test_izin_gunu_vardiya_olamaz(self):
        with self.assertRaises(ValidationError):
            validate_weekly_off(2, (0, 2, 4))
        self.assertEqual(validate_weekly_off(5, (0, 2, 4)), 5)

    def test_tersane_gunleri(self):
        with self.assertRaises(ValidationError):
            validate_yard_days([], 6)
        with self.assertRaises(ValidationError):
            validate_yard_days([0, 6], 6)


class LeaveTests(unittest.TestCase):
    def test_gun_sayisi_hafta_sonu_dahil(self):
        self.assertEqual(leave_day_count(date(2026, 6, 5), date(2026, 6, 8)), 4)  # Cum-Pzt

    def test_is_basi_izinden_sonra(self):
        with self.assertRaises(ValidationError):
            validate_leave(date(2026, 6, 5), date(2026, 6, 8), date(2026, 6, 8))
        self.assertEqual(validate_leave(date(2026, 6, 5), date(2026, 6, 8), date(2026, 6, 9)), 4)


if __name__ == "__main__":
    unittest.main()
