

Uploading personel-planlama-tanitim.mp4…

[README.md](https://github.com/user-attachments/files/36263598/README.md)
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
- **Günlük durum:** seçilen günde her geminin çalışanı, izinlisi, atananı ve eksik sayısı; mesaj olarak kopyalama.
- **Takvim:** haftalık/aylık renkli tablo (kim hangi gün nerede), bayram/arefe başlıkları işaretli.
- **Çok günlü plan:** bir gemi için birkaç günü kurallara uyarak birlikte planlama, tek tuşla kaydetme.
- **İzin bakiyesi:** yıllık izin hakkı, kullanılan ve kalan gün.
- **Uyarılar:** aylık saati eşiğe yaklaşan/dolan ve haftalık sınırı dolan izinciler (Özet ve Saat hesabı).
- **Excel / PDF:** aylık saat tablosu ve vardiya çizelgesi indirme (Türkçe karakter destekli).
- **Geçmiş:** kim kimi ne zaman atadı, hangi kayıt değişti.
- **Ayarlar:** kural sayıları (72 saat, haftalık 3 vardiya vb.), ekrandan bayram takvimi, sistem kontrolü ve yazma testi.
- **Gemi başına gereken yağcı:** gemi kaydında "en az N yağcı" tanımlanırsa eksik, bu sayıya göre hesaplanır.
- **İzin etki analizi:** izin girerken "bu izin A gemisinde 3 gün eksik yaratıyor, şu günler için aday yok" uyarısı.
- **Adil dağılım:** isteğe bağlı; adaylar bu ayki normal saati AZ olandan çoğa sıralanır, her adayda "bu ay X saat" yazar.
- **Vardiya takası:** iki atamayı kuralları denetleyerek değiştirir (aynı gün gemi, farklı gün kişi takası).
- **Fazla mesai / puantaj:** kapasite üstü saat + bayram/arefe saatleri, kişi bazında ve günlük dökümle (Excel/PDF).
- **Kişi sayfası:** bir kişinin aylık takvimi, saatleri, izin bakiyesi, görüşleri ve son atamaları tek ekranda.
- **Toplu personel yükleme:** Excel şablonu, satır satır hata raporu, çift kaydı atlama.
- **Silinenleri geri getirme:** silinen personel saklanır; izin, atama ve görüşleri korunur.
- **Sapma raporu:** sistemin ilk önerisi ile sizin seçiminiz arasındaki fark, seçim nedenleri.
- **Telegram günlük özeti, otomatik test, otomatik yedek, Supabase ping:** GitHub Actions ile.
- **Tablo/Kart görünümü:** listelerde telefonda rahat okunan kart görünümü.
- **Yedek ve hatalar:** JSON/CSV yedek indirme, hata kayıtları.

## Klasör yapısı
```
app.py                 giriş ve sayfa yönlendirme
pages/                 her sayfa ayrı dosya
core/                  saf iş kuralları (veritabanından bağımsız): rules, suggest, hours, schedule, validators, holidays_tr,
                       errors, settings, overview, grid, alerts, multiday, leave_balance, reporting,
                       leave_impact, swap, digest, importer, deviation
db/                    Supabase istemcisi ve CRUD (repo.py)
services/              veri -> kural bağlamı, atama, Excel/PDF üretimi
scripts/backup.py      tüm tabloları JSON olarak yedekler
scripts/daily_report.py  günlük özeti Telegram'a gönderir
.github/workflows/     tests.yml (otomatik test), keepalive.yml, backup.yml, daily_telegram.yml
assets/fonts/          PDF için DejaVu yazı tipi (Türkçe karakterler)
config/holidays.json   bayram ve arefe takvimi (her yıl güncelleyin)
supabase/schema.sql    tüm tabloları oluşturur (yeni kurulum)
supabase/migration_v2.sql  sürüm 2 tabloları (v1'den güncelleyenler için)
supabase/migration_v3.sql  sürüm 3 eki: gemi başına gereken yağcı, silinenleri geri getirme, sapma günlüğü
supabase/migration_v4.sql  sürüm 3.2 eki: grupçu personel (gün-gemi planı)
supabase/migration_v5.sql  sürüm 3.4 eki: kullanıcılar ve giriş (yeni kurulumda schema.sql bunu içerir)
supabase/migration_v6.sql  sürüm 3.5 eki: yönetici puanları, sorun uyarıları; ESKİ ÇARKÇI/KAPTAN GÖRÜŞLERİNİ SİLER (önce yedek alın)
tests/                 birim testleri
logs/                  yerel hata logu (errors.log)
```

## 1) Supabase kurulumu (ücretsiz)
1. https://supabase.com adresinde hesap açın, **New project** ile proje oluşturun.
2. **SQL Editor** > yeni sorgu > `supabase/schema.sql` içeriğini yapıştırıp **Run** deyin.
3. **Project Settings > API** bölümünden şunları alın:
   - **Project URL**
   - **service_role** anahtarı (gizli; yalnızca sunucuda kullanılır)

**Önceki sürümden güncelliyorsanız:** `schema.sql` zaten çalıştırıldıysa yalnızca `supabase/migration_v2.sql`
dosyasını SQL Editor'de çalıştırın (settings, holidays, leave_balances, audit_log tabloları). Mevcut verilere dokunmaz.
Çalıştırmadan da uygulama açılır (varsayılan kurallarla); yeni sayfalar tablo eksikliğini açıkça söyler.
**Sürüm 3'e geçerken** ayrıca `supabase/migration_v3.sql` dosyasını çalıştırın (gemi başına gereken yağcı, silinen personeli
geri getirme ve Sapma raporu için). Çalıştırmazsanız bu üç özellik devre dışı kalır, gerisi çalışır; silme işlemi eskisi gibi
**Grupçu personel için** `supabase/migration_v4.sql` dosyasını da çalıştırın (`schema.sql` yeni kurulumda bunu zaten içerir).
kalıcı olur ve arayüz bunu açıkça söyler.
Kontrol için **Ayarlar > Sistem kontrolü** sayfasına bakın.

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

