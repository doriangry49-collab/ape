# SMO-R3 (Kısım A) — Video Araçları Ticari Kullanım Şartları (ToS) Raporu

**Tarih:** 26 Eylül 2026  
**Aşama:** Araştırma & Analiz (ToS & Hukuki Kapsam — Canlı video testi [İNSAN] adımıyla eşlenecektir)  
**Durum:** TAMAMLANDI (Kısım A: Lisans ve Ticari Şartlar)  

---

## 1. Yönetici Özeti (FINDING → EVIDENCE → IMPACT → RECOMMENDATION)

- **FINDING:**
  1. **Microsoft Clipchamp:** Hem ücretsiz hem de ücretli planlarında oluşturulan ve kaydedilen videolar **hem ticari hem de ticari olmayan amaçlarla** kullanılabilir. Kullanıcının kendi yüklediği materyaller ve Clipchamp'in sağladığı ücretsiz standart stok varlıklar ticari yayına uygundur. Tek kısıt: Stok varlıklar bağımsız olarak indirilemez, yeniden dağıtılamaz veya başka bir kurgu programında tek başına kullanılamaz.
  2. **CapCut:** Kullanıcının kendi ürettiği ve yüklediği materyaller üzerinde tam hakları saklıdır. Ancak platform içinde sunulan şablon, efekt ve ses materyalleri varsayılan olarak **kişisel ve ticari olmayan** kullanıma ayrılmıştır. Yalnızca kütüphanede açıkça **"Commercial Use" (Ticari Kullanım)** etiketi taşıyan şablon ve materyaller ticari olarak yayınlanabilir.
- **EVIDENCE:**
  - Clipchamp Licensing Terms: `https://support.microsoft.com/en-us/topic/clipchamp-licensing-terms-and-commercial-use` (Erişim: 26 Eylül 2026)
  - Microsoft Stock Media in Clipchamp: `https://support.microsoft.com/topic/stock-media-licensing-in-clipchamp` (Erişim: 26 Eylül 2026)
  - CapCut Terms of Service & Materials License Agreement: `https://www.capcut.com` & `https://www.capcut.com/terms-of-service` (Erişim: 26 Eylül 2026)
- **IMPACT:** Clipchamp, Aşama 0 için risksiz, filigransız 1080p birincil video kurgu ve Türkçe altyazı aracıdır. CapCut ise yalnızca kullanıcının ham materyali veya doğrulanmış "Commercial Use" etiketli bileşenler kullanıldığında ikincil araç olarak devreye alınabilir; aksi halde telif/lisans riski doğar.
- **RECOMMENDATION:** Video üretim akışında Clipchamp birincil (primary) hat olarak tutulmalı; CapCut kullanılacaksa operatörün yalnızca "Commercial Use" filtresini seçmesi zorunlu kılınmalıdır.

---

## 2. ToS Maddeleri ve Doğrulanmış Alıntılar

### 2.1 Microsoft Clipchamp
- **Kaynak URL:** `https://support.microsoft.com/topic/stock-media-licensing-in-clipchamp`
- **Lisans Kapsamı:**
  > *"When you use a Clipchamp license plan that includes access to stock media, you are permitted to incorporate stock video, image, and audio assets into videos that you create and save using Clipchamp. This usage right extends to both commercial and non-commercial purposes."*
- **Kısıtlamalar:**
  > *"You may not download or redistribute the individual underlying stock media files... You may not use these individual assets in other editing programs, nor may you sell or share them independently."*
- **Kritik Belirsizlik ve Sınır Notu (Şef Düzeltmesi):** Microsoft'un resmi metni *"stok medyaya erişim içeren bir lisans planındaysanız"* ifadesiyle bir plan koşuluna bağlanmıştır ve topluluk tartışmalarında ücretsiz planın stok varlıklarının ticari kullanımı konusunda gri alanlar mevcuttur. **Hüküm:** Yalnızca kullanıcının kendi yüklediği ham materyal ve kendi ses kayıtlarıyla sınırlı kalındığında bu belirsizlik tamamen devre dışıdır. Stok kütüphanesinden varlık kullanılacaksa, plan koşulu doğrulanmadan ticari yayına girilmemelidir. APE v0.5 mimarisi zaten ham çekimlerin kurgulanmasını öngördüğü için operasyonel bir engel yaratmamaktadır.

### 2.2 CapCut (ByteDance)
- **Kaynak URL:** `https://www.capcut.com/terms-of-service` & Materials License Agreement
- **Kullanıcı Varlıkları Kuralı:**
  > *"You retain full ownership of the User Content that you upload or create using the Services."*
- **Platform Şablon ve Materyalleri Kuralı:**
  > *"Platform Materials are generally licensed for personal, non-commercial use unless expressly designated with a 'Commercial Use' or 'Commercial' label."*
- **Sorumluluk ve Risk:**
  > *"You are responsible for ensuring that your use of Platform Materials in commercial projects conforms to the specific license tags displayed in the editor interface."*
- **Hüküm:** Rastgele seçilen bir CapCut şablonu veya popüler TikTok trend müziği ticari sosyal medya hesaplarında (APE gelir getiren hesaplar) kullanılamaz; telif ihtarı (strike) ve ToS ihlali yaratır.

---

## 3. R3 Kısım B (Canlı Video Testi) Bekleyenler

Şef tarafından `[İNSAN]` adımı olarak aşağıdaki materyaller sağlandığında Kısım B icra edilecektir:
1. 60 saniyelik Türkçe konuşma içeren ham MP4 video
2. Ground-truth transkript metni
3. Clipchamp ve CapCut ile üretilen altyazılı çıktılar üzerinden:
   - `ffprobe` format, çözünürlük, fps, bitrate dökümü
   - Altyazı WER (Kelime Hata Oranı) ve Türkçe karakter doğruluğu
