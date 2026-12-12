"""Değişiklik geçmişi: kim kimi ne zaman atadı, neler değişti."""
import streamlit as st

from ui.common import fetch, fmt_ts, get_repo, show_flash
from ui.render import records

from ui.auth_ui import require_admin  # noqa: E402
require_admin()
repo = get_repo()
show_flash()
st.title("Geçmiş")

if not repo.table_exists("audit_log"):
    st.error("Geçmiş tablosu henüz oluşturulmamış. Supabase > SQL Editor'de `supabase/migration_v2.sql` "
             "dosyasını çalıştırın.")
    st.stop()

rows = fetch(repo.audit_log)
if not rows:
    st.info("Henüz kayıt yok. Atama, personel, izin gibi değişiklikler burada listelenir.")
    st.stop()

actions = sorted({r["action"] for r in rows})
c1, c2 = st.columns([2, 2])
chosen = c1.multiselect("İşlem türü", actions, default=actions)
text = c2.text_input("Ara (isim, gemi, tarih)")
view = [{"Zaman": fmt_ts(r["created_at"]), "İşlem": r["action"], "Ayrıntı": r["summary"]}
        for r in rows if r["action"] in chosen and text.lower() in (r["summary"] or "").lower()]
st.caption(f"{len(view)} kayıt (en yeni üstte, son 300 değişiklik)")
records(view, "Ayrıntı", key="hist")
