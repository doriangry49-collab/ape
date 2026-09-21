# 📊 GELİR BİRİMİ 001: HAFTALIK PORTFÖY VE TALEP ÖLÇÜM TABLOSU

Bu tablo; Gebze bölgesindeki inbound kanallardan gelen taleplerin hacmini, operasyonel hızımızı ve nihai yetki belgesi dönüşüm oranlarını haftalık olarak takip etmek için tasarlanmıştır.

---

## 🎯 TEMEL PERFORMANS GÖSTERGELERİ (KPI HEDEFLERİ)

| Metrik | Tanım | Sağlıklı Eşik Değeri | Açıklama |
|---|---|---|---|
| **Gelen Talep (Inbound Leads)** | Form, arama veya mesajla fiyat analizi isteyen mülk sahibi sayısı | **Haftalık 5 - 10 adet** | Huniye giren ham hacim |
| **İlk Yanıt Süresi (FRT)** | Talep geldikten sonra mülk sahibini arama/mesaj atma süresi | **< 15 Dakika** | Gayrimenkulde ilk 30 dakikada aranan müşterinin dönüşüm ihtimali 7 kat daha yüksektir |
| **Rapor Teslim Süresi** | 2 sayfalık piyasa fiyat analizinin müşteriye iletilme süresi | **< 24 Saat** | Güven ve profesyonellik testi |
| **Görüşme / Randevu Oranı** | Analiz teslimi sonrası mülkü yerinde görme randevusu alma oranı | **%40 - %60** | Analizin kalitesini ve ilgiyi gösterir |
| **İmzalanan Yetki Belgesi** | Resmi aracılık/yetki sözleşmesi imzalanan portföy sayısı | **Haftalık 1 - 2 adet** | Nihai gelir üreten çıktı |
| **Dönüşüm Oranı (Lead -> Portföy)**| İmzalanan Sözleşme / Gelen Toplam Talep | **%15 - %20** | Tüm akışın verimliliği |

---

## 🗓️ HAFTALIK TAKİP ŞABLONU (HAFTA BAZINDA ÇETELE)

| Hafta No | Tarih Aralığı | Toplam Talep | Kanal Dağılımı (Web / Harita / Referans / Sosyal) | Ort. İlk Yanıt Süresi | Teslim Edilen Analiz | Yapılan Yüz Yüze Görüşme | İmzalanan Portföy | İptal / Ret Nedeni (En Sık) |
|---|---|---|---|---|---|---|---|---|
| **Hafta 1** | 21.09 - 27.09.2026 | _Örn: 4_ | 2 Web, 1 GBP, 1 Referans | 12 dk | 4 | 2 | 1 | "Fiyatı çok yüksek istiyor, pazarlık istemiyor" |
| **Hafta 2** | 28.09 - 04.10.2026 | | | | | | | |
| **Hafta 3** | 05.10 - 11.10.2026 | | | | | | | |
| **Hafta 4** | 12.10 - 18.10.2026 | | | | | | | |

---

## 🗂️ AIRTABLE / GOOGLE SHEETS VERİTABANI SÜTUN YAPISI

Formdan Airtable'a otomatik yazılacak ve n8n ile Şef'in telefonuna iletilecek sütun alanları:

1. `Talep_ID`: Otomatik artan tekil numara (Örn: `GBZ-2026-001`)
2. `Tarih_Saat`: Formun gönderildiği tam an
3. `Ad_Soyad`: Mülk sahibinin adı soyadı
4. `Telefon`: İletişim numarası (Tıklanabilir `tel:` formatı)
5. `Mahalle`: Gebze içi seçilen mahalle (Örn: `Tatlıkuyu`)
6. `Mulk_Tipi`: Daire / Dubleks / Müstakil / İşyeri
7. `Metrekare_Brut`: m² bilgisi
8. `Oda_Sayisi`: 1+1, 2+1, 3+1, 4+1
9. `Bulundugu_Kat`: Kat numarası
10. `Bina_Yasi`: 0-5, 6-10, 11-20, 20+
11. `Satis_Amaci`: Satılık / Kiralık / Sadece Değerini Merak Ediyorum
12. `Durum`: `Yeni Talep` -> `Arandı` -> `Analiz Gönderildi` -> `Randevu Alındı` -> `Sözleşme İmzalandı` -> `Reddedildi`
13. `Yanit_Suresi_Dakika`: İlk arama arasındaki dakika farkı
14. `Notlar`: Mülk sahibinin özel istekleri ve emsal açıklamaları
