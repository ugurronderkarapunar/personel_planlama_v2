# 🚢 Personel Planlama & Vardiya Yönetim Sistemi

Gemi personeli (Yağcı, Çarkçı, Kaptan) için kural tabanlı vardiya önerisi, çalışma/bayram saati hesabı ve operasyonel eksik takibi sunan uçtan uca karar destek uygulaması.

## 🎥 Uygulama Tanıtımı

[VIDEO_LINKINI_BURAYA_YAPISTIRIN](https://github.com/user-attachments/assets/f73470c5-a620-4b12-832b-501c4e512332
)

---

## 🎯 Çözdüğü Problem ve Değer Önerisi
Denizcilik operasyonlarında gemi bazlı vardiya planlaması; yasal çalışma kapasiteleri, ardışık vardiya kısıtları, izin çakışmaları ve kaptan/çarkçı onayları nedeniyle manuel takipte yüksek hata riski taşır. **Personel Planlama**, tüm bu iş kurallarını tek bir arayüzde otomatize ederek operasyonel planlama süresini kısaltır ve adil iş yükü dağılımı sağlar.

## ✨ Öne Çıkan Özellikler

- **Akıllı Vardiya Öneri Motoru:** Gemi, makine tipi, karar verici (Kaptan/Çarkçı) puanları (1-5), veto kısıtları ve aylık çalışma saatlerini analiz ederek en uygun en fazla 4 adayı önerir; atama sonrası ertesi gün vardiya çıkışını otomatik işler.
- **Kapsamlı Saat ve Puantaj Hesabı:** 72 saatlik normal çalışma kapasitesi, bayram/arefe saatleri, fazla mesai ve haftalık vardiya sınırlarını otomatik hesaplar; eşik uyarıları üretir.
- **Operasyonel Görünürlük & Planlama:** Günlük gemi/eksik özeti (tek tıkla mesaj kopyalama), haftalık/aylık renkli takvim, çok günlü toplu planlama, kural denetimli vardiya takası ve sapma raporlaması sunar.
- **İzin ve Etki Analizi:** Hafta sonu ve resmi tatilleri dikkate alarak izin günü hesaplar; girilen iznin gelecek günlerde yaratacağı personel eksikliğini önceden uyarır.
- **Raporlama ve Veri Yönetimi:** Türkçe karakter destekli **Excel / PDF** puantaj ve çizelge çıktıları, toplu personel aktarımı, denetim geçmişi ve silinen personeli veri kaybı olmadan geri getirme desteği sağlar.

## 🛠️ Teknoloji Yığını ve Mimari
- **Arayüz:** Python, Streamlit (Mobil ve masaüstü uyumlu kart/tablo görünümü)
- **Veritabanı:** Supabase (PostgreSQL, RLS korumalı yapı)
- **Mimari & Kalite:** Veritabanından tamamen izole edilmiş saf iş kuralları katmanı (`core/`), 120+ birim ve duman testi (`unittest`)
- **Otomasyon (GitHub Actions):** Her push'ta otomatik test, haftalık JSON yedekleme, veritabanı keep-alive ve sabah 07:30 Telegram günlük operasyon özeti

## 🚀 Hızlı Kurulum

1. **Veritabanı:** Supabase üzerinde yeni bir proje oluşturup `supabase/schema.sql` dosyasını SQL Editor'de çalıştırın.
2. **Yerel Ortam:**
   ```bash
   git clone [https://github.com/KULLANICI/personel-planlama.git](https://github.com/KULLANICI/personel-planlama.git)
   cd personel-planlama
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml

https://github.com/user-attachments/assets/f73470c5-a620-4b12-832b-501c4e512332

