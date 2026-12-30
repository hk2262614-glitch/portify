/* Portify AI — 6-Step Guided Questionnaire with Autosave & Repeatable Item CRUD */
(function () {
  document.addEventListener('DOMContentLoaded', () => {
    const configEl = document.getElementById('questionnaire-config');
    if (!configEl) return;

    const config = JSON.parse(configEl.textContent);
    const csrf = window.Portify.getCsrfToken();
    const statusPill = document.getElementById('autosave-status');
    const completionBar = document.getElementById('completion-bar');
    const completionLabel = document.getElementById('completion-label');

    let currentStep = config.currentStep || 1;
    let saveTimer = null;

    const state = {
      educations: config.collections.educations || [],
      projects: config.collections.projects || [],
      experiences: config.collections.experiences || [],
      certifications: config.collections.certifications || [],
      achievements: config.collections.achievements || [],
    };

    function setStatus(kind, text) {
      if (!statusPill) return;
      statusPill.className = `autosave-pill ${kind}`;
      statusPill.textContent = text;
    }

    function updateCompletion(pct) {
      if (typeof pct !== 'number') return;
      if (completionBar) completionBar.style.width = `${pct}%`;
      if (completionLabel) completionLabel.textContent = `${pct}% complete`;
    }

    function escapeHtml(str) {
      return String(str || '').replace(/[&<>"']/g, (ch) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
      }[ch]));
    }

    function safeHref(url) {
      try {
        const parsed = new URL(url);
        return (parsed.protocol === 'https:' || parsed.protocol === 'http:') ? url : '';
      } catch {
        return '';
      }
    }

    async function jsonPost(url, payload) {
      const res = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrf,
        },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({ ok: false, error: 'Unexpected server response.' }));
      if (!res.ok || !data.ok) {
        const msg = data.error || (data.errors ? Object.values(data.errors).join(' ') : 'Could not save changes.');
        throw new Error(msg);
      }
      return data;
    }

    function collectFieldsPayload() {
      const payload = { current_step: currentStep };
      document.querySelectorAll('[data-autosave]').forEach((el) => {
        const key = el.getAttribute('data-autosave');
        if (el.type === 'checkbox') {
          payload[key] = el.checked;
        } else {
          payload[key] = el.value;
        }
      });
      return payload;
    }

    function clearFieldErrors() {
      document.querySelectorAll('[data-field-error]').forEach((el) => {
        el.textContent = '';
      });
    }

    async function saveNow() {
      clearFieldErrors();
      setStatus('saving', 'Saving...');
      try {
        const res = await fetch(config.urls.autosave, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrf,
          },
          body: JSON.stringify(collectFieldsPayload()),
        });
        const data = await res.json().catch(() => ({ ok: false }));
        if (!res.ok || !data.ok) {
          if (data.errors) {
            Object.entries(data.errors).forEach(([field, msg]) => {
              const target = document.querySelector(`[data-field-error="${field}"]`);
              if (target) target.textContent = msg;
            });
          }
          setStatus('error', 'Check fields');
          return false;
        }
        updateCompletion(data.completion);
        setStatus('saved', `Saved ${data.saved_at}`);
        return true;
      } catch {
        setStatus('error', 'Offline / retry');
        return false;
      }
    }

    function scheduleAutosave() {
      setStatus('saving', 'Unsaved changes...');
      clearTimeout(saveTimer);
      saveTimer = setTimeout(saveNow, 650);
    }

    // Bind autosave inputs
    document.querySelectorAll('[data-autosave]').forEach((el) => {
      const evt = (el.type === 'checkbox' || el.tagName === 'SELECT') ? 'change' : 'input';
      el.addEventListener(evt, scheduleAutosave);
    });

    // Step navigation
    function showStep(stepNum) {
      currentStep = Math.max(1, Math.min(6, stepNum));
      document.querySelectorAll('.step-pane').forEach((pane) => {
        pane.classList.toggle('active', Number(pane.getAttribute('data-step')) === currentStep);
      });
      document.querySelectorAll('.stepper-btn').forEach((btn) => {
        const num = Number(btn.getAttribute('data-go-step'));
        btn.classList.toggle('active', num === currentStep);
        btn.classList.toggle('completed', num < currentStep);
      });
      const url = new URL(window.location.href);
      url.searchParams.set('step', String(currentStep));
      window.history.replaceState({}, '', url.toString());
      window.scrollTo({ top: 0, behavior: 'smooth' });
      saveNow();
    }

    document.querySelectorAll('[data-go-step]').forEach((btn) => {
      btn.addEventListener('click', () => {
        showStep(Number(btn.getAttribute('data-go-step')));
      });
    });

    document.querySelectorAll('[data-next-step]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const ok = await saveNow();
        if (!ok) {
          window.Portify.toast('Please fix the highlighted validation errors first.');
          return;
        }
        const target = btn.getAttribute('data-next-step');
        if (target === 'editor') {
          window.location.href = config.urls.editor;
        } else {
          showStep(Number(target));
        }
      });
    });

    document.querySelectorAll('[data-prev-step]').forEach((btn) => {
      btn.addEventListener('click', () => showStep(Number(btn.getAttribute('data-prev-step'))));
    });

    // Profile image upload & remove
    const avatarInput = document.getElementById('avatar-input');
    const avatarPreview = document.getElementById('avatar-preview');
    const avatarError = document.getElementById('avatar-error');
    const removeAvatarBtn = document.getElementById('remove-avatar-btn');

    if (avatarInput) {
      avatarInput.addEventListener('change', async () => {
        if (avatarError) avatarError.textContent = '';
        const file = avatarInput.files && avatarInput.files[0];
        if (!file) return;
        if (file.size > 2 * 1024 * 1024) {
          if (avatarError) avatarError.textContent = 'Profile image must be 2 MB or smaller.';
          avatarInput.value = '';
          return;
        }
        const formData = new FormData();
        formData.append('profile_image', file);
        setStatus('saving', 'Uploading photo...');
        try {
          const res = await fetch(config.urls.uploadAvatar, {
            method: 'POST',
            headers: { 'X-CSRFToken': csrf },
            body: formData,
          });
          const data = await res.json().catch(() => ({ ok: false, error: 'Upload failed.' }));
          if (!res.ok || !data.ok) {
            if (avatarError) avatarError.textContent = data.error || 'Upload failed.';
            setStatus('error', 'Upload failed');
            return;
          }
          if (avatarPreview) {
            avatarPreview.innerHTML = `<img src="${escapeHtml(data.image_url)}" alt="Profile preview">`;
          }
          if (removeAvatarBtn) removeAvatarBtn.style.display = 'inline-flex';
          setStatus('saved', 'Photo uploaded');
          window.Portify.toast('Profile photo updated.');
        } catch {
          if (avatarError) avatarError.textContent = 'Network error during upload.';
          setStatus('error', 'Upload error');
        }
        avatarInput.value = '';
      });
    }

    if (removeAvatarBtn) {
      removeAvatarBtn.addEventListener('click', async () => {
        try {
          await jsonPost(config.urls.removeAvatar, {});
          const fullName = document.querySelector('[data-autosave="full_name"]')?.value || 'P';
          const initial = fullName.trim().charAt(0).toUpperCase() || 'P';
          if (avatarPreview) avatarPreview.textContent = initial;
          removeAvatarBtn.style.display = 'none';
          window.Portify.toast('Profile photo removed.');
        } catch (err) {
          window.Portify.toast(err.message);
        }
      });
    }

    // ---------- Repeatable Item CRUD Helpers ----------
    const itemConfigs = {
      education: {
        listKey: 'educations',
        listId: 'education-list',
        formId: 'education-form',
        fields: ['institution', 'degree', 'department', 'graduation_year', 'academic_achievements'],
        render(item) {
          const meta = [item.degree, item.department, item.graduation_year].filter(Boolean).map(escapeHtml).join(' • ');
          return `
            <h4>${escapeHtml(item.institution)}</h4>
            ${meta ? `<div class="item-card-meta">${meta}</div>` : ''}
            ${item.academic_achievements ? `<p>${escapeHtml(item.academic_achievements)}</p>` : ''}
          `;
        },
      },
      project: {
        listKey: 'projects',
        listId: 'project-list',
        formId: 'project-form',
        fields: ['name', 'technologies', 'description', 'github_url', 'live_demo_url'],
        render(item) {
          const links = [];
          if (safeHref(item.github_url)) links.push(`<a href="${escapeHtml(item.github_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--primary);font-weight:600;">GitHub</a>`);
          if (safeHref(item.live_demo_url)) links.push(`<a href="${escapeHtml(item.live_demo_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--primary);font-weight:600;">Live Demo</a>`);
          return `
            <h4>${escapeHtml(item.name)}</h4>
            ${item.technologies ? `<div class="item-card-meta">${escapeHtml(item.technologies)}</div>` : ''}
            ${item.description ? `<p>${escapeHtml(item.description)}</p>` : ''}
            ${links.length ? `<div style="margin-top:0.35rem;font-size:0.82rem;display:flex;gap:0.75rem;">${links.join('')}</div>` : ''}
          `;
        },
      },
      experience: {
        listKey: 'experiences',
        listId: 'experience-list',
        formId: 'experience-form',
        fields: ['entry_type', 'role', 'organization', 'duration', 'location', 'description'],
        render(item) {
          const badge = item.entry_type === 'internship' ? 'Internship' : 'Work';
          const meta = [badge, item.organization, item.duration, item.location].filter(Boolean).map(escapeHtml).join(' • ');
          return `
            <h4>${escapeHtml(item.role)}</h4>
            <div class="item-card-meta">${meta}</div>
            ${item.description ? `<p>${escapeHtml(item.description)}</p>` : ''}
          `;
        },
      },
      certification: {
        listKey: 'certifications',
        listId: 'certification-list',
        formId: 'certification-form',
        fields: ['name', 'issuer', 'year', 'credential_url'],
        render(item) {
          const meta = [item.issuer, item.year].filter(Boolean).map(escapeHtml).join(' • ');
          return `
            <h4>${escapeHtml(item.name)}</h4>
            ${meta ? `<div class="item-card-meta">${meta}</div>` : ''}
            ${safeHref(item.credential_url) ? `<a href="${escapeHtml(item.credential_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--primary);font-size:0.82rem;font-weight:600;">View Credential</a>` : ''}
          `;
        },
      },
      achievement: {
        listKey: 'achievements',
        listId: 'achievement-list',
        formId: 'achievement-form',
        fields: ['title', 'year', 'description'],
        render(item) {
          return `
            <h4>${escapeHtml(item.title)}</h4>
            ${item.year ? `<div class="item-card-meta">${escapeHtml(item.year)}</div>` : ''}
            ${item.description ? `<p>${escapeHtml(item.description)}</p>` : ''}
          `;
        },
      },
    };

    function renderItemList(type) {
      const cfg = itemConfigs[type];
      const listEl = document.getElementById(cfg.listId);
      if (!listEl) return;
      const items = state[cfg.listKey];
      if (!items.length) {
        listEl.innerHTML = `<div class="notice-box">No entries added yet. Empty sections are simply hidden from your generated portfolio.</div>`;
        return;
      }
      listEl.innerHTML = items.map((item) => `
        <div class="item-card" data-item-id="${item.id}">
          <div>${cfg.render(item)}</div>
          <div class="item-card-actions">
            <button type="button" class="btn btn-secondary btn-sm" data-edit-item="${type}" data-id="${item.id}">Edit</button>
            <button type="button" class="btn btn-danger btn-sm" data-delete-item="${type}" data-id="${item.id}">Delete</button>
          </div>
        </div>
      `).join('');

      listEl.querySelectorAll('[data-edit-item]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const id = Number(btn.getAttribute('data-id'));
          const found = state[cfg.listKey].find((x) => x.id === id);
          if (!found) return;
          const form = document.getElementById(cfg.formId);
          form.dataset.editingId = String(id);
          cfg.fields.forEach((f) => {
            const input = form.querySelector(`[name="${f}"]`);
            if (input) input.value = found[f] || '';
          });
          const submitBtn = form.querySelector('[type="submit"]');
          if (submitBtn) submitBtn.textContent = 'Update Entry';
          form.querySelector('[data-cancel-edit]')?.style.setProperty('display', 'inline-flex');
          form.scrollIntoView({ behavior: 'smooth', block: 'center' });
        });
      });

      listEl.querySelectorAll('[data-delete-item]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const id = Number(btn.getAttribute('data-id'));
          if (!window.confirm('Remove this entry from your portfolio?')) return;
          try {
            const data = await jsonPost(`${config.urls.saveItemBase}${type}/${id}/delete/`, {});
            state[cfg.listKey] = state[cfg.listKey].filter((x) => x.id !== id);
            updateCompletion(data.completion);
            renderItemList(type);
            window.Portify.toast('Entry removed.');
          } catch (err) {
            window.Portify.toast(err.message);
          }
        });
      });
    }

    function resetSubform(form, cfg) {
      form.reset();
      delete form.dataset.editingId;
      const errBox = form.querySelector('.form-error');
      if (errBox) errBox.textContent = '';
      const submitBtn = form.querySelector('[type="submit"]');
      if (submitBtn) submitBtn.textContent = form.getAttribute('data-add-label') || 'Add Entry';
      form.querySelector('[data-cancel-edit]')?.style.setProperty('display', 'none');
    }

    Object.entries(itemConfigs).forEach(([type, cfg]) => {
      renderItemList(type);
      const form = document.getElementById(cfg.formId);
      if (!form) return;

      form.querySelector('[data-cancel-edit]')?.addEventListener('click', () => resetSubform(form, cfg));

      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const errBox = form.querySelector('.form-error');
        if (errBox) errBox.textContent = '';
        const payload = {};
        if (form.dataset.editingId) payload.id = Number(form.dataset.editingId);
        cfg.fields.forEach((f) => {
          const input = form.querySelector(`[name="${f}"]`);
          if (input) payload[f] = input.value.trim();
        });

        try {
          setStatus('saving', 'Saving entry...');
          const data = await jsonPost(`${config.urls.saveItemBase}${type}/`, payload);
          const idx = state[cfg.listKey].findIndex((x) => x.id === data.item.id);
          if (idx >= 0) state[cfg.listKey][idx] = data.item;
          else state[cfg.listKey].push(data.item);
          updateCompletion(data.completion);
          renderItemList(type);
          resetSubform(form, cfg);
          setStatus('saved', 'Entry saved');
          window.Portify.toast('Saved to your portfolio.');
        } catch (err) {
          if (errBox) errBox.textContent = err.message;
          setStatus('error', 'Check entry');
        }
      });
    });

    // Show initial step without spurious save
    document.querySelectorAll('.step-pane').forEach((pane) => {
      pane.classList.toggle('active', Number(pane.getAttribute('data-step')) === currentStep);
    });
    document.querySelectorAll('.stepper-btn').forEach((btn) => {
      const num = Number(btn.getAttribute('data-go-step'));
      btn.classList.toggle('active', num === currentStep);
      btn.classList.toggle('completed', num < currentStep);
    });
  });
})();