## 5) Otomasyon (isteğe bağlı, önerilir)
GitHub reposunda **Settings > Secrets and variables > Actions** bölümüne `SUPABASE_URL` ve `SUPABASE_KEY` ekleyin.
- **keepalive.yml:** her gün Supabase'e küçük bir okuma yapar, ücretsiz proje duraklatılmaz.
  (Depoda 60 gün hiç etkinlik olmazsa GitHub zamanlanmış işleri durdurur; Actions sekmesinden yeniden açın.)
- **backup.yml:** her pazar tüm tabloları JSON olarak *artifact* yükler, 90 gün saklar.
  Yedekte personel verisi olduğu için bu iş **yalnızca özel (private) depoda** çalışır; depo herkese açıksa atlanır.
  Elle çalıştırmak: Actions > Haftalık yedek > Run workflow. Yerelde: `python scripts/backup.py`.

### Telegram günlük özeti
1. Telegram'da **@BotFather**'a `/newbot` yazın, bot oluşturun ve verdiği **token**'ı alın.
2. Oluşturduğunuz bota bir mesaj yazın (ör. "merhaba"). Tarayıcıda `https://api.telegram.org/bot<TOKEN>/getUpdates`
   adresini açın; çıktıdaki `"chat":{"id": ...}` değeri **chat id**'nizdir (grup için eksi işaretli sayı).
3. GitHub Secrets'a `TELEGRAM_BOT_TOKEN` ve `TELEGRAM_CHAT_ID` ekleyin (`SUPABASE_URL` ve `SUPABASE_KEY` zaten ekli olmalı).
4. **Actions > Günlük Telegram özeti > Run workflow** ile deneyin. Sonra her sabah 07:30'da (İstanbul) kendiliğinden gelir.
Mesaj personel adı içerir; yalnızca Telegram'a gider, Actions log'una yazılmaz. Botu kimlerin göreceğine dikkat edin.

### Otomatik test (tests.yml)
Her `git push` ve çekme isteğinde sözdizimi, 120+ birim testi ve sayfa duman testi çalışır. Actions sekmesinde yeşil ✓ veya
kırmızı ✗ görürsünüz. Dikkat: Streamlit Cloud yine de yeni kodu yayınlar, test başarısızlığı yayını durdurmaz; durdurmak için
GitHub'da *branch protection* kuralı gerekir. Kırmızı ✗ görürseniz Reboot etmeden önce Actions çıktısına bakın.

## Sürümleme ve çalışan sürüme geri dönüş
Sürüm numarası kenar çubuğunda ve *Ayarlar > Sistem kontrolü*'nde görünür; değişiklikler `CHANGELOG.md` dosyasındadır.
Çalıştığını doğruladığınız her sürümü GitHub'da **etiketleyin** (ör. `v3.1.0`). Sorun çıkarsa etiketten bir `stable` dalı açıp
uygulamayı ona bağlayarak dakikalar içinde dönebilirsiniz. **Veriler Supabase'dedir, koddan bağımsızdır; geri dönünce kaybolmaz.**
Veritabanı değişiklikleri yalnızca ekleme yaptığı için eski kod yeni şemayla çalışır (bir test bunu denetler).
Adım adım anlatım ve yayın öncesi kontrol listesi: **`SURUMLEME.md`**.

## Manuel test
`docs/Personel_Planlama_Test_Senaryolari.xlsx`: 219 senaryo (kritik/önemli/küçük önceliklerle), test verisi, otomatik özet ve
"yayına alma kararı" hücresi, hata kaydı sayfası. Test personelini hızlı yüklemek için `docs/personel_test_verisi.xlsx`
(önce TEST-A, TEST-B, TEST-C gemilerini ve makine eşleştirmesini girin). **Testleri gerçek veriyle değil, ikinci bir TEST
ortamında (ayrı Supabase + ayrı Streamlit uygulaması) yapın.**

