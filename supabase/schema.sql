-- Personel Planlama: Supabase (Postgres) şeması.
-- Supabase panelinde SQL Editor'e yapıştırıp bir kez çalıştırın.

create table if not exists machine_types (
  id bigint generated always as identity primary key,
  name text not null unique
);

create table if not exists ships (
  id bigint generated always as identity primary key,
  name text not null unique,
  in_shipyard boolean not null default false,
  decision_maker text check (decision_maker in ('Kaptan', 'Çarkçı'))
);

create table if not exists ship_machines (
  ship_id bigint not null references ships(id) on delete cascade,
  machine_type_id bigint not null references machine_types(id) on delete cascade,
  primary key (ship_id, machine_type_id)
);

create table if not exists personnel (
  id bigint generated always as identity primary key,
  full_name text not null,
  role text not null check (role in ('Yağcı', 'Çarkçı', 'Kaptan')),
  status text not null check (status in ('Sabit', 'İzinci', 'Tersane 8-5', 'Tersane Nöbet')),
  shift_days smallint[] not null default '{}',
  weekly_off smallint check (weekly_off between 0 and 6),
  ship_id bigint references ships(id) on delete set null,
  yard_days smallint[] not null default '{}',
  yard_ship_id bigint references ships(id) on delete set null,
  active boolean not null default true,
  created_at timestamptz not null default now()
);

-- Yağcının daha önce görev yaptığı gemiler (makine ilişkisi ship_machines üzerinden bulunur)
create table if not exists personnel_history (
  personnel_id bigint not null references personnel(id) on delete cascade,
  ship_id bigint not null references ships(id) on delete cascade,
  primary key (personnel_id, ship_id)
);

create table if not exists leaves (
  id bigint generated always as identity primary key,
  personnel_id bigint not null references personnel(id) on delete cascade,
  leave_type text not null check (leave_type in ('Yıllık', 'Mazeret', 'Babalık', 'Ücretsiz', 'Rapor')),
  start_date date not null,
  end_date date not null,
  return_date date not null,
  day_count integer not null,
  check (end_date >= start_date),
  check (return_date > end_date)
);

create table if not exists opinions (
  id bigint generated always as identity primary key,
  evaluator_id bigint not null references personnel(id) on delete cascade,
  oiler_id bigint not null references personnel(id) on delete cascade,
  score smallint check (score between 1 and 5),
  veto boolean not null default false,
  reason text not null default '',
  unique (evaluator_id, oiler_id),
  check (score is not null or veto)
);

-- Öneriden seçilen vardiyalar. Vardiya çıkışı = work_date + 1 gün (uygulama tarafından türetilir).
create table if not exists assignments (
  id bigint generated always as identity primary key,
  personnel_id bigint not null references personnel(id) on delete cascade,
  ship_id bigint not null references ships(id) on delete cascade,
  work_date date not null,
  replaced_person_id bigint references personnel(id) on delete set null,
  created_at timestamptz not null default now(),
  unique (personnel_id, work_date)
);

create table if not exists error_logs (
  id bigint generated always as identity primary key,
  code text not null,
  ref text,
  message text,
  detail text,
  created_at timestamptz not null default now()
);

-- ===== Sürüm 2 tabloları =====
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


-- Güvenlik: RLS açık, politika yok. Yalnızca sunucu tarafındaki service_role anahtarı erişebilir.
-- (service_role anahtarını yalnızca Streamlit secrets içinde tutun, asla GitHub'a koymayın.)
alter table machine_types enable row level security;
alter table ships enable row level security;
alter table ship_machines enable row level security;
alter table personnel enable row level security;
alter table personnel_history enable row level security;
alter table leaves enable row level security;
alter table opinions enable row level security;
alter table assignments enable row level security;
alter table error_logs enable row level security;
alter table settings enable row level security;
alter table holidays enable row level security;
alter table leave_balances enable row level security;
alter table audit_log enable row level security;

-- ===== Sürüm 3 =====
-- Gemi başına vardiya gününde gereken en az yağcı sayısı (boş = belirtilmedi)
alter table ships add column if not exists required_oilers smallint
  check (required_oilers is null or required_oilers between 0 and 10);

-- Silinen personel kaydı saklanır ve geri getirilebilir
alter table personnel add column if not exists deleted_at timestamptz;

-- Öneri ile seçim arasındaki fark (Sapma raporu)
create table if not exists suggestion_log (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  ship_name text not null,
  work_date date not null,
  chosen_person text not null,
  chosen_rank integer not null,
  top_person text not null,
  chosen_score numeric,
  top_score numeric,
  candidate_count integer not null,
  reason text not null default ''
);
alter table suggestion_log enable row level security;

-- Sürüm 3.2 eki: grupçu personel için gün-gemi eşleşmesi (migration_v4.sql ile aynı)
alter table personnel add column if not exists weekday_ships jsonb not null default '[]'::jsonb;
