"""Giriş güvenliği: 5 hatalı denemede 5 dakika kilit, kalan hak, e-posta kodu ile sıfırlama."""
import unittest
from datetime import datetime, timedelta

from services.lockout import MAX_ATTEMPTS, LOCK_MINUTES, after_failure, after_success, is_locked, remaining_attempts
from services.reset import CODE_TTL_MINUTES, MAX_CODE_TRIES, make_code, verify_code

NOW = datetime(2026, 12, 12, 10, 0, 0)


class KilitTests(unittest.TestCase):
    def test_bes_hatali_denemede_bes_dakika_kilit(self):
        count, locked = 0, None
        for _ in range(MAX_ATTEMPTS):
            count, locked = after_failure(count, NOW, locked)
        self.assertEqual(MAX_ATTEMPTS, 5)
        self.assertEqual(LOCK_MINUTES, 5)
        self.assertEqual(locked, NOW + timedelta(minutes=5))
        self.assertTrue(is_locked(locked, NOW))
        self.assertFalse(is_locked(locked, NOW + timedelta(minutes=5, seconds=1)))

    def test_kalan_hak_gosterilir(self):
        self.assertEqual(remaining_attempts(0), 5)
        self.assertEqual(remaining_attempts(3), 2)
        self.assertEqual(remaining_attempts(5), 0)

    def test_basarida_sayac_sifirlanir(self):
        self.assertEqual(after_success(), (0, None))

    def test_kilit_suresi_dolunca_kilit_kalkar(self):
        self.assertFalse(is_locked(None, NOW))


class KodTests(unittest.TestCase):
    def test_kod_dort_hanelidir_ve_dogrulanir(self):
        code, digest, expires = make_code(NOW)
        self.assertEqual(len(code), 4)
        self.assertTrue(code.isdigit())
        self.assertNotIn(code, digest)  # özet düz kod değil
        self.assertEqual(expires, NOW + timedelta(minutes=CODE_TTL_MINUTES))
        ok, msg = verify_code(code, digest, expires, NOW, tries=0)
        self.assertTrue(ok)

    def test_yanlis_kod_reddedilir_ve_kalan_deneme_soylenir(self):
        code, digest, expires = make_code(NOW)
        wrong = "0000" if code != "0000" else "1111"
        ok, msg = verify_code(wrong, digest, expires, NOW, tries=0)
        self.assertFalse(ok)
        self.assertIn(str(MAX_CODE_TRIES - 1), msg)

    def test_suresi_dolan_kod_gecersiz(self):
        code, digest, expires = make_code(NOW)
        ok, _ = verify_code(code, digest, expires, NOW + timedelta(minutes=CODE_TTL_MINUTES + 1), tries=0)
        self.assertFalse(ok)

    def test_cok_fazla_yanlis_deneme_kodu_iptal_eder(self):
        code, digest, expires = make_code(NOW)
        ok, msg = verify_code(code, digest, expires, NOW, tries=MAX_CODE_TRIES)
        self.assertFalse(ok)
        self.assertIn("yeni kod", msg)


if __name__ == "__main__":
    unittest.main()