## Bilmeniz gerekenler
- **Supabase duraklatma:** ücretsiz projeler bir süre (yaklaşık 1 hafta) kullanılmazsa duraklatılabilir. Supabase panelinden
  **Restore** ile geri açılır. Veri silinmez ama uygulama o sürede hata kodu verir (`ERR-PLN-001/002`).
- **Yedek:** ücretsiz planda Supabase'in otomatik yedeği yoktur. Haftalık yedek iş akışını açın veya
  *Yedek ve hatalar* sayfasından indirin.
- **Hız:** okumalar 30 saniye bellekte tutulur, her kayıt işlemi önbelleği temizler. Başka bir yerden (ör. Supabase
  panelinden) veri değiştirirseniz sayfada en geç 30 saniye sonra görünür.
- **Bayram takvimi:** ilk kurulumda `config/holidays.json` (2026-2027) kullanılır. **Ayarlar > Bayram takvimi** sayfasından
  "dosyadaki bayramları aktar" derseniz takvim veritabanına geçer ve ekrandan düzenlenir. Dini bayram tarihlerini
  Diyanet takvimiyle doğrulayın. Kayıt olmayan yılda uygulama uyarı verir.
- **Hata kodları:** her hata `ERR-PLN-0xx` kodu ve kayıt numarasıyla ekranda görünür; `logs/errors.log` ve
  Supabase `error_logs` tablosuna yazılır (bulutta yerel log silinebildiği için ikisi birlikte tutulur).

## Kural varsayımları
Sayısal kurallar (6 saat, haftada 3, 72 saat, 10/14/6, öneri sayısı, uyarı eşiği) **Ayarlar > Kurallar** sayfasından değişir.
Aşağıdakiler mantıksal varsayımlardır ve `core/` içindedir:
- Vardiya çıkışı, vardiya yapılan günün **ertesi günüdür** ve atamadan türetilir.
- Aynı gün hem arefe hem bayram işaretliyse arefe önceliklidir. `resmi_tatil` kayıtları saat hesabında bayram gibi sayılır.
- Arefe günü **çalışılırsa** 10 saat (6+4) bayram/arefe saati sayılır; arefe günü vardiya çıkışı saat yazmaz.
- **Grupçu** durumu: vardiya günlerinin her biri ayrı bir gemide olabilir (Personel formu > Durum: Grupçu). Excel'den eklenemez.
- Bayram/arefe saatleri 72 saatlik normal kapasiteye sayılmaz.
- Tersane Nöbet gemi vardiyası sayılır (6 saat, ertesi gün vardiya çıkışı, haftalık 3 sınırına dahil).
- Sabit personelin düzenli vardiyaları da aylık saate dahildir.
- Vardiya günü seçerken Pazar ile Pazartesi de ardışık sayılır.
- Gemide karar verici seçilmemişse kaptan veya çarkçıdan gelen herhangi bir veto engeller.
- Uyarılar yalnızca izinci ve Tersane 8-5 personel için üretilir; Sabit/nöbetçilerin düzenli vardiyası zaten haftada 3 vardiyaya
  ulaşabildiği için sürekli uyarı çıkmasını önler. Saat tablosunda ise herkes için "Dolu/Yaklaşıyor" durumu görünür.
- Günlük durumda "eksik", vardiya günü olup izinde olan Sabit personel sayısından yerine yapılan atamaların düşülmesiyle bulunur.
- İzin bakiyesinde yalnızca "Yıllık" türü düşülür; yıl sınırını aşan izinler yıllara bölünür.
- Geçmiş kaydı en iyi çabayla yazılır: yazılamazsa asıl işlem (atama vb.) yine de tamamlanır.
- **Gereken yağcı sayısı** tanımlıysa "eksik" yalnızca yağcılar üzerinden hesaplanır (çarkçı/kaptan izni eksik saymaz).
  Tanımlı değilse eski mantık: vardiya günü olup izinde olan Sabit personel sayısı eksi yapılan atamalar.
- **Adil dağılım** için "az" ölçüsü, kişinin o ayki **normal saatidir** (bayram/arefe saatleri sayılmaz). Puanı alt sınırın altında
  kalanlar listenin sonuna atılır, puansızlar etkilenmez. Veto ve diğer tüm kurallar aynen geçerlidir.
- **Vardiya takası** yalnızca öneriden yapılmış atamalar içindir; Sabit kişilerin haftalık düzeni takas edilmez.
- **İzin etki analizi** bir tahmindir: aynı adayı birden çok güne sırayla dağıtarak hesaplar, sonradan girilen izinleri bilemez.
- **Silinenleri geri getirme** yalnızca personel içindir. Gemi, izin gibi diğer kayıtlar silinince kalıcı gider.
- **Sapma raporu** yalnızca Öneri sayfasından yapılan seçimleri kaydeder.
