"""Supabase istemcisini taklit eden minimal bellek içi sahte istemci (yalnızca testler için)."""
import copy


class _Result:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, store, name):
        self.store, self.name = store, name
        self.op, self.payload, self.filters, self._order, self._desc, self._limit = "select", None, [], None, False, None
        self.on_conflict = None

    def select(self, *_):
        self.op = "select"; return self

    def insert(self, row):
        self.op, self.payload = "insert", row; return self

    def update(self, row):
        self.op, self.payload = "update", row; return self

    def upsert(self, row, on_conflict=None):
        self.op, self.payload, self.on_conflict = "upsert", row, on_conflict; return self

    def delete(self):
        self.op = "delete"; return self

    def eq(self, k, v):
        self.filters.append((k, v)); return self

    def order(self, k, desc=False):
        self._order, self._desc = k, desc; return self

    def limit(self, n):
        self._limit = n; return self

    def _match(self, row):
        return all(row.get(k) == v for k, v in self.filters)

    def execute(self):
        rows = self.store.tables.setdefault(self.name, [])
        if self.op == "insert":
            row = dict(self.payload)
            if "id" not in row and self.name not in ("ship_machines", "personnel_history"):
                self.store.seq += 1
                row["id"] = self.store.seq
            rows.append(row)
            return _Result([copy.deepcopy(row)])
        if self.op == "upsert":
            keys = self.on_conflict.split(",")
            for r in rows:
                if all(r.get(k) == self.payload[k] for k in keys):
                    r.update(self.payload); return _Result([copy.deepcopy(r)])
            self.store.seq += 1
            row = {**self.payload, "id": self.store.seq}
            rows.append(row); return _Result([row])
        if self.op == "update":
            hit = [r for r in rows if self._match(r)]
            for r in hit:
                r.update(self.payload)
            return _Result(copy.deepcopy(hit))
        if self.op == "delete":
            self.store.tables[self.name] = [r for r in rows if not self._match(r)]
            return _Result([])
        out = [copy.deepcopy(r) for r in rows if self._match(r)]
        if self._order:
            out.sort(key=lambda r: r.get(self._order), reverse=self._desc)
        return _Result(out[: self._limit] if self._limit else out)


class FakeClient:
    def __init__(self):
        self.tables, self.seq = {}, 0

    def table(self, name):
        return _Query(self, name)
