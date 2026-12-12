import unittest

from core.access import User, can_manage, can_view, validate_scopes, visible_people
from core.constants import ROLE_CAPTAIN, ROLE_ENGINEER, ROLE_OILER
from core.models import Person


def u(name, manages=(), views=(), admin=False):
    return User(id=1, username=name, display_name=name, manages=tuple(manages), views=tuple(views),
                is_admin=admin, active=True)


SAVAS = u("savas", manages=[ROLE_CAPTAIN], views=[ROLE_CAPTAIN, ROLE_ENGINEER, "Güverte Lt.", "Gemici"])
ADMIN = u("proje", admin=True)


class AccessTests(unittest.TestCase):
    def test_yonetici_kendi_rolunu_yonetir(self):
        self.assertTrue(can_manage(SAVAS, ROLE_CAPTAIN))
        self.assertFalse(can_manage(SAVAS, ROLE_ENGINEER))

    def test_gorebildigi_ama_yonetmedigi_rol(self):
        self.assertTrue(can_view(SAVAS, ROLE_ENGINEER))
        self.assertFalse(can_manage(SAVAS, ROLE_ENGINEER))

    def test_gorunmeyen_rol(self):
        self.assertFalse(can_view(SAVAS, ROLE_OILER))

    def test_proje_yoneticisi_her_seyi_gorur_ve_yonetir(self):
        for r in (ROLE_OILER, ROLE_ENGINEER, ROLE_CAPTAIN):
            self.assertTrue(can_view(ADMIN, r))
            self.assertTrue(can_manage(ADMIN, r))

    def test_gorunen_kisiler_filtrelenir(self):
        people = [Person(1, "A", ROLE_CAPTAIN, "Sabit"), Person(2, "B", ROLE_OILER, "Sabit"),
                  Person(3, "C", ROLE_ENGINEER, "Sabit")]
        self.assertEqual([p.id for p in visible_people(SAVAS, people)], [1, 3])
        self.assertEqual([p.id for p in visible_people(ADMIN, people)], [1, 2, 3])

    def test_yonetilen_roller_gorulenlerin_icinde_olmali(self):
        self.assertEqual(validate_scopes([ROLE_CAPTAIN], [ROLE_ENGINEER]), ["Yönetilen roller görülebilir roller içinde olmalı."])
        self.assertEqual(validate_scopes([ROLE_CAPTAIN], [ROLE_CAPTAIN]), [])

    def test_bilinmeyen_rol_reddedilir(self):
        self.assertTrue(validate_scopes([], ["Pilot"]))


if __name__ == "__main__":
    unittest.main()


class YoneticiTumYetkiTests(unittest.TestCase):
    def test_proje_yoneticisi_yonetilen_rol_listesi_bos_olsa_da_her_rolu_yonetir(self):
        admin = User(id=1, username="uygur", display_name="Uğur", manages=(), views=(), is_admin=True)
        for role in (ROLE_OILER, ROLE_ENGINEER, ROLE_CAPTAIN, "Güverte Lt.", "Gemici", "Pilot"):
            self.assertTrue(can_view(admin, role))
            self.assertTrue(can_manage(admin, role))
