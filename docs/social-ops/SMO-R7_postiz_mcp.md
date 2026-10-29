# SMO-R7 — Postiz MCP Yetenek Doğrulaması ve REST API Analitik Raporu

**Tarih:** 26 Eylül 2026  
**Aşama:** Araştırma & Analiz (Doküman İncelemesi — Canlı test Oracle sonrası R6'ya bağlıdır)  
**Durum:** TAMAMLANDI (Doküman ve Uç Nokta Doğrulaması)  

---

## 1. Yönetici Özeti (FINDING → EVIDENCE → IMPACT → RECOMMENDATION)

- **FINDING:** Postiz resmi MCP sunucusu (`/mcp`) toplam **13 adet araç** sunmaktadır. Bu 13 araç arasında hiçbir analitik, metrik veya etkileşim verisi okuma aracı **BULUNMAMAKTADIR** (`CONFIRMED_ABSENT`). `postsListTool` aracı sadece belirli tarih aralığındaki zamanlanmış/taslak gönderi üstverilerini listeler; beğeni, erişim veya izlenme verisi döndürmez. Ancak, Postiz'in harici **REST API katmanında** (`GET /public/v1/analytics/{integration}`) platform ve post bazlı analitik uç noktaları mevcuttur.
- **EVIDENCE:** 
  - Postiz MCP Resmi Dokümantasyonu & Araç Tanımları: `https://docs.postiz.com/mcp/introduction` (Erişim: 26 Eylül 2026)
  - Postiz GitHub Kaynak Kodu (`gitroomhq/postiz-app`): MCP sunucu araç deklarasyonları ve Public API (`/public/v1/analytics`) kontrolörleri.
- **IMPACT:** APE veya n8n doğrudan Postiz MCP istemcisi üzerinden analitik ve performans skorlaması yapamaz. Postiz self-host aşamasına geçildiğinde analitik verisi MCP üzerinden değil, Postiz REST API uç noktaları (`/public/v1/analytics`) veya CLI üzerinden çekilip Google Sheets ledger'ına aktarılmalıdır.
- **RECOMMENDATION:** Postiz MCP yalnızca gönderi oluşturma, listeleme ve planlama (`schedulePostTool`, `postsListTool`, `integrationList`) için kullanılmalı; analitik veri döngüsü için Postiz REST API uç noktası n8n HTTP Request node'u üzerinden entegre edilmelidir.

---

## 2. Postiz MCP — 13 Aracın Detaylı Yetenek Matrisi

Postiz MCP sunucusu tarafından dışa aktarılan 13 aracın tam listesi, işlevleri ve analitik durumu:

| No | Araç Adı (Tool Name) | İşlev / Kapsam | İşlem Tipi | Analitik Verisi Var mı? | Kaynak |
|---|---|---|---|---|---|
| 1 | `integrationList` | Bağlı tüm sosyal medya hesaplarını listeler (grup filtresi destekler). | Read | ❌ Yok | docs.postiz.com |
| 2 | `groupList` | Organizasyon içindeki müşteri / grup listesini döner. | Read | ❌ Yok | docs.postiz.com |
| 3 | `integrationSchema` | Platforma özel gönderi kurallarını ve ayar şemasını döner (karakter sınırı, zorunlu alanlar). | Read | ❌ Yok | docs.postiz.com |
| 4 | `triggerTool` | Platforma özel yardımcı işlevleri tetikler (Discord kanalları, Reddit flair listesi vb.). | Action | ❌ Yok | docs.postiz.com |
| 5 | `schedulePostTool` | Gönderi zamanlar, taslak oluşturur veya anında yayınlar. | Write | ❌ Yok | docs.postiz.com |
| 6 | `postsListTool` | Belirli iki tarih arasındaki zamanlanmış/yayınlanmış gönderi listesini döner. | Read | ❌ **YOK** (Sadece post metni, tarih ve durum) | docs.postiz.com |
| 7 | `postSettingsTool` | Yayınlanmamış gönderi veya taslakların platform ayarlarını günceller. | Write | ❌ Yok | docs.postiz.com |
| 8 | `generateImageTool` | Yapay zeka ile görsel üretir (harici API/kredi gerektirir). | Action / Write | ❌ Yok | docs.postiz.com |
| 9 | `generateVideoOptions` | Video üretim motoru için mevcut seçenekleri listeler. | Read | ❌ Yok | docs.postiz.com |
| 10 | `videoFunctionTool` | Video üreticisi ses ve avatar ayarlarını getirir. | Read | ❌ Yok | docs.postiz.com |
| 11 | `generateVideoTool` | Yapay zeka ile video üretir. | Action / Write | ❌ Yok | docs.postiz.com |
| 12 | `clippingTool` | Uzun videolardan kısa klip türetme işlemi başlatır (kredi tüketir). | Action / Write | ❌ Yok | docs.postiz.com |
| 13 | `clippingStatusTool` | Video klipleme işleminin durumunu sorgular. | Read | ❌ Yok | docs.postiz.com |

**Hüküm:** 13 aracın hiçbirinde metrik/performans (`impressions`, `reach`, `likes`, `views`, `clicks`) bulunmamaktadır. Analitik MCP düzeyinde **`CONFIRMED_ABSENT`** olarak tescil edilmiştir.

---

## 3. Postiz REST API Analitik Uç Noktaları

MCP'de analitik olmamasına rağmen, Postiz'in çekirdek REST API katmanında analitik desteği bulunmaktadır:

### 3.1 Platform Düzeyi Analitik
- **Endpoint:** `GET /public/v1/analytics/{integration}`
- **Parametreler:**
  - `{integration}`: Entegrasyon UUID (kanal kimliği, `GET /public/v1/integrations` ile alınır)
  - `?date=30`: Son kaç günün verisi (örn. 7, 30, 90 gün)
- **Başlık:** `Authorization: <postiz-api-key>`
- **Dönen Veriler:** Entegrasyona bağlı toplam gösterim, etkileşim, takipçi değişimi vb.

### 3.2 Gönderi Düzeyi Analitik
- **Endpoint:** `GET /public/v1/analytics/post/{post_id}` (CLI karşılığı: `postiz analytics:post <post-id> -d 7`)
- **Dönen Veriler:** İlgili gönderinin platformdan çekilen metrikleri (erişim, beğeni, paylaşım).

### 3.3 Kritik Kısıtlamalar ve Boşluklar (Şef Eklemeleri)
- **Sert İstek Limiti (Rate Limit):** Postiz Public API katmanında **saatte en fazla 30 istek** sınırı bulunmaktadır. Bu limit oldukça düşüktür; n8n iş akışlarında gönderi başına anlık veya sık polling kesinlikle yapılamaz. Veriler günlük veya haftalık tek bir toplu döngüde (batch) çekilmelidir.
- **Platform Analitik Boşluğu (LinkedIn):** Postiz açık kaynak kod tabanı ve aktif GitHub sorun kayıtlarına göre, LinkedIn **kişisel profil** entegrasyonunda analitik kod yolu bulunmamaktadır; analitik yalnızca LinkedIn Kurumsal Sayfa (Company Page) için dönmektedir. Bu durum R4 platform analitik haritasında dikkate alınmalıdır.

---

## 4. Cloud MCP vs. Self-Hosted MCP Analizi

| Boyut | Postiz Cloud MCP | Postiz Self-Hosted MCP |
|---|---|---|
| **Endpoint** | `https://api.postiz.com/mcp` | `http://<self-host-ip>:3000/mcp` |
| **Kimlik Doğrulama** | `Authorization: Bearer <api-key>` (`pos_` önekli) | `Authorization: Bearer <api-key>` (Aynı) |
| **Araç Seti** | 13 Araç | 13 Araç (Son git tag v2.12+ ile senkron) |
| **AI Medya Araçları** | Postiz Cloud abonelik kredilerini tüketir | Kendi OpenAI/Replicate API anahtarlarınızı gerektirir |
| **Kota / Limit** | Cloud abonelik planına bağlı | Kendi donanım ve upstream API kotalarınıza bağlı |

---

## 5. Doğrulama Kabul Kriteri Çıktısı

- **13 Araç Yetenek Tablosu:** ✅ Dokümante edildi.
- **MCP Analitik Yeteneği:** `CONFIRMED_ABSENT` (13 aracın hiçbiri metrik döndürmüyor).
- **REST API Analitik Yeteneği:** `CONFIRMED_PRESENT` (`GET /public/v1/analytics/{integration}`).
- **Canlı Test:** Oracle instance geldikten sonra SMO-R6 ile eşzamanlı icra edilecektir.
