/* CatalogFrame Studio — Statik Dogrulama Vitrini (Backend yok, sifir sahte istatistik) */

window.CONFIG = {
  SITE_URL: 'https://catalogframe.com.tr',
  GA4_MEASUREMENT_ID: '', // Yayin oncesi gercek G-XXXXXXXXXX degeri girilir
  WEBHOOK_URL: '', // Opsiyonel Make / n8n / Apps Script webhook
  WHATSAPP_NUMBER: '905000000000', // Yayin oncesi gercek numara ile degistirin
  CONTACT_EMAIL: 'iletisim@catalogframe.com.tr'
};

const CATEGORIES = {
  sofa: {
    beforeSrc: 'assets/sofa-before.webp',
    beforeAlt: 'Atölye ortamında ham ışıklı ceviz iskeletli keten koltuk fotoğrafı',
    afterSrc: 'assets/sofa-after.webp',
    afterAlt: 'Temsili sahnelenmiş ceviz iskeletli keten koltuk yaşam alanı görünümü',
    caption:
      'Koltuk örneği (temsili): Ceviz çerçeve ve keten doku korunur; beton atölye zemini ve floresan ışık yerine doğal pencereli yaşam alanı sahnelenir.'
  },
  lamp: {
    beforeSrc: 'assets/lamp-before.webp',
    beforeAlt: 'Tezgah üzerinde ham ışıklı el yapımı seramik masa lambası fotoğrafı',
    afterSrc: 'assets/lamp-after.webp',
    afterAlt: 'Doğal ışıkta sahnelenmiş el yapımı seramik masa lambası temsili katalog görseli',
    caption:
      'Seramik / aydınlatma örneği (temsili): Mat seramik gövde ve keten abajur dokusu korunur; düz tezgah ışığı yerine yönlü gün ışıklı konsol sahnesi oluşturulur.'
  }
};

function initGA4() {
  window.dataLayer = window.dataLayer || [];
  window.gtag =
    window.gtag ||
    function gtag() {
      window.dataLayer.push(arguments);
    };

  const id = (window.CONFIG.GA4_MEASUREMENT_ID || '').trim();
  if (!id || !/^G-[A-Z0-9]+$/i.test(id)) {
    return;
  }

  const script = document.createElement('script');
  script.async = true;
  script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
  document.head.appendChild(script);
  window.gtag('js', new Date());
  window.gtag('config', id);
}

function captureUtmParams() {
  const params = new URLSearchParams(window.location.search);
  const keys = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'];
  const storedRaw = sessionStorage.getItem('cf_utm');
  const utm = storedRaw ? JSON.parse(storedRaw) : {};

  keys.forEach((k) => {
    const val = params.get(k);
    if (val) {
      utm[k] = val.slice(0, 120);
    }
  });

  sessionStorage.setItem('cf_utm', JSON.stringify(utm));
  return utm;
}

function trackEvent(eventName, payload) {
  const utm = captureUtmParams();
  const detail = Object.assign({ event: eventName }, utm, payload || {});
  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push(detail);

  if (typeof window.gtag === 'function' && window.CONFIG.GA4_MEASUREMENT_ID) {
    window.gtag('event', eventName, Object.assign({}, utm, payload || {}));
  }
}

