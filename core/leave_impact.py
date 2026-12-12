"""İzin etki analizi: bir izin girilirse hangi günlerde eksik oluşur, yerine aday bulunur mu?"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from .constants import FIXED_LIKE
from .constants import STATUS_YARD_WATCH
from .models import Assignment, Context, Leave
from .multiday import plan_days
from .overview import day_overview
from .schedule import fixed_shift_dates, iter_days


@dataclass
class DayImpact:
    day: date
    ship_name: str
    need: int      # bu izin yüzünden yeni oluşan eksik kişi sayısı
    covered: int   # yerine aday bulunan kişi sayısı

    @property
    def shortfall(self) -> int:
        return self.need - self.covered


def ship_on_day(p, d: date, ctx: Context):
    """Kişinin d gününde düzenli olarak çalışacağı gemi (grupçu ise o günün gemisi); yoksa None."""
    if p.status in FIXED_LIKE:
        return p.ship_for_weekday(d.weekday()) if d in fixed_shift_dates(p, d, d, ctx) else None
    if p.status == STATUS_YARD_WATCH:
        return p.yard_ship_id if d in fixed_shift_dates(p, d, d, ctx) else None
    return None


def leave_impact(person_id: int, start: date, end: date, ctx: Context) -> list:
    """Gerçek veriyi DEĞİŞTİRMEDEN, izin girilirse oluşacak eksikleri ve karşılanabilirliği hesaplar.

    Her gün, kişinin o gün çalışacağı gemiye göre değerlendirilir (grupçu personelde gemi güne göre değişir).
    Aynı gündeki birden çok gemi için seçilen yedekler, sonraki gemilerde tekrar seçilmez.
    """
    p = ctx.people.get(person_id)
    if p is None:
        return []
    ctx2 = replace(ctx, leaves=list(ctx.leaves) + [Leave(person_id, start, end, "Yıllık")])

    need_by_ship: dict = {}   # ship_id -> {gün: eksik kişi}
    for d in iter_days(start, end):
        sid = ship_on_day(p, d, ctx)
        if sid is None or sid not in ctx.ships:
            continue
        before = next(s for s in day_overview(d, ctx).ships if s.ship.id == sid).missing
        after = next(s for s in day_overview(d, ctx2).ships if s.ship.id == sid).missing
        if after > before:
            need_by_ship.setdefault(sid, {})[d] = after - before

    results = []
    for sid in sorted(need_by_ship, key=lambda i: ctx.ships[i].name):
        days_need = need_by_ship[sid]
        plans = plan_days(sid, list(days_need), ctx2, need=days_need, exclude_ids={person_id})
        name = ctx.ships[sid].name
        results += [DayImpact(pl.day, name, pl.need, len(pl.picks)) for pl in plans]
        # Bu gemide seçilen yedekler, aynı günün diğer gemi hesabında yeniden seçilmesin
        ctx2 = replace(ctx2, assignments=list(ctx2.assignments) + [
            Assignment(c.person_id, sid, pl.day) for pl in plans for c in pl.picks])
    return sorted(results, key=lambda r: r.day)


def impact_messages(impact) -> list:
    """Her gemi için ayrı uyarı: [(seviye, metin)]. Seviye 'warning' (aday yok) veya 'info' (hepsi karşılandı)."""
    out = []
    for name in dict.fromkeys(i.ship_name for i in impact):   # gemilerin ilk görülme sırası korunur
        rows = [i for i in impact if i.ship_name == name]
        lack = [i for i in rows if i.shortfall > 0]
        if lack:
            days = ", ".join(f"{i.day:%d.%m}" for i in lack)
            out.append(("warning", f"Bu izin {name} gemisinde {len(rows)} günde eksik yaratıyor. "
                                   f"{len(lack)} gün için uygun aday bulunamıyor: {days}"))
        else:
            out.append(("info", f"Bu izin {name} gemisinde {len(rows)} günde eksik yaratıyor; "
                                "hepsi için uygun aday var."))
    return out
