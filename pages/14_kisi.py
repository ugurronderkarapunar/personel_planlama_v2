"""Kişi sayfası: bir personelin takvimi, saatleri, izin bakiyesi, görüşleri ve geçmişi tek ekranda."""
from datetime import date

import streamlit as st

from core.alerts import build_alerts
from core.constants import ROLE_OILER, WEEKDAYS
from core.grid import person_cells
from core.hours import month_summary
from core.leave_balance import annual_days_used, remaining
from core.reporting import cell_label, ship_codes
from core.schedule import iter_days, month_bounds
from ui.common import fmt_date, get_repo, load_ctx, show_flash
from ui.render import grid_html, legend_html, records

repo = get_repo()
show_flash()
st.title("Kişi")

ctx = load_ctx()
people = sorted((p for p in ctx.people.values()), key=lambda p: p.name)
if not people:
    st.info("Henüz personel yok.")
    st.stop()

pid = st.selectbox("Personel", [p.id for p in people], format_func=lambda i: f"{ctx.people[i].name} ({ctx.people[i].role})")
p = ctx.people[pid]
today = date.today()
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
          "Ekim", "Kasım", "Aralık"]
c1, c2 = st.columns(2)
year = c1.selectbox("Yıl", list(range(today.year - 2, today.year + 3)), index=2)
month = c2.selectbox("Ay", list(range(1, 13)), index=today.month - 1, format_func=lambda m: MONTHS[m - 1])

# ---- genel bilgi ----
ship = ctx.ships.get(p.ship_id or p.yard_ship_id)
days_txt = ", ".join(WEEKDAYS[i] for i in (p.shift_days or p.yard_days)) or "—"
st.caption(f"{p.role}, {p.status}. Gemi: {ship.name if ship else '—'}. Vardiya/tersane günleri: {days_txt}. "
           f"Haftalık izin: {WEEKDAYS[p.weekly_off] if p.weekly_off is not None else '—'}.")
for a in (a for a in build_alerts(ctx, date(year, month, 1) if (year, month) != (today.year, today.month) else today)
          if a.person_id == pid):
    (st.error if a.level == "kritik" else st.warning)(a.text)

# ---- saatler ----
s = month_summary(p, year, month, ctx)
m = st.columns(4)
m[0].metric("Vardiya", s["shift_count"])
m[1].metric("Normal saat", f"{s['normal_hours']} / {ctx.rules.monthly_capacity}")
m[2].metric("Kalan kapasite", ctx.rules.monthly_capacity - s["normal_hours"])
m[3].metric("Bayram/arefe saati", s["holiday_hours"])

# ---- aylık takvim ----
st.subheader("Aylık takvim")
first, last = month_bounds(year, month)
days = list(iter_days(first, last))
codes = ship_codes(ctx)
headers = []
for d in days:
    kind = ctx.calendar.day_type(d)
    if kind == "normal":
        kind = "weekend" if d.weekday() >= 5 else "normal"
    headers.append((f"{d.day} {WEEKDAYS[d.weekday()][:3]}", kind))
cells = [(c.code, cell_label(c, ctx, codes)) for c in person_cells(p, days, ctx)]
st.markdown(grid_html(headers, [(p.name, cells)]), unsafe_allow_html=True)
st.markdown(legend_html({codes[sh.id]: sh.name for sh in ctx.ships.values()}), unsafe_allow_html=True)

# ---- izin bakiyesi ----
st.subheader("Yıllık izin")
entitled = {b["personnel_id"]: b["entitlement"] for b in repo.balances() if b["year"] == year}
hak = entitled.get(pid, ctx.rules.annual_leave_default)
used = annual_days_used(ctx.leaves, pid, year)
b = st.columns(3)
b[0].metric(f"{year} hakkı", hak)
b[1].metric("Kullanılan", used)
b[2].metric("Kalan", remaining(hak, used))
mine_leaves = sorted((l for l in ctx.leaves if l.person_id == pid), key=lambda l: l.start, reverse=True)[:10]
if mine_leaves:
    records([{"Tür": l.leave_type, "Başlangıç": fmt_date(l.start), "Bitiş": fmt_date(l.end),
              "Gün": (l.end - l.start).days + 1} for l in mine_leaves], "Tür", key="kisi_leave")

# ---- görüşler ----
st.subheader("Görüşler")
if p.role == ROLE_OILER:
    ops = [o for o in ctx.opinions if o.oiler_id == pid]
    st.caption("Çarkçı ve kaptanların bu yağcı hakkındaki puan ve vetoları.")
    rows = [{"Veren": ctx.people[o.evaluator_id].name if o.evaluator_id in ctx.people else "?",
             "Puan": o.score if o.score is not None else "—", "Veto": "Evet" if o.veto else "—",
             "Neden": o.reason} for o in ops]
else:
    ops = [o for o in ctx.opinions if o.evaluator_id == pid]
    st.caption("Bu kişinin yağcılar hakkında verdiği puan ve vetolar.")
    rows = [{"Yağcı": ctx.people[o.oiler_id].name if o.oiler_id in ctx.people else "?",
             "Puan": o.score if o.score is not None else "—", "Veto": "Evet" if o.veto else "—",
             "Neden": o.reason} for o in ops]
if rows:
    records(rows, list(rows[0])[0], key="kisi_op")
else:
    st.caption("Kayıtlı görüş yok.")

# ---- atamalar ----
st.subheader("Son atamalar")
mine = sorted((a for a in ctx.assignments if a.person_id == pid), key=lambda a: a.work_date, reverse=True)[:15]
if mine:
    records([{"Tarih": fmt_date(a.work_date), "Gemi": ctx.ships[a.ship_id].name if a.ship_id in ctx.ships else "?"}
             for a in mine], "Tarih", key="kisi_asg")
else:
    st.caption("Öneriden yapılmış atama yok.")
