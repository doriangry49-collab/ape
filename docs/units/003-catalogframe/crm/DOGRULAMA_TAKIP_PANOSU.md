# CatalogFrame Studio — 7 Günlük Doğrulama Takip Panosu

**Karar Kaydı:** `dec_fd761dbb` (`VALIDATE_WITH_USERS`, `56/100`)  
**Hedef:** Tam SaaS backend kodlamadan önce gerçek üretici talebini ve ödeme isteğini ölçmek.  
**Kaynak Şablon:** `crm/top50_mobilya_dekor_sablon.csv` (`b2b_outreach.py` uyumlu 8 sütun; uydurma veri içermez).

---

## Günlük Uygulama Takvimi

| Gün | Eylem | Çıktı / Ölçüm | Durum |
| :--- | :--- | :--- | :--- |
| Gün 1 | Statik vitrin (`web/index.html`) yayın ayarı: `DOMAIN`, `GA4_MEASUREMENT_ID`, `WHATSAPP_NUMBER`, `CONTACT_EMAIL` | Çalışan URL + GA4/UTM event testi | Bekliyor |
| Gün 2 | İnegöl (15), Modoko (10), Masko (10) ve Shopify/İkas/Trendyol (15) gerçek marka listesinin `top50_mobilya_dekor_sablon.csv` içine doldurulması | 50 doğrulanmış kamuya açık kayıt | Bekliyor |
| Gün 3 | `WebXRayScanner` (`scan_xray=True`) ile 50 sitenin katalog görsel ve dönüşüm eksikliklerinin çıkarılması | İlk 50 satır için `xray_summary` | Bekliyor |
| Gün 4 | Telegram onay kapısından ilk 15 kişiselleştirilmiş B2B erişim paketinin Şef onayına sunulması | Gönderilen: `0 / 15` | Bekliyor |
| Gün 5 | İkinci 20 markanın kontrollü erişimi + gelen tekil ürün fotoğraflarının üretimi | Gönderilen: `0 / 35` | Bekliyor |
| Gün 6 | Son 15 markanın erişimi + teslim edilen örnekler için fiyat teklifi (`990 TL` / `2.490 TL`) paylaşımı | Gönderilen: `0 / 50` | Bekliyor |
| Gün 7 | Karar kapısı değerlendirmesi (`GO` / `PIVOT` / `KILL`) | Aşağıdaki eşik tablosu | Bekliyor |

---

## Haftalık Metrik ve Karar Eşiği Tablosu

| Metrik | Mevcut Değer | `GO` (`BUILD_MVP`) Eşiği | `PIVOT` Sinyali | `KILL` Eşiği |
| :--- | :---: | :---: | :---: | :---: |
| Ulaşılan Marka Sayısı | `0 / 50` | `50` | `>= 30` | `< 30` (operasyon eksik) |
| Nitelikli Yanıt Sayısı | `0` | `>= 5` | `>= 5` | `< 3` |
| Ücretsiz Tekil Örnek Talebi | `0` | `>= 4` | `>= 3` | `<= 1` |
| Ücretli Pilot / Ön-Sipariş (`>= 990 TL`) | `0` | `>= 2` | `0` | `0` |
| En Çok Seçilen Paket (`pricing_select`) | — | Veri bekleniyor | Fiyat revizyonu | Talep yok |
