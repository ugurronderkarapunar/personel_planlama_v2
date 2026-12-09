"""Günlük özet metni (Telegram/e-posta için)."""
from __future__ import annotations

from datetime import date

from .alerts import build_alerts
from .models import Context
from .overview import day_overview, whatsapp_text


def daily_digest(ctx: Context, d: date, max_alerts: int = 8) -> str:
    ov = day_overview(d, ctx)
    lines = [whatsapp_text(ov)]
    if ov.total_missing:
        lines.append(f"EKSİK TOPLAM: {ov.total_missing} kişi. Öneri sayfasından aday bulun.")
    else:
        lines.append("Eksik yok.")
    if ov.on_leave:
        lines.append("Bugün izinde: " + ", ".join(p.name for p in ov.on_leave))
    alerts = build_alerts(ctx, d)
    for a in alerts[:max_alerts]:
        lines.append(f"{'KRİTİK' if a.level == 'kritik' else 'Uyarı'}: {a.name}: {a.text}")
    if len(alerts) > max_alerts:
        lines.append(f"... ve {len(alerts) - max_alerts} uyarı daha.")
    return "\n".join(lines)
