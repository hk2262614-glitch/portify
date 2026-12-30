import json
import os
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.text import slugify
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_GET, require_POST

from accounts.models import UserProfile

from .constants import (
    COLOR_THEMES,
    DEFAULT_SECTION_ORDER,
    FONT_CHOICES_DICT,
    FREE_FEATURES,
    LAYOUT_CHOICES_DICT,
    PREMIUM_FEATURES,
    QUESTIONNAIRE_STEPS,
    SECTION_LABELS,
    TEMPLATE_MAP,
    TEMPLATES,
)
from .exporter import build_portfolio_zip
from .generator import build_portfolio_context
from .models import Achievement, Certification, Education, Experience, Portfolio, Project
from .validators import (
    validate_custom_domain,
    validate_hex_color,
    validate_profile_image,
    validate_safe_url,
    validate_section_order,
)


def _get_profile(user) -> UserProfile:
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def _get_owned_portfolio(user, pk: int) -> Portfolio:
    return get_object_or_404(Portfolio, pk=pk, owner=user)


def _parse_json_body(request):
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def _clamp_str(value, max_len: int) -> str:
    return str(value if value is not None else '').strip()[:max_len]


def _serialize_item(item_type: str, obj) -> dict:
    if item_type == 'education':
        return {
            'id': obj.id,
            'institution': obj.institution,
            'degree': obj.degree,
            'department': obj.department,
            'graduation_year': obj.graduation_year,
            'academic_achievements': obj.academic_achievements,
        }
    if item_type == 'project':
        return {
            'id': obj.id,
            'name': obj.name,
            'description': obj.description,
            'technologies': obj.technologies,
            'github_url': obj.github_url,
            'live_demo_url': obj.live_demo_url,
        }
    if item_type == 'experience':
        return {
            'id': obj.id,
            'entry_type': obj.entry_type,
            'role': obj.role,
            'organization': obj.organization,
            'duration': obj.duration,
            'location': obj.location,
            'description': obj.description,
        }
    if item_type == 'certification':
        return {
            'id': obj.id,
            'name': obj.name,
            'issuer': obj.issuer,
            'year': obj.year,
            'credential_url': obj.credential_url,
        }
    if item_type == 'achievement':
        return {
            'id': obj.id,
            'title': obj.title,
            'description': obj.description,
            'year': obj.year,
        }
    return {}


def _serialize_portfolio_collections(portfolio: Portfolio) -> dict:
    return {
        'educations': [_serialize_item('education', i) for i in portfolio.educations.all()],
        'projects': [_serialize_item('project', i) for i in portfolio.projects.all()],
        'experiences': [_serialize_item('experience', i) for i in portfolio.experiences.all()],
        'certifications': [_serialize_item('certification', i) for i in portfolio.certifications.all()],
        'achievements': [_serialize_item('achievement', i) for i in portfolio.achievements.all()],
    }


def _build_public_absolute_url(request, slug: str) -> str:
    return request.build_absolute_uri(reverse('public_portfolio', kwargs={'slug': slug}))


# ---------- Public Marketing Pages ----------

def landing_view(request):
    faqs = [
        {
            'q': 'Do I need any coding skills to use Portify AI?',
            'a': 'Not at all. Answer the guided 6-step questionnaire, pick a template, adjust colors or fonts, and Portify AI builds a responsive portfolio site ready to preview, publish, or download.',
        },
        {
            'q': 'Does Portify AI invent fake experience or projects?',
            'a': 'Never. Portify AI strictly populates your portfolio with the qualifications, skills, projects, and achievements you provide. Empty sections are simply hidden rather than filled with invented text.',
        },
        {
            'q': 'Is my personal information kept private?',
            'a': 'Yes. Your account credentials stay encrypted using Django authentication. Phone numbers are hidden from public portfolios by default unless you explicitly choose to display them, and you can also toggle email visibility.',
        },
        {
            'q': 'How does publishing and exporting work?',
            'a': 'You can publish directly to a unique URL on this server (/p/your-slug/) and unpublish anytime, or download a self-contained ZIP containing HTML, CSS, JavaScript, and your profile photo to host on Netlify, GitHub Pages, or Vercel.',
        },
        {
            'q': 'Can I upgrade to Premium right now?',
            'a': 'Paid checkout is intentionally disabled until a legitimate payment gateway (such as Stripe or Razorpay) is configured. Every user can start building immediately on the Free plan with no credit card required.',
        },
    ]
    return render(request, 'landing.html', {
        'templates': TEMPLATES,
        'free_features': FREE_FEATURES,
        'premium_features': PREMIUM_FEATURES,
        'faqs': faqs,
    })


