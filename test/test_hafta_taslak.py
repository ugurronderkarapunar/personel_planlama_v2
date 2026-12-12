"""Haftalık plan taslağı: eksik gün-gemi boşluklarını sırayla önerir; hiçbir şeyi kaydetmez."""
import unittest

from core.constants import ROLE_OILER
from core.constants import ROLE_CAPTAIN
from core.models import Assignment, Opinion, Ship
from core.week_draft import draft_period
from tests.helpers import day, make_ctx, person


class HaftaTaslakTests(unittest.TestCase):
    def setUp(self):
        self.ships = [Ship(1, "GEMİ A", required_oilers=1)]

    def test_her_bos_gun_icin_ayri_kisi_onerir(self):
        people = [person(1, "AHMET", ROLE_OILER, "İzinci"), person(2, "BEKİR", ROLE_OILER, "İzinci"),
                  person(10, "KAPTAN", ROLE_CAPTAIN, "Sabit", ship_id=1, shift_days=(0, 1))]
        ctx = make_ctx(people, ships=self.ships, opinions=[Opinion(10, 1, 3), Opinion(10, 2, 4)], history={1: {1}, 2: {1}})
        res = draft_period(ctx, day(0), day(1))
        self.assertEqual(len(res.items), 2)
        self.assertEqual({i.day for i in res.items}, {day(0), day(1)})
        self.assertEqual(len({i.person_id for i in res.items}), 2)  # aynı kişi iki güne bölünmedi
        self.assertEqual(res.unfilled, [])
        self.assertEqual({i.ship_name for i in res.items}, {"GEMİ A"})

    def test_adayi_olmayan_gun_bosluk_olarak_raporlanir(self):
        ctx = make_ctx([], ships=self.ships)
        res = draft_period(ctx, day(0), day(0))
        self.assertEqual(res.items, [])
        self.assertEqual([(d, name) for d, name in res.unfilled], [(day(0), "GEMİ A")])

    def test_zaten_dolu_gun_icin_oneri_yok(self):
        people = [person(1, "AHMET", ROLE_OILER, "İzinci"),
                  person(10, "KAPTAN", ROLE_CAPTAIN, "Sabit", ship_id=1, shift_days=(0, 1))]
        ctx = make_ctx(people, ships=self.ships, assignments=[Assignment(1, 1, day(0))], history={1: {1}},
                       opinions=[Opinion(10, 1, 3)])
        res = draft_period(ctx, day(0), day(0))
        self.assertEqual(res.items, [])
        self.assertEqual(res.unfilled, [])

    def test_taslak_gercek_veriyi_degistirmez(self):
        people = [person(1, "AHMET", ROLE_OILER, "İzinci"),
                  person(10, "KAPTAN", ROLE_CAPTAIN, "Sabit", ship_id=1, shift_days=(0, 1))]
        ctx = make_ctx(people, ships=self.ships, opinions=[Opinion(10, 1, 3)], history={1: {1}})
        draft_period(ctx, day(0), day(1))
        self.assertEqual(ctx.assignments, [])


if __name__ == "__main__":
    unittest.main()


class TaslakPerformansSozlesmesiTests(unittest.TestCase):
    """Optimizasyon sonrası sonuçların değişmediğini sabitler: aynı veriyle aynı taslak."""

    def test_iki_gemi_ayni_gun_bagimsiz_doldurulur(self):
        ships = [Ship(1, "GEMİ A", required_oilers=1), Ship(2, "GEMİ B", required_oilers=1)]
        people = [person(1, "AHMET", ROLE_OILER, "İzinci"), person(2, "BEKİR", ROLE_OILER, "İzinci"),
                  person(10, "KAPTAN", ROLE_CAPTAIN, "Sabit", ship_id=1, shift_days=(0,))]
        ctx = make_ctx(people, ships=ships, opinions=[Opinion(10, 1, 3), Opinion(10, 2, 4)],
                       history={1: {1, 2}, 2: {1, 2}})
        res = draft_period(ctx, day(0), day(0))
        self.assertEqual(len(res.items), 2)
        self.assertEqual(len({i.person_id for i in res.items}), 2)  # iki gemiye aynı kişi yazılmaz
        self.assertEqual(res.unfilled, [])
