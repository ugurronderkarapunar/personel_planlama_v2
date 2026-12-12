"""Hesap akışı: isimle giriş, ilk girişte şifre belirleme, kilit, e-posta ile sıfırlama."""
import unittest
from datetime import datetime, timedelta

from core.constants import ROLE_CAPTAIN, ROLE_ENGINEER
from db.repo import Repo
from services.accounts import (FIRST_LOGIN, authenticate, complete_reset, create_account, request_reset,
                               set_password, verify_reset_code)
from services.auth import check_password_strength, hash_password
from tests.fake_supabase import FakeClient

NOW = datetime(2026, 12, 12, 10, 0, 0)


class SifreKuraliTests(unittest.TestCase):
    def test_en_az_4_karakter(self):
        self.assertIsNotNone(check_password_strength("123"))
        self.assertIsNone(check_password_strength("1234"))

    def test_buyuk_kucuk_harf_duyarli_saklanir(self):
        from services.auth import verify_password
        h = hash_password("Ab12")
        self.assertTrue(verify_password("Ab12", h))
        self.assertFalse(verify_password("ab12", h))
        self.assertFalse(verify_password("AB12", h))


class HesapTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient(), cache_ttl=0)
        create_account(self.repo, "erdem", "Erdem Akbulut", "erdem@example.com",
                       manages=[ROLE_ENGINEER], views=[ROLE_ENGINEER, ROLE_CAPTAIN])

    def test_yeni_hesapta_sifre_yok_ilk_giris(self):
        row, msg = authenticate(self.repo, "erdem", "herhangi", NOW)
        self.assertEqual(msg, FIRST_LOGIN)
        self.assertIsNone(row["password_hash"])

    def test_ilk_girişte_sifre_belirlenir_sonra_giris_yapilir(self):
        row = self.repo.user_by_username("erdem")
        set_password(self.repo, row["id"], "1234")
        ok, msg = authenticate(self.repo, "erdem", "1234", NOW)
        self.assertIsNotNone(ok)
        self.assertEqual(msg, "")
        self.assertIsNone(authenticate(self.repo, "erdem", "12345", NOW)[0])  # büyük-küçük/yanlış

    def test_bes_hatali_giriste_kilit_ve_kalan_hak(self):
        set_password(self.repo, self.repo.user_by_username("erdem")["id"], "Ab12")
        for i in range(4):
            row, msg = authenticate(self.repo, "erdem", "yanlis", NOW)
            self.assertIn(f"Kalan deneme hakkı: {4 - i}", msg)
        row, msg = authenticate(self.repo, "erdem", "yanlis", NOW)
        self.assertIn("kilitli", msg)
        # kilit içinde doğru şifre de reddedilir
        self.assertIsNone(authenticate(self.repo, "erdem", "Ab12", NOW + timedelta(minutes=1))[0])
        # 5 dakika sonra doğru şifre kabul edilir
        self.assertIsNotNone(authenticate(self.repo, "erdem", "Ab12", NOW + timedelta(minutes=5, seconds=1))[0])

    def test_pasif_kullanici_giremez(self):
        self.repo.update_user(self.repo.user_by_username("erdem")["id"], {"active": False})
        self.assertIsNone(authenticate(self.repo, "erdem", "x", NOW)[0])

    def test_gecersiz_yetki_hesap_acmaz(self):
        with self.assertRaises(ValueError):
            create_account(self.repo, "emir", "Emir Okat", "e@x.com", manages=[ROLE_CAPTAIN], views=[])

    def test_ayni_kullanici_adi_tekrar_acilamaz(self):
        with self.assertRaises(ValueError):
            create_account(self.repo, "erdem", "Başka", "b@x.com", manages=[], views=[])


class SifreSifirlamaTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient(), cache_ttl=0)
        create_account(self.repo, "erdem", "Erdem Akbulut", "erdem@example.com", manages=[], views=[])
        set_password(self.repo, self.repo.user_by_username("erdem")["id"], "Ab12")
        self.sent = []

    def sender(self, to, subject, body):
        self.sent.append((to, body))

    def code_from_mail(self):
        body = self.sent[-1][1]
        return next(tok for tok in body.split() if tok.isdigit() and len(tok) == 4)

    def test_kod_e_postayla_gider_ve_dogrulaninca_sifre_degisir(self):
        request_reset(self.repo, self.sender, "erdem", NOW)
        self.assertEqual(self.sent[-1][0], "erdem@example.com")
        self.assertTrue(verify_reset_code(self.repo, "erdem", self.code_from_mail(), NOW)[0])
        complete_reset(self.repo, "erdem", "Yeni99")
        self.assertIsNotNone(authenticate(self.repo, "erdem", "Yeni99", NOW)[0])
        self.assertIsNone(authenticate(self.repo, "erdem", "Ab12", NOW)[0])

    def test_yanlis_kod_kalan_hak_gosterir(self):
        request_reset(self.repo, self.sender, "erdem", NOW)
        ok, msg = verify_reset_code(self.repo, "erdem", "0000" if self.code_from_mail() != "0000" else "1111", NOW)
        self.assertFalse(ok)
        self.assertIn("Kalan deneme hakkı: 4", msg)

    def test_e_posta_adresi_olmayan_sifirlayamaz(self):
        create_account(self.repo, "emir", "Emir Okat", "", manages=[], views=[])
        with self.assertRaises(ValueError):
            request_reset(self.repo, self.sender, "emir", NOW)


if __name__ == "__main__":
    unittest.main()
