"""Builds a self-contained static HTML/CSS/JS ZIP export for a portfolio."""
import io
import os
import zipfile
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string

from .generator import build_portfolio_context

EXPORT_JS = """// Portify AI - Exported portfolio interactivity
document.addEventListener('DOMContentLoaded', () => {
  const navToggle = document.querySelector('[data-pf-nav-toggle]');
  const navLinks = document.querySelector('[data-pf-nav-links]');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
      const expanded = navToggle.getAttribute('aria-expanded') === 'true';
      navToggle.setAttribute('aria-expanded', String(!expanded));
      navLinks.classList.toggle('is-open');
    });
    navLinks.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        navToggle.setAttribute('aria-expanded', 'false');
        navLinks.classList.remove('is-open');
      });
    });
  }

  const revealTargets = document.querySelectorAll('.pf-reveal');
  if ('IntersectionObserver' in window && revealTargets.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.1 }
    );
    revealTargets.forEach((el) => observer.observe(el));
  } else {
    revealTargets.forEach((el) => el.classList.add('is-visible'));
  }
});
"""

README_TEMPLATE = """{name} - Static Portfolio Export
Generated with Portify AI

Contents:
- index.html                      Your complete portfolio page
- assets/portfolio_templates.css  Theme and responsive layout styles
- assets/portfolio.js             Navigation and animation script
{image_line}
How to host this portfolio for free:
1. Open index.html in any browser to preview locally.
2. Upload the contents of this folder to Netlify Drop, GitHub Pages, Vercel, or Cloudflare Pages.
3. No backend or build step is required.
"""


def _read_safe_profile_image(portfolio) -> tuple[str, bytes | None]:
    """Read uploaded profile image bytes safely ensuring path stays within MEDIA_ROOT."""
    if not portfolio.profile_image:
        return '', None
    try:
        media_root = Path(settings.MEDIA_ROOT).resolve()
        file_path = Path(portfolio.profile_image.path).resolve()
        if not str(file_path).startswith(str(media_root) + os.sep):
            return '', None
        if not file_path.is_file():
            return '', None
        ext = file_path.suffix.lower()
        if ext not in ('.jpg', '.jpeg', '.png', '.webp'):
            return '', None
        return f'assets/profile{ext}', file_path.read_bytes()
    except Exception:
        return '', None


def build_portfolio_zip(portfolio) -> io.BytesIO:
    """Return an in-memory BytesIO containing the complete static portfolio ZIP."""
    export_img_rel, img_bytes = _read_safe_profile_image(portfolio)
    context = build_portfolio_context(
        portfolio,
        is_preview=False,
        is_export=True,
        is_public=True,
        export_profile_image_path=export_img_rel,
    )

    html = render_to_string('portfolios/render_portfolio.html', context)

    css_path = Path(settings.BASE_DIR) / 'static' / 'css' / 'portfolio_templates.css'
    css_bytes = css_path.read_bytes() if css_path.is_file() else b''

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode='w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('index.html', html.encode('utf-8'))
        zf.writestr('assets/portfolio_templates.css', css_bytes)
        zf.writestr('assets/portfolio.js', EXPORT_JS.encode('utf-8'))
        if export_img_rel and img_bytes is not None:
            zf.writestr(export_img_rel, img_bytes)
            image_line = f'- {export_img_rel}            Your uploaded profile image\n'
        else:
            image_line = ''
        readme = README_TEMPLATE.format(name=context['display_name'], image_line=image_line)
        zf.writestr('README.txt', readme.encode('utf-8'))

    buffer.seek(0)
    return buffer
