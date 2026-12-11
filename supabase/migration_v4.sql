-- Sürüm 3.2 eki: grupçu personel için gün-gemi eşleşmesi. Mevcut verilere dokunmaz.
-- Supabase > SQL Editor'de bir kez çalıştırın. İki kez çalıştırmak zarar vermez.
-- (Önce migration_v3.sql çalıştırılmış olmalıdır.)

-- Örn. [{"weekday": 4, "ship_id": 2}] : Cuma (4) günü 2 numaralı gemide çalışır.
-- Boş dizi = grupçu değil, tüm vardiyalar ana gemide.
alter table personnel add column if not exists weekday_ships jsonb not null default '[]'::jsonb;
