# APE Holding — 3. Girişim (Venture #3) Fırsat Dosyası ve Anayasal Karar Raporu

**Tarih:** 2026-12-29  
**Kaynak Tarama Artefaktı:** `.build/scans/2026-12-29-tech-scan.json`  
**Canlı Kanıt Paketi:** `.build/research/venture_003_live_evidence.json`  
**Karar Hattı:** `OpportunityEngine` -> `ResearchEngine` (7 Aşamalı Anayasal Hat) -> `DecisionEngine` (`Scorer v1` + `ConstitutionValidator`) -> `RoadmapGenerator` -> `BriefGenerator`  
**Yönetişim İlkesi:** `RFC-011` (Kanıta Dayalı Seçim), `SPEC-0012` (`ERROR != UNKNOWN`), `SPEC-0017` (Sıfır Uydurma / Anti-Goodhart)

---

## 1. Yönetici Karar Özeti (`BUILD_MVP / VALIDATE_WITH_USERS / KILL`)

APE Holding'in ilk iki aktif girişimi (`ArchFrame Studio` — gayrimenkul sanal mobilya; `YachtFrame Studio` — yat vitrin/kabin sahneleme) ile aynı düşük sermayeli (`\$0/ay` başlangıç sabit altyapı) ve tekrarlayan gelirli model kapsamında 3 aday değerlendirilmiştir.

`Scorer v1` ve `ConstitutionValidator` çekirdek kuralları **değiştirilmeden ve elle skor ayarı yapılmadan** çalıştırılmıştır.

| Aday Girişim | Slug | Decision ID (Son) | Kanıt SHA-256 (İlk 12) | Vektör Skorları (D / F / C / R) | Genel Skor | Anayasal Karar (`ConstitutionValidator`) | Holding Kararı |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- |
| **CatalogFrame Studio** (`Ecommerce Product Photo Staging Studio`) | `ecommerce_product_photo_staging_studio` | `dec_fd761dbb` | `e57de8a5ad00` | `0 / 70 / 100 / 75` | **56/100** | `VALIDATE_WITH_USERS` (`RULE_GO_VALIDATE_BORDERLINE`) | **VENTURE #3 ADAYI — VALIDATE_WITH_USERS** |
| **GeoFrame Watchdog** (`AI Search Visibility and Technical GEO Monitor`) | `ai_search_visibility_and_technical_geo_monitor` | `dec_bc033591` | `5031e2d9f1d5` | `10 / 55 / 100 / 75` | **54/100** | `VALIDATE_WITH_USERS` (`RULE_GO_VALIDATE_BORDERLINE`) | **İKİNCİL SIRA — VALIDATE_WITH_USERS** |
| **SignLite** (`DocuSign Alternative Lightweight E-Signature`, Kontrol) | `docusign_alternative_lightweight_e-signature` | `dec_df96bcd3` | `0e9d5fb3499b` | `0 / 70 / 100 / 75` | **56/100** | `VALIDATE_WITH_USERS` (`RULE_GO_VALIDATE_BORDERLINE`) | **KILL (Rekabet + Regülasyon + Sıfır Sinerji)** |

### Karşılaştırmalı Çıktı Notları
- **Baseline (yalnızca ham `ResearchEngine` çıktısı):** Üç aday da `evidence_flags = UNKNOWN` kaldığı için `WATCH / WAIT_FOR_SIGNAL` (`dec_5c6832b4`, `dec_dc25b824`, `dec_291b9aca`) üretmiştir.
- **Canlı kanıt eklentisi sonrası:** HackerNews Algolia API ve GitHub Issues API üzerinden doğrulanan gerçek URL'li gözlemler `BusinessEvidence` ve `EvidenceProvenance` olarak eklendiğinde üç adayda da `payment_signal=True`, `identifiable_customer=True`, `ai_solvability=True` doğrulanmış, ancak genel skorlar `< 60` eşiğinde kaldığı için **hiçbir adaya `BUILD_MVP` izni verilmemiştir**.
- **Seçim Gerekçesi (`CatalogFrame Studio`):** Aynı anayasal karar (`VALIDATE_WITH_USERS`) içinde, **açık kaynak rekabet yoğunluğunun en düşük olması**, **güncel e-ticaret ürün sahnesi ağrı sinyalinin doğrulanması** ve **`ArchFrame` / `YachtFrame` ile ~%85 kod/altyapı paylaşımı** nedeniyle 3. Holding Girişimi olarak `CatalogFrame Studio` öne alınmıştır.

