# CatalogFrame Studio — 7 Günlük Statik Doğrulama Vitrini

Bu dizin, `docs/units/003-venture-dossier/VENTURE_003_OPPORTUNITY_DOSSIER.md` (`dec_fd761dbb`, `VALIDATE_WITH_USERS`) kararını uygulamak üzere **backend yazılmadan** hazırlanan `$0/ay` sabit maliyetli doğrulama paketidir.

## İçerik
- `web/index.html`, `web/style.css`, `web/app.js`: Tek sayfalık editoryal vitrin, dokunmatik önce/sonra kaydırıcı, KVKK onaylı concierge pilot formu, GA4/UTM olay hunisi.
- `web/assets/*.webp`: 4 adet optimize edilmiş temsili doğrulama görseli (koltuk ve seramik masa lambası önce/sonra çiftleri).
- `web/robots.txt`, `web/sitemap.xml`, `web/llms.txt`: Teknik SEO ve AI arama keşif dosyaları.
- `crm/top50_mobilya_dekor_sablon.csv`: `src/ape/growth/b2b_outreach.py` (`load_csv_leads`, `prepare_b2b_batch`) ile birebir uyumlu 8 sütunlu, boş/uydurmasız 50 marka şablonu.
- `crm/DOGRULAMA_TAKIP_PANOSU.md`: Gün 1–7 uygulama ve `GO / PIVOT / KILL` karar eşiği tablosu.

## Yayın Öncesi Doldurulacak Parametreler
1. **Alan adı (`DOMAIN`):** `https://catalogframe.com.tr` yer tutucusunu (`index.html`, `robots.txt`, `sitemap.xml`, `llms.txt`, `app.js`) gerçek yayın alan adınızla güncelleyin.
2. **İletişim kanalları (`web/app.js`):** `WHATSAPP_NUMBER` (`905000000000`), `CONTACT_EMAIL` ve opsiyonel `WEBHOOK_URL` değerlerini girin.
3. **Analitik (`web/app.js`):** Gerçek `GA4_MEASUREMENT_ID` (`G-XXXXXXXXXX`) değerini girin.

## `b2b_outreach.py` ile Çoklu Marka Kullanımı (Örnek)

```python
from pathlib import Path
from ape.growth.b2b_outreach import prepare_b2b_batch
from ape.growth.registry import VentureGrowthProfile

profile = VentureGrowthProfile(
    venture_id="catalogframe",
    brand_name="CatalogFrame Studio",
    site_domain="https://catalogframe.com.tr",
    workspace_dir=Path("docs/units/003-catalogframe"),
    env_file=Path("docs/units/003-catalogframe/.env"),
    db_path=Path("docs/units/003-catalogframe/crm/social_queue.db"),
    enabled_platforms=("instagram_reels", "youtube_shorts"),
)

result = prepare_b2b_batch(
    profile,
    csv_path=Path("docs/units/003-catalogframe/crm/top50_mobilya_dekor_sablon.csv"),
    limit=10,
    demo_path="/#demo",
    utm_campaign="catalogframe_top50",
    brand_name="CatalogFrame Studio",
    portfolio_context="ürün kataloğunuz",
    value_prop=(
        "ham atölye veya stüdyo ürün fotoğraflarında ölçü, doku ve etiket bütünlüğünü "
        "koruyarak tutarlı yaşam alanı ve katalog sahneleri üretir."
    ),
    pricing_line=(
        "Başlangıç paketi 40 sahne (990 TL) ile aylık taahhüt olmadan denenebilir. "
        "Dilerseniz tek bir ürün fotoğrafınız için ücretsiz deneme hazırlayabiliriz."
    ),
    email_subject_template="{office} — Ürün Fotoğraflarında Katalog Sahneleme Örneği",
)
```

Not: Şablon CSV satırlarındaki `ofis_adi` ve `yetkili_danisman` alanları boş bırakılmıştır; `prepare_b2b_batch()` boş satırları güvenli biçimde atlar.
