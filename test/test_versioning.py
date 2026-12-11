"""Sürümleme güvenceleri: sürüm/günlük uyumu, yalnızca eklemeli migration'lar, şema eşliği."""
import re
import unittest
from pathlib import Path

from core.version import APP_VERSION
from db.repo import Repo

ROOT = Path(__file__).resolve().parent.parent


def statements(sql: str) -> list:
    lines = [l for l in sql.splitlines() if not l.strip().startswith("--")]
    return [s.strip().lower() for s in "\n".join(lines).split(";") if s.strip()]


class VersionTests(unittest.TestCase):
    def test_surum_bicimi(self):
        self.assertRegex(APP_VERSION, r"^\d+\.\d+\.\d+$")

    def test_changelog_guncel_surumu_iceriyor(self):
        log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertTrue(any(l.startswith(f"## {APP_VERSION}") for l in log.splitlines()),
                        f"CHANGELOG.md içinde '## {APP_VERSION}' başlığı yok")

    def test_changelog_en_ustte_guncel_surum(self):
        heads = [l for l in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines() if l.startswith("## ")]
        self.assertTrue(heads[0].startswith(f"## {APP_VERSION}"))

    def test_surumleme_rehberi_var(self):
        self.assertTrue((ROOT / "SURUMLEME.md").exists())

    def test_test_dosyalari_repoda_ve_gecerli(self):
        from openpyxl import load_workbook
        wb = load_workbook(ROOT / "docs" / "Personel_Planlama_Test_Senaryolari.xlsx")
        self.assertEqual(wb.sheetnames, ["Okuyun", "Özet", "Test verisi", "Senaryolar", "Hata kaydı"])
        nos = [r[0] for r in wb["Senaryolar"].iter_rows(min_row=5, max_col=1, values_only=True) if r[0]]
        self.assertGreaterEqual(len(nos), 200)
        self.assertEqual(len(nos), len(set(nos)), "yinelenen senaryo numarası")

    def test_hazir_personel_dosyasi_iceri_aktarilabilir(self):
        from core.importer import parse_rows
        from services.imports import read_xlsx
        rows = read_xlsx((ROOT / "docs" / "personel_test_verisi.xlsx").read_bytes())
        res = parse_rows(rows, {"TEST-A": 1, "TEST-B": 2, "TEST-C": 3}, [])
        self.assertEqual((len(res.valid), res.errors), (12, []))


class MigrationSafetyTests(unittest.TestCase):
    FORBIDDEN = [r"\bdrop\b", r"\btruncate\b", r"\bdelete\s+from\b", r"\brename\b",
                 r"alter\s+table\s+\S+\s+alter\s+column", r"\bupdate\s+\S+\s+set\b"]

    def migrations(self):
        files = sorted((ROOT / "supabase").glob("migration_v*.sql"))
        self.assertGreaterEqual(len(files), 2)
        return files

    def test_migrationlar_yalnizca_ekleme_yapar(self):
        for f in self.migrations():
            for stmt in statements(f.read_text(encoding="utf-8")):
                for pat in self.FORBIDDEN:
                    self.assertIsNone(re.search(pat, stmt), f"{f.name}: yıkıcı ifade: {stmt[:80]}")

    def test_not_null_sutun_varsayilanli_olmali(self):
        """Eski kod yeni sütunu bilmeden satır eklerse, NOT NULL + varsayılansız sütun onu bozar."""
        for f in self.migrations():
            for stmt in statements(f.read_text(encoding="utf-8")):
                if "add column" in stmt and "not null" in stmt:
                    self.assertIn("default", stmt, f"{f.name}: NOT NULL sütun varsayılansız: {stmt[:80]}")

    def test_yeni_kurulum_semasi_tum_tablolari_ve_sutunlari_icerir(self):
        schema = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
        for t in (*Repo.TABLES, *Repo.OPTIONAL_TABLES, "error_logs"):
            self.assertIn(f"create table if not exists {t} ", schema, f"schema.sql içinde {t} yok")
        self.assertIn("required_oilers", schema)
        self.assertIn("deleted_at", schema)

    def test_migrationdaki_tablolar_semada_da_var(self):
        schema = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
        for f in self.migrations():
            for t in re.findall(r"create table if not exists (\w+)", f.read_text(encoding="utf-8").lower()):
                self.assertIn(f"create table if not exists {t} ", schema, f"{f.name}: {t} schema.sql'de yok")


class ColumnCheckTests(unittest.TestCase):
    def test_sutun_yoksa_false(self):
        from tests.fake_supabase import FakeClient

        class NoCol(FakeClient):
            def table(self, name):
                q = super().table(name)
                orig = q.select
                def select(*cols):
                    if "deleted_at" in cols:
                        raise RuntimeError("column does not exist")
                    return orig(*cols)
                q.select = select
                return q
        repo = Repo(NoCol())
        self.assertFalse(repo.column_exists("personnel", "deleted_at"))
        self.assertTrue(repo.column_exists("personnel", "full_name"))


if __name__ == "__main__":
    unittest.main()
