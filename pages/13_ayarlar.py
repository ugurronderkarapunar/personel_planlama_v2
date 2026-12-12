"""Ayarlar: kurallar (72 saat, haftalık 3 vb.), bayram takvimi ve sistem kontrolü."""
from datetime import date

import streamlit as st

from core.version import APP_VERSION, RELEASE_DATE
from core.settings import DEFAULT_RULES, RULE_META, Rules, rules_to_dict, validate_rules
from services.context_builder import holidays_file_entries, load_rules
from ui.common import fetch, flash, fmt_date, get_repo, guarded, show_flash
from ui.render import records

repo = get_repo()
show_flash()
st.title("Ayarlar")

tab_rules, tab_cal, tab_sys, tab_phone = st.tabs(["Kurallar", "Bayram takvimi", "Sistem kontrolü", "Telefona ekle"])

# ---------------- Kurallar ----------------
with tab_rules:
    if not repo.table_exists("settings"):
        st.error("Ayarlar tablosu henüz oluşturulmamış. Supabase > SQL Editor'de `supabase/migration_v2.sql` "
                 "dosyasını çalıştırın. O zamana kadar varsayılan kurallar geçerlidir.")
    current = load_rules(repo)
    st.caption("Değişiklikler öneri, saat hesabı ve uyarılara hemen yansır. Geçmiş atamalar silinmez.")
    values = {}
    for name, (label, lo, hi, hint) in RULE_META.items():
        if (lo, hi) == (0, 1):   # aç/kapa ayarı
            values[name] = int(st.checkbox(label, value=bool(getattr(current, name)), help=hint or None,
                                           key="rule_" + name))
        else:
            values[name] = st.number_input(label, min_value=lo, max_value=hi, step=1,
                                           value=getattr(current, name), help=hint or None, key="rule_" + name)
    c1, c2 = st.columns(2)
    if c1.button("Kuralları kaydet", type="primary", use_container_width=True):
        with guarded():
            new = validate_rules(Rules(**{k: int(v) for k, v in values.items()}))
            changed = ", ".join(f"{RULE_META[k][0]}: {getattr(current, k)} → {v}"
                                for k, v in rules_to_dict(new).items() if v != getattr(current, k))
            repo.save_settings(rules_to_dict(new), changed)
            flash("Kurallar kaydedildi." if changed else "Değişiklik yok.")
            st.rerun()
    if c2.button("Varsayılana dön", use_container_width=True):
        with guarded():
            repo.save_settings(rules_to_dict(DEFAULT_RULES), "varsayılana dönüldü")
            for name in RULE_META:
                st.session_state.pop("rule_" + name, None)
            flash("Varsayılan kurallar (6 saat, haftada 3 vardiya, 72 saat) geri yüklendi.")
            st.rerun()
    st.caption("Personelin vardiya günü sayısı (en fazla 3, ardışık olmayan) bu ayarlardan bağımsızdır.")

# ---------------- Bayram takvimi ----------------
with tab_cal:
    if not repo.table_exists("holidays"):
        st.error("Takvim tablosu henüz oluşturulmamış. `supabase/migration_v2.sql` dosyasını çalıştırın.")
    else:
        rows = fetch(repo.holidays)
        TYPE_LABEL = {"arefe": "Arefe", "bayram": "Bayram", "resmi_tatil": "Resmi tatil (bayram gibi hesaplanır)"}
        if not rows:
            st.info("Takvim şu an `config/holidays.json` dosyasından okunuyor. Ekrandan düzenlemek için "
                    "önce dosyadaki kayıtları veritabanına aktarın.")
            if st.button("Dosyadaki bayramları veritabanına aktar", type="primary"):
                with guarded():
                    n = repo.import_holidays(holidays_file_entries())
                    flash(f"{n} kayıt aktarıldı. Artık takvim buradan düzenlenir.")
                    st.rerun()
        else:
            years = sorted({int(str(r["holiday_date"])[:4]) for r in rows} | {date.today().year, date.today().year + 1})
            year = st.selectbox("Yıl", years, index=years.index(date.today().year))
            shown = [r for r in rows if str(r["holiday_date"]).startswith(str(year))]
            records([{"Tarih": fmt_date(date.fromisoformat(str(r["holiday_date"])[:10])),
                      "Tür": TYPE_LABEL[r["type"]].split(" (")[0], "Ad": r["name"]} for r in shown],
                    "Tarih", key="hol")
            if not shown:
                st.warning(f"{year} yılı için kayıt yok. Aşağıdan ekleyin; bu yıl için bayram/arefe saatleri "
                           "hesaplanmaz.")

        st.subheader("Gün ekle veya düzelt")
        st.caption("Aynı tarihe ikinci kez kayıt girerseniz mevcut kayıt güncellenir. "
                   "Bir gün hem arefe hem bayramsa arefe seçin.")
        d = st.date_input("Tarih", value=date.today(), format="DD.MM.YYYY", key="hol_date")
        kind = st.selectbox("Tür", list(TYPE_LABEL), format_func=TYPE_LABEL.get)
        name = st.text_input("Ad (ör. Kurban Bayramı 2. gün)")
        if st.button("Kaydet", key="hol_save", type="primary"):
            with guarded():
                repo.save_holiday(d, kind, name)
                flash("Takvim güncellendi.")
                st.rerun()
        if rows:
            hid = st.selectbox("Silinecek gün", [r["id"] for r in rows],
                               format_func=lambda i: next(
                                   f'{str(r["holiday_date"])[:10]} {r["type"]} {r["name"]}' for r in rows if r["id"] == i))
            if st.checkbox("Silmeyi onaylıyorum", key="hol_conf") and st.button("Günü sil"):
                with guarded():
                    repo.delete_holiday(hid)
                    flash("Gün silindi.")
                    st.rerun()