def pricing_view(request):
    profile = _get_profile(request.user) if request.user.is_authenticated else None
    return render(request, 'pricing.html', {
        'profile': profile,
        'free_features': FREE_FEATURES,
        'premium_features': PREMIUM_FEATURES,
        'payment_gateway_enabled': settings.PAYMENT_GATEWAY_ENABLED,
    })


# ---------- Dashboard & Portfolio Lifecycle ----------

@login_required
def dashboard_view(request):
    profile = _get_profile(request.user)
    portfolios = list(request.user.portfolios.prefetch_related('educations', 'projects'))
    for p in portfolios:
        p.template_meta = TEMPLATE_MAP.get(p.template_key, TEMPLATE_MAP['minimal'])
        p.public_url = _build_public_absolute_url(request, p.slug)
        p.completion = p.completion_percentage()

    can_create = profile.is_premium or len(portfolios) < 1
    return render(request, 'portfolios/dashboard.html', {
        'profile': profile,
        'portfolios': portfolios,
        'published_count': sum(1 for p in portfolios if p.is_published),
        'can_create': can_create,
        'templates': TEMPLATES,
    })


@login_required
def create_portfolio_view(request):
    profile = _get_profile(request.user)
    existing_count = request.user.portfolios.count()
    if not profile.is_premium and existing_count >= 1:
        messages.warning(
            request,
            'The Free plan includes 1 portfolio. Edit your existing portfolio or configure a payment gateway to enable Premium multi-portfolio accounts.',
        )
        return redirect('portfolios:dashboard')

    requested_template = (request.POST.get('template_key') or request.GET.get('template') or 'minimal').strip()
    template_meta = TEMPLATE_MAP.get(requested_template) or TEMPLATE_MAP['minimal']
    if template_meta['is_premium'] and not profile.is_premium:
        messages.info(request, f'{template_meta["name"]} is a Premium template. Your new portfolio starts with Minimal Professional.')
        template_meta = TEMPLATE_MAP['minimal']

    if request.method == 'POST':
        title = _clamp_str(request.POST.get('title') or 'My Portfolio', 140) or 'My Portfolio'
        portfolio = Portfolio.objects.create(
            owner=request.user,
            title=title,
            template_key=template_meta['key'],
            full_name=_clamp_str(request.user.first_name, 160),
            contact_email=request.user.email or '',
            section_order=list(DEFAULT_SECTION_ORDER),
        )
        messages.success(request, 'Portfolio created! Complete the guided steps below to generate your site.')
        return redirect('portfolios:questionnaire', pk=portfolio.pk)

    return render(request, 'portfolios/create.html', {
        'templates': TEMPLATES,
        'selected_template': template_meta['key'],
        'is_premium': profile.is_premium,
    })


