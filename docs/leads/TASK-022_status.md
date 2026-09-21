# 📋 TASK-022 — LEAD GÜNCELLİK VE AKTİVİTE DENETİMİ (FRESHNESS AUDIT)

**Tarih:** 21.09.2026  
**Kural:** Son 3 ayda aktivite olmayan lead'ler ilk dalgadan çıkarılır. Hiçbir şey gönderilmedi.

---

## 📊 6 HIGH LEAD GÜNCELLİK VE AKTİVİTE TABLOSU

| Lead No | Repo & Issue | Yıldız | Arşiv mi? | Repo Son Commit | Issue Açılış | Issue Son Yorum | Son 3 Ayda Aktif mi? | Karar |
|---|---|---|---|---|---|---|---|---|
| **#1** | `ONEARMY/community-platform#4889` | **1,403** | ❌ Hayır | **20.09.2026** (Dün) | **12.09.2026** (9 gün önce) | **12.09.2026** (Maintainer) | 🟢 **EVET (Son 9 gün)** | 🎯 **1. DALGA TEK HEDEF** |
| **#2** | `ASVGay/the-rhapsodies#917` | 1 | ❌ Hayır | 19.09.2026 | 29.05.2025 (16 ay) | Yorum yok | 🔴 **HAYIR** (Issue 16 aydır durgun) | ⏳ Düşük Öncelik / İzleme |
| **#10** | `edmondsoun/living-timeline#2` | 0 | ❌ Hayır | 09.08.2024 (2 yıl) | 09.08.2024 | Yorum yok | 🔴 **HAYIR** (Repo 2 yıldır terk edilmiş) | ❌ **İLK DALGADAN ÇIKARILDI** |
| **#3** | `supabase-community/seed#213` | 787 | ❌ Hayır | 12.05.2026 (4 ay) | 22.01.2026 (8 ay) | Yorum yok | 🔴 **HAYIR** (8 aydır aktivite yok) | ⏳ Düşük Öncelik / İzleme |
| **#4** | `supabase-community/seed#193` | 787 | ❌ Hayır | 12.05.2026 (4 ay) | 07.08.2024 (2 yıl) | 21.04.2025 (17 ay) | 🔴 **HAYIR** (17 aydır yorum yok) | ⏳ Düşük Öncelik / İzleme |
| **#7** | `webinstall/webi-installer-requests#46` | 17 | ❌ Hayır | 29.08.2022 (4 yıl) | 26.07.2022 | Yorum yok | 🔴 **HAYIR** (4 yıldır terk edilmiş) | ❌ **İLK DALGADAN ÇIKARILDI** |

---

## 💡 STRATEJİK DEĞERLENDİRME VE ÇIKARILAN DERSLER

1. **#10 (living-timeline) Tuzaktan Kurtardı:**
   - Şef'in tarih kontrolü şüphesi %100 haklı çıktı. `living-timeline` 9 Ağustos 2024'te açılıp aynı gün bırakılmış ve 2 yıldır tek bir commit bile almamış **ölü bir repodur**. Oraya yorum yazmak, spam filtresine takılacak ve hesabı lekileyecek boş bir kurşun olacaktı.
2. **#7 (webinstall):** 4 yıldır tek bir commit almamış, tamamen terk edilmiştir.
3. **#2 (the-rhapsodies):** Repo aktif olsa da #917 issue'su 16 aydır sahipsizdir.
4. **Gerçek ve Sıcak Fırsat Tek Bir Noktadadır: LEAD #1 (ONEARMY)**
   - 1.403 yıldızlı canlı ana repo (dün commit atılmış).
   - Issue **12 Eylül 2026'da (9 gün önce)** açılmış.
   - Maintainer `mariojsnunes` bizzat *"Snaplet alternatifi biliyor musunuz?"* sorusunu sormuş.
   - Tüm cephanemizi ve odağımızı dürüstçe Lead #1'e yoğunlaştırmalıyız.