---

## 2. Canlı Ağrı Sinyalleri ve Kanıt Defteri (Live Evidence Ledger)

Aşağıdaki sinyaller `2026-12-29` tarihinde ücretsiz herkese açık `hn.algolia.com` ve `api.github.com` uç noktalarından doğrudan çekilmiştir. Sahte veya sentetik alıntı içermez.

### 2.1. CatalogFrame Studio — `Ecommerce Product Photo Staging Studio` (`19` Canlı Snapshot)
- **Doğrulanmış Yönetici Özeti:** `deliverables/ecommerce_product_photo_staging_studio/EXECUTIVE_BRIEF.md`
- **Güncel Ağrı Sinyali (2026-12-04, HN):** `usaphp` — *"I think it's because that's where the money are. I've been running a small e-commerce brand and it's shocking how bad these are for product photography scenes"* — https://news.ycombinator.com/item?id=50754961
- **Stüdyo Maliyeti & Gecikme Ağrısı (HN):**
  - `speculator` (2021-06-14, YC S21 `Revery.AI` başlığı, 103 puan / 62 yorum): *"clients have also expressed interest in using our services to generate photoshoot images to forgo expensive studio photography. Studio costs can be high, not to mention the delay in getting new..."* — https://news.ycombinator.com/item?id=27505899
  - `jameshart` (2020-07-24): *"It's expensive and slow to hire a photographer and a studio and a model, and you have to ship the clothes there ahead of the launch on your website"* — https://news.ycombinator.com/item?id=23934340
- **Ticari Aktivite ve API Maliyet Sinyalleri (HN):**
  - `Show HN: AI-Powered Product Photography` (`stylized.ai`) — https://news.ycombinator.com/item?id=34486778
  - `Show HN: A simple tool for product photos` (`ai-photogenerator.org`, 2026-01-15) — https://news.ycombinator.com/item?id=46627447
  - `Seedream 5.0 Lite API Pricing Breakdown` (2026-02-25) — https://news.ycombinator.com/item?id=47146196
  - `ihrimech` (`fittingme.ai`, 2026-08-09) — https://news.ycombinator.com/item?id=49235721
  - `lawmike` (`wearview.co`, 2025-10-18) — https://news.ycombinator.com/item?id=45630814
- **GitHub Açık Kaynak Yoğunluğu (Rate-limit öncesi aynı oturum gözlemi):** `29` depo — en yüksek yıldızlı açık kaynak projeler `shubham8kale/Product-photography-AI` (`5` yıldız) ve `Dinu-Sri/ai-product-studio` (`3` yıldız).

### 2.2. GeoFrame Watchdog — `AI Search Visibility and Technical GEO Monitor` (`20` Canlı Snapshot)
- **Doğrulanmış Yönetici Özeti:** `deliverables/ai_search_visibility_and_technical_geo_monitor/EXECUTIVE_BRIEF.md`
- **Piyasa ve Ürün Sinyalleri (HN):**
  - `Launch HN: Sitefire (YC W26) - Automating actions to improve AI visibility` (2026-03-20, 36 puan / 27 yorum) — https://news.ycombinator.com/item?id=47457472
  - `Show HN: LLMGeoKit - Free scanner for AI/LLM visibility` (2026-01-30) — https://news.ycombinator.com/item?id=46819470
  - `Show HN: MCP that gives Codex/Claude your SEO and AI visibility data` (2026-09-12) — https://news.ycombinator.com/item?id=49673524
  - `geek_at` (2026-12-27): *"yeah its basically the default now and if you use frontier llms they usually check it before they run anything."* (`llms.txt`) — https://news.ycombinator.com/item?id=51076722
