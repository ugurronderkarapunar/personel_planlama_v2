"""Puanlama: 4 kriter (yağcı) / 3 kriter (zabitan), ağırlıklı ortalama; veto ve 3 eşiği engeller ve neden yazar."""
import unittest

from core.constants import ROLE_CAPTAIN, ROLE_ENGINEER, ROLE_OILER
from core.scoring import ORDER, decide, overall_score, validate_criteria, weights


class AgirlikTests(unittest.TestCase):
    def test_yagci_agirliklari_yuzde_yuz(self):
        w = weights(ROLE_OILER)
        self.assertAlmostEqual(sum(w.values()), 1.0)
        self.assertAlmostEqual(w["uyum"], 0.50)
        self.assertAlmostEqual(w["gelis_gidis"], 0.15)
        self.assertAlmostEqual(w["is_bilgisi"], 0.30)
        self.assertAlmostEqual(w["portfoy_iliskisi"], 0.05)

    def test_zabitanda_uyum_kriteri_yok(self):
        for role in (ROLE_CAPTAIN, ROLE_ENGINEER):
            w = weights(role)
            self.assertNotIn("uyum", w)
            self.assertAlmostEqual(sum(w.values()), 1.0)

    def test_siralama_sabit(self):
        self.assertEqual(ORDER, ("uyum", "is_bilgisi", "gelis_gidis", "portfoy_iliskisi"))


class OrtalamaTests(unittest.TestCase):
    def test_hepsi_5_ise_5(self):
        self.assertEqual(overall_score(ROLE_OILER, dict(uyum=5, is_bilgisi=5, gelis_gidis=5, portfoy_iliskisi=5)), 5.0)

    def test_karisik_agirlikli_ortalama(self):
        # 0.5*5 + 0.3*3 + 0.15*1 + 0.05*1 = 3.6
        s = overall_score(ROLE_OILER, dict(uyum=5, is_bilgisi=3, gelis_gidis=1, portfoy_iliskisi=1))
        self.assertAlmostEqual(s, 3.6)

    def test_eksik_kriter_kalan_agirliklarla_hesaplanir(self):
        self.assertEqual(overall_score(ROLE_OILER, dict(is_bilgisi=4)), 4.0)

    def test_hic_puan_yoksa_none(self):
        self.assertIsNone(overall_score(ROLE_OILER, {}))

    def test_zabitanda_uyum_degeri_yok_sayilir(self):
        s = overall_score(ROLE_CAPTAIN, dict(uyum=1, is_bilgisi=5, gelis_gidis=5, portfoy_iliskisi=5))
        self.assertEqual(s, 5.0)

    def test_gecersiz_puan_reddedilir(self):
        with self.assertRaises(ValueError):
            validate_criteria(dict(uyum=0))
        with self.assertRaises(ValueError):
            validate_criteria(dict(is_bilgisi=6))
        validate_criteria(dict(uyum=1, is_bilgisi=5))  # geçerli


class KararTests(unittest.TestCase):
    def test_veto_her_zaman_engeller(self):
        blocked, reason, _ = decide(ROLE_OILER, dict(uyum=5, is_bilgisi=5, gelis_gidis=5, portfoy_iliskisi=5), True)
        self.assertTrue(blocked)
        self.assertIn("veto", reason.lower())

    def test_ortalama_3_alti_engeller_ve_neden_yazar(self):
        blocked, reason, score = decide(ROLE_OILER, dict(uyum=2, is_bilgisi=2, gelis_gidis=2, portfoy_iliskisi=2), False)
        self.assertTrue(blocked)
        self.assertEqual(score, 2.0)
        self.assertIn("3", reason)

    def test_ortalama_tam_3_engellenmez(self):
        blocked, _, _ = decide(ROLE_OILER, dict(uyum=3, is_bilgisi=3, gelis_gidis=3, portfoy_iliskisi=3), False)
        self.assertFalse(blocked)

    def test_puansiz_engellenmez(self):
        blocked, _, score = decide(ROLE_OILER, {}, False)
        self.assertFalse(blocked)
        self.assertIsNone(score)


if __name__ == "__main__":
    unittest.main()
