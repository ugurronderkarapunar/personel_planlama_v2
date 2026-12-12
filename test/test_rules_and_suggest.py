import unittest

from core.models import Assignment, Leave, Opinion
from core.rules import evaluate, relation_strength
from core.suggest import score_for, suggest
from tests.helpers import day, make_ctx, person, uniform

SHIP_A = 1


def codes(ev):
    return {r.code for r in ev.reasons}


def base(**kw):
    """İki gemi, A gemisinde çarkçı + kaptan; yağcı 10 daha önce A'da çalışmış izinci."""
    people = [
        person(10, "YAĞCI BİR"),
        person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=SHIP_A, shift_days=(0, 2, 4)),
        person(30, "KAPTAN VELİ", role="Kaptan", status="Sabit", ship_id=SHIP_A, shift_days=(1, 3, 5)),
    ]
    kw_people = kw.pop("people", [])
    return make_ctx(people + kw_people, history={10: {SHIP_A}}, **kw)


class RuleTests(unittest.TestCase):
    def ev(self, ctx, pid=10, d=None):
        return evaluate(ctx.people[pid], ctx.ships[SHIP_A], d or day(2), ctx)

    def test_uygun_izinci(self):
        self.assertTrue(self.ev(base()).eligible)

    def test_izinli(self):
        ctx = base(leaves=[Leave(10, day(1), day(3))])
        self.assertIn("IZINLI", codes(self.ev(ctx)))

    def test_haftalik_izin_gunu(self):
        ctx = base()
        self.assertIn("HAFTALIK_IZIN", codes(self.ev(ctx, d=day(6))))  # weekly_off=6 (Pazar)

    def test_baska_gemide_vardiya(self):
        ctx = base(assignments=[Assignment(10, 2, day(2))])
        self.assertIn("BASKA_VARDIYA", codes(self.ev(ctx)))

    def test_vardiya_cikisi_izinci(self):
        ctx = base(assignments=[Assignment(10, 2, day(1))])  # dün başka gemide vardiya
        self.assertIn("VARDIYA_CIKISI", codes(self.ev(ctx)))

    def test_vardiya_cikisi_hicbir_gemiye_onerilmez(self):
        ctx = base(assignments=[Assignment(10, SHIP_A, day(1))])
        for ship_id in (1, 2):
            ctx.history[10] = {1, 2}
            ev = evaluate(ctx.people[10], ctx.ships[ship_id], day(2), ctx)
            self.assertIn("VARDIYA_CIKISI", codes(ev))

    def test_tersane_8_5_onerilmez(self):
        ctx = base(people=[person(11, "TERSANE KİŞİ", status="Tersane 8-5", yard_days=(0, 1))])
        ctx.history[11] = {SHIP_A}
        self.assertIn("TERSANE_8_5", codes(self.ev(ctx, pid=11)))

    def test_tersane_nobet_gunu_mesgul(self):
        ctx = base(people=[person(12, "NÖBET KİŞİ", status="Tersane Nöbet", yard_days=(2,), yard_ship_id=2)])
        ctx.history[12] = {SHIP_A}
        self.assertIn("BASKA_VARDIYA", codes(self.ev(ctx, pid=12, d=day(2))))

    def test_sabit_vardiya_gunu_sarti(self):
        s = person(13, "SABİT KİŞİ", status="Sabit", ship_id=SHIP_A, shift_days=(0, 2, 4))
        ctx = base(people=[s])
        self.assertIn("VARDIYA_GUNU_DEGIL", codes(self.ev(ctx, pid=13, d=day(1))))

    def test_izinciye_vardiya_gunu_sarti_aranmaz(self):
        self.assertNotIn("VARDIYA_GUNU_DEGIL", codes(self.ev(base())))

    def test_gecmis_yok(self):
        ctx = base()
        ctx.history[10] = set()
        self.assertIn("GECMIS_YOK", codes(self.ev(ctx)))

    def test_makine_tipi_iliskisi(self):
        ctx = base(ship_machines={1: {100}, 2: {100}})
        ctx.history[10] = {2}
        self.assertEqual(relation_strength(ctx.people[10], ctx.ships[1], ctx), 1)
        self.assertTrue(self.ev(ctx).eligible)

    def test_farkli_makine_iliskisiz(self):
        ctx = base(ship_machines={1: {100}, 2: {200}})
        ctx.history[10] = {2}
        self.assertEqual(relation_strength(ctx.people[10], ctx.ships[1], ctx), 0)

    def test_veto_edilen_onerilmez_ve_neden_yazilir(self):
        # Veto pörtföy sahibinin kararıdır: kalıcı değildir, öneri motorunda engeller ve neden yazar
        ctx = base(vetoed_ids={10})
        res = suggest(1, day(2), ctx)
        self.assertNotIn(10, [c.person_id for c in res.candidates])
        self.assertTrue(any(name == ctx.people[10].name and "veto" in reason.lower()
                            for name, reason in res.notes))

    def test_veto_kaldirilinca_yeniden_onerilir(self):
        ctx = base(vetoed_ids=set())
        self.assertIn(10, [c.person_id for c in suggest(1, day(2), ctx).candidates])

    def test_haftalik_3_vardiya_siniri(self):
        ctx = base(assignments=[Assignment(10, 2, day(0)), Assignment(10, 2, day(4)), Assignment(10, 2, day(5))])
        self.assertIn("HAFTALIK_LIMIT", codes(self.ev(ctx, d=day(2))))

    def test_aylik_72_saat_siniri(self):
        # Haziran'da 12 vardiya (haftada <=3, hiçbiri ardışık değil) = 72 saat; 13.'sü aşar
        days = [day(i) for i in (0, 2, 4, 7, 9, 11, 14, 16, 18, 21, 23, 25)]  # 12 gün, 6 gün aralıksız değil
        ctx = base(assignments=[Assignment(10, 2, d) for d in days])
        ev = evaluate(ctx.people[10], ctx.ships[SHIP_A], day(28), ctx)  # Pazartesi 29 Haziran
        self.assertIn("AYLIK_KAPASITE", codes(ev))

    def test_aylik_72_altinda_uygun(self):
        days = [day(i) for i in (0, 2, 4, 7, 9, 11, 14, 16, 18, 21, 23)]  # 11 vardiya = 66 saat
        ctx = base(assignments=[Assignment(10, 2, d) for d in days])
        ev = evaluate(ctx.people[10], ctx.ships[SHIP_A], day(28), ctx)
        self.assertNotIn("AYLIK_KAPASITE", codes(ev))


