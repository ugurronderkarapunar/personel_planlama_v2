-- Sürüm 2 eki: mevcut verilere dokunmaz, yalnızca yeni tabloları ekler.
-- Supabase > SQL Editor'de bir kez çalıştırın. İki kez çalıştırmak zarar vermez.

-- Ayarlanabilir kurallar (72 saat, haftalık 3 vardiya vb.)
create table if not exists settings (
  key text primary key,
  value text not null
);

-- Bayram / arefe / resmi tatil takvimi (ekrandan düzenlenir)
create table if not exists holidays (
  id bigint generated always as identity primary key,
  holiday_date date not null unique,
  type text not null check (type in ('arefe', 'bayram', 'resmi_tatil')),
  name text not null default ''
);

-- Yıllık izin hakkı (kişi ve yıl bazında)
create table if not exists leave_balances (
  id bigint generated always as identity primary key,
  personnel_id bigint not null references personnel(id) on delete cascade,
  year integer not null,
  entitlement integer not null check (entitlement >= 0),
  unique (personnel_id, year)
);

-- Değişiklik geçmişi (kim kimi ne zaman atadı vb.)
create table if not exists audit_log (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  action text not null,
  summary text not null default ''
);

alter table settings enable row level security;
alter table holidays enable row level security;
alter table leave_balances enable row level security;
alter table audit_log enable row level security;
