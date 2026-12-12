-- ============================================================================
-- TEK SEFERLİK, GERİ ALINAMAZ SİLME: eski çarkçı ve kaptan görüşleri (opinions)
-- ============================================================================
-- Ne zaman: migration_v6.sql çalıştırıldıktan sonra, bir kez.
-- Önce: Ayarlar > Yedek ile tam JSON yedeği alın ve saklayın.
-- Not: Görüşlerin içinde veto kayıtları da vardır; bunlar da silinir (yeni modelde veto yoktur).
-- Çalıştırma: Supabase > SQL Editor'de yalnızca aşağıdaki satırı çalıştırın.

delete from opinions;
