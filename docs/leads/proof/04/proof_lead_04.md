# Kanıt Paketi: Lead #4 (supabase-community/seed#193)

## 1. Issue Güncel Durumu
- **Repo:** `supabase-community/seed`
- **Issue URL:** [https://github.com/supabase-community/seed/issues/193](https://github.com/supabase-community/seed/issues/193)
- **Başlık:** `Cant run npx @snaplet/seed init on windows 11`
- **Durum:** 🟢 **AÇIK (OPEN)**
- **Son Aktivite:** 21 Nisan 2025 (macOS kullanıcısı da aynı hatayı aldığını doğruladı: `npm error Cannot read properties of null (reading 'matches')` during `pnpm/execa` child process execution).
- **Hata Nedeni:** `@snaplet/seed`'in CLI init betiği işletim sistemi düzeyinde alt süreçler (`execa` / `pnpm` / `npm`) açarak `@snaplet/copycat` ve Prisma bağımlılıklarını kurmaya çalışırken çöküyor.

## 2. Somut Kanıt (Windows 11 Derleme ve Çalıştırma Doğrulaması)
- `ai-db-seeder` Windows 11 ortamında PyInstaller ile derlendi:
  - Dosya konumu: `ai-db-seeder/dist/db-seed/db-seed.exe`
- Çalıştırma Doğrulaması (`--help` ve `generate`):
  ```
  Usage: db-seed.exe [OPTIONS] COMMAND [ARGS]...
  AI-Native Relational Database Seeder CLI
  Commands:
    generate  Inspect database schema, perform topological sorting, and generate realistic synthetic seed data.
  ```
- Gerçek test veritabanında çalıştırma logu:
  ```
  AI-Native Database Seeder v0.1.0
  Connecting to database: sqlite:///.../test_tickets.db...
  Found 2 tables.
  Topological Table Order: customers -> support_tickets
  Generating 2 rows per table with Cross-Column Cohesion...
  [OK] Dry-run completed successfully. Zero changes committed to DB.
  ```
- **Sonuç:** `db-seed.exe` Windows 11 üzerinde hiçbir Node kurulumu, npx init çökmesi veya execa hatası olmadan yerel olarak başarıyla çalışmaktadır.

## 3. Güncellenmiş ve Doğrulanmış Outreach Taslağı

> *"Hi @supabase-community — regarding issue #193 and the Windows 11 initialization crash in `@snaplet/seed`: the crash stems from execa/npm child process installation failures during `init`. We compiled `ai-db-seeder` as a standalone Windows binary that doesn't rely on Node/npx lifecycle hooks at all. We've verified it running natively on Windows 11 against local databases and are glad to share the binary build to test if it unblocks your workflow."*
