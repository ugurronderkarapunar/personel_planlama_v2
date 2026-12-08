"""Veri erişim katmanı (CRUD). Tüm Supabase çağrıları buradan geçer."""
from __future__ import annotations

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


class Repo:
    def __init__(self, client):
        self.c = client

    # ---- genel yardımcılar ----
    @_wrap("ERR-PLN-002")
    def _select(self, table, order=None, **eq):
        q = self.c.table(table).select("*")
        for k, v in eq.items():
            q = q.eq(k, v)
        if order:
            q = q.order(order)
        return q.execute().data or []

    @_wrap("ERR-PLN-003")
    def _insert(self, table, row):
        return self.c.table(table).insert(row).execute().data[0]

    @_wrap("ERR-PLN-003")
    def _update(self, table, id_, row):
        return self.c.table(table).update(row).eq("id", id_).execute().data

    @_wrap("ERR-PLN-003")
    def _delete(self, table, **eq):
        q = self.c.table(table).delete()
        for k, v in eq.items():
            q = q.eq(k, v)
        q.execute()

    # ---- makine tipleri ----
    def machine_types(self):
        return self._select("machine_types", order="name")

    def add_machine_type(self, name):
        return self._insert("machine_types", {"name": name.strip().upper()})

    def delete_machine_type(self, id_):
        self._delete("machine_types", id=id_)

    # ---- gemiler ----
    def ships(self):
        return self._select("ships", order="name")

    def add_ship(self, name, in_shipyard, decision_maker):
        return self._insert("ships", {"name": name.strip().upper(), "in_shipyard": in_shipyard,
                                      "decision_maker": decision_maker})

    def update_ship(self, id_, name, in_shipyard, decision_maker):
        self._update("ships", id_, {"name": name.strip().upper(), "in_shipyard": in_shipyard,
                                    "decision_maker": decision_maker})

    def delete_ship(self, id_):
        self._delete("ships", id=id_)

    def ship_machines(self):
        return self._select("ship_machines")

    def set_ship_machines(self, ship_id, machine_ids):
        self._delete("ship_machines", ship_id=ship_id)
        for m in machine_ids:
            self._insert("ship_machines", {"ship_id": ship_id, "machine_type_id": m})

    # ---- personel ----
    def personnel(self):
        return self._select("personnel", order="full_name")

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
        return pid

    def delete_person(self, id_):
        self._delete("personnel", id=id_)

    def history(self):
        return self._select("personnel_history")

    # ---- izinler ----
    def leaves(self):
        return self._select("leaves", order="start_date")

    def add_leave(self, person_id, leave_type, start: date, end: date, return_date: date):
        return self._insert("leaves", {
            "personnel_id": person_id, "leave_type": leave_type, "start_date": start.isoformat(),
            "end_date": end.isoformat(), "return_date": return_date.isoformat(),
            "day_count": leave_day_count(start, end)})

    def delete_leave(self, id_):
        self._delete("leaves", id=id_)

    # ---- görüşler ----
    def opinions(self):
        return self._select("opinions")

    @_wrap("ERR-PLN-003")
    def save_opinion(self, evaluator_id, oiler_id, score, veto, reason):
        row = {"evaluator_id": evaluator_id, "oiler_id": oiler_id, "score": score,
               "veto": veto, "reason": reason.strip()}
        self.c.table("opinions").upsert(row, on_conflict="evaluator_id,oiler_id").execute()

    def delete_opinion(self, id_):
        self._delete("opinions", id=id_)

    # ---- atamalar ----
    def assignments(self):
        return self._select("assignments", order="work_date")

    def add_assignment(self, person_id, ship_id, work_date: date, replaced_person_id=None):
        return self._insert("assignments", {
            "personnel_id": person_id, "ship_id": ship_id, "work_date": work_date.isoformat(),
            "replaced_person_id": replaced_person_id})

    def delete_assignment(self, id_):
        self._delete("assignments", id=id_)

    # ---- hata logları ve yedek ----
    def log_error(self, entry: dict):
        self.c.table("error_logs").insert({
            "code": entry["code"], "ref": entry["ref"], "message": entry["message"],
            "detail": (entry["detail"] + "\n" + entry.get("trace", ""))[:4000]}).execute()

    def recent_errors(self, limit=50):
        data = self.c.table("error_logs").select("*").order("id", desc=True).limit(limit).execute().data
        return data or []

    TABLES = ("machine_types", "ships", "ship_machines", "personnel", "personnel_history",
              "leaves", "opinions", "assignments")

    @_wrap("ERR-PLN-011")
    def export_all(self) -> dict:
        return {t: self._select(t) for t in self.TABLES}
