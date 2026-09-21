# Kanıt Paketi: Lead #7 (webinstall/webi-installer-requests#46)

## 1. Issue Güncel Durumu
- **Repo:** `webinstall/webi-installer-requests`
- **Issue URL:** [https://github.com/webinstall/webi-installer-requests/issues/46](https://github.com/webinstall/webi-installer-requests/issues/46)
- **Başlık:** `Request for snaplet`
- **Durum:** 🟢 **AÇIK (OPEN)**
- **Son Aktivite:** 16 Ekim 2023
- **Açıklama:** CI ortamlarında geçici/test veritabanlarını hızlıca beslemek için webi üzerinden snaplet kurulumu talep edilmiş.

## 2. Somut Kanıt (Tek Binary / Hızlı CI Kurulumu)
- `Snaplet` Node.js, devasa bağımlılıklar ve npm kurulum süresi gerektirmekteydi.
- `ai-db-seeder` Windows (`db-seed.exe`) ve Linux tek ikili dosya olarak paketlenebilir:
  - CI koşucularında (GitHub Actions / GitLab CI) `curl -fsSL ... | sh` veya doğrudan binary çekilerek saniyeler içinde çalıştırılabilir.
  - Test veritabanlarını `--dry-run` veya doğrudan connection string üzerinden anında besleyebilir.

## 3. Güncellenmiş ve Doğrulanmış Outreach Taslağı

> *"Hi @webinstall — saw request #46 asking for Snaplet packaging to seed temporal databases in CI environments. Following Snaplet's shutdown, `ai-db-seeder` provides a standalone binary alternative that runs without installing Node/npm dependencies in CI pipelines. We'd be glad to provide a clean package recipe for webi if you are still looking to support database seeding tools."*
