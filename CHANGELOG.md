[CHANGELOG.md](https://github.com/user-attachments/files/36263588/CHANGELOG.md)
# Değişiklik günlüğü

Sürüm numarası: **MAJOR.MINOR.PATCH**. Yeni özellik MINOR, hata düzeltmesi PATCH, büyük yeniden yapılanma MAJOR artırır.
Her sürüm GitHub'da `v3.1.0` gibi bir **etiket (tag)** ile işaretlenir; geri dönüş için bkz. `SURUMLEME.md`.
Veritabanı değişiklikleri **yalnızca eklemelidir**; bu yüzden eski sürüm kodu yeni şemayla da çalışır (bir test bunu denetler).

## 3.6.0 - 2026-12-12
- Giriş: kullanıcı listeden adını seçer. İlk girişte kişi kendi şifresini belirler (en az 4 karakter, büyük-küçük harf duyarlı); sonraki girişlerde sorulur.
- Kaba kuvvet koruması: 5 hatalı denemeden sonra hesap 5 dakika kilitlenir; ekranda kalan deneme hakkı gösterilir.
- Şifre sıfırlama: "Şifremi unuttum" ile kayıtlı e-posta adresine 4 haneli kod gider (10 dakika geçerli, en fazla 5 yanlış deneme). Kod doğrulanınca yeni şifre belirlenir.
- E-posta: Gmail SMTP ve uygulama şifresi, gizli ayarlarda (`.streamlit/secrets.toml.example` örneğine bakın).
- Görüşler sayfası yeniden yazıldı: pörtföy sahibi yalnızca yönettiği rolde kriter puanı ve veto girer, sorun uyarısı ekler; diğer roller salt okunur görünür.
- Yönetici bir kullanıcının şifresini sıfırlayabilir; kullanıcı bir sonraki girişte yeni şifresini belirler.
- Veri: `migration_v5.sql` (kullanıcı tablosu, e-posta, kilit ve sıfırlama alanları) ve `migration_v6.sql` (kriter puanları, vetolar, sorun uyarıları). Her ikisi de yalnızca ekleme yapar.

## 3.5.0 - 2026-12-12
- Puanlama: pörtföy sahibi her personeli 1-5 arası değerlendirir. Yağcı, güverte lt. ve gemici: çarkçı/kaptanla uyum (%50), iş bilgisi (%30), işe geliş-gidiş (%15), pörtföy ilişkisi (%5). Kaptan ve çarkçı (zabitan): uyum kriteri yoktur; kalan kriterler orantılı ağırlıklanır.
- Ortalama 3'ün altındaki kişi önerilmez; neden yazılır. Puanı girilmemiş kişi puansız kalır ve önerilebilir.
- Veto: pörtföy sahibi bir personeli vetolayabilir. Veto varsa puan ne olursa olsun önerilmez; neden yazılır. Veto kalıcı değildir, istenen zaman kaldırılır.
- Öneri: her seferinde en uygun 4 aday gösterilir; önerilmeyenler için neden listelenir.
- Sorun uyarıları: bir yöneticinin işaretlediği sorun öneri listesinde uyarı olarak görünür; adayı elemez ve puanı değiştirmez.
- Eski çarkçı/kaptan görüşleri puan ve veto olarak kullanılmaz. Eski görüş tabanlı veto kuralı kaldırıldı.
- Veri: `manager_scores` (kriter kolonları), `vetoes`, `person_flags` tabloları. `supabase/migration_v6.sql` yalnızca ekleme yapar.
- Eski görüşlerin silinmesi ayrı ve elle çalıştırılan bir adımdır (`supabase/manuel/eski_gorusleri_sil.sql`); önce yedek alın.

## 3.4.0 - 2026-12-12
- Giriş: kullanıcı adı ve şifreyle giriş. Hiç kullanıcı yokken "İlk kurulum" ekranı proje yöneticisi hesabını oluşturur.
- Hesaplar yalnızca proje yöneticisi tarafından açılır (Sistem > Kullanıcılar). Geçici şifre verilir; kullanıcı ilk girişte şifresini değiştirmek zorundadır.
- Şifreler özet (PBKDF2-SHA256) olarak saklanır; açık metin yoktur. Yönetici şifre sıfırlayabilir ve hesabı pasifleştirebilir.
- Rol bazlı yetki tanımı: her kullanıcının yönettiği roller ve salt okunur görebildiği roller. Proje yöneticisi her şeyi görür ve yönetir.
- Veritabanı: `supabase/migration_v5.sql` (users tablosu, yalnızca ekleme). Yeni kurulumda `schema.sql` bunu zaten içerir.
- Henüz uygulanmadı (sonraki sürüm): sayfalarda kişi listelerinin kullanıcının görebildiği rollere göre filtrelenmesi, yazma işlemlerinde yönetme yetkisinin denetlenmesi, bölüm algoritmaları (Zabitan, Güverte) ve Gemici / Güverte Lt. rollerinin personel olarak eklenmesi. Bu tamamlanana kadar giriş yapan herkes tüm sayfaları görebilir.

## 3.3.0 - 2026-12-12
- Düzeltme: İzin uyarısı, birden çok gemide eksik yaratan izinlerde her gemi için ayrı ve doğru sayılarla gösterilir (önceden tek gemi adı ve toplam gün sayısı yazılıyordu).
- Excel personel şablonuna "Gün-Gemi Planı" sütunu eklendi; Grupçu personel Excel'den eklenebilir (ör. "Pazartesi=GEMİ A; Cuma=GEMİ B").
- Yedekten geri yükleme: Ayarlar > Sistem kontrolü'nde JSON yedeği yüklenir; yalnızca veritabanında olmayan kayıtlar eklenir, hiçbir şey silinmez veya üzerine yazılmaz. Önizleme ve onay kutusu ile çalışır.
- Haftalık taslak: Çok günlü plan sayfasında bir tarih aralığındaki eksik gün-gemi boşlukları sırayla önerilir; "Taslağı kaydet" basılana kadar veri değişmez.
- Performans: Veto kontrolü yalnızca ilgili görüşlere bakar; taslak gün özetini gün başına bir kez hesaplar. Grupçu eklemesiyle oluşan yavaşlama giderildi (ölçüm: scripts/perf_check.py).
- Test: izin uyarısı, grupçu içe aktarma, geri yükleme, haftalık taslak ve gemi sayfası Excel yükleme için davranış testleri eklendi.
- Şablon örnekleri değişti: grupçu örneği eklendi (eski test beklentileri buna göre güncellendi).

## 3.2.0 - 2026-12-11
- Arefe kuralı: arefe günü çalışılırsa 10 saat (6+4) bayram/arefe saati sayılır; arefe günü vardiya çıkışı artık saat yazmaz.
  Ayarlar'da "Arefe günü vardiya çıkışı" yerine "Arefe günü çalışma (saat)" alanı var. Arefe, aylık normal kapasiteye sayılmaz.
- Yeni durum: Grupçu. Vardiya günlerinin her biri ayrı bir gemide olabilir (ör. Pzt-Çar Beykoz, Cuma Moda);
  Personel formunda her gün için gemi seçilir ve vardiya planı özet olarak gösterilir. Günlük durum, Takvim, Öneri,
  Kural kontrolleri, Personel listesi ve izin etki analizi bu gemiyi kullanır (izin, gün-gemi bazında değerlendirilir). `supabase/migration_v4.sql` (yalnızca ekleme) çalıştırılmalıdır.
- Gemi ve makine sayfasına Excel ile toplu gemi yükleme eklendi (şablon: Gemi Adı, Makine Tipi). Eksik makine tipleri otomatik oluşturulur; mevcut gemiler tekrar eklenmez.
- Sürüm notu sayfaların altında; açılır "Sürüm notu" bölümünde bu sürümün değişiklikleri görünür.

## 3.1.0 - 2026-12-09
- Sürüm numarası ve değişiklik günlüğü; sürüm kenar çubuğunda ve Ayarlar > Sistem kontrolü'nde görünür.
- Özellik uyumluluk kontrolü: hangi migration'ın eksik olduğunu gösterir.
- Veritabanı migration dosyalarının yalnızca eklemeli olduğunu denetleyen test.
- `SURUMLEME.md`: etiketleme, çalışan sürüme geri dönüş, veri güvenliği.
- `docs/Personel_Planlama_Test_Senaryolari.xlsx`: 219 manuel test senaryosu (mutlu yol, negatif, sınır, veri bütünlüğü,
  dayanıklılık, mobil), otomatik özet ve yayına alma kararı; `docs/personel_test_verisi.xlsx`: Toplu yükleme ile yüklenebilen test personeli.

## 3.0.0 - 2026-12-09
- Gemi başına gereken yağcı sayısı, izin etki analizi, adil dağılım, vardiya takası.
- Fazla mesai/puantaj raporu, Kişi sayfası, Excel'den toplu personel yükleme.
- Silinen personeli geri getirme, Sapma raporu, Telegram günlük özeti.
- GitHub Actions ile otomatik test. `supabase/migration_v3.sql`.

## 2.0.0 - 2026-12-09
- Günlük durum, Takvim, Çok günlü plan, İzin bakiyesi, Uyarılar, Geçmiş.
- Ayarlanabilir kurallar ve ekrandan bayram takvimi, Excel/PDF raporları, Tablo/Kart görünümü.
- Haftalık yedek ve Supabase ping iş akışları. `supabase/migration_v2.sql`.

## 1.0.0 - ilk sürüm
- Gemi, makine, personel, izin, görüş sayfaları; öneri algoritması (en fazla 4 aday), vardiya çıkışı,
  aylık saat hesabı (bayram/arefe kuralları), hata kodları ve loglama, Supabase veri depolama.
