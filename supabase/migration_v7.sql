-- Sürüm 3.7 eki: önceden tanımlı hesaplar. Kullanıcılar ilk girişte e-posta ve şifreyle kayıt olur.
-- Supabase > SQL Editor'de bir kez çalıştırın. (Önce migration_v5.sql çalıştırılmış olmalıdır.)
-- Zaten varsa atlanır (on conflict do nothing).
insert into users (username, display_name, email, password_hash, manages, views, is_admin, active) values
  ('savas',   'Savaş Bayraktutan', '', null,
     '["Kaptan"]'::jsonb, '["Kaptan","Çarkçı","Güverte Lt.","Gemici"]'::jsonb, false, true),
  ('erdem',   'Erdem Akbulut', '', null,
     '["Çarkçı"]'::jsonb, '["Çarkçı","Kaptan","Yağcı"]'::jsonb, false, true),
  ('emir',    'Emir Okat', '', null,
     '["Güverte Lt.","Gemici"]'::jsonb, '["Güverte Lt.","Gemici"]'::jsonb, false, true),
  ('tevfik',  'Tevfik Duman', '', null,
     '["Yağcı"]'::jsonb, '["Yağcı","Çarkçı"]'::jsonb, false, true),
  ('ugur',    'Uğur Karapunar', '', null,
     '["Kaptan","Çarkçı","Yağcı","Güverte Lt.","Gemici"]'::jsonb,
     '["Kaptan","Çarkçı","Yağcı","Güverte Lt.","Gemici"]'::jsonb, true, true)
on conflict (username) do nothing;
