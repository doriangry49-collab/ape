# SMO-R1 — Buffer Free API Doğrulama ve Canlı Zamanlama PoC Raporu

> ### 📌 Ortam Notu: n8n Altyapı ve Kurulum Durumu (27-28 Eylül 2026)
> - **Mevcut Durum:** Sistemde önceden kurulu veya arka planda çalışan aktif bir n8n servisi (yerel port 5678/3000/8080) bulunmamaktadır.
> - **Docker Durumu:** PC üzerinde `Docker version 29.6.2` kuruludur ancak arka plandaki Docker Desktop motoru (daemon), Windows WSL2 `wslinstaller/wslservice` süreçlerinin systemd oturum kilitlenmesi nedeniyle GUI arayüzünü açamamıştır.
> - **Uygulanan Çözüm:** R1 canlı testleri, `ape_repo/.env` üzerinden güvenli biçimde okunan Buffer kişisel API anahtarı ile izole Python test motoru (`scratch/test_buffer_r1.py`) üzerinden Buffer GraphQL API'ye doğrudan bağlanarak icra edilmiştir.

---

## 1. Yönetici Özeti (FINDING → EVIDENCE → IMPACT → RECOMMENDATION)

- **FINDING:** 
  1. Buffer Free API kimlik doğrulaması (`Bearer` kişisel API anahtarı ile) %100 başarıyla çalışmaktadır.
  2. Bağlı **3 kanalın tamamı** (Google Business Profile, Instagram İşletme, Facebook Sayfası) API tarafından listelenmiş ve her birine `dueAt` (+10 dakika) zaman damgasıyla gönderi başarıyla kuyruğa eklenmiştir (`post.status: scheduled`).
  3. Canlı test sırasında platform bazlı kritik API şema kuralları keşfedilmiştir:
     - **Google Business Profile:** `metadata.google.type` alanını zorunlu tutar (`whats_new`, `event`, `offer`).
     - **Facebook Sayfası:** `metadata.facebook.type` alanını zorunlu tutar (`post`, `reel`, `story`).
     - **Instagram İşletme:** Salt metin gönderiyi reddeder; en az bir görsel/video URL'si (`assets`) ve `metadata.instagram.shouldShareToFeed: true` parametresini zorunlu tutar.
  4. Resmi dokümandaki kota başlıkları canlı HTTP yanıtlarında birebir kanıtlanmıştır:
     - **Pencere Limiti:** 15 dakikada 100 istek (`ratelimit: "100-in-15min"; r=83; t=470`).
     - **Aylık Limit:** 30 günde 3.000 istek (`x-ratelimit-limit: 3000`, `x-ratelimit-remaining: 2983`).
- **EVIDENCE:** 
  - Buffer GraphQL Endpoint: `https://api.buffer.com` (Test İcrası: 28 Eylül 2026 10:17 UTC)
  - Ham Sonuç Kaydı: `ape_repo/scratch/buffer_r1_final_result.json`
  - Buffer Destek Dokümanı: `https://support.buffer.com/article/599-connecting-and-refreshing-your-google-business-profile`
  - Buffer API Dokümanı: `https://developers.buffer.com/guides/api-limits.html`
- **IMPACT:** Aşama 0 yayın omurgamızın Buffer Free API üzerinden 3 kanala birden insansız zamanlama yapabileceği kesin olarak tescil edilmiştir. n8n'de kurulacak `publish_post` alt akışı, Instagram için görsel yükleme ve platform metadata parametrelerini bu şemaya göre zorunlu parametre olarak geçmelidir.
- **RECOMMENDATION:** R1'in zamanlanan test gönderileri kuyruktadır. R2 (Buffer MCP ve Analitik Doğrulaması) adımı, Buffer'ın metrik yenileme gecikmesi (~24 saat) nedeniyle bu test gönderilerinin üzerinden en az 24 saat geçtikten sonra tetiklenmelidir.

---

## 2. Doğrulanan Kanal Matrisi

Hesap: `do***@gmail.com` | Organizasyon: `My Organization` (ID: `6455...568d`)

| No | Platform / Servis | Kanal Adı | Kanal ID (Maskeli) | Durum | Canlı Test Sonucu |
|---|---|---|---|---|---|
| 1 | `googlebusiness` | Lokal gayrimenkul | `6ab7...ad0a` | Bağlı (Aktif) | ✅ Gönderi Kuyruğa Girdi (`6aba...6beb`) |
| 2 | `instagram` | doriangry48 | `6ab7...aba4` | Bağlı (Aktif) | ✅ Gönderi Kuyruğa Girdi (`6aba...a283`) |
| 3 | `facebook` | Lokal Gayrimenkul | `6455...c194` | Bağlı (Aktif) | ✅ Gönderi Kuyruğa Girdi (`6aba...270d`) |

