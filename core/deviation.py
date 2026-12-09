"""Öneriden sapma analizi: sistemin ilk önerisi ile kullanıcının seçimi arasındaki fark."""
from __future__ import annotations

from collections import Counter


def summarize(rows: list) -> dict:
    """rows: suggestion_log satırları (chosen_rank, chosen_person, top_person, chosen_score, top_score, reason)."""
    total = len(rows)
    followed = sum(1 for r in rows if r["chosen_rank"] == 1)
    deviated = [r for r in rows if r["chosen_rank"] > 1]
    gaps = [float(r["top_score"]) - float(r["chosen_score"]) for r in deviated
            if r.get("top_score") is not None and r.get("chosen_score") is not None]
    return {
        "total": total,
        "followed": followed,
        "deviated": len(deviated),
        "follow_rate": (followed / total) if total else None,
        "by_rank": dict(sorted(Counter(r["chosen_rank"] for r in rows).items())),
        "skipped_top": Counter(r["top_person"] for r in deviated).most_common(5),
        "chosen_instead": Counter(r["chosen_person"] for r in deviated).most_common(5),
        "avg_score_gap": (sum(gaps) / len(gaps)) if gaps else None,
        "reasons": [(r["work_date"], r["chosen_person"], r["reason"]) for r in deviated if r.get("reason")],
    }
