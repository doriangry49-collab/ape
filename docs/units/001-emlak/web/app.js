// Configuration: Set this to your n8n or Airtable webhook URL when ready
window.CONFIG = {
  // Example n8n webhook: "https://your-n8n-instance.com/webhook/emlak-talep"
  WEBHOOK_URL: "", 
  AUTO_NOTIFY: true
};

document.addEventListener('DOMContentLoaded', () => {
  const valuationForm = document.getElementById('valuationForm');
  const submitBtn = document.getElementById('submitBtn');
  
  // Modals
  const kvkkModal = document.getElementById('kvkkModal');
  const openKvkkBtn = document.getElementById('openKvkkModal');
  const closeKvkkBtn = document.getElementById('closeKvkkModal');
  
  const successModal = document.getElementById('successModal');
  const closeSuccessBtn = document.getElementById('closeSuccessModal');

  // Radio Cards Interaction
  const radioCards = document.querySelectorAll('.radio-card');
  radioCards.forEach(card => {
    card.addEventListener('click', () => {
      radioCards.forEach(c => c.classList.remove('active'));
      card.classList.add('active');
      const radio = card.querySelector('input[type="radio"]');
      if (radio) radio.checked = true;
    });
  });

  // KVKK Modal Controls
  if (openKvkkBtn) {
    openKvkkBtn.addEventListener('click', (e) => {
      e.preventDefault();
      kvkkModal.style.display = 'flex';
    });
  }

  if (closeKvkkBtn) {
    closeKvkkBtn.addEventListener('click', () => {
      kvkkModal.style.display = 'none';
    });
  }

  if (closeSuccessBtn) {
    closeSuccessBtn.addEventListener('click', () => {
      successModal.style.display = 'none';
    });
  }

  // Close modals on backdrop click
  window.addEventListener('click', (e) => {
    if (e.target === kvkkModal) kvkkModal.style.display = 'none';
    if (e.target === successModal) successModal.style.display = 'none';
  });

  // Form Submit Handler
  if (valuationForm) {
    valuationForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      // Collect data
      const neighborhood = document.getElementById('neighborhood').value;
      const propertyType = document.getElementById('propertyType').value;
      const roomCount = document.getElementById('roomCount').value;
      const sqmBrut = document.getElementById('sqmBrut').value;
      const floorLevel = document.getElementById('floorLevel').value;
      const buildingAge = document.getElementById('buildingAge').value;
      const occupancy = document.getElementById('occupancy').value;
      const purpose = document.querySelector('input[name="purpose"]:checked')?.value || 'Satış';
      const fullName = document.getElementById('fullName').value.trim();
      const phone = document.getElementById('phone').value.trim();
      const kvkkConsent = document.getElementById('kvkkConsent').checked;

      if (!kvkkConsent) {
        alert('Lütfen KVKK Aydınlatma Metnini onaylayınız.');
        return;
      }

      // Prepare payload
      const payload = {
        id: 'GBZ-' + Date.now().toString().slice(-6),
        timestamp: new Date().toISOString(),
        fullName,
        phone,
        neighborhood,
        propertyType,
        roomCount,
        sqmBrut: parseInt(sqmBrut, 10),
        floorLevel,
        buildingAge,
        occupancy,
        purpose,
        status: 'Yeni Talep'
      };

      // Button loading state
      const originalBtnHtml = submitBtn.innerHTML;
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span>Talebiniz İletiliyor...</span>';

      try {
        if (window.CONFIG.WEBHOOK_URL) {
          // Send to n8n or Airtable Webhook
          await fetch(window.CONFIG.WEBHOOK_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
          });
        } else {
          // Fallback / Standalone mode: Save to localStorage for demo
          const existing = JSON.parse(localStorage.getItem('emlak_talepleri') || '[]');
          existing.push(payload);
          localStorage.setItem('emlak_talepleri', JSON.stringify(existing));
          console.log('[Gelir Birimi 001] Talep Yerel Kaydedildi (Webhook Yapılandırılabilir):', payload);
        }

        // Show Success Modal
        valuationForm.reset();
        // Reset radio active state to first item
        radioCards.forEach((c, idx) => {
          c.classList.toggle('active', idx === 0);
          const r = c.querySelector('input[type="radio"]');
          if (r) r.checked = (idx === 0);
        });

        successModal.style.display = 'flex';

      } catch (error) {
        console.error('Gönderim hatası:', error);
        alert('Talebiniz alınırken bir bağlantı sorunu oluştu, lütfen tekrar deneyiniz.');
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalBtnHtml;
      }
    });
  }
});
