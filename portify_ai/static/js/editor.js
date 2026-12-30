/* Portify AI — Real-Time Portfolio Generator & Live Preview Editor */
(function () {
  document.addEventListener('DOMContentLoaded', () => {
    const cfgEl = document.getElementById('editor-config');
    if (!cfgEl) return;

    const cfg = JSON.parse(cfgEl.textContent);
    const csrf = window.Portify.getCsrfToken();
    const state = { ...cfg.state };
    const iframe = document.getElementById('preview-iframe');
    const frameWrap = document.getElementById('preview-frame-wrap');
    const saveStatus = document.getElementById('editor-save-status');
    const publishBtn = document.getElementById('editor-publish-btn');
    const publishBadge = document.getElementById('editor-publish-badge');
    const publicLinkBox = document.getElementById('editor-public-url');
    const openLiveBtn = document.getElementById('editor-open-live');
    const copyLinkBtn = document.getElementById('editor-copy-link');

    let saveTimer = null;

    function setSaveStatus(kind, text) {
      if (!saveStatus) return;
      saveStatus.className = `autosave-pill ${kind}`;
      saveStatus.textContent = text;
    }

    function sendPreviewUpdate() {
      if (!iframe || !iframe.contentWindow) return;
      const theme = cfg.themes[state.color_theme] || cfg.themes.indigo;
      const font = cfg.fonts[state.font_choice] || cfg.fonts.inter;
      const customAccent = (cfg.isPremium && /^#[0-9a-fA-F]{6}$/.test(state.custom_accent_color || ''))
        ? state.custom_accent_color
        : '';

      iframe.contentWindow.postMessage({
        type: 'portify:update',
        payload: {
          template_key: state.template_key,
          accent_primary: customAccent || theme.primary,
          accent_secondary: customAccent || theme.secondary,
          heading_font: font.heading,
          body_font: font.body,
          layout_choice: state.layout_choice,
          section_order: state.section_order,
          hero_headline: state.hero_headline,
          hero_subheadline: state.hero_subheadline,
          about_content: state.about_content,
          contact_heading: state.contact_heading,
          contact_note: state.contact_note,
        },
      }, window.location.origin);
    }

    if (iframe) {
      iframe.addEventListener('load', () => sendPreviewUpdate());
    }

    function updatePublicUrlUI(url, isPublished) {
      state.public_url = url;
      state.is_published = isPublished;
      if (publicLinkBox) publicLinkBox.textContent = url;
      if (copyLinkBtn) copyLinkBtn.setAttribute('data-copy', url);
      if (openLiveBtn) {
        openLiveBtn.href = url;
        openLiveBtn.style.display = isPublished ? 'inline-flex' : 'none';
      }
      if (publishBadge) {
        publishBadge.className = `badge ${isPublished ? 'badge-published' : 'badge-draft'}`;
        publishBadge.textContent = isPublished ? 'Published' : 'Draft';
      }
      if (publishBtn) {
        publishBtn.textContent = isPublished ? 'Unpublish' : 'Publish Live';
        publishBtn.className = `btn btn-sm ${isPublished ? 'btn-secondary' : 'btn-primary'}`;
      }
    }

    async function persist(reloadPreview = false) {
      setSaveStatus('saving', 'Saving...');
      try {
        const res = await fetch(cfg.urls.autosave, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrf,
          },
          body: JSON.stringify({
            title: state.title,
            slug: state.slug,
            template_key: state.template_key,
            color_theme: state.color_theme,
            custom_accent_color: state.custom_accent_color,
            font_choice: state.font_choice,
            layout_choice: state.layout_choice,
            section_order: state.section_order,
            custom_domain: state.custom_domain,
            hero_headline: state.hero_headline,
            hero_subheadline: state.hero_subheadline,
            about_content: state.about_content,
            contact_heading: state.contact_heading,
            contact_note: state.contact_note,
            show_email_publicly: state.show_email_publicly,
            show_phone_publicly: state.show_phone_publicly,
          }),
        });
        const data = await res.json().catch(() => ({ ok: false }));
        if (!res.ok || !data.ok) {
          const msg = data.errors ? Object.values(data.errors).join(' ') : (data.error || 'Could not save.');
          setSaveStatus('error', 'Error');
          window.Portify.toast(msg, 3400);
          return;
        }
        state.slug = data.slug;
        updatePublicUrlUI(data.public_url, state.is_published);
        const slugInput = document.getElementById('editor-slug');
        if (slugInput && document.activeElement !== slugInput) slugInput.value = data.slug;
        setSaveStatus('saved', `Saved ${data.saved_at}`);
        if (reloadPreview && iframe) {
          iframe.src = `${cfg.urls.preview}?t=${Date.now()}`;
        }
      } catch {
        setSaveStatus('error', 'Retry needed');
      }
    }

    function scheduleSave(reloadPreview = false) {
      sendPreviewUpdate();
      setSaveStatus('saving', 'Unsaved...');
      clearTimeout(saveTimer);
      saveTimer = setTimeout(() => persist(reloadPreview), 450);
    }

    // Sidebar Tabs
    document.querySelectorAll('.editor-tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        const target = tab.getAttribute('data-tab');
        document.querySelectorAll('.editor-tab').forEach((t) => t.classList.toggle('active', t === tab));
        document.querySelectorAll('.editor-pane').forEach((p) => p.classList.toggle('active', p.getAttribute('data-pane') === target));
      });
    });

    // Device viewport toggle
    document.querySelectorAll('[data-device]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const mode = btn.getAttribute('data-device');
        document.querySelectorAll('[data-device]').forEach((b) => b.classList.toggle('active', b === btn));
        frameWrap?.classList.toggle('mobile', mode === 'mobile');
      });
    });

    // Template selection buttons
    document.querySelectorAll('[data-template-key]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.getAttribute('data-template-key');
        const isPremiumTpl = btn.getAttribute('data-premium') === 'true';
        if (isPremiumTpl && !cfg.isPremium) {
          window.Portify.toast('Premium template — paid checkout is disabled until a payment gateway is configured.', 3500);
          return;
        }
        state.template_key = key;
        document.querySelectorAll('[data-template-key]').forEach((b) => b.classList.toggle('active', b === btn));
        scheduleSave(false);
      });
    });

    // Color theme swatches
    document.querySelectorAll('[data-color-theme]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.color_theme = btn.getAttribute('data-color-theme');
        state.custom_accent_color = '';
        const hexInput = document.getElementById('editor-custom-hex');
        if (hexInput) hexInput.value = '';
        document.querySelectorAll('[data-color-theme]').forEach((b) => b.classList.toggle('active', b === btn));
        scheduleSave(false);
      });
    });

    // Custom hex color (Premium)
    const hexInput = document.getElementById('editor-custom-hex');
    if (hexInput) {
      hexInput.addEventListener('input', () => {
        if (!cfg.isPremium) {
          window.Portify.toast('Custom accent hex colors require a Premium plan.');
          return;
        }
        const val = hexInput.value.trim();
        if (/^#[0-9a-fA-F]{6}$/.test(val)) {
          state.custom_accent_color = val;
          scheduleSave(false);
        }
      });
    }

    // Bind text/select/checkbox controls
    document.querySelectorAll('[data-editor-field]').forEach((el) => {
      const field = el.getAttribute('data-editor-field');
      const needsReload = el.getAttribute('data-reload-preview') === 'true';
      const evt = (el.type === 'checkbox' || el.tagName === 'SELECT') ? 'change' : 'input';
      el.addEventListener(evt, () => {
        state[field] = el.type === 'checkbox' ? el.checked : el.value;
        scheduleSave(needsReload);
      });
    });

    // Section Reordering (Drag & Drop + Up/Down buttons)
    const reorderList = document.getElementById('section-reorder-list');
    function syncOrderFromDom() {
      if (!reorderList) return;
      state.section_order = Array.from(reorderList.querySelectorAll('.reorder-item')).map((li) => li.getAttribute('data-section'));
      scheduleSave(false);
    }

    if (reorderList) {
      let dragged = null;
      reorderList.addEventListener('dragstart', (e) => {
        const li = e.target.closest('.reorder-item');
        if (!li) return;
        dragged = li;
        li.classList.add('dragging');
      });
      reorderList.addEventListener('dragend', () => {
        if (dragged) dragged.classList.remove('dragging');
        dragged = null;
      });
      reorderList.addEventListener('dragover', (e) => {
        e.preventDefault();
        const over = e.target.closest('.reorder-item');
        if (!dragged || !over || over === dragged) return;
        const rect = over.getBoundingClientRect();
        const after = e.clientY > rect.top + rect.height / 2;
        reorderList.insertBefore(dragged, after ? over.nextSibling : over);
      });
      reorderList.addEventListener('drop', (e) => {
        e.preventDefault();
        syncOrderFromDom();
      });

      reorderList.addEventListener('click', (e) => {
        const moveBtn = e.target.closest('[data-move]');
        if (!moveBtn) return;
        const li = moveBtn.closest('.reorder-item');
        if (!li) return;
        if (moveBtn.getAttribute('data-move') === 'up' && li.previousElementSibling) {
          reorderList.insertBefore(li, li.previousElementSibling);
          syncOrderFromDom();
        } else if (moveBtn.getAttribute('data-move') === 'down' && li.nextElementSibling) {
          reorderList.insertBefore(li.nextElementSibling, li);
          syncOrderFromDom();
        }
      });
    }

    // Refresh preview button
    document.getElementById('editor-refresh-preview')?.addEventListener('click', () => {
      if (iframe) iframe.src = `${cfg.urls.preview}?t=${Date.now()}`;
    });

    // Publish / Unpublish toggle
    if (publishBtn) {
      publishBtn.addEventListener('click', async () => {
        publishBtn.disabled = true;
        try {
          const res = await fetch(cfg.urls.publish, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
              'X-CSRFToken': csrf,
            },
            body: JSON.stringify({ publish: !state.is_published }),
          });
          const data = await res.json();
          if (data.ok) {
            updatePublicUrlUI(data.public_url, data.is_published);
            window.Portify.toast(data.message, 3200);
          } else {
            window.Portify.toast('Could not update publication status.');
          }
        } catch {
          window.Portify.toast('Network error while publishing.');
        } finally {
          publishBtn.disabled = false;
        }
      });
    }

    updatePublicUrlUI(state.public_url, state.is_published);
  });
})();