- **GitHub Talep ve Açık Kaynak Yoğunluğu:**
  - `tailwindlabs/tailwindcss.com#2388` (`feat: add llms.txt endpoint`, 93 yorum, 2025-11-18) — https://github.com/tailwindlabs/tailwindcss.com/pull/2388
  - `nystudio107/craft-seomatic#1641` (`Add support for llms.txt`, 29 yorum, 2025-08-22) — https://github.com/nystudio107/craft-seomatic/issues/1641
  - Rate-limit öncesi aynı oturum depo taraması: `14,778` depo (`AgriciDaniel/claude-seo` `37,199` yıldız, `Ryze-AI-Adgent/open-seo-mcp-claude-skills` `13,192` yıldız, `zubair-trabzada/geo-seo-claude` `12,570` yıldız, `Albert-Weasker/niubigeo` `11,521` yıldız). Yüksek rekabet nedeniyle ikincil sıradadır.

### 2.3. SignLite — `DocuSign Alternative Lightweight E-Signature` (`10` Canlı Snapshot, Kontrol / `KILL`)
- **Doğrulanmış Yönetici Özeti:** `deliverables/docusign_alternative_lightweight_e-signature/EXECUTIVE_BRIEF.md`
- **Fiyat Ağrısı Sinyalleri (HN):**
  - `Any Cheaper Alternatives to Docusign?` (7 puan / 6 yorum) — https://news.ycombinator.com/item?id=28270883
  - `Anonbrit` (2025-06-22, DocuSign C&D başlığı) — https://news.ycombinator.com/item?id=44346968
  - `verdverm` (2023-12-21, DocuSeal başlığı): self-hosted API özelliğinin pahalı kurumsal pakete kilitlenmesi şikayeti — https://news.ycombinator.com/item?id=38724170
- **Neden `KILL`?** Rate-limit öncesi aynı oturum depo taraması `56` açık kaynak alternatif ve üç güçlü lider göstermiştir: `docusealco/docuseal` (`19,428` yıldız), `documenso/documenso` (`16,215` yıldız), `OpenSignLabs/OpenSign` (`7,479` yıldız). Ayrıca Türkiye'de nitelikli elektronik imza / KEP hukuki yükümlülükleri ve mevcut APE görsel üretim çekirdeğiyle sıfır sinerji nedeniyle bu aday elenmiştir.

### 2.4. Bilinen Araç Sınırları ve Gürültü Şeffaflığı (`SPEC-0012` / `SPEC-0017`)
1. **GitHub Rate-Limit (`HTTP 403`):** `evaluate_venture_003.py` koşusunun ikinci yarısında kimlik doğrulamasız GitHub Search API kota sınırına (`10 req/dk`) takılınmıştır. Hata sessizce yutulmamış, `live_fetch_errors` altında kayıt altına alınmıştır.
2. **`Scorer v1` Ham Skor Kısıtı:** `Competition = 100` sonucu "rakip yok" anlamına gelmez; `GitHubTrendingResearchProvider`'ın uzun İngilizce konu cümlesini birebir aratması nedeniyle `0` rakip döndürmesinden kaynaklanır. Gerçek rekabet değerlendirmesi yukarıdaki manuel doğrulanmış GitHub yıldız ve HN lansman verileriyle tamamlanmıştır.
3. **`EvidenceInterpreter` Sözlük Kapsamı:** `src/ape/intelligence/evidence/interpreter.py` daha önce edge-observability (`Datadog`, `Honeycomb`) için kalibre edildiğinden e-ticaret/GEO alanlarında `dimension_coverage` değerleri `%20-%40` kalmıştır. Ayrıca genel GitHub araması bazı alakasız sorunları (`DeviceFarmer/stf#35`, `endless-sky/endless-sky#8075`, `chatmcp/mcpso#1`) döndürmüştür; bu kayıtlar karar gerekçesine dahil edilmemiştir.

---

## 3. Seçilen 3. Holding Girişimi: `CatalogFrame Studio` Fırsat Dosyası

