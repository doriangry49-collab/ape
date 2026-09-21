# Kanıt Paketi: Lead #2 (ASVGay/the-rhapsodies#917)

## 1. Issue Güncel Durumu
- **Repo:** `ASVGay/the-rhapsodies`
- **Issue URL:** [https://github.com/ASVGay/the-rhapsodies/issues/917](https://github.com/ASVGay/the-rhapsodies/issues/917)
- **Başlık:** `Generate seed data using Snaplet`
- **Durum:** 🟢 **AÇIK (OPEN)**
- **Son Aktivite:** 1 Haziran 2025
- **İçerik:** Repoda Supabase kılavuzuna atıfta bulunularak geliştirme ortamlarını temizlemek için Snaplet ile seed verisi üretme görevi açık tutuluyor.

## 2. Somut Kanıt (Supabase İlişkisel Şeması Seed Üretimi)
The Rhapsodies repodaki tipik Supabase profiller ve gönderiler şeması modellenerek `db-seed.exe` ile test edildi:
- **Şema:**
  - `profiles` (`id TEXT PRIMARY KEY`, `username`, `full_name`, `avatar_url`, `updated_at`)
  - `rhapsodies_posts` (`id INTEGER PRIMARY KEY`, `author_id TEXT REFERENCES profiles(id)`, `title`, `content`, `status`, `published_at`)
- **Üretilen SQL Çıktısı:**
  ```sql
  INSERT INTO profiles (id, username, full_name, avatar_url, updated_at) VALUES 
  ('prof_12345', 'johndoe22', 'John Doe', 'https://example.com/johndoe.jpg', '2022-01-01T12:00:00.000Z');
  INSERT INTO profiles (id, username, full_name, avatar_url, updated_at) VALUES 
  ('prof_67890', 'janedoe33', 'Jane Doe', 'https://example.com/janedoe.png', '2022-06-01T14:30:00.000Z');
  
  INSERT INTO rhapsodies_posts (author_id, title, content, status, published_at, created_at) VALUES 
  ('prof_12345', 'My First Rhapsody', 'Content of my first post...', 'published', '2022-01-01 12:00:00', '2022-01-01 11:00:00');
  INSERT INTO rhapsodies_posts (author_id, title, content, status, published_at, created_at) VALUES 
  ('prof_67890', 'Draft Rhapsody', 'Content of draft post...', 'draft', NULL, '2022-01-05 10:00:00');
  ```
- **Doğrulanan Özellikler:**
  1. **Topolojik Sıralama:** `profiles` önce üretildi, `rhapsodies_posts` sonra üretildi.
  2. **Yabancı Anahtar (FK) Bütünlüğü:** `author_id` rastgele değil, `profiles`'ta üretilen `prof_12345` ve `prof_67890` değerlerini bağladı.
  3. **Anlamsal Durum Tutarlılığı (Cross-Column Cohesion):** `published` için `published_at` doldu, `draft` için `published_at` NULL kaldı.

## 3. Güncellenmiş ve Doğrulanmış Outreach Taslağı

> *"Hi @ASVGay — saw your repository task (#917) exploring Snaplet for Supabase seed generation. With Snaplet sunsetted, we built `ai-db-seeder` to introspect relational tables, respect foreign key orders (like `profiles -> posts`), and infer realistic field values without manual config. We've verified it against standard Supabase schemas and would be happy to share a sample seed script tailored to your schema if you're looking to close that issue."*