document.addEventListener('DOMContentLoaded', () => {
  initGA4();
  const utmData = captureUtmParams();

  const compareStage = document.getElementById('compareStage');
  const compareRange = document.getElementById('compareRange');
  const compareBeforeWrap = document.getElementById('compareBeforeWrap');
  const compareBeforeImg = document.getElementById('compareBeforeImg');
  const compareAfterImg = document.getElementById('compareAfterImg');
  const compareDivider = document.getElementById('compareDivider');
  const compareCaption = document.getElementById('compareCaption');
  const tabButtons = document.querySelectorAll('.tab-btn');

  let sliderInteracted = false;
  let demoViewed = false;
  let formStarted = false;

  function syncBeforeImageWidth() {
    if (!compareStage || !compareBeforeImg) return;
    compareBeforeImg.style.width = compareStage.clientWidth + 'px';
  }

  function updateSlider(val) {
    const clamped = Math.max(5, Math.min(95, Number(val) || 50));
    if (compareBeforeWrap) compareBeforeWrap.style.width = clamped + '%';
    if (compareDivider) compareDivider.style.left = clamped + '%';
  }

  if (compareRange) {
    syncBeforeImageWidth();
    updateSlider(compareRange.value);
    window.addEventListener('resize', syncBeforeImageWidth);

    compareRange.addEventListener('input', (e) => {
      updateSlider(e.target.value);
      if (!sliderInteracted) {
        sliderInteracted = true;
        trackEvent('demo_slider_interact', { initial_position: Number(e.target.value) });
      }
    });
  }

  tabButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const catKey = btn.dataset.category;
      const cat = CATEGORIES[catKey];
      if (!cat) return;

      tabButtons.forEach((b) => {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
      });
      btn.classList.add('active');
      btn.setAttribute('aria-selected', 'true');

      compareBeforeImg.src = cat.beforeSrc;
      compareBeforeImg.alt = cat.beforeAlt;
      compareAfterImg.src = cat.afterSrc;
      compareAfterImg.alt = cat.afterAlt;
      compareCaption.textContent = cat.caption;
      updateSlider(50);
      if (compareRange) compareRange.value = '50';

      trackEvent('category_switch', { category: catKey });
    });
  });

  if (compareStage && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && !demoViewed) {
            demoViewed = true;
            trackEvent('demo_view', { section: 'compare_slider' });
            observer.disconnect();
          }
        });
      },
      { threshold: 0.35 }
    );
    observer.observe(compareStage);
  }

  const planSelect = document.getElementById('planTier');
  document.querySelectorAll('.plan-select-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const tier = btn.dataset.plan || '2490_workshop';
      if (planSelect) planSelect.value = tier;
      trackEvent('pricing_select', { plan_tier: tier });
    });
  });

  const kvkkModal = document.getElementById('kvkkModal');
  const openKvkkBtn = document.getElementById('openKvkkBtn');
  const closeKvkkBtn = document.getElementById('closeKvkkBtn');

  if (openKvkkBtn && kvkkModal) {
    openKvkkBtn.addEventListener('click', () => {
      kvkkModal.hidden = false;
    });
  }
  if (closeKvkkBtn && kvkkModal) {
    closeKvkkBtn.addEventListener('click', () => {
      kvkkModal.hidden = true;
    });
  }
  if (kvkkModal) {
    kvkkModal.addEventListener('click', (e) => {
      if (e.target === kvkkModal) kvkkModal.hidden = true;
    });
  }

  const pilotForm = document.getElementById('pilotForm');
  const formError = document.getElementById('formError');
  const conciergeResult = document.getElementById('conciergeResult');
  const waActionLink = document.getElementById('waActionLink');
  const mailActionLink = document.getElementById('mailActionLink');
  const conciergeNote = document.getElementById('conciergeNote');

  if (pilotForm) {
    pilotForm.addEventListener('focusin', () => {
      if (!formStarted) {
        formStarted = true;
        trackEvent('pilot_form_start', { form_id: 'pilotForm' });
      }
    });

    pilotForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      formError.hidden = true;

      const brandName = document.getElementById('brandName').value.trim();
      const region = document.getElementById('region').value;
      const skuRange = document.getElementById('skuRange').value;
      const planTier = document.getElementById('planTier').value;
      const contactName = document.getElementById('contactName').value.trim();
      const contactInfo = document.getElementById('contactInfo').value.trim();
      const kvkkConsent = document.getElementById('kvkkConsent').checked;

      if (!brandName || !contactName || !contactInfo) {
        formError.textContent = 'Lütfen marka adı, yetkili adı ve iletişim bilgisini doldurunuz.';
        formError.hidden = false;
        return;
      }

      if (!kvkkConsent) {
        formError.textContent = 'Devam etmek için KVKK aydınlatma metnini onaylayınız.';
        formError.hidden = false;
        return;
      }

      const messageLines = [
        'Merhaba CatalogFrame Studio,',
        '',
        'Ücretsiz tekil ürün örneği talebi:',
        'Marka: ' + brandName,
        'Şehir / Küme: ' + region,
        'SKU Aralığı: ' + skuRange,
        'Paket Hipotezi: ' + planTier,
        'Yetkili: ' + contactName,
        'İletişim: ' + contactInfo
      ];

      if (utmData.utm_source) {
        messageLines.push(
          'Kaynak: ' + utmData.utm_source + ' / ' + (utmData.utm_medium || 'direct')
        );
      }

      const fullMessage = messageLines.join('\n');
      const waNumber = String(window.CONFIG.WHATSAPP_NUMBER || '').replace(/\D+/g, '');
      const contactEmail = String(window.CONFIG.CONTACT_EMAIL || '').trim();

      if (waActionLink && waNumber) {
        waActionLink.href =
          'https://wa.me/' + waNumber + '?text=' + encodeURIComponent(fullMessage);
      }
      if (mailActionLink && contactEmail) {
        mailActionLink.href =
          'mailto:' +
          contactEmail +
          '?subject=' +
          encodeURIComponent('CatalogFrame Pilot Talebi — ' + brandName) +
          '&body=' +
          encodeURIComponent(fullMessage);
      }

      let channel = 'concierge_link';
      const webhookUrl = (window.CONFIG.WEBHOOK_URL || '').trim();
      if (webhookUrl) {
        try {
          const resp = await fetch(webhookUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              brandName,
              region,
              skuRange,
              planTier,
              contactName,
              contactInfo,
              utm: utmData,
              submittedAt: new Date().toISOString()
            })
          });
          if (resp.ok) {
            channel = 'webhook';
            conciergeNote.textContent =
              'Talebiniz kayıt altına alındı. Dilerseniz yukarıdaki kanallardan fotoğraf paylaşabilirsiniz.';
          } else {
            conciergeNote.textContent =
              'Otomatik kayıt yanıt vermedi; lütfen WhatsApp veya e-posta bağlantısı ile iletiniz.';
          }
        } catch (_err) {
          conciergeNote.textContent =
            'Otomatik kayıt şu an erişilemiyor; lütfen WhatsApp veya e-posta bağlantısı ile iletiniz.';
        }
      } else {
        conciergeNote.textContent =
          'Doğrulama modu: Sunucu kaydı kapalıdır. Talebiniz yukarıdaki WhatsApp veya e-posta bağlantısıyla iletilir.';
      }

      conciergeResult.hidden = false;
      trackEvent('pilot_submit', {
        plan_tier: planTier,
        region,
        sku_range: skuRange,
        concierge_channel: channel
      });
    });
  }
});
