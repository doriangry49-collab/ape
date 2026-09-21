# Kanıt Paketi: Lead #1 (ONEARMY/community-platform#4889)

## 1. Issue Güncel Durumu
- **Repo:** `ONEARMY/community-platform`
- **Issue URL:** [https://github.com/ONEARMY/community-platform/issues/4889](https://github.com/ONEARMY/community-platform/issues/4889)
- **Başlık:** `seed.ts depends on @snaplet/seed 0.98.0, unmaintained since 2024 and failing npm audit`
- **Durum:** 🟢 **AÇIK (OPEN)**
- **Son Aktivite:** 12 Eylül 2026
- **Maintainer Yanıtı:** Maintainer issue altına doğrudan şunu yazdı:
  > *"interesting. do you know of alternatives to snaplet? as for those columns, they dont have foreign keys. They have a weak reference to questions, research_updates, projects, news, comments. where the table is resolved via the content_type"*
- **Önem:** Maintainer doğrudan Snaplet alternatifi soruyor. En sıcak ve en yüksek dönüş potansiyeli olan lead.

## 2. Somut Kanıt (npm audit Reproduction Log)
`@snaplet/seed 0.98.0` paketinin temiz bir projede `npm install` ve `npm audit` çıktısı:
```json
{
  "metadata": {
    "vulnerabilities": {
      "info": 0,
      "low": 3,
      "moderate": 1,
      "high": 10,
      "critical": 1,
      "total": 15
    },
    "dependencies": {
      "total": 310
    }
  }
}
```
**Kritik Zafiyetler:**
- `tar <= 7.5.20`: 1 Critical (GHSA-23hp-3jrh-7fpw Decompression/parse DoS), 6 High severity (Arbitrary File Read/Write via Hardlink Target Escape CWE-22, Uncontrolled recursion).
- `tmp <= 0.2.5`: High severity (Path Traversal via unsanitized prefix/postfix GHSA-ph9p-34f9-6g65).
- `uuid < 11.1.1`: Moderate severity (Missing buffer bounds check).

`ai-db-seeder`, Node bağımlılık havuzuna girmeyen tek bir bağımsız ikili dosya (`db-seed.exe`) veya bağımsız bir Python CLI olarak çalıştırıldığında bu 15 güvenlik açığını sıfıra indirmektedir.

## 3. Güncellenmiş ve Doğrulanmış Outreach Taslağı
*(Doğrulanmamış "zero-dependency npm" iddiası çıkarıldı, somut yardım ve maintainer'ın sorusuna doğrudan yanıt dili kullanıldı)*

> *"Hey @ONEARMY — saw your question on issue #4889 looking for Snaplet alternatives. The 15 transitive vulnerabilities in `@snaplet/seed 0.98.0` (notably in tar and tmp) are unfixable since the package was abandoned. We built `ai-db-seeder` as an open-source, schema-aware relational seeder that runs without Node dependency overhead. We're also aware of polymorphic/weak references (resolving via `content_type`) and would love to share a working sample script for your `seed.ts` setup if you'd find that helpful."*
