"""Portfolio generator that strictly transforms user-provided answers into template context.

Design principle: NEVER invent or fabricate qualifications, companies, metrics,
achievements, or project details. Every displayed fact comes from user input.
"""
import re
from typing import Any

from .constants import (
    COLOR_THEMES,
    FONT_CHOICES_DICT,
    LAYOUT_CHOICES_DICT,
    SECTION_LABELS,
    TEMPLATE_MAP,
)
from .validators import validate_hex_color, validate_safe_url, validate_section_order


def split_tags(raw: str) -> list[str]:
    """Split a comma or newline separated string into trimmed unique tags preserving order."""
    if not raw:
        return []
    parts = re.split(r'[,\n;]+', raw)
    seen = set()
    tags = []
    for part in parts:
        cleaned = part.strip()
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            tags.append(cleaned)
    return tags


def _safe_url_or_empty(url: str) -> str:
    try:
        return validate_safe_url(url)
    except Exception:
        return ''


def _compute_initials(name: str) -> str:
    words = [w for w in (name or '').strip().split() if w]
    if not words:
        return 'P'
    if len(words) == 1:
        return words[0][0].upper()
    return (words[0][0] + words[-1][0]).upper()


def _owner_is_premium(portfolio) -> bool:
    profile = getattr(portfolio.owner, 'profile', None)
    return bool(profile and profile.is_premium)


