"""Sapma raporu: sistemin ilk önerisi ile sizin seçiminiz arasındaki fark."""
import pandas as pd
import streamlit as st

from core.deviation import summarize
from ui.common import fetch, get_repo, show_flash
from ui.render import records

repo = get_repo()
show_flash()
st.title("Sapma raporu")
st.caption("Öneri sayfasında bir aday seçtiğinizde, sistemin ilk önerisi ve seçiminiz kaydedilir. "
           "İlk öneriden sık sapıyorsanız kurallar (puanlar, adil dağılım, vetolar) gerçek tercihinizi "
           "yansıtmıyor olabilir.")

if not repo.table_exists("suggestion_log"):
    st.error("Sapma tablosu henüz oluşturulmamış. Supabase > SQL Editor'de `supabase/migration_v3.sql` "
             "dosyasını çalıştırın.")
    st.stop()

rows = fetch(repo.suggestion_logs)
if not rows:
    st.info("Henüz kayıt yok. Öneri sayfasından bir aday seçtikçe burada birikir.")
    st.stop()

s = summarize(rows)
m = st.columns(3)
m[0].metric("Toplam seçim", s["total"])
m[1].metric("İlk öneriye uyma", f"%{round(s['follow_rate'] * 100)}")
m[2].metric("Farklı seçim", s["deviated"])
if s["avg_score_gap"] is not None:
    st.caption(f"Farklı seçilen adaylar, ilk öneriden ortalama {s['avg_score_gap']:.1f} puan düşüktü.")

st.subheader("Seçilen sıra")
st.caption("1 = sistemin ilk önerisi.")
st.bar_chart(pd.Series(s["by_rank"], name="Seçim sayısı"))

if s["deviated"]:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Sık atlanan ilk öneriler")
        st.dataframe(pd.DataFrame(s["skipped_top"], columns=["Kişi", "Kaç kez atlandı"]),
                     use_container_width=True, hide_index=True)
    with c2:
        st.subheader("Onun yerine seçilenler")
        st.dataframe(pd.DataFrame(s["chosen_instead"], columns=["Kişi", "Kaç kez seçildi"]),
                     use_container_width=True, hide_index=True)
    if s["follow_rate"] is not None and s["follow_rate"] < 0.6 and s["total"] >= 10:
        st.warning("İlk öneriye uyma oranı düşük. Atlanan kişilerin görüşlerini ve puanlarını gözden geçirin; "
                   "Ayarlar'dan adil dağılımı açıp denemek de bir seçenektir.")

if s["reasons"]:
    st.subheader("Yazılan nedenler")
    records([{"Tarih": str(d)[:10], "Seçilen": who, "Neden": why} for d, who, why in s["reasons"]],
            "Tarih", key="dev_reason")
