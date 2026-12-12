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

-- Sürüm 3.4 eki: kullanıcılar, yetki, kilit ve e-posta ile sıfırlama (migration_v5.sql ile aynı)
create table if not exists users (
  id bigint generated always as identity primary key,
  username text not null unique,
  display_name text not null default '',
  email text not null default '',
  password_hash text,                              -- boş: kullanıcı ilk girişte belirler
  manages jsonb not null default '[]'::jsonb,
  views jsonb not null default '[]'::jsonb,
  is_admin boolean not null default false,
  active boolean not null default true,
  failed_attempts integer not null default 0,
  locked_until timestamptz,
  reset_digest text,
  reset_expires timestamptz,
  reset_tries integer not null default 0,
  reset_verified boolean not null default false,
  created_at timestamptz not null default now()
);
alter table users enable row level security;

-- Sürüm 3.5 eki: pörtföy sahibi puanları, vetolar, sorun uyarıları (migration_v6.sql ile aynı; silme içermez)
-- supabase/manuel/eski_gorusleri_sil.sql (önce Ayarlar > Yedek ile yedek alın).

-- 1) Kriter puanları (yağcı: uyum, iş bilgisi, geliş-gidiş, pörtföy ilişkisi; zabitan: uyum boş kalır)
create table if not exists manager_scores (
  person_id bigint primary key references personnel(id) on delete cascade,
  uyum smallint check (uyum is null or uyum between 1 and 5),
  is_bilgisi smallint check (is_bilgisi is null or is_bilgisi between 1 and 5),
  gelis_gidis smallint check (gelis_gidis is null or gelis_gidis between 1 and 5),
  portfoy_iliskisi smallint check (portfoy_iliskisi is null or portfoy_iliskisi between 1 and 5),
  evaluator_username text not null default '',
  updated_at timestamptz not null default now()
);
alter table manager_scores enable row level security;

-- 2) Veto (pörtföy sahibinin kararı; kalıcı değil; istenen zaman kaldırılır)
create table if not exists vetoes (
  person_id bigint primary key references personnel(id) on delete cascade,
  by_username text not null default '',
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table vetoes enable row level security;

-- 3) Sorun uyarıları (bilgi amaçlı; adayı elemez, puanı değiştirmez)
create table if not exists person_flags (
  id bigint generated always as identity primary key,
  person_id bigint not null references personnel(id) on delete cascade,
  against_person_id bigint references personnel(id) on delete set null,
  flagger_username text not null default '',
  note text not null default '',
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table person_flags enable row level security;
