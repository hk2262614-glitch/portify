/* Portify AI — Global SaaS interactions */
(function () {
  window.Portify = window.Portify || {};

  window.Portify.getCsrfToken = function () {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  };

  window.Portify.toast = function (message, duration = 2600) {
    let el = document.getElementById('portify-toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'portify-toast';
      el.className = 'toast';
      el.setAttribute('role', 'status');
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    el.textContent = message;
    el.classList.add('show');
    clearTimeout(el._timer);
    el._timer = setTimeout(() => el.classList.remove('show'), duration);
  };

  window.Portify.copyText = function (text, successMsg = 'Link copied to clipboard!') {
    if (!text) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text)
        .then(() => window.Portify.toast(successMsg))
        .catch(() => fallbackCopy(text, successMsg));
    } else {
      fallbackCopy(text, successMsg);
    }
  };

  function fallbackCopy(text, successMsg) {
    const input = document.createElement('textarea');
    input.value = text;
    input.setAttribute('readonly', '');
    input.style.position = 'absolute';
    input.style.left = '-9999px';
    document.body.appendChild(input);
    input.select();
    try {
      document.execCommand('copy');
      window.Portify.toast(successMsg);
    } catch (e) {
      window.Portify.toast('Could not copy automatically.');
    }
    document.body.removeChild(input);
  }

  document.addEventListener('DOMContentLoaded', () => {
    // Mobile navbar toggle
    const header = document.querySelector('.site-header');
    const toggle = document.querySelector('[data-nav-toggle]');
    if (header && toggle) {
      toggle.addEventListener('click', () => {
        const isOpen = header.classList.toggle('nav-open');
        toggle.setAttribute('aria-expanded', String(isOpen));
      });
    }

    // Dismiss flash messages
    document.querySelectorAll('[data-flash-close]').forEach((btn) => {
      btn.addEventListener('click', () => btn.closest('.flash-msg')?.remove());
    });

    // Auto-dismiss info/success flashes after 6 seconds
    document.querySelectorAll('.flash-msg.success, .flash-msg.info').forEach((msg) => {
      setTimeout(() => msg.remove(), 6000);
    });

    // FAQ Accordion
    document.querySelectorAll('.faq-trigger').forEach((btn) => {
      btn.addEventListener('click', () => {
        const item = btn.closest('.faq-item');
        const willOpen = !item.classList.contains('open');
        document.querySelectorAll('.faq-item.open').forEach((openItem) => {
          openItem.classList.remove('open');
          openItem.querySelector('.faq-trigger')?.setAttribute('aria-expanded', 'false');
        });
        if (willOpen) {
          item.classList.add('open');
          btn.setAttribute('aria-expanded', 'true');
        }
      });
    });

    // Copy link buttons
    document.querySelectorAll('[data-copy]').forEach((btn) => {
      btn.addEventListener('click', () => {
        window.Portify.copyText(btn.getAttribute('data-copy'));
      });
    });

    // Confirm destructive actions
    document.querySelectorAll('form[data-confirm]').forEach((form) => {
      form.addEventListener('submit', (e) => {
        if (!window.confirm(form.getAttribute('data-confirm'))) {
          e.preventDefault();
        }
      });
    });

    // Template picker selection highlight on Create page
    document.querySelectorAll('.picker-card input[type="radio"]').forEach((radio) => {
      radio.addEventListener('change', () => {
        document.querySelectorAll('.picker-card').forEach((c) => c.classList.remove('selected'));
        radio.closest('.picker-card')?.classList.add('selected');
      });
    });
  });
})();
