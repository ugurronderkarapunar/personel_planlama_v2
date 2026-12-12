import unittest

from datetime import date

from core.constants import STATUS_FIXED, STATUS_GROUP
from core.holidays_tr import HolidayCalendar
from core.leave_impact import leave_impact
from core.models import Context, Person, Ship
from core.schedule import fixed_shift_dates
from services.context_builder import to_person


class GrupcuTests(unittest.TestCase):
    def setUp(self):
        # Pzt-Çar-Cum vardiyası, ana gemi 1 (Beykoz); Cuma 2 numaralı gemide (Moda)
        self.p = Person(id=1, name="ALİ", role="Yağcı", status=STATUS_FIXED,
                        shift_days=(0, 2, 4), ship_id=1, weekday_ships=((4, 2),))

    def test_gun_gemisi(self):
        self.assertEqual(self.p.ship_for_weekday(0), 1)
        self.assertEqual(self.p.ship_for_weekday(4), 2)

    def test_grupcu_degilse_ana_gemi(self):
        q = Person(id=2, name="VELİ", role="Yağcı", status=STATUS_FIXED, shift_days=(1,), ship_id=3)
        self.assertEqual(q.ship_for_weekday(1), 3)
        self.assertEqual(q.all_ship_ids(), {3})

    def test_tum_gemiler(self):
        self.assertEqual(self.p.all_ship_ids(), {1, 2})

    def test_veritabani_satiri_okunur(self):
        row = {"id": 1, "full_name": "ALİ", "role": "Yağcı", "status": STATUS_FIXED, "shift_days": [0, 2, 4],
               "ship_id": 1, "weekday_ships": [{"weekday": 4, "ship_id": 2}], "active": True}
        self.assertEqual(to_person(row).weekday_ships, ((4, 2),))

    def test_eski_satirda_grupcu_alani_yok(self):
        row = {"id": 1, "full_name": "ALİ", "role": "Yağcı", "status": STATUS_FIXED, "shift_days": [0],
               "ship_id": 1, "active": True}
        self.assertEqual(to_person(row).weekday_ships, ())


class GrupcuLeaveImpactTests(unittest.TestCase):
    def test_izin_her_gunu_o_gunun_gemisinde_degerlendirir(self):
        # Tek yağcı grupçu: Pzt-Çar Beykoz (1), Cuma Moda (2). Her gemide en az 1 yağcı gerekli.
        ships = {1: Ship(1, "BEYKOZ", required_oilers=1), 2: Ship(2, "MODA", required_oilers=1)}
        p = Person(id=1, name="ALİ", role="Yağcı", status=STATUS_FIXED,
                   shift_days=(0, 2, 4), ship_id=1, weekday_ships=((4, 2),))
        ctx = Context(people={1: p}, ships=ships, calendar=HolidayCalendar())
        imp = leave_impact(1, date(2026, 12, 7), date(2026, 12, 11), ctx)  # Pzt-Cuma
        self.assertEqual([(i.day, i.ship_name) for i in imp],
                         [(date(2026, 12, 7), "BEYKOZ"), (date(2026, 12, 9), "BEYKOZ"),
                          (date(2026, 12, 11), "MODA")])
        self.assertTrue(all(i.covered == 0 for i in imp))


class GrupcuStatusTests(unittest.TestCase):
    def test_grupcu_durumu_sabit_gibi_vardiya_uretir(self):
        p = Person(id=1, name="ALİ", role="Yağcı", status=STATUS_GROUP, shift_days=(0, 4), ship_id=1,
                   weekday_ships=((0, 1), (4, 2)))
        ctx = Context(people={1: p}, ships={}, calendar=HolidayCalendar())
        self.assertEqual(fixed_shift_dates(p, date(2026, 12, 7), date(2026, 12, 11), ctx),
                         {date(2026, 12, 7), date(2026, 12, 11)})


class ServesShipTests(unittest.TestCase):
    def test_ana_ve_grupcu_gemileri_kapsar(self):
        p = Person(id=1, name="ALİ", role="Yağcı", status=STATUS_GROUP, shift_days=(0, 4), ship_id=1,
                   weekday_ships=((4, 2),))
        self.assertTrue(p.serves_ship(1))
        self.assertTrue(p.serves_ship(2))
        self.assertFalse(p.serves_ship(3))

    def test_grupcu_olmayan_ana_gemi(self):
        q = Person(id=2, name="VELİ", role="Yağcı", status=STATUS_FIXED, shift_days=(1,), ship_id=3)
        self.assertTrue(q.serves_ship(3))
        self.assertFalse(q.serves_ship(1))
        self.assertFalse(Person(id=3, name="X", role="Yağcı", status="İzinci").serves_ship(1))