### 3.1. Ürün Tezi ve Dar Konumlandırma (Neden Kazanabilir?)
Genel amaçlı "AI ürün fotoğrafı" araçları (`stylized.ai`, genel difüzyon modelleri) küçük markalarda **ürün geometrisini, dikiş/doku bütünlüğünü ve ambalaj/etiket yazısını bozduğu** için güven kaybeder (`#50754961`).

**CatalogFrame Studio** önerilen dar niş:
- **Hedef Müşteri:** Mobilya ve ev dekorasyonu üreticileri (İnegöl, Modoko, Masko), butik seramik/aydınlatma/aksesuar markaları ve çok SKU'lu Shopify/Trendyol/İkas satıcıları.
- **Temel Vaat:** Ürünün gerçek ölçüsü, dokusu, logosu ve renk tonu korunur; aynı ürün için tutarlı katalog ve yaşam alanı sahneleri dakikalar içinde üretilir. (Yalın, ölçülü, sıfır AI klişeli çıktı.)
- **Farklılaşma:** `ArchFrame Studio` (iç mekan mimari koruma) ve `YachtFrame Studio` (gövde/kabin geometri kilidi) projelerinde kullanılan **geometri ve ışık koruma mimarisinin** doğrudan katalog ürünlerine uyarlanması.

### 3.2. Gelir Modeli ve Birim Ekonomisi (Tahmini — Doğrulanacak Varsayımlar)
| Kalem | Varsayım (Test Öncesi Hipotez) | Not |
| :--- | :--- | :--- |
| **Başlangıç Sabit Maliyet** | `\$0/ay` | Cloudflare Pages / Render free tier, SQLite WAL / Supabase free tier |
| **Başlangıç Paket (Kredi)** | `990 TL` (40 sahne) | Tek seferlik düşük sürtünmeli deneme paketi |
| **Aylık Abonelik (Atölye)** | `2.490 TL / ay` (120 sahne) | Sezonluk katalog yenileyen üreticiler için tekrarlayan gelir |
| **Ajans / Üretici Paketi** | `5.900 TL / ay` (350 sahne) | Toplu SKU / çoklu marka yönetimi |
| **Tahmini Görsel Maliyeti** | `~2 - 6 TL / onaylı sahne` | Kullanılan görsel API'ye ve yeniden üretim oranına bağlı; **gerçek API faturasıyla ölçülecek** |
| **Hedef Brüt Marj** | `%70 - %82` | Yalnızca onaylanan üretim sonrası ölçümle kesinleşecek |
| **Başabaş Eşiği** | İlk `1 - 2` ödeme yapan abone | Sabit altyapı maliyetinin `\$0/ay` tutulması şartıyla |

### 3.3. Mevcut APE Holding Altyapısıyla Ortak Modül Haritası
| Holding Modülü | Yeniden Kullanım Durumu | Sağladığı Yetenek |
| :--- | :--- | :--- |
| `src/ape/growth/` (`GrowthDistributionUnit`) | Doğrudan kullanılır (`ventures_growth.yaml` kaydı) | Marka-izole `social_queue.db`, UTM zorlama, haftalık karne |
| `src/ape/growth/brand_voice_gate.py` | Doğrudan kullanılır | Sıfır emoji ve sıfır AI klişesi kapısı |
| `src/ape/growth/telegram_gate.py` | Doğrudan kullanılır | Şef onaylı sosyal medya ve B2B erişim kapısı |
| `src/ape/growth/b2b_outreach.py` | Doğrudan kullanılır | Mükerrer gönderim korumalı Top-200 üretici erişim kuyruğu |
| `src/ape/business/units/web_agency.py` | Doğrudan kullanılır | Hedef üretici sitelerinde görsel/SEO/dönüşüm X-Ray taraması |
| `ArchFrame` / `YachtFrame` ödeme ve kredi hattı | Şablon olarak uyarlanır | PayTR idempotency (`ON CONFLICT`), fail-closed `refund_credits`, oturum güvenliği |

---

## 4. 7 Günlük `\$0` Sermayeli Doğrulama Protokolü (`VALIDATE_WITH_USERS`)

Anayasal karar `VALIDATE_WITH_USERS` olduğundan **tam SaaS backend kodlaması yasaktır**. Aşağıdaki kapı geçilmeden `BUILD_MVP` aşamasına geçilmez:

