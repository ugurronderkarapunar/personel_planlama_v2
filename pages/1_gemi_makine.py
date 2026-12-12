"""Gemi, makine tipi ve eşleştirme sayfası."""
import pandas as pd
import streamlit as st

from core.importer import parse_ship_rows
from services.imports import apply_ship_import, read_ship_xlsx, ship_template_xlsx
from ui.common import fetch, flash, get_repo, guarded, show_flash

from ui.auth_ui import require_admin  # noqa: E402
require_admin()
repo = get_repo()
show_flash()
st.title("Gemi ve makine")

DM_OPTIONS = [None, "Kaptan", "Çarkçı"]
DM_LABEL = {None: "Belirtilmedi", "Kaptan": "Kaptan", "Çarkçı": "Çarkçı"}

ships, machines, links = fetch(repo.ships, repo.machine_types, repo.ship_machines)

tab_ship, tab_machine, tab_link = st.tabs(["Gemiler", "Makine tipleri", "Eşleştirme"])

# ---------------- Gemiler ----------------
with tab_ship:
    with st.expander("Excel ile toplu gemi yükleme"):
        st.caption("Şablondaki Gemi Adı ve Makine Tipi sütunlarını doldurup yükleyin. "
                   "Makine tipleri yoksa otomatik oluşturulur.")
        st.download_button("Gemi şablonunu indir (Excel)", ship_template_xlsx(),
                           file_name="gemi_sablonu.xlsx")
        up = st.file_uploader("Doldurulmuş gemi Excel dosyası (.xlsx)", type=["xlsx"], key="ship_imp_file")
        if up is not None and st.button("Dosyayı yükle", type="primary", key="ship_imp_go"):
            with guarded():
                res = parse_ship_rows(read_ship_xlsx(up.getvalue()))
                if res.errors:
                    for e in res.errors:
                        st.error(e)
                    st.warning("Hatalar düzeltilmeden hiçbir gemi yüklenmedi.")
                else:
                    stats = apply_ship_import(repo, res.items)
                    flash(f"Gemi yükleme tamamlandı: {stats['gemi_eklendi']} yeni gemi, "
                          f"{stats['gemi_guncellendi']} mevcut gemi güncellendi, "
                          f"{stats['makine_eklendi']} yeni makine tipi.")
                    st.rerun()

    st.subheader("Gemi ekle")
    with st.form("ship_add", clear_on_submit=True):
        name = st.text_input("Gemi adı")
        yard = st.checkbox("Tersanede")
        dm = st.selectbox("Görüşü öncelikli olan (karar verici)", DM_OPTIONS, format_func=DM_LABEL.get,
                          help="Bu geminin yağcı vetosunda kimin sözü geçerli olacak.")
        req = st.number_input("Vardiya gününde gereken en az yağcı (0 = belirtilmedi)", min_value=0,
                              max_value=10, value=0, help="Tanımlarsanız günlük durumda eksik, bu sayıya göre hesaplanır.")
        if st.form_submit_button("Gemiyi ekle", type="primary"):
            with guarded():
                if not name.strip():
                    st.warning("Gemi adı boş olamaz.")
                else:
                    repo.add_ship(name, yard, dm, int(req) or None)
                    flash("Gemi eklendi.")
                    st.rerun()

    if ships:
        st.subheader("Gemi düzelt veya sil")
        sid = st.selectbox("Gemi", [s["id"] for s in ships],
                           format_func=lambda i: next(s["name"] for s in ships if s["id"] == i))
        cur = next(s for s in ships if s["id"] == sid)
        n2 = st.text_input("Gemi adı", value=cur["name"], key=f"sn{sid}")
        y2 = st.checkbox("Tersanede", value=cur["in_shipyard"], key=f"sy{sid}")
        d2 = st.selectbox("Karar verici", DM_OPTIONS, index=DM_OPTIONS.index(cur.get("decision_maker")),
                          format_func=DM_LABEL.get, key=f"sd{sid}")
        r2 = st.number_input("Gereken en az yağcı (0 = belirtilmedi)", min_value=0, max_value=10,
                             value=int(cur.get("required_oilers") or 0), key=f"sr{sid}")
        c1, c2 = st.columns(2)
        if c1.button("Değişiklikleri kaydet", key=f"ssave{sid}", type="primary"):
            with guarded():
                repo.update_ship(sid, n2, y2, d2, int(r2) or None)
                flash("Gemi güncellendi.")
                st.rerun()
        confirm = c2.checkbox("Silmeyi onaylıyorum", key=f"sconf{sid}")
        if c2.button("Gemiyi sil", key=f"sdel{sid}", disabled=not confirm):
            with guarded():
                repo.delete_ship(sid)
                flash("Gemi silindi.")
                st.rerun()

        st.dataframe(pd.DataFrame([{
            "Gemi": s["name"], "Konum": "Tersanede" if s["in_shipyard"] else "Dışarıda",
            "Karar verici": DM_LABEL[s.get("decision_maker")],
            "Gereken yağcı": s.get("required_oilers") or "—"} for s in ships]),
            use_container_width=True, hide_index=True)
    else:
        st.info("Henüz gemi yok. Yukarıdan ilk gemiyi ekleyin.")

# ---------------- Makine tipleri ----------------
with tab_machine:
    with st.form("mt_add", clear_on_submit=True):
        mname = st.text_input("Makine tipi adı")
        if st.form_submit_button("Makine tipini ekle", type="primary"):
            with guarded():
                if not mname.strip():
                    st.warning("Makine tipi adı boş olamaz.")
                else:
                    repo.add_machine_type(mname)
                    flash("Makine tipi eklendi.")
                    st.rerun()
    if machines:
        mid = st.selectbox("Silinecek makine tipi", [m["id"] for m in machines],
                           format_func=lambda i: next(m["name"] for m in machines if m["id"] == i))
        ok = st.checkbox("Silmeyi onaylıyorum", key="mt_conf")
        if st.button("Makine tipini sil", disabled=not ok):
            with guarded():
                repo.delete_machine_type(mid)
                flash("Makine tipi silindi.")
                st.rerun()
        st.dataframe(pd.DataFrame({"Makine tipi": [m["name"] for m in machines]}),
                     use_container_width=True, hide_index=True)
    else:
        st.info("Henüz makine tipi yok.")

# ---------------- Eşleştirme ----------------
with tab_link:
    if not ships or not machines:
        st.info("Eşleştirme için en az bir gemi ve bir makine tipi gerekir.")
    else:
        sid = st.selectbox("Gemi", [s["id"] for s in ships], key="link_ship",
                           format_func=lambda i: next(s["name"] for s in ships if s["id"] == i))
        current = [l["machine_type_id"] for l in links if l["ship_id"] == sid]
        picked = st.multiselect("Bu geminin makine tipleri", [m["id"] for m in machines],
                                default=current, key=f"link{sid}",
                                format_func=lambda i: next(m["name"] for m in machines if m["id"] == i))
        if st.button("Eşleştirmeyi kaydet", type="primary"):
            with guarded():
                repo.set_ship_machines(sid, picked)
                flash("Eşleştirme kaydedildi.")
                st.rerun()
        st.caption("Aynı makine tipini kullanan gemiler, yağcı önerisinde birbirinin geçmişi sayılır.")
