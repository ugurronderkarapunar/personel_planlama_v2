-- Sürüm 3.4 eki: kullanıcılar, rol bazlı yetki, kilit ve e-posta ile şifre sıfırlama. Mevcut verilere dokunmaz.
-- Supabase > SQL Editor'de bir kez çalıştırın. Şifreler yalnızca özet (hash) olarak saklanır.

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
