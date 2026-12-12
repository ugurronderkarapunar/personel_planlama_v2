-- Sürüm 3.5 eki: pörtföy sahibi puanları (4 kriter), vetolar ve sorun uyarıları. Mevcut verilere dokunmaz.
-- Supabase > SQL Editor'de bir kez çalıştırın. (Önce migration_v5.sql çalıştırılmış olmalıdır.)
-- Eski çarkçı/kaptan görüşlerinin silinmesi AYRI ve elle çalıştırılan bir adımdır:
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
