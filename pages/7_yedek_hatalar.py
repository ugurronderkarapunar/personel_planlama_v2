"""Veri yedeği ve hata kayıtları."""
import io
import json
import zipfile
from datetime import datetime

import pandas as pd
import streamlit as st

from core.errors import LOG_FILE
from ui.common import get_repo, guarded, show_flash

from ui.auth_ui import require_admin  # noqa: E402
require_admin()
repo = get_repo()
show_flash()
st.title("Yedek ve hatalar")

st.subheader("Veri yedeği")
st.caption("Ücretsiz Supabase planında düzenli yedek yoktur. Arada bir yedek indirmeniz önerilir.")
with guarded():
    if st.button("Yedeği hazırla"):
        data = repo.export_all()
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        st.download_button("JSON olarak indir", json.dumps(data, ensure_ascii=False, indent=1, default=str),
                           file_name=f"personel_planlama_{stamp}.json", mime="application/json")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for table, rows in data.items():
                z.writestr(f"{table}.csv", pd.DataFrame(rows).to_csv(index=False))
        st.download_button("CSV (zip) olarak indir", buf.getvalue(),
                           file_name=f"personel_planlama_{stamp}.zip", mime="application/zip")

st.subheader("Son hatalar")
with guarded():
    errs = repo.recent_errors(50)
    if errs:
        st.dataframe(pd.DataFrame(errs)[["created_at", "code", "ref", "message", "detail"]],
                     use_container_width=True, hide_index=True)
    else:
        st.caption("Kayıtlı hata yok.")

if LOG_FILE.exists():
    with st.expander("Yerel log dosyası (son 30 satır)"):
        st.code("".join(LOG_FILE.read_text(encoding="utf-8").splitlines(True)[-30:]) or "boş")
