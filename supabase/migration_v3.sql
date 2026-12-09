-- Sürüm 3 eki: mevcut verilere dokunmaz. Supabase > SQL Editor'de bir kez çalıştırın.
-- İki kez çalıştırmak zarar vermez. (Önce migration_v2.sql çalıştırılmış olmalıdır.)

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
