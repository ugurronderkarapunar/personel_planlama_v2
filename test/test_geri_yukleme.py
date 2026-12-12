"""Yedekten geri yükleme: yalnızca eksik kayıtları ekler, mevcut kayıtların üzerine yazmaz."""
import unittest

from db.repo import Repo
from services.restore import plan_restore, restore_backup
from tests.fake_supabase import FakeClient
from tests.smoke_pages import seeded_repo


class PlanRestoreTests(unittest.TestCase):
    def test_id_olan_tabloda_eksikler_eklenir_mevcutlar_atlanir(self):
        current = {"ships": [{"id": 1, "name": "A"}]}
        backup = {"ships": [{"id": 1, "name": "A"}, {"id": 2, "name": "B"}]}
        plan = plan_restore(current, backup, ["ships"])
        new, skipped = plan["ships"]
        self.assertEqual(new, [{"id": 2, "name": "B"}])
        self.assertEqual(skipped, 1)

    def test_id_olmayan_tabloda_ayni_satir_tekrar_eklenmez(self):
        current = {"ship_machines": [{"ship_id": 1, "machine_type_id": 1}]}
        backup = {"ship_machines": [{"ship_id": 1, "machine_type_id": 1},
                                    {"ship_id": 1, "machine_type_id": 2}]}
        new, skipped = plan_restore(current, backup, ["ship_machines"])["ship_machines"]
        self.assertEqual(new, [{"ship_id": 1, "machine_type_id": 2}])
        self.assertEqual(skipped, 1)

    def test_yedekte_olmayan_tablo_bos_plan(self):
        self.assertEqual(plan_restore({}, {}, ["ships"])["ships"], ([], 0))


class RestoreRoundTripTests(unittest.TestCase):
    def test_yedek_bos_veritabanina_geri_yuklenir_ve_tekrar_etkisizdir(self):
        original = seeded_repo()
        backup = original.export_all()
        fresh = Repo(FakeClient(), cache_ttl=0)

        report = restore_backup(fresh, backup)
        self.assertEqual(sorted(s["name"] for s in fresh.ships()), sorted(s["name"] for s in original.ships()))
        self.assertEqual(len(fresh.personnel()), len(original.personnel()))
        self.assertGreater(report["ships"][0], 0)

        again = restore_backup(fresh, backup)  # ikinci kez: hiçbir şey eklenmemeli
        self.assertEqual(sum(v[0] for v in again.values()), 0)
        self.assertEqual(len(fresh.personnel()), len(original.personnel()))


if __name__ == "__main__":
    unittest.main()
