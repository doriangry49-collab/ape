# SMO-R8 — Açık Kalemler Araştırma Raporu

**Tarih:** 26 Eylül 2026  
**Aşama:** Araştırma & Analiz  
**Durum:** TAMAMLANDI (Tüm kalemler kaynaklı olarak doğrulandı)  

---

## 1. Yönetici Özeti (FINDING → EVIDENCE → IMPACT → RECOMMENDATION)

- **FINDING:**
  1. **Canva Ücretsiz Plan:** Toplu üretim (Bulk Create), Akıllı Boyutlandırma (Magic Switch), Marka Kiti (Brand Kit - 3 renk paleti hariç) ve Şeffaf Arka Planlı PNG indirme özellikleri **ücretsiz planda tamamen kapalıdır**.
  2. **Google Alerts:** Bir Google hesabı başına **1.000 adede kadar alarm** tamamen ücretsiz ve sınırsız süreyle oluşturulabilir (E-posta veya RSS teslimatı).
  3. **F5Bot:** Ücretsiz planda hesap başına **en fazla 5 anahtar kelime** ve **günlük maksimum 20 e-posta uyarısı** sunulmaktadır (Reddit, Hacker News, Lobsters; teslimat gecikmesi ~2 saat).
  4. **KWatch:** Ücretsiz planda yalnızca **2 adet Reddit ve 2 adet Hacker News** anahtar kelimesi izlenebilir. X (Twitter), LinkedIn, Facebook ve Instagram izlemesi ücretsiz planda **yoktur** (Ücretli planlar $19/ay'dan başlar).
  5. **Postiz AGPL-3.0 (Madde 13 Ağ Etkileşimi):** Postiz kaynak kodu değiştirilmeden (unmodified container/self-host) bir REST API veya MCP servisi olarak çalıştırıldığında, APE veya n8n'in kendi kaynak kodlarını açma (copyleft viral bulaşma) zorunluluğu **yoktur**. Sadece Postiz'in çekirdek kodu değiştirilip ağ üzerinden hizmet verilirse değişikliklerin açılması gerekir.
- **EVIDENCE:**
  - Canva Pricing & Features: `https://www.canva.com/pricing/` & `https://www.canva.com/help/article/bulk-create` (Erişim: 26 Eylül 2026)
  - Google Alerts Support: `https://support.google.com/websearch/answer/4815696` (Erişim: 26 Eylül 2026)
  - F5Bot Pricing & FAQ: `https://f5bot.com` (Erişim: 26 Eylül 2026)
  - KWatch Pricing: `https://kwatch.io` (Erişim: 26 Eylül 2026)
  - GNU AGPL-3.0 Section 13: `https://www.gnu.org/licenses/agpl-3.0.en.html` (Erişim: 26 Eylül 2026)
- **IMPACT:** Sosyal dinlemede Google Alerts ve F5Bot Aşama 0 için $0 bütçeyle çalışabilir ancak F5Bot'un 5 kelimelik sınırı nedeniyle sadece ana marka/anahtar terimler izlenebilir. Canva'da toplu üretim ve boyutlandırma otomasyonu ücretsiz yapılamaz; her format tek tek el ile veya harici açık kaynak scriptlerle (ImageMagick/Pillow/ffmpeg) üretilmelidir. Postiz AGPL-3.0 lisansı mimarimize hukuki engel oluşturmaz.
- **RECOMMENDATION:** Canva şablonları temel alınmalı ancak toplu varyasyonlar için APE içi basit Python scriptleri (Pillow) veya doğrudan n8n görsel düğümleri değerlendirilmeli; dinleme katmanında Google Alerts (RSS beslemesi) + F5Bot ücretsiz kotaları kullanılmalıdır.

---

## 2. Detaylı İnceleme

### 2.1 Canva Ücretsiz Plan Kapsamı
| Özellik | Ücretsiz Plan Durumu | Pro Plan Durumu | Not |
|---|---|---|---|
| **Toplu Üretim (Bulk Create)** | ❌ Kapalı | ✅ Var (CSV/Excel import) | Ücretsiz planda her tasarım tek tek düzenlenmeli |
| **Marka Kiti (Brand Kit)** | ⚠️ Kısıtlı | ✅ Tam Erişim | Ücretsiz: Yalnızca 3 renk paleti; font veya logo yükleme yok |
| **Boyut Değiştirme (Magic Switch)** | ❌ Kapalı | ✅ Var (Tek tıkla çoklu boyut) | Ücretsiz: Yeni tuval açıp kopyala-yapıştır gerekir |
| **Şeffaf Arka Plan (PNG)** | ❌ Kapalı | ✅ Var | Ücretsiz: Arka plan her zaman opaktır |
| **SVG Dışa Aktarma** | ❌ Kapalı | ✅ Var | Vektör dışa aktarım Pro'da |
| **Bulut Depolama** | 5 GB | 1 TB | Sosyal medya şablonları için 5 GB Aşama 0'da yeterli |
| **Desteklenen Dışa Aktarımlar** | Standart PNG, JPG, PDF Standart/Baskı (RGB), MP4, GIF | Tüm formatlar + CMYK | 1080p video ve standart görsel indirme serbest |

### 2.2 Sosyal Dinleme ve İstihbarat Limitleri
- **Google Alerts:**
  - Sınır: Hesap başına 1.000 aktif alarm.
  - Maliyet: $0 (Tamamen Ücretsiz).
  - Dağıtım: E-posta veya doğrudan RSS beslemesi (n8n ile RSS node üzerinden otomatik tüketilebilir).
  - Kapsam: Web geneli, haber siteleri, bloglar.
- **F5Bot:**
  - Sınır: Hesap başına 5 anahtar kelime, günde en fazla 20 e-posta uyarısı.
  - Maliyet: $0 (Kişisel / Free Plan).
  - Dağıtım: E-posta bildirimi.
  - Gecikme: ~2 saat (ücretli planlarda 5 dk veya anlık).
  - Kapsam: Reddit, Hacker News, Lobsters.
- **KWatch (kwatch.io):**
  - Sınır: 2 Reddit ve 2 Hacker News anahtar kelimesi.
  - Maliyet: $0 (Free Tier).
  - Kapsam: Sosyal ağlar (X/Twitter, LinkedIn, FB) tamamen ücretli plandadır (Essential $19/ay).

### 2.3 Postiz AGPL-3.0 Ağ Etkileşimi (Section 13) Analizi
*Not: Bu bir teknik mimari değerlendirmesidir, resmi hukuki mütalaa değildir.*

- **Madde 13 Hükmü:** "Programı değiştirirseniz, değiştirilmiş sürümünüz bir bilgisayar ağı üzerinden onunla uzaktan etkileşime giren tüm kullanıcılara... kaynak kodunu bir ağ sunucusundan ücretsiz olarak alma fırsatı sunmalıdır."
- **APE Mimarisine Etkisi:**
  1. Postiz resmi Docker konteyneri olarak **hiçbir kaynak kodu değiştirilmeden** çalıştırılacaktır.
  2. Postiz yalnızca arkada bir mikroservis/araç olarak kalacak ve n8n/APE tarafından REST API / MCP protokolü üzerinden çağrılacaktır.
  3. AGPL-3.0 kuralı, değiştirilmemiş yazılımın salt ağ üzerinden çağrılması (SaaS/API kullanımı) durumunda çağıran sistemin (APE motoru, promptlar, n8n iş akışları) kaynak kodunun açılmasını **zorunlu kılmaz**.
  4. Dolayısıyla APE için lisans riski bulunmamaktadır.

---

## 3. Zorunlu Çıktı Formatı

```
FREE / OPEN
──────────────
APE (dahili karar ve zeka motoru)
n8n (self-host / community sürümü)
Google Alerts (hesap başına 1.000 alarm, RSS desteği)
F5Bot (5 anahtar kelime, 20 alert/gün, Reddit/HN)
Google Sheets (Aşama 0 ledger ve kuyruk)
Google Drive (varlık depolama ve klasörleme)
Clipchamp (1080p filigransız, ticari kullanıma uygun)
Postiz Self-Host (AGPL-3.0, çekirdek modifiye edilmeden ağ üzerinden API ile kullanım)
Native Analytics (Meta Business Suite, YouTube Studio, X Analytics - manuel export)

FREE'DE ENGEL
──────────────
Canva → Toplu üretim (Bulk Create), Magic Switch (boyutlandırma), şeffaf PNG ve marka kiti kapalı (manuel tasarım şart)
Buffer Free → Kanal sayısı 3, kuyruk sınırı kanal başına 10 post
CapCut → Yalnızca "Commercial Use" etiketli materyaller ticari olarak yayınlanabilir; pro şablonlar filigranlı
KWatch → Ücretsiz planda yalnızca 2 Reddit + 2 HN kelimesi; X, LinkedIn, FB tamamen kapalı

PAID GEREKTİRİYOR
──────────────
Opus Clip (ücretsiz filigranlı, 3 gün sonra siliniyor)
Descript (ücretsiz 720p, filigranlı, 1 saat transkript)
Mixpost (Instagram, API ve MCP yalnızca $299 Pro lisansında)
X API (yeni geliştiriciler için ücretsiz yazma yok; post başına $0.015, linkli $0.20)
Orshot (60 render sonrası $30/ay)
```
