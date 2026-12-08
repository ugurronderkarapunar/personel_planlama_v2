# Personel Planlama

Gemi personeli için vardiya önerisi ve saat hesabı uygulaması. Streamlit (arayüz) + Supabase (veri).
Telefon ve bilgisayarda tarayıcıdan açılır. Tek kullanıcılıdır, uygulama içinde şifre ekranı yoktur.

## Neler yapar
- **Gemi ve makine:** gemi (tersanede/dışarıda), makine tipi, eşleştirme, gemi başına "karar verici" (Kaptan/Çarkçı).
- **Personel:** Yağcı, Çarkçı, Kaptan. Durumlar: Sabit, İzinci, Tersane 8-5, Tersane Nöbet. Adlar otomatik BÜYÜK HARF.
- **İzinler:** takvimden tarih, otomatik gün sayısı (hafta sonu/bayram dahil), iş başı tarihi.
- **Görüşler:** çarkçı/kaptan her yağcı için 1-5 puan, veto ve neden girer.
- **Öneri:** gün ve gemi için en uygun en fazla 4 yağcıyı puana göre önerir; seçilen kişi atanır ve ertesi gün vardiya çıkışı olur.
- **Saat hesabı:** aylık vardiya sayısı, normal saat (72 saat kapasite), bayram/arefe saati (ayrı kalem).
- **Yedek ve hatalar:** JSON/CSV yedek indirme, hata kayıtları.

## Klasör yapısı
```
app.py                 giriş ve sayfa yönlendirme
pages/                 her sayfa ayrı dosya
core/                  saf iş kuralları (veritabanından bağımsız): rules, suggest, hours, schedule, validators, holidays_tr, errors
db/                    Supabase istemcisi ve CRUD (repo.py)
services/              veri -> kural bağlamı, atama
config/holidays.json   bayram ve arefe takvimi (her yıl güncelleyin)
supabase/schema.sql    tablo oluşturma betiği
tests/                 birim testleri
logs/                  yerel hata logu (errors.log)
```

## 1) Supabase kurulumu (ücretsiz)
1. https://supabase.com adresinde hesap açın, **New project** ile proje oluşturun.
2. **SQL Editor** > yeni sorgu > `supabase/schema.sql` içeriğini yapıştırıp **Run** deyin.
3. **Project Settings > API** bölümünden şunları alın:
   - **Project URL**
   - **service_role** anahtarı (gizli; yalnızca sunucuda kullanılır)

> Tablolarda RLS açıktır ve politika yoktur; yalnızca service_role anahtarı erişebilir. Bu anahtarı GitHub'a koymayın.

## 2) Yerelde çalıştırma
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # içine Supabase bilgilerini yazın
streamlit run app.py
```

## 3) Testler
```bash
python -m unittest discover -s tests -t .
```
Her öneri kuralı, saat hesabı (arefe 10 / bayram 14 / bayram çıkışı 6 örneği dahil), doğrulamalar ve
veritabanı akışı (sahte Supabase ile) test edilir.

## 4) GitHub ve Streamlit Community Cloud
```bash
git init && git add . && git commit -m "Personel Planlama ilk sürüm"
git branch -M main
git remote add origin https://github.com/KULLANICI/personel-planlama.git
git push -u origin main
```
1. https://share.streamlit.io adresinde GitHub ile giriş yapın, **Create app** ile repoyu seçin, ana dosya `app.py`.
2. **Advanced settings > Secrets** alanına `secrets.toml.example` içeriğini kendi değerlerinizle yapıştırın.
3. **Gizlilik:** uygulamada giriş ekranı yoktur. Uygulamayı **özel (private)** yapıp yalnızca kendi e-postanıza erişim verin
   (uygulama **Share** ayarlarından). Aksi halde adresi bilen herkes personel verisini görür.

## Bilmeniz gerekenler
- **Supabase duraklatma:** ücretsiz projeler bir süre (yaklaşık 1 hafta) kullanılmazsa duraklatılabilir. Supabase panelinden
  **Restore** ile geri açılır. Veri silinmez ama uygulama o sürede hata kodu verir (`ERR-PLN-001/002`).
- **Yedek:** ücretsiz planda otomatik yedek yoktur. *Yedek ve hatalar* sayfasından düzenli indirin.
- **Bayram takvimi:** `config/holidays.json` 2026 ve 2027 için hazırdır. Dini bayram tarihlerini Diyanet takvimiyle doğrulayın,
  her yıl yenisini ekleyin. Kayıt olmayan yılda uygulama uyarı verir.
- **Hata kodları:** her hata `ERR-PLN-0xx` kodu ve kayıt numarasıyla ekranda görünür; `logs/errors.log` ve
  Supabase `error_logs` tablosuna yazılır (bulutta yerel log silinebildiği için ikisi birlikte tutulur).

## Kural varsayımları (değiştirmek isterseniz `core/` içinde)
- Vardiya çıkışı, vardiya yapılan günün **ertesi günüdür** ve atamadan türetilir.
- Aynı gün hem arefe hem bayram işaretliyse arefe önceliklidir. `resmi_tatil` kayıtları saat hesabında bayram gibi sayılır.
- Arefe günü **çalışılırsa** normal 6 saat sayılır (kuralda belirtilmediği için varsayım).
- Bayram/arefe saatleri 72 saatlik normal kapasiteye sayılmaz.
- Tersane Nöbet gemi vardiyası sayılır (6 saat, ertesi gün vardiya çıkışı, haftalık 3 sınırına dahil).
- Sabit personelin düzenli vardiyaları da aylık saate dahildir.
- Vardiya günü seçerken Pazar ile Pazartesi de ardışık sayılır.
- Gemide karar verici seçilmemişse kaptan veya çarkçıdan gelen herhangi bir veto engeller.
