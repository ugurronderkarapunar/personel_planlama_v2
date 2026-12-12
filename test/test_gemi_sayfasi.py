"""Gemi ve makine sayfası: Excel ile toplu gemi yükleme akışının uçtan uca testi (sahte Streamlit ile)."""
import unittest

from services.imports import ship_template_xlsx
from tests.smoke_pages import run_page, seeded_repo


ADMIN = {"auth_user": {"id": 1, "username": "ugur", "display_name": "Uğur", "is_admin": True,
                       "manages": [], "views": [], "active": True}}
TEKNIK = {"auth_user": {"id": 2, "username": "tevfik", "display_name": "Tevfik", "is_admin": False,
                        "manages": ["Yağcı"], "views": ["Yağcı", "Çarkçı"], "active": True}}


class _Upload:
    def __init__(self, data):
        self._data = data

    def getvalue(self):
        return self._data


def _sheet_bytes(rows):
    """Şablonla aynı yapıda, verilen satırları içeren bir gemi dosyası üretir."""
    import io
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(["Gemi Adı", "Makine Tipi"])
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class GemiSayfasiYuklemeTests(unittest.TestCase):
    def test_sablon_indirme_akisi_calisir(self):
        repo = seeded_repo()
        status, fake = run_page("pages/1_gemi_makine.py", repo, session=ADMIN)
        self.assertEqual(status, "ok")
        self.assertTrue(ship_template_xlsx())

    def test_yonetici_olmayan_gemi_sayfasini_acamaz(self):
        status, _ = run_page("pages/1_gemi_makine.py", seeded_repo(), session=TEKNIK)
        self.assertEqual(status, "stop")

    def test_excel_yukleme_yeni_gemi_ve_makine_ekler(self):
        repo = seeded_repo()
        data = _sheet_bytes([("GEMİ C", "MAN 6L, YENİ MAKİNE"), ("GEMİ C", "")])
        status, _ = run_page("pages/1_gemi_makine.py", repo,
                             press=("Dosyayı yükle",), upload=_Upload(data), session=ADMIN)
        self.assertEqual(status, "rerun")
        names = {s["name"] for s in repo.ships()}
        self.assertIn("GEMİ C", names)
        self.assertIn("YENİ MAKİNE", {m["name"] for m in repo.machine_types()})
        new_id = next(s["id"] for s in repo.ships() if s["name"] == "GEMİ C")
        self.assertEqual(len([l for l in repo.ship_machines() if l["ship_id"] == new_id]), 2)


if __name__ == "__main__":
    unittest.main()
