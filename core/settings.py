"""Ayarlanabilir kurallar. Varsayılanlar spesifikasyondaki değerlerdir; ekrandan değiştirilebilir."""
from __future__ import annotations

from dataclasses import dataclass, fields

from .errors import ValidationError


@dataclass(frozen=True)
class Rules:
    shift_hours: int = 6            # normal vardiya saati
    max_weekly_shifts: int = 3      # haftalık en fazla vardiya
    monthly_capacity: int = 72      # aylık normal saat kapasitesi
    arefe_worked_hours: int = 10    # arefe günü çalışma (6 + 4)
    bayram_worked_hours: int = 14   # bayram günü çalışma
    bayram_exit_hours: int = 6      # bayram günü vardiya çıkışı
    suggestion_limit: int = 4       # öneri sayfasında en fazla aday
    warn_hours: int = 60            # aylık saat uyarı eşiği
    annual_leave_default: int = 14  # yeni personel için varsayılan yıllık izin hakkı (gün)
    fair_distribution: int = 0      # 1 = adaylar bu ayki saati az olana göre sıralanır
    fair_min_score: int = 3         # adil dağılımda bu puanın altındakiler sona atılır


DEFAULT_RULES = Rules()

# alan -> (etiket, en az, en çok, açıklama)
RULE_META = {
    "shift_hours": ("Normal vardiya saati", 1, 24, "Bir vardiyanın süresi"),
    "max_weekly_shifts": ("Haftalık en fazla vardiya", 1, 7, "Bu sayıya ulaşan kişi o hafta önerilmez"),
    "monthly_capacity": ("Aylık normal kapasite (saat)", 1, 400, "Bayram/arefe saatleri buna sayılmaz"),
    "arefe_worked_hours": ("Arefe günü çalışma (saat)", 0, 48, "6 + 4; arefe günü çıkışı saat yazmaz"),
    "bayram_worked_hours": ("Bayram günü çalışma (saat)", 0, 48, "6 + 8"),
    "bayram_exit_hours": ("Bayram günü vardiya çıkışı (saat)", 0, 48, ""),
    "suggestion_limit": ("Öneri sayısı (en fazla aday)", 1, 10, ""),
    "warn_hours": ("Aylık uyarı eşiği (saat)", 1, 400, "Bu saate ulaşan izinci uyarı listesine girer"),
    "annual_leave_default": ("Varsayılan yıllık izin hakkı (gün)", 0, 60, "İzin bakiyesi sayfasında başlangıç değeri"),
    "fair_distribution": ("Adil dağılım: bu ay saati az olanı öne çıkar", 0, 1,
                          "Açıksa adaylar bu ayki normal saate göre, az olan önce sıralanır"),
    "fair_min_score": ("Adil dağılımda en düşük puan", 1, 5,
                       "Bu puanın altındaki adaylar listenin sonuna atılır; puansızlar etkilenmez"),
}


def validate_rules(r: Rules) -> Rules:
    for name, (label, lo, hi, _) in RULE_META.items():
        v = getattr(r, name)
        if not isinstance(v, int) or not lo <= v <= hi:
            raise ValidationError(f"{label}: {lo} ile {hi} arasında tam sayı olmalıdır.")
    if r.monthly_capacity < r.shift_hours:
        raise ValidationError("Aylık kapasite, tek vardiya saatinden küçük olamaz.")
    if r.warn_hours > r.monthly_capacity:
        raise ValidationError("Uyarı eşiği, aylık kapasiteden büyük olamaz.")
    return r


def rules_from_dict(data: dict) -> Rules:
    """Kayıtlı ayarlardan Rules kurar; eksik veya bozuk değerler için varsayılanı kullanır."""
    values = {}
    for f in fields(Rules):
        try:
            values[f.name] = int(data[f.name])
        except (KeyError, TypeError, ValueError):
            values[f.name] = getattr(DEFAULT_RULES, f.name)
    return Rules(**values)


def rules_to_dict(r: Rules) -> dict:
    return {f.name: getattr(r, f.name) for f in fields(Rules)}
