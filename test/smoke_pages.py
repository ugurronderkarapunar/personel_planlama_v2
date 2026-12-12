"""Duman testi: Streamlit kurulu olmayan ortamda sayfaları sahte 'streamlit' ile uçtan uca çalıştırır.

Çalıştırma: python -m tests.smoke_pages
Gerçek Streamlit davranışını DOĞRULAMAZ; yalnızca sayfa kodunda hata (NameError, yanlış çağrı vb.) arar.
"""
import runpy
import sys
import types
from datetime import date

from tests.fake_supabase import FakeClient


class Rerun(BaseException):
    pass


class Stop(BaseException):
    pass


class Fake:
    def __init__(self, press=()):
        self.press, self.session_state, self.secrets, self.out = set(press), {}, {}, []
        self.upload = None

    # bağlam yöneticisi gibi davranır
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: self._noop(name, *a, **k)

    def _noop(self, name, *a, **k):
        self.out.append((name, a[:1]))
        return self

    # özel davranışlar
    def cache_resource(self, *a, **k):
        if a and callable(a[0]):
            return a[0]
        return lambda f: f
    cache_data = cache_resource

    @property
    def sidebar(self):
        """Gerçek st.sidebar bir bileşendir ('with st.sidebar:' ile kullanılır)."""
        return Fake(self.press)

    def columns(self, spec, **k):
        n = spec if isinstance(spec, int) else len(spec)
        return [Fake(self.press) for _ in range(n)]

    def tabs(self, names): return [Fake(self.press) for _ in names]
    def stop(self): raise Stop()
    def rerun(self): raise Rerun()
    def navigation(self, pages): return Fake()

    def _pick(self, options, index=None, default=None):
        options = list(options)
        if default is not None:
            return default
        return options[index if index is not None else 0] if options else None

    def selectbox(self, label, options, index=0, **k): return self._pick(options, index)
    def radio(self, label, options, index=0, **k): return self._pick(options, index)
    def multiselect(self, label, options, default=None, **k): return list(default or [])
    def text_input(self, label, value="", **k): return value or "yeni isim soyisim"
    def number_input(self, label, value=0, **k): return value
    def text_area(self, label, value="", **k): return value
    def checkbox(self, label, value=False, **k): return value
    def date_input(self, label, value=None, **k): return value or date.today()
    def button(self, label, **k): return any(p in label for p in self.press)
    def form_submit_button(self, label, **k): return False
    def file_uploader(self, *a, **k): return self.upload
    def download_button(self, *a, **k): return False
    def form(self, *a, **k): return Fake(self.press)
    def expander(self, *a, **k): return Fake(self.press)
    def container(self, *a, **k): return Fake(self.press)
    def popover(self, *a, **k): return Fake(self.press)


def seeded_repo():
    from db.repo import Repo
    r = Repo(FakeClient())
    mt = r.add_machine_type("MAN 6L")["id"]
    a = r.add_ship("GEMİ A", False, "Kaptan")["id"]
    b = r.add_ship("GEMİ B", True, None)["id"]
    r.set_ship_machines(a, [mt]); r.set_ship_machines(b, [mt])
    base = {"shift_days": [], "yard_days": [], "yard_ship_id": None, "active": True}
    capt = r.save_person({**base, "full_name": "KAPTAN VELİ", "role": "Kaptan", "status": "Sabit",
                          "shift_days": [1, 3], "weekly_off": 6, "ship_id": a})
    for nm in ("AHMET YILMAZ", "BEKİR DEMİR", "CEMAL ŞAHİN"):
        pid = r.save_person({**base, "full_name": nm, "role": "Yağcı", "status": "İzinci",
                             "weekly_off": 6, "ship_id": None}, [b])
        r.save_opinion(capt, pid, 3, False, "")
    r.add_leave(capt, "Yıllık", date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10))
    return r


def run_page(path, repo, press=(), upload=None, session=None):
    fake = Fake(press)
    fake.upload = upload
    mod = types.ModuleType("streamlit")
    mod.__dict__.update({n: getattr(fake, n) for n in dir(Fake) if not n.startswith("_")})
    mod.session_state, mod.secrets = fake.session_state, fake.secrets
    fake.session_state.update(session or {})
    mod.__getattr__ = lambda n: getattr(fake, n)
    sys.modules["streamlit"] = mod
    for m in [m for m in sys.modules if m.startswith("ui.")]:
        del sys.modules[m]
    import ui.common as common
    common._repo = lambda: repo
    try:
        runpy.run_path(path, run_name="__main__")
        return "ok", fake
    except Rerun:
        return "rerun", fake
    except Stop:
        return "stop", fake


