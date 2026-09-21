# Kanıt Paketi: Lead #3 (supabase-community/seed#213)

## 1. Issue Güncel Durumu
- **Repo:** `supabase-community/seed`
- **Issue URL:** [https://github.com/supabase-community/seed/issues/213](https://github.com/supabase-community/seed/issues/213)
- **Başlık:** `High severity npm audit vulnerabilities in v0.98.0 dependencies`
- **Durum:** 🟢 **AÇIK (OPEN)**
- **Son Aktivite:** 22 Ocak 2026
- **Açıklama:** `@snaplet/seed` sürüm 0.98.0'ın transitive bağımlılıklarının yüksek riskli güvenlik açığı vermesi raporlandı. Repoda hiçbir bakım/yama yapılmadığı için açık bekliyor.

## 2. Somut Kanıt (Zafiyet ve Bağımlılık Karşılaştırması)
- `@snaplet/seed 0.98.0`: 310 transitive paket, 1 Critical, 10 High, 1 Moderate, 3 Low (Toplam 15 CVE).
- `ai-db-seeder`:
  - Standalone binary (`db-seed.exe`) olarak paketlendiğinde: **0 Node bağımlılığı, 0 npm audit açığı**.
  - Doğrudan veritabanı introspeksiyonu yaparak `seed.sql` üretir veya DB'ye basar.

## 3. Güncellenmiş ve Doğrulanmış Outreach Taslağı
*(Doğrulanmamış "zero-dependency" genellemesi yerine, Node zafiyetlerinden bağımsız çalışma vurgulandı)*

> *"Hello @supabase-community — saw issue #213 regarding high-severity npm audit vulnerabilities in `@snaplet/seed 0.98.0` (with 15 unresolved CVEs across tar and tmp). We built `ai-db-seeder` as an open-source alternative that bypasses the fragile Node dependency graph entirely, generating clean, constraint-aware seed SQL directly from your database schema. Happy to share test results or collaborate on a benchmark for the community."*
