"""İzin uyarısı: birden çok gemide eksik yaratan izinde her gemi için ayrı, doğru mesaj."""
import unittest
from datetime import date

from core.leave_impact import DayImpact, impact_messages


class IzinUyariTests(unittest.TestCase):
    def test_iki_gemi_icin_ayri_mesaj_ve_dogru_sayilar(self):
        impact = [
            DayImpact(date(2026, 12, 7), "BEYKOZ", 1, 0),   # eksik, aday yok
            DayImpact(date(2026, 12, 9), "BEYKOZ", 1, 1),   # eksik, aday var
            DayImpact(date(2026, 12, 11), "MODA", 1, 1),    # eksik, aday var
        ]
        msgs = impact_messages(impact)
        self.assertEqual(msgs, [
            ("warning", "Bu izin BEYKOZ gemisinde 2 günde eksik yaratıyor. "
                        "1 gün için uygun aday bulunamıyor: 07.12"),
            ("info", "Bu izin MODA gemisinde 1 günde eksik yaratıyor; hepsi için uygun aday var."),
        ])

    def test_tek_gemi_tek_mesaj(self):
        impact = [DayImpact(date(2026, 12, 7), "MODA", 1, 0)]
        self.assertEqual(len(impact_messages(impact)), 1)

    def test_etki_yoksa_mesaj_yok(self):
        self.assertEqual(impact_messages([]), [])


if __name__ == "__main__":
    unittest.main()
