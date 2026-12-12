"""Önceden tanımlı hesaplara kayıt, hesap düzenleme/silme güvenliği ve yönetici dışı sayfa gizleme."""
import unittest

from core.access import ADMIN_ONLY_PAGES, User, admin_only_pages_hidden, can_open_page
from db.repo import Repo
from services.accounts import (FIRST_LOGIN, authenticate, create_account, delete_account, register)
from services.auth import verify_password
from tests.fake_supabase import FakeClient
from datetime import datetime

NOW = datetime(2026, 12, 12, 10, 0, 0)


class KayitTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient(), cache_ttl=0)
        create_account(self.repo, "erdem", "Erdem Akbulut", "", manages=["Çarkçı"], views=["Çarkçı"])

    def test_kayit_e_posta_ve_sifre_alir_ve_giris_acar(self):
        register(self.repo, "erdem", "erdem@example.com", "1234")
        row, msg = authenticate(self.repo, "erdem", "1234", NOW)
        self.assertEqual(msg, "")
        self.assertEqual(row["email"], "erdem@example.com")

    def test_kayitli_hesap_tekrar_kayit_edilemez(self):
        register(self.repo, "erdem", "erdem@example.com", "1234")
        with self.assertRaises(ValueError):
            register(self.repo, "erdem", "baska@example.com", "5678")

    def test_gecersiz_e_posta_reddedilir(self):
        with self.assertRaises(ValueError):
            register(self.repo, "erdem", "gecersiz", "1234")

    def test_kisa_sifre_reddedilir_ve_hesap_bos_kalir(self):
        with self.assertRaises(ValueError):
            register(self.repo, "erdem", "erdem@example.com", "12")
        row, msg = authenticate(self.repo, "erdem", "x", NOW)
        self.assertEqual(msg, FIRST_LOGIN)

    def test_sifre_ozet_olarak_saklanir(self):
        register(self.repo, "erdem", "erdem@example.com", "Ab12")
        self.assertTrue(verify_password("Ab12", self.repo.user_by_username("erdem")["password_hash"]))


class HesapSilmeTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient(), cache_ttl=0)
        create_account(self.repo, "ugur", "Uğur", "u@example.com", manages=[], views=[], is_admin=True)
        create_account(self.repo, "erdem", "Erdem", "e@example.com", manages=["Çarkçı"], views=["Çarkçı"])
        self.admin_id = self.repo.user_by_username("ugur")["id"]
        self.erdem_id = self.repo.user_by_username("erdem")["id"]

    def test_yonetici_baska_hesabi_siler(self):
        delete_account(self.repo, self.admin_id, self.erdem_id)
        self.assertIsNone(self.repo.user_by_username("erdem"))

    def test_yonetici_olmayan_silemez(self):
        with self.assertRaises(ValueError):
            delete_account(self.repo, self.erdem_id, self.admin_id)
        self.assertIsNotNone(self.repo.user_by_username("ugur"))

    def test_kendi_hesabini_silemez(self):
        with self.assertRaises(ValueError):
            delete_account(self.repo, self.admin_id, self.admin_id)
        self.assertIsNotNone(self.repo.user_by_username("ugur"))


class GorunurlukTests(unittest.TestCase):
    def test_yonetici_dis_sayfalar_gizlenir(self):
        self.assertEqual(ADMIN_ONLY_PAGES, {"2_personel", "1_gemi_makine", "12_gecmis", "7_yedek_hatalar"})
        user = User(id=2, username="tevfik", display_name="T", manages=("Yağcı",), views=("Yağcı", "Çarkçı"))
        for page in ADMIN_ONLY_PAGES:
            self.assertFalse(can_open_page(user, page))
        self.assertTrue(can_open_page(user, "4_gorusler"))

    def test_yonetici_tum_sayfalari_acar(self):
        admin = User(id=1, username="ugur", display_name="U", is_admin=True)
        for page in ADMIN_ONLY_PAGES:
            self.assertTrue(can_open_page(admin, page))

    def test_gizlenecek_liste(self):
        user = User(id=2, username="x", display_name="X")
        self.assertEqual(admin_only_pages_hidden(user), ADMIN_ONLY_PAGES)
        self.assertEqual(admin_only_pages_hidden(User(id=1, username="a", display_name="A", is_admin=True)), set())


if __name__ == "__main__":
    unittest.main()