---

## 3. Canlı API Zamanlama Sonuçları ve Ham Çıktılar

### 3.1 Canlı Test Gönderisi Parametreleri
- **Zamanlama Türü:** `schedulingType: automatic`
- **Gönderi Modu:** `mode: customScheduled`
- **Hedef Zaman (`dueAt`):** `2026-09-28T07:27:05.000Z` (+10 dakika)

### 3.2 Ham API Yanıtları (Maskeli)

#### A. Google Business Profile Test Yanıtı
```json
{
  "channel": "Lokal gayrimenkul",
  "service": "googlebusiness",
  "http_status": 200,
  "createPost": {
    "post": {
      "id": "6aba71d992984ea898166beb",
      "status": "scheduled",
      "dueAt": "2026-09-28T07:27:05.000Z"
    }
  },
  "ratelimit_headers": {
    "ratelimit": "\"100-in-15min\"; r=85; t=471",
    "x-ratelimit-limit": "3000",
    "x-ratelimit-remaining": "2985",
    "x-ratelimit-reset": "1793171396"
  }
}
```

#### B. Instagram İşletme Test Yanıtı
```json
{
  "channel": "doriangry48",
  "service": "instagram",
  "http_status": 200,
  "createPost": {
    "post": {
      "id": "6aba71d992984ea89816a283",
      "status": "scheduled",
      "dueAt": "2026-09-28T07:27:05.000Z"
    }
  },
  "ratelimit_headers": {
    "ratelimit": "\"100-in-15min\"; r=84; t=470",
    "x-ratelimit-limit": "3000",
    "x-ratelimit-remaining": "2984",
    "x-ratelimit-reset": "1793171396"
  }
}
```

#### C. Facebook Sayfası Test Yanıtı
```json
{
  "channel": "Lokal Gayrimenkul",
  "service": "facebook",
  "http_status": 200,
  "createPost": {
    "post": {
      "id": "6aba71d992984ea89816270d",
      "status": "scheduled",
      "dueAt": "2026-09-28T07:27:05.000Z"
    }
  },
  "ratelimit_headers": {
    "ratelimit": "\"100-in-15min\"; r=83; t=470",
    "x-ratelimit-limit": "3000",
    "x-ratelimit-remaining": "2983",
    "x-ratelimit-reset": "1793171396"
  }
}
```

---

## 4. API İstek Limitleri (RateLimit) Ölçüm Tablosu

Buffer API yanıt başlıklarından ham olarak kaydedilen limit değerleri:

| Başlık (Header) | Ölçülen Değer | Resmi Dokümandaki Değer | Doğrulama Durumu |
|---|---|---|---|
| `ratelimit` | `"100-in-15min"; r=83; t=470` | 100 istek / 15 dakika | ✅ TAM EŞLEŞME |
| `x-ratelimit-limit` | `3000` | 3.000 istek / 30 gün | ✅ TAM EŞLEŞME |
| `x-ratelimit-remaining` | `2983` | İstek başına 1 azalır | ✅ TAM EŞLEŞME |
| `x-ratelimit-reset` | `1793171396` | 30 günlük kota sıfırlanma Unix zamanı | ✅ TAM EŞLEŞME |

---

## 5. Kritik Mimari Çıkarımlar ve n8n Tasarım Kuralları

1. **Instagram Metin Gönderisi İmkânsız:** Instagram API salt metin gönderiyi reddetmektedir. APE içerik üretim motoru Instagram için mutlaka görsel URL'si (`assets.image.url`) sağlamalıdır.
2. **Metadata Şartı:** Buffer GraphQL API'si `PostInputMetaData` gerektirmekte; Google için `google.type: whats_new`, Facebook için `facebook.type: post`, Instagram için `instagram.shouldShareToFeed: true` parametreleri n8n alt akışına varsayılan olarak gömülmelidir.
3. **Kanal Sayısı Sınırı:** Free hesapta bağlı 3 kanal tam kapasitededir. 4. bir kanal (örn. X veya YouTube) eklenmek istendiğinde Buffer Free planı yükseltme talep edecektir (Aşama 1'de Postiz gereksinimini teyit eder).

---

## 6. Kabul Kriteri Kontrol Listesi

- [x] Gönderi kuyruğa girdi (`status: scheduled`)
- [x] Ham API yanıtı (maskeli) kaydedildi
- [x] Her kanal için ayrı test sonucu elde edildi (Google, IG, FB)
- [x] Ham `RateLimit` başlıkları ölçüldü ve resmi limitlerle karşılaştırıldı
- [x] Google Business Profile desteği doğrulandı
- [x] Token ve hesap hijyeni sağlandı (açık token yazılmadı)