@login_required
def questionnaire_view(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    profile = _get_profile(request.user)
    collections = _serialize_portfolio_collections(portfolio)

    try:
        step = int(request.GET.get('step', portfolio.current_step or 1))
    except ValueError:
        step = portfolio.current_step or 1
    step = max(1, min(6, step))

    initial_data = {
        'portfolioId': portfolio.pk,
        'currentStep': step,
        'urls': {
            'autosave': reverse('portfolios:api_autosave', kwargs={'pk': portfolio.pk}),
            'uploadAvatar': reverse('portfolios:api_upload_avatar', kwargs={'pk': portfolio.pk}),
            'removeAvatar': reverse('portfolios:api_remove_avatar', kwargs={'pk': portfolio.pk}),
            'saveItemBase': f'/api/portfolios/{portfolio.pk}/items/',
            'editor': reverse('portfolios:editor', kwargs={'pk': portfolio.pk}),
        },
        'collections': collections,
    }

    return render(request, 'portfolios/questionnaire.html', {
        'portfolio': portfolio,
        'profile': profile,
        'steps': QUESTIONNAIRE_STEPS,
        'initial_step': step,
        'initial_data': initial_data,
        'completion': portfolio.completion_percentage(),
    })


@login_required
def editor_view(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    profile = _get_profile(request.user)

    ordered_keys = validate_section_order(portfolio.section_order)
    section_items = [{'key': k, 'label': SECTION_LABELS.get(k, k.title())} for k in ordered_keys]

    editor_config = {
        'portfolioId': portfolio.pk,
        'isPremium': profile.is_premium,
        'urls': {
            'autosave': reverse('portfolios:api_autosave', kwargs={'pk': portfolio.pk}),
            'preview': reverse('portfolios:preview', kwargs={'pk': portfolio.pk}),
            'publish': reverse('portfolios:toggle_publish', kwargs={'pk': portfolio.pk}),
            'export': reverse('portfolios:export', kwargs={'pk': portfolio.pk}),
        },
        'state': {
            'title': portfolio.title,
            'slug': portfolio.slug,
            'template_key': portfolio.template_key,
            'color_theme': portfolio.color_theme,
            'custom_accent_color': portfolio.custom_accent_color,
            'font_choice': portfolio.font_choice,
            'layout_choice': portfolio.layout_choice,
            'section_order': ordered_keys,
            'custom_domain': portfolio.custom_domain,
            'hero_headline': portfolio.hero_headline,
            'hero_subheadline': portfolio.hero_subheadline,
            'about_content': portfolio.about_content,
            'contact_heading': portfolio.contact_heading,
            'contact_note': portfolio.contact_note,
            'show_email_publicly': portfolio.show_email_publicly,
            'show_phone_publicly': portfolio.show_phone_publicly,
            'is_published': portfolio.is_published,
            'public_url': _build_public_absolute_url(request, portfolio.slug),
        },
        'themes': COLOR_THEMES,
        'fonts': FONT_CHOICES_DICT,
        'sectionLabels': SECTION_LABELS,
        'paymentGatewayEnabled': settings.PAYMENT_GATEWAY_ENABLED,
    }

    return render(request, 'portfolios/editor.html', {
        'portfolio': portfolio,
        'profile': profile,
        'templates': TEMPLATES,
        'themes': COLOR_THEMES,
        'fonts': FONT_CHOICES_DICT,
        'layouts': LAYOUT_CHOICES_DICT,
        'section_items': section_items,
        'public_url': _build_public_absolute_url(request, portfolio.slug),
        'editor_config': editor_config,
    })


@login_required
@xframe_options_sameorigin
def preview_portfolio_view(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    context = build_portfolio_context(portfolio, is_preview=True, is_export=False, is_public=False)
    return render(request, 'portfolios/render_portfolio.html', context)


@login_required
@require_GET
def export_portfolio_view(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    zip_buffer = build_portfolio_zip(portfolio)
    safe_name = slugify(portfolio.full_name or portfolio.title or 'portfolio') or 'portfolio'
    return FileResponse(
        zip_buffer,
        as_attachment=True,
        filename=f'{safe_name}-portify.zip',
        content_type='application/zip',
    )


@login_required
@require_POST
def toggle_publish_view(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    wants_json = 'application/json' in request.headers.get('Accept', '') or request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    payload = _parse_json_body(request) if request.content_type == 'application/json' else None
    if payload is not None and 'publish' in payload:
        new_state = bool(payload['publish'])
    else:
        new_state = not portfolio.is_published

    portfolio.is_published = new_state
    portfolio.published_at = datetime.now(dt_timezone.utc) if new_state else None
    portfolio.save(update_fields=['is_published', 'published_at', 'updated_at'])

    public_url = _build_public_absolute_url(request, portfolio.slug)
    msg = 'Portfolio published and live at your public URL.' if new_state else 'Portfolio unpublished. The public URL now returns 404.'

    if wants_json:
        return JsonResponse({
            'ok': True,
            'is_published': portfolio.is_published,
            'public_url': public_url,
            'message': msg,
        })

    messages.success(request, msg)
    next_target = request.POST.get('next', 'dashboard')
    if next_target == 'editor':
        return redirect('portfolios:editor', pk=portfolio.pk)
    return redirect('portfolios:dashboard')


@login_required
@require_POST
def delete_portfolio_view(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    # Remove uploaded profile image from disk cleanly
    if portfolio.profile_image:
        try:
            portfolio.profile_image.delete(save=False)
        except Exception:
            pass
    name = portfolio.title
    portfolio.delete()
    messages.success(request, f'"{name}" has been permanently deleted.')
    return redirect('portfolios:dashboard')


def public_portfolio_view(request, slug: str):
    portfolio = get_object_or_404(Portfolio, slug=slug, is_published=True)
    context = build_portfolio_context(portfolio, is_preview=False, is_export=False, is_public=True)
    return render(request, 'portfolios/render_portfolio.html', context)


# ---------- JSON API Endpoints ----------

@login_required
@require_POST
def autosave_portfolio_api(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    profile = _get_profile(request.user)
    data = _parse_json_body(request)
    if data is None:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON payload.'}, status=400)

    errors = {}
    text_fields = {
        'title': 140,
        'full_name': 160,
        'professional_title': 180,
        'location': 160,
        'phone': 40,
        'short_bio': 3000,
        'programming_languages': 1500,
        'frameworks': 1500,
        'tools': 1500,
        'technical_skills': 1500,
        'soft_skills': 1500,
        'career_objective': 2500,
        'preferred_job_role': 160,
        'professional_interests': 1500,
        'contact_preferences': 240,
        'hero_headline': 200,
        'hero_subheadline': 320,
        'about_content': 4000,
        'contact_heading': 160,
        'contact_note': 1500,
    }
    for field, max_len in text_fields.items():
        if field in data:
            setattr(portfolio, field, _clamp_str(data[field], max_len))

    if 'contact_email' in data:
        email = _clamp_str(data['contact_email'], 254)
        if email:
            try:
                validate_email(email)
            except ValidationError:
                errors['contact_email'] = 'Please enter a valid email address.'
            else:
                portfolio.contact_email = email
        else:
            portfolio.contact_email = ''

    for url_field in ('github_url', 'linkedin_url', 'website_url'):
        if url_field in data:
            try:
                setattr(portfolio, url_field, validate_safe_url(str(data[url_field] or '')))
            except ValidationError as exc:
                errors[url_field] = exc.message

    for bool_field in ('show_email_publicly', 'show_phone_publicly'):
        if bool_field in data:
            setattr(portfolio, bool_field, bool(data[bool_field]))

    if 'current_step' in data:
        try:
            step = int(data['current_step'])
            portfolio.current_step = max(1, min(6, step))
        except (ValueError, TypeError):
            pass

    if 'template_key' in data:
        t_key = str(data['template_key']).strip()
        if t_key not in TEMPLATE_MAP:
            errors['template_key'] = 'Unknown template selected.'
        elif TEMPLATE_MAP[t_key]['is_premium'] and not profile.is_premium:
            errors['template_key'] = 'This template requires a Premium plan.'
        else:
            portfolio.template_key = t_key

    if 'color_theme' in data:
        c_key = str(data['color_theme']).strip()
        if c_key in COLOR_THEMES:
            portfolio.color_theme = c_key
        else:
            errors['color_theme'] = 'Unknown color theme.'

    if 'custom_accent_color' in data:
        raw_hex = str(data['custom_accent_color'] or '').strip()
        if raw_hex and not profile.is_premium:
            errors['custom_accent_color'] = 'Custom hex colors require a Premium plan.'
        else:
            try:
                portfolio.custom_accent_color = validate_hex_color(raw_hex)
            except ValidationError as exc:
                errors['custom_accent_color'] = exc.message

    if 'font_choice' in data:
        f_key = str(data['font_choice']).strip()
        if f_key in FONT_CHOICES_DICT:
            portfolio.font_choice = f_key

    if 'layout_choice' in data:
        l_key = str(data['layout_choice']).strip()
        if l_key in LAYOUT_CHOICES_DICT:
            portfolio.layout_choice = l_key

    if 'section_order' in data:
        portfolio.section_order = validate_section_order(data['section_order'])

    if 'custom_domain' in data:
        raw_domain = str(data['custom_domain'] or '').strip()
        if raw_domain and not profile.is_premium:
            errors['custom_domain'] = 'Custom domain settings require a Premium plan.'
        else:
            try:
                portfolio.custom_domain = validate_custom_domain(raw_domain)
            except ValidationError as exc:
                errors['custom_domain'] = exc.message

    if 'slug' in data:
        desired = slugify(str(data['slug'] or ''))[:90]
        if desired:
            if Portfolio.objects.filter(slug=desired).exclude(pk=portfolio.pk).exists():
                errors['slug'] = 'That public URL slug is already taken.'
            else:
                portfolio.slug = desired

    if errors:
        return JsonResponse({'ok': False, 'errors': errors}, status=400)

    portfolio.save()
    return JsonResponse({
        'ok': True,
        'saved_at': portfolio.updated_at.strftime('%H:%M:%S'),
        'slug': portfolio.slug,
        'public_url': _build_public_absolute_url(request, portfolio.slug),
        'completion': portfolio.completion_percentage(),
    })


@login_required
@require_POST
def upload_avatar_api(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    uploaded = request.FILES.get('profile_image')
    if not uploaded:
        return JsonResponse({'ok': False, 'error': 'Please choose an image file.'}, status=400)

    try:
        canonical_ext = validate_profile_image(uploaded)
    except ValidationError as exc:
        return JsonResponse({'ok': False, 'error': exc.message}, status=400)

    # Normalize filename extension to match verified magic bytes
    base_name = os.path.splitext(uploaded.name)[0] or 'avatar'
    uploaded.name = f'{slugify(base_name)[:40] or "avatar"}{canonical_ext}'

    old_image = portfolio.profile_image
    portfolio.profile_image = uploaded
    portfolio.save(update_fields=['profile_image', 'updated_at'])

    if old_image and old_image.name != portfolio.profile_image.name:
        try:
            old_image.delete(save=False)
        except Exception:
            pass

    return JsonResponse({
        'ok': True,
        'image_url': portfolio.profile_image.url,
    })


@login_required
@require_POST
def remove_avatar_api(request, pk: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    if portfolio.profile_image:
        try:
            portfolio.profile_image.delete(save=False)
        except Exception:
            pass
        portfolio.profile_image = None
        portfolio.save(update_fields=['profile_image', 'updated_at'])
    return JsonResponse({'ok': True})


ITEM_CONFIG = {
    'education': Education,
    'project': Project,
    'experience': Experience,
    'certification': Certification,
    'achievement': Achievement,
}


@login_required
@require_POST
def save_item_api(request, pk: int, item_type: str):
    portfolio = _get_owned_portfolio(request.user, pk)
    model_cls = ITEM_CONFIG.get(item_type)
    if not model_cls:
        raise Http404('Unknown item type.')

    data = _parse_json_body(request)
    if data is None:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON payload.'}, status=400)

    item_id = data.get('id')
    if item_id:
        obj = get_object_or_404(model_cls, pk=item_id, portfolio=portfolio)
    else:
        obj = model_cls(portfolio=portfolio)

    try:
        if item_type == 'education':
            institution = _clamp_str(data.get('institution'), 200)
            if not institution:
                return JsonResponse({'ok': False, 'error': 'College or university name is required.'}, status=400)
            obj.institution = institution
            obj.degree = _clamp_str(data.get('degree'), 160)
            obj.department = _clamp_str(data.get('department'), 160)
            obj.graduation_year = _clamp_str(data.get('graduation_year'), 40)
            obj.academic_achievements = _clamp_str(data.get('academic_achievements'), 1500)

        elif item_type == 'project':
            name = _clamp_str(data.get('name'), 180)
            if not name:
                return JsonResponse({'ok': False, 'error': 'Project name is required.'}, status=400)
            obj.name = name
            obj.description = _clamp_str(data.get('description'), 2000)
            obj.technologies = _clamp_str(data.get('technologies'), 320)
            obj.github_url = validate_safe_url(str(data.get('github_url') or ''))
            obj.live_demo_url = validate_safe_url(str(data.get('live_demo_url') or ''))

        elif item_type == 'experience':
            role = _clamp_str(data.get('role'), 180)
            if not role:
                return JsonResponse({'ok': False, 'error': 'Role or position title is required.'}, status=400)
            entry_type = str(data.get('entry_type') or Experience.TYPE_WORK)
            obj.entry_type = entry_type if entry_type in (Experience.TYPE_INTERNSHIP, Experience.TYPE_WORK) else Experience.TYPE_WORK
            obj.role = role
            obj.organization = _clamp_str(data.get('organization'), 180)
            obj.duration = _clamp_str(data.get('duration'), 100)
            obj.location = _clamp_str(data.get('location'), 140)
            obj.description = _clamp_str(data.get('description'), 2500)

        elif item_type == 'certification':
            name = _clamp_str(data.get('name'), 200)
            if not name:
                return JsonResponse({'ok': False, 'error': 'Certification name is required.'}, status=400)
            obj.name = name
            obj.issuer = _clamp_str(data.get('issuer'), 160)
            obj.year = _clamp_str(data.get('year'), 40)
            obj.credential_url = validate_safe_url(str(data.get('credential_url') or ''))

        elif item_type == 'achievement':
            title = _clamp_str(data.get('title'), 200)
            if not title:
                return JsonResponse({'ok': False, 'error': 'Achievement title is required.'}, status=400)
            obj.title = title
            obj.description = _clamp_str(data.get('description'), 1500)
            obj.year = _clamp_str(data.get('year'), 40)
    except ValidationError as exc:
        return JsonResponse({'ok': False, 'error': exc.message}, status=400)

    obj.save()
    return JsonResponse({
        'ok': True,
        'item': _serialize_item(item_type, obj),
        'completion': portfolio.completion_percentage(),
    })


@login_required
@require_POST
def delete_item_api(request, pk: int, item_type: str, item_id: int):
    portfolio = _get_owned_portfolio(request.user, pk)
    model_cls = ITEM_CONFIG.get(item_type)
    if not model_cls:
        raise Http404('Unknown item type.')
    obj = get_object_or_404(model_cls, pk=item_id, portfolio=portfolio)
    obj.delete()
    return JsonResponse({
        'ok': True,
        'completion': portfolio.completion_percentage(),
    })