def build_portfolio_context(
    portfolio,
    *,
    is_preview: bool = False,
    is_export: bool = False,
    is_public: bool = False,
    export_profile_image_path: str = '',
) -> dict[str, Any]:
    """Build sanitized context dict for rendering preview, public page, and ZIP export."""
    is_premium = _owner_is_premium(portfolio)

    # Enforce template tier safely on render as well
    template_meta = TEMPLATE_MAP.get(portfolio.template_key) or TEMPLATE_MAP['minimal']
    if template_meta['is_premium'] and not is_premium:
        template_meta = TEMPLATE_MAP['minimal']

    theme_meta = COLOR_THEMES.get(portfolio.color_theme) or COLOR_THEMES['indigo']
    accent_primary = theme_meta['primary']
    accent_secondary = theme_meta['secondary']
    accent_soft = theme_meta['soft']

    if is_premium and portfolio.custom_accent_color:
        try:
            validated_hex = validate_hex_color(portfolio.custom_accent_color)
            if validated_hex:
                accent_primary = validated_hex
                accent_secondary = validated_hex
        except Exception:
            pass

    font_meta = FONT_CHOICES_DICT.get(portfolio.font_choice) or FONT_CHOICES_DICT['inter']
    layout_key = portfolio.layout_choice if portfolio.layout_choice in LAYOUT_CHOICES_DICT else 'standard'
    section_order = validate_section_order(portfolio.section_order)

    full_name = portfolio.full_name.strip()
    display_name = full_name or (portfolio.title.strip() if is_preview else 'Portfolio')
    prof_title = portfolio.professional_title.strip()
    location = portfolio.location.strip()

    hero_headline = portfolio.hero_headline.strip() or display_name
    hero_subheadline = portfolio.hero_subheadline.strip() or prof_title
    about_text = portfolio.about_content.strip() or portfolio.short_bio.strip()

    # Profile image URL handling (export uses relative path inside ZIP)
    profile_image_url = ''
    if export_profile_image_path:
        profile_image_url = export_profile_image_path
    elif portfolio.profile_image:
        try:
            profile_image_url = portfolio.profile_image.url
        except Exception:
            profile_image_url = ''

    # Privacy-aware contact exposure: never leak private info on public or exported pages
    public_email = portfolio.contact_email.strip() if portfolio.show_email_publicly else ''
    public_phone = portfolio.phone.strip() if portfolio.show_phone_publicly else ''

    # Grouped skills (only include non-empty groups)
    skill_groups = []
    for label, raw in [
        ('Programming Languages', portfolio.programming_languages),
        ('Frameworks & Libraries', portfolio.frameworks),
        ('Tools & Platforms', portfolio.tools),
        ('Technical Skills', portfolio.technical_skills),
        ('Soft Skills', portfolio.soft_skills),
    ]:
        items = split_tags(raw)
        if items:
            skill_groups.append({'label': label, 'items': items})

    interests = split_tags(portfolio.professional_interests)

    projects = [
        {
            'name': p.name.strip(),
            'description': p.description.strip(),
            'tech_list': split_tags(p.technologies),
            'github_url': _safe_url_or_empty(p.github_url),
            'live_demo_url': _safe_url_or_empty(p.live_demo_url),
        }
        for p in portfolio.projects.all()
        if p.name.strip()
    ]

    experiences = [
        {
            'entry_type': e.entry_type,
            'entry_type_label': e.get_entry_type_display(),
            'role': e.role.strip(),
            'organization': e.organization.strip(),
            'duration': e.duration.strip(),
            'location': e.location.strip(),
            'description': e.description.strip(),
        }
        for e in portfolio.experiences.all()
        if e.role.strip()
    ]

    educations = [
        {
            'institution': ed.institution.strip(),
            'degree': ed.degree.strip(),
            'department': ed.department.strip(),
            'graduation_year': ed.graduation_year.strip(),
            'academic_achievements': ed.academic_achievements.strip(),
        }
        for ed in portfolio.educations.all()
        if ed.institution.strip()
    ]

    certifications = [
        {
            'name': c.name.strip(),
            'issuer': c.issuer.strip(),
            'year': c.year.strip(),
            'credential_url': _safe_url_or_empty(c.credential_url),
        }
        for c in portfolio.certifications.all()
        if c.name.strip()
    ]

    achievements = [
        {
            'title': a.title.strip(),
            'description': a.description.strip(),
            'year': a.year.strip(),
        }
        for a in portfolio.achievements.all()
        if a.title.strip()
    ]

    social_links = []
    if _safe_url_or_empty(portfolio.github_url):
        social_links.append({'label': 'GitHub', 'url': _safe_url_or_empty(portfolio.github_url)})
    if _safe_url_or_empty(portfolio.linkedin_url):
        social_links.append({'label': 'LinkedIn', 'url': _safe_url_or_empty(portfolio.linkedin_url)})
    if _safe_url_or_empty(portfolio.website_url):
        social_links.append({'label': 'Website', 'url': _safe_url_or_empty(portfolio.website_url)})

    has_about = bool(about_text or portfolio.career_objective.strip() or portfolio.preferred_job_role.strip() or interests)
    has_contact = bool(public_email or public_phone or portfolio.contact_preferences.strip() or social_links or location)

    section_visibility = {
        'about': has_about,
        'skills': bool(skill_groups),
        'projects': bool(projects),
        'experience': bool(experiences),
        'education': bool(educations),
        'certifications': bool(certifications),
        'achievements': bool(achievements),
        'contact': has_contact,
    }

    active_nav_sections = [
        {'key': key, 'label': SECTION_LABELS.get(key, key.title())}
        for key in section_order
        if section_visibility.get(key)
    ]

    return {
        'template_key': template_meta['key'],
        'template_name': template_meta['name'],
        'accent_primary': accent_primary,
        'accent_secondary': accent_secondary,
        'accent_soft': accent_soft,
        'heading_font': font_meta['heading'],
        'body_font': font_meta['body'],
        'layout_key': layout_key,
        'section_order': section_order,
        'section_visibility': section_visibility,
        'active_nav_sections': active_nav_sections,
        'display_name': display_name,
        'initials': _compute_initials(display_name),
        'hero_headline': hero_headline,
        'hero_subheadline': hero_subheadline,
        'location': location,
        'profile_image_url': profile_image_url,
        'about_text': about_text,
        'career_objective': portfolio.career_objective.strip(),
        'preferred_job_role': portfolio.preferred_job_role.strip(),
        'interests': interests,
        'skill_groups': skill_groups,
        'projects': projects,
        'experiences': experiences,
        'educations': educations,
        'certifications': certifications,
        'achievements': achievements,
        'public_email': public_email,
        'public_phone': public_phone,
        'contact_preferences': portfolio.contact_preferences.strip(),
        'contact_heading': portfolio.contact_heading.strip() or "Let's Connect",
        'contact_note': portfolio.contact_note.strip(),
        'social_links': social_links,
        'is_preview': is_preview,
        'is_export': is_export,
        'is_public': is_public,
        'page_title': f'{display_name} — {prof_title}' if prof_title else display_name,
        'css_href': 'assets/portfolio_templates.css' if is_export else '/static/css/portfolio_templates.css',
        'js_href': 'assets/portfolio.js' if is_export else '',
    }