if __name__ == "__main__":
    import glob
    failed = 0
    for page in sorted(glob.glob("pages/*.py")) + ["app.py"]:
        try:
            status, _ = run_page(page, seeded_repo())
            print(f"{page:28s} {status}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            import traceback
            print(f"{page:28s} HATA: {type(exc).__name__}: {exc}")
            traceback.print_exc()
    # Veritabanı erişilemezken sayfalar yarım çizilmeden DURMALI (NameError olmamalı)
    from db.repo import Repo

    class Broken:
        def table(self, *_):
            raise RuntimeError("relation does not exist")

    for page in sorted(glob.glob("pages/*.py")):
        try:
            status, _ = run_page(page, Repo(Broken()))
            print(f"[db bozuk] {page:24s} {status}")
            if page.endswith(("7_yedek_hatalar.py", "13_ayarlar.py")):  # tanı sayfaları açık kalır
                continue
            assert status == "stop", f"{page} durmadı: {status}"
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"[db bozuk] {page:24s} HATA: {type(exc).__name__}: {exc}")
    # Yeni özelliklerin düğme akışları
    repo = seeded_repo()
    st_, fk = run_page("pages/11_raporlar.py", repo, press={"hazırla"})
    built = [k for k in fk.session_state if str(k).startswith("rep_")]
    print("raporlar:", st_, "uretilen:", len(built))
    assert len(built) == 6 and all(fk.session_state[k][:2] in (b"%P", b"PK") for k in built)
    st_, _ = run_page("pages/13_ayarlar.py", repo, press={"Kuralları kaydet"})
    print("ayarlar kaydet:", st_, repo.settings().get("monthly_capacity"))
    assert repo.settings().get("monthly_capacity") == "72"
    st_, _ = run_page("pages/13_ayarlar.py", repo, press={"Dosyadaki bayramları"})
    print("takvim ice aktar:", st_, len(repo.holidays()))
    assert len(repo.holidays()) > 20
    st_, _ = run_page("pages/10_cok_gunlu_plan.py", repo, press={"Planı hazırla", "Planı kaydet"})
    print("cok gunlu plan:", st_, "atama:", len(repo.assignments()))
    # Takas: iki atama oluştur, sayfadan uygula
    from datetime import date as _d
    from core.holidays_tr import HolidayCalendar
    from services.assign import assign_person
    repo = seeded_repo()
    ships = {s_["name"]: s_["id"] for s_ in repo.ships()}
    who = [p_["id"] for p_ in repo.personnel() if p_["role"] == "Yağcı"]
    d0 = _d.today()
    assign_person(repo, HolidayCalendar(), who[0], ships["GEMİ A"], d0)
    assign_person(repo, HolidayCalendar(), who[1], ships["GEMİ B"], d0)
    before = sorted((r["personnel_id"], r["ship_id"]) for r in repo.assignments())
    st_, _ = run_page("pages/15_takas.py", repo, press={"Takası uygula"})
    after = sorted((r["personnel_id"], r["ship_id"]) for r in repo.assignments())
    print("takas:", st_, "degisti:", before != after)
    # Kişi ve sapma sayfaları veriyle
    for pg in ("pages/14_kisi.py", "pages/16_sapma.py"):
        print(pg, run_page(pg, repo)[0])
    # Excel'den toplu yükleme ve silinenleri geri getirme (Personel sayfası)
    from services.imports import template_xlsx

    class Up:
        def getvalue(self): return template_xlsx()
    repo = seeded_repo()
    n0 = len(repo.personnel())
    st_, _ = run_page("pages/2_personel.py", repo, press={"kişiyi içe aktar"}, upload=Up())
    print("toplu yukleme:", st_, "eklenen:", len(repo.personnel()) - n0)
    # Görüşler: yönetici oturumuyla sayfa çizilmeli (oturumsuz sayfa durur)
    admin = {"auth_user": {"id": 1, "username": "uygur", "display_name": "Uğur Karapunar",
                           "manages": ["Kaptan", "Çarkçı", "Yağcı", "Güverte Lt.", "Gemici"],
                           "views": ["Kaptan", "Çarkçı", "Yağcı", "Güverte Lt.", "Gemici"],
                           "is_admin": True, "active": True}}
    st_g, _ = run_page("pages/4_gorusler.py", repo, session=admin)
    print("gorusler (yonetici):", st_g)
    assert st_g == "ok", st_g
    # şablondaki AHMET YILMAZ örnek veride zaten var -> atlanır; MEHMET KAYA ve grupçu ALİ YAĞCI eklenir
    assert len(repo.personnel()) - n0 == 2
    victim = next(p_["id"] for p_ in repo.personnel() if p_["full_name"] == "AHMET YILMAZ")
    repo.delete_person(victim)
    assert victim not in [p_["id"] for p_ in repo.personnel()]
    st_, _ = run_page("pages/2_personel.py", repo, press={"Geri getir"})
    print("geri getir:", st_, victim in [p_["id"] for p_ in repo.personnel()])
    assert victim in [p_["id"] for p_ in repo.personnel()]
    # Öneri akışı: "Aday öner" -> "Seç" -> atama kaydı
    repo = seeded_repo()
    st_, _ = run_page("pages/5_oneri.py", repo, press={"Aday öner", "Seç"})
    n = len(repo.assignments())
    print("oneri akisi:", st_, "atama sayisi:", n)
    assert st_ == "rerun" and n == 1, "Seç düğmesi atama yapmadı"
    logs = repo.suggestion_logs()
    print("secim gunlugu:", len(logs), "sira:", logs[0]["chosen_rank"] if logs else None)
    assert len(logs) == 1 and logs[0]["chosen_rank"] == 1, "Seçim günlüğe yazılmadı"
    st_, _ = run_page("pages/16_sapma.py", repo)
    print("sapma raporu (kayitli):", st_)
    assert st_ == "ok"
    sys.exit(1 if failed else 0)
