# Sürümleme ve çalışan sürüme geri dönüş

Amaç: yeni bir özellik bir şeyi bozarsa, **çalışan sürüme dakikalar içinde ve veri kaybetmeden** dönebilmek.

## Temel fikir
- **Kod** GitHub'da, **veri** Supabase'de durur. İkisi birbirinden bağımsızdır. Kodu eski sürüme almak veriyi silmez.
- Her veritabanı değişikliği (migration) **yalnızca ekleme** yapar (yeni tablo, yeni boş sütun). Hiçbir şey silinmez veya
  yeniden adlandırılmaz. Bu yüzden eski kod, yeni şemayla da çalışır. `tests/test_versioning.py` bunu denetler;
  yıkıcı bir migration yazılırsa test kırmızı olur.

## Her yeni sürümde (kontrol listesi)
1. **Yedek al:** uygulamada *Yedek ve hatalar > Yedeği hazırla*, JSON'u bilgisayarına kaydet. (Haftalık otomatik yedek de var.)
2. **Testler yeşil mi?** GitHub > Actions > "Testler" ✅ olmalı.
3. `core/version.py` içindeki `APP_VERSION` ve `CHANGELOG.md` güncellendi mi?
4. Migration varsa SQL Editor'de **önce** onu çalıştır, **sonra** kodu yükle.
5. Yükledikten sonra Test senaryoları Excel'indeki P1 satırlarını dene.
6. Her şey yolundaysa **etiket (tag)** oluştur (aşağıda).

## Sürümü etiketleme (çalışan noktayı işaretleme) — terminalsiz
1. GitHub'da repoya gir > sağdaki **Releases** > **Create a new release** (veya "Draft a new release").
2. **Choose a tag** alanına `v3.1.0` yaz > **Create new tag: v3.1.0 on publish**.
3. Başlık: `3.1.0`, açıklama: CHANGELOG'dan ilgili bölümü yapıştır > **Publish release**.

Artık `v3.1.0` her zaman o günkü kodu temsil eder. **Çalıştığını doğruladığınız her sürümü etiketleyin.**

## Geri dönüş yöntemleri

### A) En kolayı: etiketten bir "stable" dalı açıp uygulamayı ona bağlamak (terminalsiz)
1. GitHub'da repo ana sayfasında dal (branch) açılır menüsüne tıkla > **Tags** sekmesi > çalışan etiketi seç (ör. `v3.0.0`).
2. Arama kutusuna `stable` yaz > **Create branch: stable from v3.0.0**.
3. Streamlit Community Cloud'da uygulamanın **⋮ > Settings** bölümünde **Branch** alanını `stable` yap, kaydet.
   Menü adları değişmiş olabilir. Branch alanını bulamazsanız: önce **Secrets** metnini bir yere kopyalayın, uygulamayı silip
   aynı repodan `stable` dalıyla yeniden dağıtın ve Secrets'ı yapıştırın. **Veriler (Supabase) bundan etkilenmez.**
4. Sorun çözülünce `main` dalını düzeltin, uygulamayı tekrar `main`'e bağlayın.

### B) `main` dalını eski hale getirmek (terminal)
```bash
git fetch --tags
git revert --no-edit v3.0.0..HEAD     # etiketten bu yana yapılan her değişikliği geri alan yeni commit'ler üretir
git push
```
Geçmiş silinmez; geri dönüşün kendisi de bir commit olur, istenirse tekrar geri alınır.

## Geri dönünce veri ne olur?
- **Hiçbir kayıt silinmez.** Personel, izin, atama, görüş, ayar, bayram takvimi olduğu gibi durur.
- Yeni sürümün eklediği tablolar ve sütunlar kalır, eski kod bunları kullanmaz (yok sayar).
- **Bilinen fark (3.x → 2.x):** 3.x'te silinen personel kayıttan silinmez, "silindi" işaretlenir ve pasif yapılır. 2.x bu işareti
  bilmediği için o kişileri **Aktif: Hayır** olarak listede gösterir. Veri kaybolmaz; 3.x'e dönünce yine "Silinenler"de görünür.
- Yeni sürüm kullanılırken girilen veriler (ör. gemi başına gereken yağcı) eski sürümde görünmez ama kaybolmaz.

## Sorun kodda değil, verideyse
Yedeğiniz varsa Supabase'de **Table Editor > ilgili tablo > Insert > Import data from CSV** ile CSV yedeğini (Yedek sayfasındaki
zip) tablo tablo geri yükleyebilirsiniz. Otomatik geri yükleme betiği şu an yoktur. Büyük veri hatasında önce Supabase
panelini (ve yedeklerinizi) kullanarak durumu inceleyin, acele toplu silme/ekleme yapmayın.

## Güvenli deneme düzeni (önerilir)
- İkinci bir ücretsiz Supabase projesi + ikinci bir Streamlit uygulaması açın; bu **TEST ortamı** olsun.
- Yeni özellikleri önce bir `dev` dalında bu ortamda deneyin (Test senaryoları Excel'i bu ortamda doldurulur).
- Sorunsuzsa `dev` dalını `main`'e birleştirin. Gerçek personel verisiyle test yapmayın.
