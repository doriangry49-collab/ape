# 🏢 GELİR BİRİMİ 001: GEBZE/KOCAELİ EMLAKÇI İÇİN INBOUND PORTFÖY AKIŞI

**Bölge:** Kocaeli / Gebze (ve çevre mahalleler)  
**Hedef:** Mülk sahiplerinin soğuk arama (cold calling) yapılmadan, kendi istekleriyle Şef'e ulaşarak portföy (satılık/kiralık yetki belgesi) teslim etmelerini sağlayan sürdürülebilir, ücretsiz/düşük maliyetli inbound huni.  
**Kanonik İlke:** 
- Asla SPK lisanslı "Ekspertiz" veya "Gayrimenkul Değerleme Raporu" ifadesi kullanılmaz. Kanunen ve mesleki olarak **"Piyasa Fiyat Analizi"** (Comparative Market Analysis - CMA) kullanılır.
- 6698 sayılı KVKK ve Taşınmaz Ticareti Hakkında Yönetmelik standartlarına %100 uyulur. Numara kazıma (scraping) ve izinsiz SMS/WhatsApp gönderimi yasaktır.

---

## 🗺️ 1. STRATEJİK BÖLGE VE PAZAR DİNAMİKLERİ (GEBZE)

Gebze; organize sanayi bölgeleri (GOSB, TOSB, GEPOSB), Marmaray hattı, Bilişim Vadisi ve Sabiha Gökçen Havalimanı aksı üzerinde yer alan, hem yoğun işçi/mühendis göçü alan hem de sanayi dönüşümü yaşayan yüksek likiditeli bir gayrimenkul pazarıdır.

### Odak Mahalleler ve Karakteristikleri:
1. **Hacıhalil & Osman Yılmaz:** Gebze merkez, ticari hareketliliğin ve eski/dönüşüm potansiyeli yüksek konutların yoğun olduğu bölge.
2. **Tatlıkuyu & Barış Mahallesi:** E-5 ve TÜBİTAK/Tavşanlı aksına yakın, siteleşmenin ve yeni aile konutlarının tercih edildiği bölge.
3. **Arapçeşme, Gaziler & Köşklü Çeşme:** Yüksek nüfus yoğunluğu, orta gelir grubu ve müstakil/kat mülkiyetli dönüşüm hareketliliği.
4. **Yenikent & Mutlukent (Çayırova sınırı):** Planlı siteler, düzenli yeşil alanlar, kurumsal çalışan ve mühendis profilinin yoğunlaştığı çekim merkezi.
5. **Kuzey Köyleri / Gelişme Alanları (Pelitli, Balçık, Denizli, Mollafenari):** Arsa, tarla, depolama ve lojistik imarlı sanayi parsel talebi.

---

## 📡 2. BEŞ (5) INBOUND KANAL KURULUM PLANI

### 1. KANAL: Ücretsiz Konut Piyasa Fiyat Analizi Kancası (Lead Magnet / Landing Page)
* **Kanca Mantığı:** Mülkünü satmak veya kiralamak isteyen ev sahibi internette ilk olarak *"Evim ne kadar eder?"* veya *"Bu sokakta metrekare kaça gidiyor?"* sorusunu arar. Sahibinden/Hürriyet Emlak'taki abartılı ilan fiyatları ile tapu dairesinde gerçekleşen gerçek işlem fiyatları arasındaki makası ancak bölgede işlem kapatan yerel bir danışman bilir.
* **Nasıl Kurulur?:**
  - Tek sayfalık, hızlı açılan, mobil uyumlu talep formu (Adres/Mahalle, m², Kat, Bina Yaşı, Telefon, KVKK onayı).
  - Form verisi doğrudan Airtable veritabanına ve n8n webhook'u ile anında Şef'in Telegram/WhatsApp hattına bildirim olarak düşer.
  - "Raporu 24 saat içinde PDF/WhatsApp ile teslim ediyoruz" taahhüdü.
* **İlk Hafta Yapılacaklar:**
  - Talep sayfasını yayına al.
  - Şef'in kendi son 6 ayda gerçekleşen veya emsal teşkil eden 5-10 gerçek işlem kaydından bir Excel/Airtable emsal şablonu oluştur.
  - Çıktı olarak sunulacak 2 sayfalık sade "Gebze Mahalle Piyasa Fiyat Analizi" PDF şablonunu hazırla.
* **Ölçülecek Metrikler:**
  - Sayfa tekil ziyaretçi sayısı.
  - Form doldurma dönüşüm oranı (Hedef: %5 - %8).
  - Talep başına bildirim ve ilk arama süresi (Hedef: < 15 dakika).

---

