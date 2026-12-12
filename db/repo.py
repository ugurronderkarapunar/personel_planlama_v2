"""Veri erişim katmanı (CRUD). Tüm Supabase çağrıları buradan geçer.

- Okumalar 30 sn bellekte tutulur (sayfalar hızlı açılır); her yazma önbelleği temizler.
- Önemli değişiklikler audit_log tablosuna (Geçmiş sayfası) yazılır.
- Yeni tablolar (settings, holidays, ...) yoksa uygulama varsayılanlarla çalışmaya devam eder.
"""
from __future__ import annotations

import copy
import time
from datetime import date
from functools import wraps

from core.constants import ROLE_OILER
from core.errors import AppError, ValidationError
from core.validators import is_upper_tr, leave_day_count


def _wrap(code: str):
    """Veritabanı hatalarını kodlu AppError'a çevirir."""
    def deco(fn):
        @wraps(fn)
        def inner(*a, **kw):
            try:
                return fn(*a, **kw)
            except AppError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise AppError(code, f"{fn.__name__}: {exc}") from exc
        return inner
    return deco


def _fd(d) -> str:
    d = d if isinstance(d, date) else date.fromisoformat(str(d)[:10])
    return d.strftime("%d.%m.%Y")


class Repo:
    NEW_TABLES = ("settings", "holidays", "leave_balances", "audit_log", "suggestion_log")

    def __init__(self, client, cache_ttl: float = 30.0):
        self.c = client
        self._ttl = cache_ttl
        self._cache: dict = {}
        self._missing: dict = {}

    # ---------- genel yardımcılar ----------
    def clear_cache(self) -> None:
        self._cache.clear()
        self._missing.clear()

    @_wrap("ERR-PLN-002")
    def _select(self, table, order=None, **eq):
        key = (table, order, tuple(sorted(eq.items())))
        hit = self._cache.get(key)
        if hit and time.monotonic() - hit[0] < self._ttl:
            return copy.deepcopy(hit[1])
        q = self.c.table(table).select("*")
        for k, v in eq.items():
            q = q.eq(k, v)
        if order:
            q = q.order(order)
        rows = q.execute().data or []
        self._cache[key] = (time.monotonic(), rows)
        return copy.deepcopy(rows)

    def _try_select(self, table, order=None):
        """Tablo henüz oluşturulmadıysa boş liste döndürür (60 sn tekrar denemez)."""
        until = self._missing.get(table)
        if until and time.monotonic() < until:
            return []
        try:
            return self._select(table, order=order)
        except AppError:
            self._missing[table] = time.monotonic() + 60
            return []

    @_wrap("ERR-PLN-003")
    def _insert(self, table, row):
        out = self.c.table(table).insert(row).execute().data[0]
        self._cache.clear()
        return out

    @_wrap("ERR-PLN-003")
    def _update(self, table, id_, row):
        out = self.c.table(table).update(row).eq("id", id_).execute().data
        self._cache.clear()
        return out

    @_wrap("ERR-PLN-003")
    def _delete(self, table, **eq):
        q = self.c.table(table).delete()
        for k, v in eq.items():
            q = q.eq(k, v)
        q.execute()
        self._cache.clear()

    @_wrap("ERR-PLN-003")
    def _upsert(self, table, row, on_conflict):
        self.c.table(table).upsert(row, on_conflict=on_conflict).execute()
        self._cache.clear()

    def table_exists(self, name: str) -> bool:
        try:
            self.c.table(name).select("*").limit(1).execute()
            return True
        except Exception:  # noqa: BLE001
            return False

    def column_exists(self, table: str, column: str) -> bool:
        try:
            self.c.table(table).select(column).limit(1).execute()
            return True
        except Exception:  # noqa: BLE001
            return False

    # ---------- değişiklik geçmişi ----------
    def audit(self, action: str, summary: str) -> None:
        """En iyi çaba: geçmiş yazılamazsa asıl işlem etkilenmez."""
        try:
            self.c.table("audit_log").insert({"action": action, "summary": summary[:500]}).execute()
        except Exception:  # noqa: BLE001
            pass

    @_wrap("ERR-PLN-002")
    def audit_log(self, limit: int = 300):
        return self.c.table("audit_log").select("*").order("id", desc=True).limit(limit).execute().data or []

    def _pname(self, id_) -> str:
        return next((r["full_name"] for r in self._select("personnel") if r["id"] == id_), f"#{id_}")

    def _sname(self, id_) -> str:
        return next((r["name"] for r in self._select("ships") if r["id"] == id_), f"#{id_}")

    # ---------- makine tipleri ----------
    def machine_types(self):
        return self._select("machine_types", order="name")

    def add_machine_type(self, name):
        row = self._insert("machine_types", {"name": name.strip().upper()})
        self.audit("Makine", f"Eklendi: {row['name']}")
        return row

    def delete_machine_type(self, id_):
        name = next((r["name"] for r in self.machine_types() if r["id"] == id_), f"#{id_}")
        self._delete("machine_types", id=id_)
        self.audit("Makine", f"Silindi: {name}")

    # ---------- gemiler ----------
    def ships(self):
        return self._select("ships", order="name")

    def add_ship(self, name, in_shipyard, decision_maker, required_oilers=None):
        payload = {"name": name.strip().upper(), "in_shipyard": in_shipyard, "decision_maker": decision_maker}
        if required_oilers is not None:  # sütun yoksa (migration_v3 çalışmadıysa) yalnızca değer girilince hata verir
            payload["required_oilers"] = required_oilers
        row = self._insert("ships", payload)
        self.audit("Gemi", f"Eklendi: {row['name']}")
        return row

    def update_ship(self, id_, name, in_shipyard, decision_maker, required_oilers=None):
        payload = {"name": name.strip().upper(), "in_shipyard": in_shipyard, "decision_maker": decision_maker}
        cur = next((r for r in self.ships() if r["id"] == id_), {})
        if required_oilers is not None or "required_oilers" in cur:
            payload["required_oilers"] = required_oilers
        self._update("ships", id_, payload)
        self.audit("Gemi", f"Güncellendi: {name.strip().upper()}")

    def delete_ship(self, id_):
        name = self._sname(id_)
        self._delete("ships", id=id_)
        self.audit("Gemi", f"Silindi: {name}")

    def ship_machines(self):
        return self._select("ship_machines")

    def set_ship_machines(self, ship_id, machine_ids):
        self._delete("ship_machines", ship_id=ship_id)
        for m in machine_ids:
            self._insert("ship_machines", {"ship_id": ship_id, "machine_type_id": m})
        self.audit("Gemi", f"Makine eşleştirmesi güncellendi: {self._sname(ship_id)}")

    # ---------- personel ----------
    def personnel(self):
        """Silinmemiş personel (silinenler geri getirilebilir, bkz. deleted_personnel)."""
        return [r for r in self._select("personnel", order="full_name") if not r.get("deleted_at")]

    def deleted_personnel(self):
        return [r for r in self._select("personnel", order="full_name") if r.get("deleted_at")]

    def save_person(self, data: dict, history_ship_ids=(), id_=None):
        if not is_upper_tr(data["full_name"]):
            raise ValidationError("Ad soyad büyük harf olmalıdır.")
        if id_ is None:
            pid = self._insert("personnel", data)["id"]
        else:
            self._update("personnel", id_, data)
            pid = id_
        self._delete("personnel_history", personnel_id=pid)
        if data["role"] == ROLE_OILER:
            for s in history_ship_ids:
                self._insert("personnel_history", {"personnel_id": pid, "ship_id": s})
        self.audit("Personel", f"{'Eklendi' if id_ is None else 'Güncellendi'}: {data['full_name']} "
                               f"({data['role']}, {data['status']})")
        return pid

    def delete_person(self, id_) -> bool:
        """Personeli siler. deleted_at sütunu varsa kayıt saklanır ve geri getirilebilir (True döner).
        Sütun yoksa (migration_v3 çalışmadıysa) kalıcı silinir (False döner)."""
        from datetime import datetime, timezone
        name = self._pname(id_)
        try:
            self._update("personnel", id_, {"deleted_at": datetime.now(timezone.utc).isoformat(),
                                            "active": False})
            self.audit("Personel", f"Silindi (geri getirilebilir): {name}")
            return True
        except AppError:
            self._delete("personnel", id=id_)
            self.audit("Personel", f"Silindi (kalıcı): {name}")
            return False

    def restore_person(self, id_):
        name = self._pname(id_)
        self._update("personnel", id_, {"deleted_at": None, "active": True})
        self.audit("Personel", f"Geri getirildi: {name}")

    def history(self):
        return self._select("personnel_history")

    # ---------- izinler ----------
    def leaves(self):
        return self._select("leaves", order="start_date")

    def add_leave(self, person_id, leave_type, start: date, end: date, return_date: date):
        row = self._insert("leaves", {
            "personnel_id": person_id, "leave_type": leave_type, "start_date": start.isoformat(),
            "end_date": end.isoformat(), "return_date": return_date.isoformat(),
            "day_count": leave_day_count(start, end)})
        self.audit("İzin", f"Eklendi: {self._pname(person_id)}, {leave_type}, "
                           f"{_fd(start)} - {_fd(end)} ({row['day_count']} gün)")
        return row

    def delete_leave(self, id_):
        row = next((r for r in self.leaves() if r["id"] == id_), None)
        self._delete("leaves", id=id_)
        if row:
            self.audit("İzin", f"Silindi: {self._pname(row['personnel_id'])}, "
                               f"{_fd(row['start_date'])} - {_fd(row['end_date'])}")

    # ---------- görüşler ----------
    def opinions(self):
        return self._select("opinions")

    # ---------- yönetici puanları ve sorun uyarıları ----------
    def manager_scores(self):
        return self._select("manager_scores")

    def set_manager_scores(self, person_id, evaluator_username: str, criteria: dict) -> None:
        """Kişinin kriter puanlarını yazar (kişi başına tek kayıt; yeniden girilince güncellenir)."""
        from core.scoring import ORDER, validate_criteria
        validate_criteria(criteria)
        row = {"person_id": person_id, "evaluator_username": evaluator_username}
        row.update({k: criteria.get(k) for k in ORDER})
        self._upsert("manager_scores", row, "person_id")
        self.audit("Puan", f"Kişi {person_id} ({evaluator_username})")

    def vetoes(self):
        return self._select("vetoes")

    def set_veto(self, person_id, by_username: str, vetoed: bool) -> None:
        """Veto koyar veya kaldırır. Veto kalıcı değildir; pörtföy sahibi istediği zaman değiştirir."""
        if vetoed:
            self._upsert("vetoes", {"person_id": person_id, "by_username": by_username, "active": True}, "person_id")
        else:
            self._delete("vetoes", person_id=person_id)
        self.audit("Veto", f"Kişi {person_id}: {'koyuldu' if vetoed else 'kaldırıldı'} ({by_username})")

    def person_flags(self):
        return self._select("person_flags", order="id")

    def add_person_flag(self, person_id, against_person_id, flagger_username: str, note: str = "") -> dict:
        row = {"person_id": person_id, "against_person_id": against_person_id,
               "flagger_username": flagger_username, "note": note.strip(), "active": True}
        out = self._insert("person_flags", row)
        self.audit("Sorun uyarısı", f"Kişi {person_id} ({flagger_username})")
        return out

    def resolve_person_flag(self, id_) -> None:
        self._update("person_flags", id_, {"active": False})
        self.audit("Sorun uyarısı", f"Kapatıldı: {id_}")

    def save_opinion(self, evaluator_id, oiler_id, score, veto, reason):
        row = {"evaluator_id": evaluator_id, "oiler_id": oiler_id, "score": score,
               "veto": veto, "reason": reason.strip()}
        self._upsert("opinions", row, "evaluator_id,oiler_id")
        self.audit("Görüş", f"{self._pname(evaluator_id)} → {self._pname(oiler_id)}: "
                            f"puan {score if score is not None else '-'}{', VETO' if veto else ''}")

    def delete_opinion(self, id_):
        row = next((r for r in self.opinions() if r["id"] == id_), None)
        self._delete("opinions", id=id_)
        if row:
            self.audit("Görüş", f"Silindi: {self._pname(row['evaluator_id'])} → {self._pname(row['oiler_id'])}")

    # ---------- atamalar ----------
    def assignments(self):
        return self._select("assignments", order="work_date")

    def add_assignment(self, person_id, ship_id, work_date: date, replaced_person_id=None):
        row = self._insert("assignments", {
            "personnel_id": person_id, "ship_id": ship_id, "work_date": work_date.isoformat(),
            "replaced_person_id": replaced_person_id})
        extra = f" (yerine: {self._pname(replaced_person_id)})" if replaced_person_id else ""
        self.audit("Atama", f"{self._pname(person_id)} → {self._sname(ship_id)}, {_fd(work_date)}{extra}")
        return row

    def delete_assignment(self, id_):
        row = next((r for r in self.assignments() if r["id"] == id_), None)
        self._delete("assignments", id=id_)
        if row:
            self.audit("Atama geri alındı", f"{self._pname(row['personnel_id'])} → "
                                            f"{self._sname(row['ship_id'])}, {_fd(row['work_date'])}")

    def swap_assignments(self, row1: dict, row2: dict) -> None:
        """İki atamayı takas eder. Aynı günse gemileri, farklı günse kişileri değiştirir."""
        p1, p2 = self._pname(row1["personnel_id"]), self._pname(row2["personnel_id"])
        s1, s2 = self._sname(row1["ship_id"]), self._sname(row2["ship_id"])
        d1, d2 = _fd(row1["work_date"]), _fd(row2["work_date"])
        if str(row1["work_date"])[:10] == str(row2["work_date"])[:10]:
            self._update("assignments", row1["id"], {"ship_id": row2["ship_id"]})
            self._update("assignments", row2["id"], {"ship_id": row1["ship_id"]})
        else:
            self._update("assignments", row1["id"], {"personnel_id": row2["personnel_id"]})
            self._update("assignments", row2["id"], {"personnel_id": row1["personnel_id"]})
        self.audit("Takas", f"{p1} ({s1}, {d1}) ⇄ {p2} ({s2}, {d2})")

    def log_suggestion(self, entry: dict) -> None:
        """Öneri-seçim günlüğü; en iyi çaba (yazılamazsa asıl işlem etkilenmez)."""
        try:
            self.c.table("suggestion_log").insert(entry).execute()
        except Exception:  # noqa: BLE001
            pass

    @_wrap("ERR-PLN-002")
    def suggestion_logs(self, limit: int = 1000):
        return self.c.table("suggestion_log").select("*").order("id", desc=True).limit(limit).execute().data or []

    # ---------- ayarlar ----------
    def settings(self) -> dict:
        return {r["key"]: r["value"] for r in self._try_select("settings")}

    def save_settings(self, data: dict, changed_note: str = ""):
        for k, v in data.items():
            self._upsert("settings", {"key": k, "value": str(v)}, "key")
        self.audit("Ayar", "Kural ayarları kaydedildi" + (f": {changed_note}" if changed_note else ""))

    # ---------- bayram takvimi ----------
    def holidays(self):
        return self._try_select("holidays", order="holiday_date")

    def save_holiday(self, d: date, kind: str, name: str):
        self._upsert("holidays", {"holiday_date": d.isoformat(), "type": kind, "name": name.strip()},
                     "holiday_date")
        self.audit("Takvim", f"{_fd(d)}: {kind} {name.strip()}".strip())

    def delete_holiday(self, id_):
        row = next((r for r in self.holidays() if r["id"] == id_), None)
        self._delete("holidays", id=id_)
        if row:
            self.audit("Takvim", f"Silindi: {_fd(row['holiday_date'])} {row['type']}")

    def import_holidays(self, entries: list) -> int:
        for e in entries:
            self._upsert("holidays", {"holiday_date": e["date"], "type": e["type"],
                                      "name": e.get("name", "")}, "holiday_date")
        self.audit("Takvim", f"{len(entries)} kayıt dosyadan içe aktarıldı")
        return len(entries)

    # ---------- izin hakkı (bakiye) ----------
    def balances(self):
        return self._try_select("leave_balances")

    def save_balance(self, person_id: int, year: int, entitlement: int):
        self._upsert("leave_balances", {"personnel_id": person_id, "year": year,
                                        "entitlement": entitlement}, "personnel_id,year")
        self.audit("İzin hakkı", f"{self._pname(person_id)}: {year} yılı {entitlement} gün")

    # ---------- hata logları ve yedek ----------
    def log_error(self, entry: dict):
        self.c.table("error_logs").insert({
            "code": entry["code"], "ref": entry["ref"], "message": entry["message"],
            "detail": (entry["detail"] + "\n" + entry.get("trace", ""))[:4000]}).execute()

    def recent_errors(self, limit=50):
        data = self.c.table("error_logs").select("*").order("id", desc=True).limit(limit).execute().data
        return data or []

    TABLES = ("machine_types", "ships", "ship_machines", "personnel", "personnel_history",
              "leaves", "opinions", "assignments")
    OPTIONAL_TABLES = ("settings", "holidays", "leave_balances", "audit_log", "suggestion_log")

    @_wrap("ERR-PLN-011")
    # ---------- kullanıcılar (giriş ve yetki) ----------
    def users(self):
        return self._select("users", order="username")

    def user_by_username(self, username: str):
        name = (username or "").strip().lower()
        return next((u for u in self.users() if u["username"] == name), None)

    def add_user(self, row: dict):
        row = dict(row, username=row["username"].strip().lower())
        out = self._insert("users", row)
        self.audit("Kullanıcı", f"Eklendi: {row['username']}")
        return out

    def delete_user(self, id_) -> None:
        """Hesabı kalıcı olarak siler (yönetici işlemi). Hesap kayıtları personel verisini etkilemez."""
        self._delete("users", id=id_)
        self.audit("Kullanıcı", f"Silindi: id {id_}")

    def update_user(self, id_, row: dict) -> None:
        self._update("users", id_, row)
        self.audit("Kullanıcı", f"Güncellendi: id {id_}")

    def restore_rows(self, table: str, rows: list) -> int:
        """Yedekten gelen satırları ekler (yalnızca geri yükleme için). Mevcut satırlara dokunmaz."""
        for row in rows:
            self.c.table(table).insert(row).execute()
        self.clear_cache()
        self.audit("Yedek", f"Geri yüklendi: {table} ({len(rows)} kayıt)")
        return len(rows)

    def export_all(self) -> dict:
        self.clear_cache()
        data = {t: self._select(t) for t in self.TABLES}
        for t in self.OPTIONAL_TABLES:
            data[t] = self._try_select(t)
        return data
