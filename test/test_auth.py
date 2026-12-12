import unittest

from services.auth import check_password_strength, hash_password, verify_password


class PasswordTests(unittest.TestCase):
    def test_dogru_sifre_dogrulanir(self):
        h = hash_password("Gizli12345")
        self.assertTrue(verify_password("Gizli12345", h))

    def test_yanlis_sifre_reddedilir(self):
        h = hash_password("Gizli12345")
        self.assertFalse(verify_password("Gizli12346", h))

    def test_ayni_sifre_farkli_ozet_uretir(self):
        self.assertNotEqual(hash_password("Gizli12345"), hash_password("Gizli12345"))

    def test_duz_metin_saklanmaz(self):
        self.assertNotIn("Gizli12345", hash_password("Gizli12345"))

    def test_bozuk_ozet_reddedilir(self):
        self.assertFalse(verify_password("x", "bozuk"))
        self.assertFalse(verify_password("x", ""))

    def test_guc_kurali(self):
        self.assertIsNotNone(check_password_strength("123"))      # 4'ten kısa
        self.assertIsNone(check_password_strength("1234"))        # yalnızca rakam da geçerli
        self.assertIsNone(check_password_strength("Ab12"))


if __name__ == "__main__":
    unittest.main()