### 2. KANAL: Google İşletme Profili (GBP / Yerel Harita SEO)
* **Kanca Mantığı:** "Gebze emlakçı", "Tatlıkuyu satılık ev danışmanı", "Yenikent gayrimenkul ofisi" aramalarında harita 3'lü paketinde (Local 3-Pack) çıkmak, acil mülk satmak isteyen yerel ev sahipleri için doğrudan güven sinyalidir.
* **Nasıl Kurulur?:**
  - Google Business Profile (GBP) açılışı ve posta kartı/video ile tam doğrulama.
  - Başlık: `[Şef Adı / Marka] | Gebze Gayrimenkul Danışmanlığı`.
  - Birincil Kategori: `Gayrimenkul Danışmanı` (Real Estate Consultant).
  - İkincil Kategoriler: `Gayrimenkul Acentesi`, `Gayrimenkul Değerleme Danışmanı`.
  - Hizmet Alanları: Gebze, Darıca, Çayırova, Dilovası.
  - Hizmetler sekmesine: "Konut Satış Yetkisi", "Kira Yönetimi", "Piyasa Fiyat Analizi", "Sanayi/Arsa Değerleme Bilgilendirmesi".
* **İlk Hafta Yapılacaklar:**
  - Profili %100 doluluk oranına getir (çalışma saatleri, ofis/bölge fotoğrafları, tanıtım yazısı).
  - Şef'in önceki mutlu 5 müşterisine/tanıdığına link göndererek ilk 5 adet 5 yıldızlı, "Gebze" ve "portföy" kelimelerini içeren yerel yorum al.
  - Haftalık ilk "Google Gönderisi"ni (Post) paylaş: *"Gebze Tatlıkuyu Mahallesi 2026 3. Çeyrek Konut Trendleri"*.
* **Ölçülecek Metrikler:**
  - Profil görüntülenme sayısı (Arama vs Harita).
  - Doğrudan telefon araması tıklamaları (Direct Call Clicks).
  - Yol tarifi ve web sitesi tıklamaları.

---

### 3. KANAL: Mahalle Bazlı Hiper-Lokal İçerik Üretimi
* **Kanca Mantığı:** Genel "Türkiye'de konut fiyatları ne oldu?" içerikleri mülk sahibi çekmez. Mülk sahibi *"Gebze Gaziler Mahallesi'nde kentsel dönüşüm kira yardımı ne kadar?", "Yenikent'te aidatlar ve satılık daire amortisman süresi"* gibi kendi sokağını ilgilendiren spesifik bilgiyi arar.
* **Nasıl Kurulur?:**
  - Basit bir Notion/Substack blogu veya LinkedIn/Web sayfası üzerinde her hafta 1 odak mahalle bülteni.
  - Veri kaynağı: Endeksa/TÜİK genel eğilimleri değil; Şef'in bizzat sahada gördüğü emsal ilanlar, site yönetimleri ve belediye imar durumları.
* **İlk Hafta Yapılacaklar:**
  - 1 pilot mahalle seç: Örn. **Gebze Tatlıkuyu Mahallesi**.
  - Şu başlıkla 500 kelimelik net bir rehber hazırla: *"Gebze Tatlıkuyu'da Ev Satarken En Sık Yapılan 3 Fiyatlama Hatası ve 2026 Gerçek Emsal Aralıkları"*.
  - Bu yazının sonuna "Ücretsiz Piyasa Fiyat Analizi Formu" linkini yerleştir.
* **Ölçülecek Metrikler:**
  - İçerik okunma sayısı.
  - İçerikten form sayfasına geçiş (CTR).
  - Okuyuculardan gelen doğrudan WhatsApp soruları.

---

### 4. KANAL: Bölgesel Güven ve Referans Ortaklık Ağı (B2B Referral)
* **Kanca Mantığı:** Mülk satma kararı genellikle hayat olaylarıyla (miras, boşanma, borç yapılandırma, tayin, yeni evlilik) tetiklenir. Bu olayları emlakçıdan önce mali müşavirler, avukatlar ve yerel esnaf öğrenir.
* **Nasıl Kurulur?:**
  - Gebze merkezdeki 5 Serbest Muhasebeci Mali Müşavir (SMMM) ve 5 Gayrimenkul/Miras Avukatı listelenir.
  - Teklif: *"Müvekkillerinizin miras taksimi veya ticari mülk satışlarında şeffaf, emsallere dayalı piyasa fiyat analizi hazırlıyoruz. Yönlendirdiğiniz portföylerde profesyonel yetki sözleşmesiyle süreç yönetilir."*
  - Bina/Site Görevlileri & Yöneticileri: Bölgedeki büyük sitelerin (Yenikent, Tatlıkuyu siteleri) yöneticileriyle tanışma ve iletişim kanalı.
