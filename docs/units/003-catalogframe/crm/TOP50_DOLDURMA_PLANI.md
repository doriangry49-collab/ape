# CatalogFrame Studio — Top-50 Mobilya ve Dekorasyon Marka Doldurma Planı

**Hedef Dosya:** `docs/units/003-catalogframe/crm/top50_mobilya_dekor_sablon.csv`  
**Durum:** `50 / 50` marka kamuya açık resmi kaynaklardan doğrulanarak dolduruldu (Dalga 1: `1–10`, Dalga 2: `11–25`, Dalga 3: `26–50`). `#25 Bellona Akdeniz Mobilya` satırı `https://www.akdenizmobilya.com` adresine güncellendi.  
**İlke (`SPEC-0017` / KVKK):** Yalnızca kamuya açık kurumsal iletişim bilgileri (`info@`, `satis@`, kurumsal WhatsApp/mağaza hattı) kaydedilir; kişisel numara veya uydurma kayıt girilmez.

---

## 1. Bölgesel ve Kanal Bazlı Kota Planı

| Küme / Kanal | Toplam Kota | Doldurulan (İlk 10) | Kalan | Birincil Kamuya Açık Kaynak |
| :--- | :---: | :---: | :---: | :--- |
| İnegöl (Koltuk / Yemek / Yatak Odası) | 15 | 15 | 0 | `imos.org.tr` üye rehberi, `inmob.org.tr`, üretici resmi `/iletisim` sayfaları |
| Modoko (İstanbul Anadolu) | 10 | 10 | 0 | `modoko.com.tr` mağaza rehberi + resmi marka `/iletisim` sayfaları |
| Masko (İstanbul Avrupa) | 10 | 10 | 0 | `masko.com.tr` mağaza rehberi + resmi marka `/iletisim` sayfaları |
| Shopify / İkas / Butik Seramik & Aydınlatma | 15 | 15 | 0 | `hipicon.com` tasarım atölyeleri + resmi marka e-ticaret `/iletisim` sayfaları |
| **Toplam** | **50** | **50** | **0** | — |

---

## 2. Önceliklendirme Puanı (`oncelik_puani`, 100 üzerinden)

1. **+35 puan:** Çok SKU'lu koltuk, yemek/yatak odası, seramik veya aydınlatma kataloğu (yüksek sahneleme ihtiyacı).
2. **+25 puan:** Mevcut sitede düzensiz ışık, karışık atölye arka planı veya düşük X-Ray skoru (`WebXRayScanner`).
3. **+20 puan:** Aktif e-ticaret veya doğrudan kurumsal WhatsApp + e-posta iletişim kanalı.
4. **+20 puan:** Sezonluk ürün ekleyen bağımsız üretici/atölye (hızlı karar verici).

---

## 3. Uygulama Sırası (Gün 2–6)

1. **Dalga 1 (Sıra 1–10 — Hazır):** İlk 10 marka için `prepare_b2b_batch(..., scan_xray=True, send_telegram=False)` çalıştırılarak yerel `PENDING_CHEF_APPROVAL` erişim paketi üretildi.
2. **Dalga 2 (Sıra 11–25 — Tamamlandı):** 12 İnegöl ve 3 Modoko üreticisinin resmi alan adı ve kurumsal iletişim bilgisi CSV'ye eklendi ve `scan_xray=True` ile 2. dalga erişim paketi üretildi.
3. **Dalga 3 (Sıra 26–50 — Tamamlandı):** 8 Masko + 4 Modoko + 13 butik seramik/aydınlatma/ev dekorasyonu markası eklendi, `#25 Bellona Akdeniz Mobilya` URL'si `https://www.akdenizmobilya.com` olarak güncellendi ve `scan_xray=True` ile 3. dalga erişim paketi üretildi.
4. **Gönderim Kilidi (`GEMINI.md` Madde 2):** Hiçbir mesaj otomatik gönderilmez; her dalga önce `data/reports/b2b_batch_YYYY-MM-DD.md` veya Telegram Şef Onay Kapısı üzerinden tek tek onaylanır.
