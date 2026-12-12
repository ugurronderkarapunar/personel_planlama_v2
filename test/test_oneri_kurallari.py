"""Öneri kuralları (yağcı): her kısıt ayrı test edilir. Bunlar regresyon korumasıdır: bozulursa test kırılır."""
import unittest

from core.constants import ROLE_CAPTAIN, ROLE_OILER
from core.models import Assignment, Leave, Opinion, Ship
from core.rules import evaluate
from tests.helpers import day, make_ctx, person

SHIP = Ship(1, "GEMİ A", required_oilers=1)
OTHER = Ship(2, "GEMİ B", required_oilers=1)


def ctx_for(history=None, assignments=(), leaves=()):
    people = [person(1, "AHMET", ROLE_OILER, "İzinci"),
              person(10, "KAPTAN", ROLE_CAPTAIN, "Sabit", ship_id=1, shift_days=(0, 1, 2, 3, 4, 5, 6))]
    return make_ctx(people, ships=[SHIP, OTHER], opinions=[Opinion(10, 1, 3)],
                    history=history if history is not None else {1: {1}},
                    assignments=list(assignments), leaves=list(leaves))


class YagciKurallariTests(unittest.TestCase):
    def codes(self, ctx, d=None):
        ev = evaluate(ctx.people[1], SHIP, d or day(0), ctx)
        return ev.eligible, [r.code for r in ev.reasons]

    def test_uygun_kisi_onerilir(self):
        self.assertEqual(self.codes(ctx_for()), (True, []))

    def test_baska_gemide_olan_gun_onerilmez(self):
        self.assertEqual(self.codes(ctx_for(assignments=[Assignment(1, 2, day(0))]))[1], ["BASKA_VARDIYA"])

    def test_izinli_gun_onerilmez(self):
        self.assertEqual(self.codes(ctx_for(leaves=[Leave(1, day(0), day(0), "Yıllık")]))[1], ["IZINLI"])

    def test_vardiya_cikisi_gunu_onerilmez(self):
        self.assertEqual(self.codes(ctx_for(assignments=[Assignment(1, 1, day(-1))]))[1], ["VARDIYA_CIKISI"])

    def test_haftalik_izin_gunu_onerilmez(self):
        self.assertEqual(self.codes(ctx_for(), d=day(6))[1], ["HAFTALIK_IZIN"])

    def test_o_gemide_daha_once_calismamis_onerilmez(self):
        self.assertEqual(self.codes(ctx_for(history={1: {2}}))[1], ["GECMIS_YOK"])
        self.assertEqual(self.codes(ctx_for(history={}))[1], ["GECMIS_YOK"])


if __name__ == "__main__":
    unittest.main()
