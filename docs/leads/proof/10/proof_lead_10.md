# Kanıt Paketi: Lead #10 (edmondsoun/living-timeline#2)

## 1. Issue Güncel Durumu
- **Repo:** `edmondsoun/living-timeline`
- **Issue URL:** [https://github.com/edmondsoun/living-timeline/issues/2](https://github.com/edmondsoun/living-timeline/issues/2)
- **Başlık:** `Set up seed file for database`
- **Durum:** 🟢 **AÇIK (OPEN)**
- **Son Aktivite:** 9 Ağustos 2024
- **Açıklama:** Prisma ile seed dosyası kurulurken soruluyor:
  > *"Questions: - Do we want to use Snaplet to auto-generate data? - If not, preference to write seed fixtures manually?"*

## 2. Somut Kanıt (Prisma Uyumlu SQL Seed Çıktısı)
Living-Timeline repodaki `users -> timeline_events` Prisma ilişkisi modellenerek `db-seed.exe` ile test edildi:
- **Şema:**
  - `users` (`id TEXT PRIMARY KEY`, `email`, `name`, `created_at`)
  - `timeline_events` (`id INTEGER PRIMARY KEY`, `user_id TEXT REFERENCES users(id)`, `title`, `event_date`, `description`, `is_milestone`, `milestone_badge`)
- **Üretilen SQL Çıktısı:**
  ```sql
  INSERT INTO users (id, email, name, created_at) VALUES 
  ('USR001', 'john.doe@example.com', 'John Doe', '2022-01-01 12:00:00');
  INSERT INTO users (id, email, name, created_at) VALUES 
  ('USR002', 'jane.smith@example.com', 'Jane Smith', '2022-01-15 14:30:00');

  INSERT INTO timeline_events (user_id, title, event_date, description, is_milestone, milestone_badge) VALUES 
  ('USR002', 'Project Kickoff', '2022-01-01', 'Initial project meeting with team members...', 1, 'Start');
  INSERT INTO timeline_events (user_id, title, event_date, description, is_milestone, milestone_badge) VALUES 
  ('USR001', 'Final Project Submission', '2022-12-31', 'Submission of final project report...', 1, 'Complete');
  ```
- **Doğrulanan Özellikler:**
  1. `user_id` FK referansı `USR001` ve `USR002` anahtarlarıyla kusursuz eşleşti.
  2. `is_milestone = 1` durumunda `milestone_badge` otomatik dolduruldu.
  3. Çıktı doğrudan Prisma migrate / `seed.sql` adımlarında çalıştırılabilir standart SQL formatındadır.

## 3. Güncellenmiş ve Doğrulanmış Outreach Taslağı

> *"Hi @edmondsoun — saw your open question in issue #2 about using Snaplet vs writing manual Prisma seed fixtures. Since Snaplet is no longer maintained, writing manual SQL fixtures is tedious. We built `ai-db-seeder` to introspect your schema and generate relational, constraint-respecting seed SQL automatically. Happy to share a working sample configuration or script for your timeline schema if you want to avoid manual fixture maintenance."*