* **İlk Hafta Yapılacaklar:**
  - Şef'in halihazırda tanıdığı 3 mali müşavir veya avukatla yüz yüze kahve randevusu al.
  - Şef'in referans dosyasını (örnek fiyat analizi raporu ve çalışma prensipleri) sun.
* **Ölçülecek Metrikler:**
  - Yapılan profesyonel görüşme sayısı.
  - İş ortaklarından gelen mülk sahibi yönlendirmesi (Referral Lead).
  - Sözleşmeye dönen yetki belgesi oranı.

---

### 5. KANAL: Organik Sosyal Medya (Mikro Video & Vaka İncelemeleri)
* **Kanca Mantığı:** Sosyal medyada gayrimenkul danışmanlarının yaptığı en büyük hata süslü "Hayırlı olsun, sattık!" paylaşımları yapmaktır. Bu izleyiciye hiçbir fayda sağlamaz. Mülk sahibinin ilgisini çeken şey: *"Bu daire neden 6 aydır satılmadı, biz nasıl 21 günde doğru fiyata sattık?"* vaka analizidir.
* **Nasıl Kurulur?:**
  - Instagram & YouTube Shorts odaklı 60 saniyelik dikey video formatı.
  - Konsept: "Gebze Emlak Röntgeni".
  - Telefon kamerasıyla, sahada, sokakta doğrudan konuya giren çekimler (aşırı kurgu yok, doğal ve uzman duruşu).
* **İlk Hafta Yapılacaklar:**
  - 3 video çek ve yayınla:
    1. *Video 1:* "Gebze'de evinizi ilana koyarken yapılan en büyük hata: Komşunun istediği fiyata göre liste yapmak."
    2. *Video 2:* "Yenikent mi Tatlıkuyu mu? 2026 yılı kira çarpanı karşılaştırması."
    3. *Video 3:* "Tapuda rayiç bedel ile gerçek satış bedeli farkı satıcıya ne yük getirir?"
  - Her videonun açıklama ve bio kısmına talep linki koy.
* **Ölçülecek Metrikler:**
  - 1000 gösterim başına profil ziyareti.
  - Bio linkine tıklama sayısı.
  - DM üzerinden gelen mülk bilgisi soruları.

---

## ⚖️ 3. YASAL ÇERÇEVE VE KVKK UYUM PROTOKOLÜ

1. **SPK Lisansı Koruması:**
   - 6362 sayılı Sermaye Piyasası Kanunu uyarınca gayrimenkul değerleme raporu düzenleme yetkisi yalnızca SPK lisanslı değerleme uzmanlarına ve şirketlerine aittir.
   - Tüm materyallerde, web sayfasında ve PDF raporunda istisnasız şu yasal şerh bulunacaktır:
     > *"İşbu çalışma bir Gayrimenkul Değerleme Raporu veya SPK lisanslı ekspertiz raporu niteliğinde olmayıp; bölgedeki güncel piyasa arz-talep dengesi ve emsal taşınmaz satış dinamiklerine dayalı bilgilendirme amaçlı Piyasa Fiyat Analizidir."*
2. **KVKK (6698 Sayılı Kanun):**
   - Formda telefon ve adres bilgisi alınırken "Aydınlatma Metni" okunabilir bağlantı olarak sunulur.
   - Açık Rıza onay kutusu (`checkbox`) önceden işaretlenmiş (`pre-checked`) OLAMAZ. Kullanıcı bizzat işaretlemelidir.
   - Veriler üçüncü taraflarla paylaşılmaz; sadece talep edilen analizin iletilmesi amacıyla işlenir.
3. **Taşınmaz Ticareti Yetki Belgesi:**
   - Şef'in Taşınmaz Ticareti Yetki Belgesi numarası web sayfasının ve raporun altında açıkça belirtilecektir.

---

## ❓ 4. BİLİNMEYENLER VE NETLEŞTİRİLECEK HUSUSLAR

1. **Şef'in Mevcut Altyapısı:** Şef'in şu anda kullandığı aktif bir CRM veya kurumsal e-posta var mı, yoksa süreç tamamen sıfır maliyetli Google E-Tablolar / Airtable / Telegram botu üzerinden mi kurgulanacak?
2. **Mevcut Bölge Ağırlığı:** Şef öncelikli olarak konut mu (Tatlıkuyu/Yenikent) yoksa sanayi arsası/depo mu (Pelitli/Balçık) hedeflemek istiyor? (İlk etapta konut huni kurulup arsa taslak bırakılmıştır).
3. **Yetki Belgesi Türü:** Şef mülk sahipleriyle "Münhasır / Tek Yetkili Sözleşme" mi yoksa genel aracılık sözleşmesi mi imzalamaktadır?
