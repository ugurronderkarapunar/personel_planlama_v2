"""Yağcı puanı Tevfik'in girdiği yönetici puanından gelir; sorun uyarısı yalnızca bilgi verir (engellemez)."""
import unittest

from core.constants import ROLE_CAPTAIN, ROLE_ENGINEER, ROLE_OILER
from core.models import Opinion, PersonFlag
from core.suggest import suggest
from tests.helpers import day, make_ctx, person, uniform
from core.models import Ship

SHIP = Ship(1, "GEMİ A", required_oilers=1)


def base(**extra):
    people = [person(1, "AHMET", ROLE_OILER, "İzinci"),
              person(10, "KAPTAN", ROLE_CAPTAIN, "Sabit", ship_id=1, shift_days=(0, 1, 2, 3, 4, 5, 6)),
              person(20, "ÇARKÇI", ROLE_ENGINEER, "Sabit", ship_id=1, shift_days=(0, 1, 2, 3, 4, 5, 6))]
    return make_ctx(people, ships=[SHIP], history={1: {1}}, **extra)


class YoneticiPuanTests(unittest.TestCase):
    def test_puan_tevfikin_girdigi_yonetici_puanindan_gelir(self):
        ctx = base(person_scores={1: uniform(4)})
        cands = suggest(1, day(0), ctx).candidates
        self.assertEqual(cands[0].score, 4)

    def test_eski_kaptan_gorusu_puan_olarak_kullanilmaz(self):
        ctx = base(opinions=[Opinion(10, 1, 5)])  # eski model: kaptan görüşü
        cands = suggest(1, day(0), ctx).candidates
        self.assertIsNone(cands[0].score)

    def test_puan_yoksa_puansiz(self):
        cands = suggest(1, day(0), base()).candidates
        self.assertIsNone(cands[0].score)


class SorunUyarisiTests(unittest.TestCase):
    def test_sorun_uyarisi_adayi_elemez_ve_uyari_olarak_gorunur(self):
        ctx = base(person_flags=[PersonFlag(person_id=1, against_person_id=20, flagger_user="tevfik", note="",
                                            active=True)])
        res = suggest(1, day(0), ctx)
        self.assertEqual([c.person_id for c in res.candidates], [1])  # hâlâ aday
        self.assertTrue(any("ÇARKÇI" in w for w in res.candidates[0].warnings))

    def test_pasif_uyari_gosterilmez(self):
        ctx = base(person_flags=[PersonFlag(person_id=1, against_person_id=20, flagger_user="tevfik", note="",
                                            active=False)])
        self.assertEqual(suggest(1, day(0), ctx).candidates[0].warnings, [])

    def test_karsi_taraf_belirtilmemis_uyari(self):
        ctx = base(person_flags=[PersonFlag(person_id=1, against_person_id=None, flagger_user="tevfik", note="",
                                            active=True)])
        self.assertTrue(any("Sorun uyarısı" in w for w in suggest(1, day(0), ctx).candidates[0].warnings))


if __name__ == "__main__":
    unittest.main()