class SuggestTests(unittest.TestCase):
    def world(self, n=6):
        people = [person(100 + i, f"YAĞCI {chr(65 + i)}") for i in range(n)]
        return people

    def test_puana_gore_siralama_ve_4_limit(self):
        ppl = self.world(6)
        ctx = make_ctx(ppl + [person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(0,))],
                       history={p.id: {1} for p in ppl},
                       person_scores={100 + i: uniform(score) for i, score in enumerate([2, 5, 4, 3, 1, 5])})
        res = suggest(1, day(2), ctx)
        self.assertEqual(len(res.candidates), 4)
        self.assertEqual([c.score for c in res.candidates], [5, 5, 4, 3])

    def test_esit_puanda_izinci_onde(self):
        from core.suggest import Candidate, sort_key
        c1 = Candidate(1, "YAĞCI A", 4.0, False, 2)
        c2 = Candidate(2, "YAĞCI B", 4.0, True, 1)
        self.assertEqual(sorted([c1, c2], key=sort_key)[0].person_id, 2)

    def test_esit_puan_izinci_sonra_iliski(self):
        from core.suggest import Candidate, sort_key
        c1 = Candidate(1, "A", 4.0, True, 1)
        c2 = Candidate(2, "B", 4.0, True, 2)
        self.assertEqual(sorted([c1, c2], key=sort_key)[0].person_id, 2)

    def test_puansiz_puanlilardan_sonra_ve_dusuk_puan_onerilmez(self):
        ppl = self.world(2)
        ctx = make_ctx(ppl + [person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1, shift_days=(0,))],
                       history={p.id: {1} for p in ppl}, person_scores={101: uniform(1)})
        res = suggest(1, day(2), ctx)
        self.assertEqual([c.person_id for c in res.candidates], [100])  # puan 1 (<3) önerilmez, puansız önerilir
        self.assertTrue(any(name == ppl[1].name and "3" in reason for name, reason in res.notes))

    def test_yonetici_puani_ve_puansiz(self):
        # Puan yağcı yöneticisinden (Tevfik) gelir; çarkçı/kaptan görüşleri puan değildir
        ctx = make_ctx([person(10, "YAĞCI A"),
                        person(20, "ÇARKÇI ALİ", role="Çarkçı", status="Sabit", ship_id=1),
                        person(30, "KAPTAN VELİ", role="Kaptan", status="Sabit", ship_id=1)],
                       opinions=[Opinion(20, 10, 4), Opinion(30, 10, 5)])
        self.assertIsNone(score_for(ctx.people[10], ctx))
        ctx.person_scores = {10: uniform(2)}
        self.assertEqual(score_for(ctx.people[10], ctx), 2)

    def test_dortten_az_aday(self):
        ppl = self.world(2)
        ctx = make_ctx(ppl, history={p.id: {1} for p in ppl})
        self.assertEqual(len(suggest(1, day(2), ctx).candidates), 2)

    def test_hic_aday_yok(self):
        ctx = make_ctx(self.world(2))  # hiçbirinin geçmişi yok
        res = suggest(1, day(2), ctx)
        self.assertTrue(res.empty)
        self.assertTrue(res.rejected)

    def test_secilen_kisi_ertesi_gun_onerilmez(self):
        ppl = self.world(2)
        ctx = make_ctx(ppl, history={p.id: {1} for p in ppl},
                       assignments=[Assignment(100, 2, day(2))])
        ids_d3 = [c.person_id for c in suggest(1, day(3), ctx).candidates]
        self.assertNotIn(100, ids_d3)
        self.assertIn(101, ids_d3)
        self.assertIn(100, [c.person_id for c in suggest(1, day(4), ctx).candidates])

    def test_ayrilan_personel_haric(self):
        ppl = self.world(2)
        ctx = make_ctx(ppl, history={p.id: {1} for p in ppl})
        ids = [c.person_id for c in suggest(1, day(2), ctx, exclude_ids={100}).candidates]
        self.assertEqual(ids, [101])


if __name__ == "__main__":
    unittest.main()
