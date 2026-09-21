# 📋 TASK-022 — NİHAİ OUTREACH TASLAKLARI (LLM VE ŞEMA ŞEFFAFLIĞI EKLENDİ)

**Tarih:** 21.09.2026  
**Durum:** Şef'in LLM/OpenRouter şeffaflık kuralları eklendi. Gönderime hazır.  
**Değişmez Kural:** Hiçbir dış platforma (GitHub/X) mesaj veya PR GÖNDERİLMEDİ. Tüm gönderimler kullanıcı tarafından elle yapılacaktır.

---

## 🔍 ŞEF'İN TESPİTLERİ VE MÜHENDİSLİK TEYİTLERİ

1. **Şema vs Satır Verisi (Gizlilik & Güvenlik Teyidi):**
   - `src/seeder/generator.py` incelendi: OpenRouter'a **yalnızca tablo adları, kolon adları, veri tipleri ve FK ilişkileri** gönderilmektedir.
   - Veritabanındaki mevcut satırlar veya üretim verileri **ASLA okunmamakta ve iletilmemektedir**. Bu durum geliştirici güveni için taslaklara eklendi.
2. **"Seed SQL" vs "Populates Database" Teyidi:**
   - `ai-db-seeder` varsayılan olarak `--dry-run` modunda standart SQL `INSERT` komutları üretir; `--no-dry-run` ile doğrudan DB'ye de yazabilir. Metinlerde her iki yetenek de netleştirildi.
3. **Standart MIT Lisansı:**
   - `ai-db-seeder/LICENSE` standart MIT metnine güncellendi, commit edildi ve GitHub'a pushlandı (`804eb64`).

---

## 🎯 GÖNDERİLECEK NİHAİ METİNLER (SIRASIYLA)

### 🥇 1. Gönderim: [Lead #10] edmondsoun/living-timeline#2
* **Hedef:** https://github.com/edmondsoun/living-timeline/issues/2
* **Gönderim Şekli:** Web tarayıcısından **ELLE (MANUEL)**

```text
Hi! On your question about Snaplet vs manual fixtures: since Snaplet is no longer maintained, I'd lean toward either a small hand-written Prisma seed or a maintained generator (the community fork at supabase-community/seed is one).

Disclosure: I'm the author of `ai-db-seeder` (https://github.com/doriangry49-collab/ai-db-seeder, MIT). It reads your schema, orders inserts by foreign keys, and uses an LLM (via OpenRouter, so an API key is required and schema column metadata—no table row data—is sent to that provider) to keep dependent columns coherent, e.g. `milestone_badge` only populated when `is_milestone` is true. It outputs standard seed SQL (or can insert directly). I've only tested it on a sample Prisma schema similar to yours, not your actual one. If you'd like to try it, I can run it on your schema and share the output.
```

---

### 🥈 2. Gönderim (En az 24 saat sonra): [Lead #1] ONEARMY/community-platform#4889
* **Hedef:** https://github.com/ONEARMY/community-platform/issues/4889
* **Gönderim Şekli:** Web tarayıcısından **ELLE (MANUEL)**

```text
Hi! To answer your question about alternatives: the community fork at supabase-community/seed keeps the Snaplet API, and drizzle-seed or a plain faker-based script are other options.

Full disclosure: I'm the author of `ai-db-seeder` (https://github.com/doriangry49-collab/ai-db-seeder, MIT), a schema-reading seeder distributed as a standalone binary (so it doesn't add Node dependencies to your tree). When I ran `npm audit` on a clean install of `@snaplet/seed 0.98.0` on 21.09.2026, it reported 15 vulnerabilities (1 critical, 10 high), whereas a pip-audit check on ai-db-seeder reported no known vulnerabilities on the same date.

Under the hood, it uses an LLM (via OpenRouter, requiring an API key) for semantic cross-column values; only column names and types are sent, zero database rows are read. I haven't tested it against your `content_type`-based weak references yet. If you'd like, I can try running it on your setup and report back what works and what doesn't. No pressure either way.
```

---

### 🥉 3. Gönderim (En az 24 saat sonra): [Lead #2] ASVGay/the-rhapsodies#917
* **Hedef:** https://github.com/ASVGay/the-rhapsodies/issues/917
* **Gönderim Şekli:** Web tarayıcısından **ELLE (MANUEL)**

```text
Hi! Since Snaplet has been discontinued, you might want to check the Supabase docs page you linked, as it may point to a deprecated tool.

Disclosure: I'm the author of `ai-db-seeder` (https://github.com/doriangry49-collab/ai-db-seeder, MIT). It reads tables, orders inserts by foreign keys, and uses an LLM (via OpenRouter, requiring an API key; only column names and types are sent, no row data) to keep dependent columns coherent, e.g. `published_at` only on published posts. It generates standard seed SQL. I tested it on a sample Supabase schema with a similar profiles → posts structure, not yours. If it would help with this issue, I can try it on your schema and share the result.
```