1. **Gün 1 — Tek Sayfa Demo ve Ölçüm:** `editorial-web-design` ilkeleriyle 3 gerçek mobilya/dekor ürününden (izinli/kendi görselleri veya kamuya açık test ürünleriyle) önce/sonra sahne örnekleri içeren statik iniş sayfası + bekleme listesi / pilot başvuru formu (`GA4` + UTM takibi).
2. **Gün 2-3 — Hedef Liste (`b2b_outreach.py`):** İnegöl/Modoko/Masko veya Shopify/İkas üzerinde aktif 50 mobilya/dekor markasının listelenmesi ve `WebXRayScanner` ile mevcut katalog görsel kalitesi eksikliklerinin raporlanması.
3. **Gün 4-6 — Kontrollü Erişim (Şef Onaylı):** Telegram onay kapısından geçen kişiselleştirilmiş örnek sahne teklifi (her markaya 1 adet ücretsiz gerçek ürün denemesi).
4. **Gün 7 — Karar Kapısı (Kabul / `KILL` Eşiği):**
   - **GO (`BUILD_MVP`):** En az `5` nitelikli yanıt ve en az `2` ücretli pilot/ön-sipariş (`>= 990 TL` tahsilat veya yazılı ödeme taahhüdü).
   - **PIVOT:** `>= 5` yanıt var ancak `0` ödeme varsa fiyatlama veya niş (ör. mobilya yerine kozmetik/parfüm veya ikincil aday `GeoFrame Watchdog`) revize edilir.
   - **KILL:** `< 3` yanıt ve `0` ücretli pilot durumunda `CatalogFrame Studio` rafa kaldırılır; ikincil aday `GeoFrame Watchdog` için aynı 7 günlük protokol çalıştırılır.

---

## 5. Proaktif 6 Sütunlu CTO Denetimi (`GEMINI.md` v3 Madde 6.5)

| Sütun | Tespit Edilen Kritik Gereksinim | Doğrulama / Önlem |
| :--- | :--- | :--- |
| **Güvenlik & Suistimal** | Görsel yükleme SSRF/MIME riski, ücretsiz deneme suistimali, kredi ön-düşüm yarış durumu | `payment-security-testing.md` kuralları: `INSERT ... ON CONFLICT DO NOTHING`, fail-closed `refund_credits`, IP/hesap kotası, filigranlı ücretsiz önizleme, boyut/MIME doğrulaması |
| **Gelir & Monetization** | Kullanım başına görsel API maliyeti abonelik gelirini aşabilir | Sert sahne kotası, maliyet/sahne loglaması, yeniden deneme sınırı ve küçük deneme paketi (`990 TL`) ile erken nakit doğrulama |
| **SEO / GEO & Organik Trafik** | Yeni iniş sayfasında AI arama ve organik görünürlük eksik kalmamalı | `robots.txt` (AI bot izinleri), `llms.txt`, `sitemap.xml`, `canonical`, JSON-LD (`SoftwareApplication` + `FAQPage`), `og:image`, WebP varlıklar, `chrome-devtools` LCP/a11y denetimi |
| **Ölçümleme & Analitik** | Ürüne ilgi ile ödeme niyeti ayrıştırılmalı | `GA4` event hunisi (`demo_view`, `upload_start`, `pilot_submit`, `checkout_start`), UTM zorunluluğu (`EditorialBrandVoiceGate`), API hata/kota logları |
| **Hukuk & KVKK** | Marka ürün fotoğraflarının saklanma süresi, telif hakkı ve açık rıza | Yüklenen görsellerin yalnızca kullanıcının hak sahibi olduğu taahhüdü, geçici depolama/otomatik silme süresi, KVKK aydınlatma metni ve kullanım şartları |
| **Otomasyon & Ölçekleme** | Manuel görsel teslim darboğazı ve çoklu girişim yönetimi | İlk 2-5 pilotta yarı otomatik kalite kontrol; doğrulama sonrası `GrowthDistributionUnit` + asenkron kuyruk worker + kalıcı veritabanı geçişi |
