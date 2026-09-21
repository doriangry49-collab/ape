# ONEARMY/community-platform `seed.ts` Geçiş Örneği (Porting Example)

**Amaç:** `@snaplet/seed` bağımlılığı ve `npm audit` güvenlik açıkları olmadan ONEARMY veritabanını (`precious-plastic` tenant'ı ile) beslemek.

---

## 1. Mevcut Durum (`@snaplet/seed` kullanan `seed.ts`)
ONEARMY mevcut `seed.ts` betiğinde:
- `@snaplet/seed` istemcisini (`createSeedClient`) kullanıyor.
- `tenant_id: 'precious-plastic'`, `moderation: 'accepted'`, `deleted: false` gibi ortak durumları aktarıyor.
- `seed/usersSeed.ts` ve `seed/profilesSeed.ts` ile kullanıcı ve profil oluşturuyor.
- **Sorun:** `@snaplet/seed 0.98.0` paketinin 15 güvenlik açığı CI ortamlarında build blokajına yol açıyor.

---

## 2. `ai-db-seeder` ile Çözüm Örneği

`ai-db-seeder`, Node bağımlılık havuzuna girmeden doğrudan veritabanı şemasını introspect ederek çalışır:

### Yöntem A: Standalone CLI ile Doğrudan Besleme
```bash
# Tek bir standalone binary ile yerel veya staging veritabanını besleme
db-seed generate --db-url "postgresql://postgres:password@localhost:5432/community_platform" --rows 10
```

### Yöntem B: DDL & `seed.sql` Formatında Temiz Çıktı
`ai-db-seeder` tarafından üretilen ve doğrudan `psql` veya DB migration adımına verilebilen SQL komutları:
```sql
-- 1. Users & Profiles
INSERT INTO users (id, email, created_at) VALUES 
('usr_01', 'jereerickson92@seed.com', CURRENT_TIMESTAMP),
('usr_02', 'aldaplaskett48@seed.com', CURRENT_TIMESTAMP);

INSERT INTO profiles (username, display_name, country, tenant_id, type, is_contactable) VALUES 
('jereerickson92', 'Jere Erickson', 'Portugal', 'precious-plastic', 'member', TRUE),
('aldaplaskett48', 'Alda Plaskett', 'Spain', 'precious-plastic', 'member', TRUE);

-- 2. Questions & Projects (Durum tutarlılığı ile)
INSERT INTO questions (author_id, title, tenant_id, moderation, deleted) VALUES 
('usr_01', 'How to calibrate shredder v4 blades?', 'precious-plastic', 'accepted', FALSE);

-- 3. Polymorphic / Weak References (content_type bazlı çözüm)
-- content_type = 'questions' -> content_id = questions.id
INSERT INTO comments (author_id, content_type, content_id, body) VALUES 
('usr_02', 'questions', 1, 'Check blade spacing tolerance at 1.5mm.');
```

---

## 3. Faydalar
1. **Sıfır Node Zafiyeti:** `@snaplet/seed` kaldırıldığında `npm audit` içerisindeki 15 CVE (tar, tmp, uuid) tamamen ortadan kalkar.
2. **Framework Bağımsızlığı:** Bun, Node veya Docker ortamında harici npm kurulumuna gerek kalmaz.