# ---------------- Sistem kontrolü ----------------
with tab_sys:
    st.caption("Kurulum sorunlarında ilk bakılacak yer.")
    st.write(f"Uygulama sürümü: **{APP_VERSION}** ({RELEASE_DATE}). Geri dönüş için SURUMLEME.md dosyasına bakın.")
    ALL = list(repo.TABLES) + ["error_logs"] + list(repo.NEW_TABLES)
    missing = []
    for t in ALL:
        ok = repo.table_exists(t)
        st.write(("✅ " if ok else "❌ ") + t)
        if not ok:
            missing.append(t)
    if missing:
        base = [t for t in missing if t not in repo.NEW_TABLES and t != "error_logs"]
        if base or "error_logs" in missing:
            st.error("Temel tablolar eksik: `supabase/schema.sql` dosyasını SQL Editor'de çalıştırın.")
        if any(t in repo.NEW_TABLES for t in missing):
            st.warning("Yeni özellik tabloları eksik: `supabase/migration_v2.sql` dosyasını çalıştırın.")
    else:
        st.success("Tüm tablolar mevcut.")

    st.subheader("Özellik uyumluluğu")
    features = [
        ("Ayarlanabilir kurallar, bayram takvimi, izin hakkı, geçmiş",
         all(repo.table_exists(t) for t in ("settings", "holidays", "leave_balances", "audit_log")), "migration_v2.sql"),
        ("Gemi başına gereken yağcı", repo.column_exists("ships", "required_oilers"), "migration_v3.sql"),
        ("Silinen personeli geri getirme", repo.column_exists("personnel", "deleted_at"), "migration_v3.sql"),
        ("Grupçu gün-gemi eşleşmesi", repo.column_exists("personnel", "weekday_ships"), "migration_v4.sql"),
        ("Sapma raporu", repo.table_exists("suggestion_log"), "migration_v3.sql"),
    ]
    for label, ok, mig in features:
        st.write(("✅ " if ok else "⚠️ ") + label + ("" if ok else f" (devre dışı: supabase/{mig} çalıştırılmalı)"))

    st.subheader("Yazma testi")
    st.caption("Anahtarın yazma yetkisi var mı? `row-level security` hatası alıyorsanız anahtar "
               "`service_role` değildir.")
    if st.button("Yazma testini çalıştır"):
        try:
            repo.c.table("error_logs").insert({"code": "TEST", "ref": "test", "message": "yazma testi",
                                               "detail": ""}).execute()
            st.success("Yazma başarılı. Anahtar doğru.")
        except Exception as exc:  # noqa: BLE001
            st.error("Yazma başarısız.")
            st.code(str(exc))

    st.subheader("Yedekten geri yükle")
    st.caption("Haftalık yedek dosyasını (JSON) yükleyin. Yalnızca veritabanında OLMAYAN kayıtlar eklenir; "
               "mevcut kayıtlar değişmez ve hiçbir şey silinmez.")
    yedek = st.file_uploader("Yedek dosyası (.json)", type=["json"], key="restore_file")
    if yedek is not None:
        import json
        from services.restore import plan_restore, restore_backup, restore_order
        try:
            backup = json.loads(yedek.getvalue().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            backup = None
            st.error("Dosya okunamadı; geçerli bir yedek JSON'u değil.")
        if isinstance(backup, dict):
            plan = plan_restore(repo.export_all(), backup, restore_order())
            records([{"Tablo": t, "Eklenecek": len(new), "Zaten var": skipped}
                     for t, (new, skipped) in plan.items() if new or skipped], "Tablo", key="restore_prev")
            if any(new for new, _ in plan.values()):
                ok = st.checkbox("Eksik kayıtların eklenmesini onaylıyorum", key="restore_ok")
                if st.button("Eksikleri geri yükle", type="primary", disabled=not ok, key="restore_go"):
                    with guarded():
                        restore_backup(repo, backup)
                        flash("Geri yükleme tamamlandı.")
                        st.rerun()
            else:
                st.info("Yedekte veritabanında olmayan kayıt yok.")

# ---------------- Telefona ekle ----------------
with tab_phone:
    st.caption("Uygulamayı telefonun ana ekranına kısayol olarak ekleyebilirsiniz. Menü adları telefon ve tarayıcı "
               "sürümüne göre biraz değişebilir.")
    st.markdown("""
**iPhone (Safari)**
1. Uygulamanın adresini **Safari**'de açın (Chrome'da bu seçenek farklıdır).
2. Alttaki **Paylaş** düğmesine (kare ve yukarı ok) dokunun.
3. **Ana Ekrana Ekle** seçeneğini bulup **Ekle**'ye dokunun.

**Android (Chrome)**
1. Uygulamanın adresini **Chrome**'da açın.
2. Sağ üstteki **⋮** menüsüne dokunun.
3. **Ana ekrana ekle** (veya **Uygulamayı yükle**) seçeneğine, sonra **Ekle**'ye dokunun.
""")
    st.info("Bu bir kısayoldur; uygulama yine tarayıcı altyapısıyla açılır. Streamlit Cloud ücretsiz uygulamaları bir süre "
            "kullanılmazsa uyutur: \"Bu uygulamayı yeniden başlat\" düğmesi çıkarsa dokunup bir dakika kadar bekleyin. "
            "Uygulama özel (private) ise telefonda da giriş yapmanız istenir.")
