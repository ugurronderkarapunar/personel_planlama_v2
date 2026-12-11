"""Sabitler: roller, durumlar, saat kuralları. Tüm sayısal kurallar burada tek yerde tutulur."""

ROLE_OILER = "Yağcı"
ROLE_ENGINEER = "Çarkçı"
ROLE_CAPTAIN = "Kaptan"
ROLES = (ROLE_OILER, ROLE_ENGINEER, ROLE_CAPTAIN)

STATUS_FIXED = "Sabit"
STATUS_GROUP = "Grupçu"           # gün-gemi planlı sabit personel (vardiya günleri ayrı gemilerde)
STATUS_RELIEF = "İzinci"
STATUS_YARD_DAY = "Tersane 8-5"
STATUS_YARD_WATCH = "Tersane Nöbet"
STATUSES = (STATUS_FIXED, STATUS_GROUP, STATUS_RELIEF, STATUS_YARD_DAY, STATUS_YARD_WATCH)
FIXED_LIKE = (STATUS_FIXED, STATUS_GROUP)   # vardiya günleri olan, düzenli çalışan durumlar

LEAVE_TYPES = ("Yıllık", "Mazeret", "Babalık", "Ücretsiz", "Rapor")

# 0 = Pazartesi ... 6 = Pazar (Python weekday() ile aynı)
WEEKDAYS = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")

# Saat kuralları
SHIFT_HOURS = 6
MAX_WEEKLY_SHIFTS = 3
MONTHLY_NORMAL_CAPACITY = 72          # 4 hafta x 18 saat
AREFE_WORKED_HOURS = 10              # arefe günü çalışma: 6 + 4
BAYRAM_WORKED_HOURS = 14              # 6 + 8
BAYRAM_EXIT_HOURS = 6
SUGGESTION_LIMIT = 4
MAX_SHIFT_DAYS = 3

# Gün tipleri
DAY_NORMAL = "normal"
DAY_AREFE = "arefe"
DAY_BAYRAM = "bayram"
