import unittest

from core.access import user_from_row
from db.repo import Repo
from services.auth import hash_password, verify_password
from tests.fake_supabase import FakeClient


class UserRepoTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(FakeClient(), cache_ttl=0)

    def test_kullanici_eklenir_ve_kullanici_adiyla_bulunur(self):
        self.repo.add_user({"username": "savas", "display_name": "Savaş", "password_hash": hash_password("Gizli12345"),
                            "manages": ["Kaptan"], "views": ["Kaptan", "Çarkçı"], "is_admin": False,
                            "must_change_password": True, "active": True})
        row = self.repo.user_by_username("savas")
        self.assertIsNotNone(row)
        self.assertTrue(verify_password("Gizli12345", row["password_hash"]))
        u = user_from_row(row)
        self.assertEqual(u.manages, ("Kaptan",))
        self.assertEqual(u.views, ("Kaptan", "Çarkçı"))

    def test_bilinmeyen_kullanici_none(self):
        self.assertIsNone(self.repo.user_by_username("yok"))

    def test_kullanici_guncellenir(self):
        row = self.repo.add_user({"username": "emir", "display_name": "Emir", "password_hash": "x",
                                  "manages": [], "views": [], "is_admin": False, "active": True})
        self.repo.update_user(row["id"], {"active": False})
        self.assertFalse(self.repo.user_by_username("emir")["active"])

    def test_kullanici_listesi(self):
        self.repo.add_user({"username": "a", "password_hash": "x", "manages": [], "views": [], "is_admin": True,
                            "active": True})
        self.assertEqual(len(self.repo.users()), 1)


if __name__ == "__main__":
    unittest.main()
