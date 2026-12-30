import re
import secrets

from django.conf import settings
from django.db import models
from django.utils.text import slugify

from .constants import (
    COLOR_THEME_CHOICES,
    DEFAULT_SECTION_ORDER,
    FONT_CHOICES,
    LAYOUT_CHOICES,
    TEMPLATE_CHOICES,
)
from .validators import safe_profile_image_upload_path


def default_section_order_list():
    return list(DEFAULT_SECTION_ORDER)


class Portfolio(models.Model):
    """Core portfolio record containing questionnaire answers, styling, and publish state."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='portfolios',
    )
    title = models.CharField(max_length=140, default='My Portfolio')
    slug = models.SlugField(max_length=140, unique=True, db_index=True)

    # Design & layout settings
    template_key = models.CharField(max_length=32, choices=TEMPLATE_CHOICES, default='minimal')
    color_theme = models.CharField(max_length=32, choices=COLOR_THEME_CHOICES, default='indigo')
    custom_accent_color = models.CharField(max_length=7, blank=True, default='')
    font_choice = models.CharField(max_length=32, choices=FONT_CHOICES, default='inter')
    layout_choice = models.CharField(max_length=32, choices=LAYOUT_CHOICES, default='standard')
    section_order = models.JSONField(default=default_section_order_list)

    # Progress & publication
    current_step = models.PositiveSmallIntegerField(default=1)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    custom_domain = models.CharField(max_length=253, blank=True, default='')

    # Step 1: Personal information
    full_name = models.CharField(max_length=160, blank=True, default='')
    professional_title = models.CharField(max_length=180, blank=True, default='')
    profile_image = models.FileField(
        upload_to=safe_profile_image_upload_path,
        blank=True,
        null=True,
    )
    location = models.CharField(max_length=160, blank=True, default='')
    contact_email = models.EmailField(max_length=254, blank=True, default='')
    phone = models.CharField(max_length=40, blank=True, default='')
    show_email_publicly = models.BooleanField(default=True)
    show_phone_publicly = models.BooleanField(default=False)
    short_bio = models.TextField(blank=True, default='')

    # Step 3: Skills (stored as comma/newline separated lists entered by the user)
    programming_languages = models.TextField(blank=True, default='')
    frameworks = models.TextField(blank=True, default='')
    tools = models.TextField(blank=True, default='')
    technical_skills = models.TextField(blank=True, default='')
    soft_skills = models.TextField(blank=True, default='')

    # Step 6: Career information & social links
    career_objective = models.TextField(blank=True, default='')
    preferred_job_role = models.CharField(max_length=160, blank=True, default='')
    professional_interests = models.TextField(blank=True, default='')
    contact_preferences = models.CharField(max_length=240, blank=True, default='')
    github_url = models.URLField(max_length=300, blank=True, default='')
    linkedin_url = models.URLField(max_length=300, blank=True, default='')
    website_url = models.URLField(max_length=300, blank=True, default='')

    # Editable generated content overrides (never fabricated; user-controlled)
    hero_headline = models.CharField(max_length=200, blank=True, default='')
    hero_subheadline = models.CharField(max_length=320, blank=True, default='')
    about_content = models.TextField(blank=True, default='')
    contact_heading = models.CharField(max_length=160, blank=True, default='')
    contact_note = models.TextField(blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self.generate_unique_slug(self.full_name or self.title or 'portfolio')
        super().save(*args, **kwargs)

    @classmethod
    def generate_unique_slug(cls, seed: str, exclude_pk=None) -> str:
        base = slugify(seed)[:90] or 'portfolio'
        base = re.sub(r'-+', '-', base).strip('-') or 'portfolio'
        candidate = base
        counter = 1
        qs = cls.objects.all()
        if exclude_pk:
            qs = qs.exclude(pk=exclude_pk)
        while qs.filter(slug=candidate).exists():
            suffix = secrets.token_hex(2) if counter > 5 else str(counter)
            candidate = f'{base[:84]}-{suffix}'
            counter += 1
        return candidate

    def completion_percentage(self) -> int:
        checks = [
            bool(self.full_name.strip()),
            bool(self.professional_title.strip()),
            bool(self.short_bio.strip() or self.career_objective.strip()),
            bool(
                self.programming_languages.strip()
                or self.frameworks.strip()
                or self.tools.strip()
                or self.technical_skills.strip()
                or self.soft_skills.strip()
            ),
            self.educations.exists(),
            self.projects.exists(),
        ]
        return int(round((sum(checks) / len(checks)) * 100))

    def __str__(self) -> str:
        return f'{self.title} ({self.slug})'


class Education(models.Model):
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='educations')
    institution = models.CharField(max_length=200)
    degree = models.CharField(max_length=160, blank=True, default='')
    department = models.CharField(max_length=160, blank=True, default='')
    graduation_year = models.CharField(max_length=40, blank=True, default='')
    academic_achievements = models.TextField(blank=True, default='')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']

    def __str__(self) -> str:
        return f'{self.degree} - {self.institution}'.strip(' -')


class Project(models.Model):
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='projects')
    name = models.CharField(max_length=180)
    description = models.TextField(blank=True, default='')
    technologies = models.CharField(max_length=320, blank=True, default='')
    github_url = models.URLField(max_length=300, blank=True, default='')
    live_demo_url = models.URLField(max_length=300, blank=True, default='')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']

    def __str__(self) -> str:
        return self.name


class Experience(models.Model):
    TYPE_INTERNSHIP = 'internship'
    TYPE_WORK = 'work'
    ENTRY_TYPE_CHOICES = [
        (TYPE_INTERNSHIP, 'Internship'),
        (TYPE_WORK, 'Work Experience'),
    ]

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='experiences')
    entry_type = models.CharField(max_length=20, choices=ENTRY_TYPE_CHOICES, default=TYPE_WORK)
    role = models.CharField(max_length=180)
    organization = models.CharField(max_length=180, blank=True, default='')
    duration = models.CharField(max_length=100, blank=True, default='')
    location = models.CharField(max_length=140, blank=True, default='')
    description = models.TextField(blank=True, default='')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']

    def __str__(self) -> str:
        return f'{self.role} at {self.organization}'.strip()


class Certification(models.Model):
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='certifications')
    name = models.CharField(max_length=200)
    issuer = models.CharField(max_length=160, blank=True, default='')
    year = models.CharField(max_length=40, blank=True, default='')
    credential_url = models.URLField(max_length=300, blank=True, default='')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']

    def __str__(self) -> str:
        return self.name


class Achievement(models.Model):
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='achievements')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    year = models.CharField(max_length=40, blank=True, default='')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']

    def __str__(self) -> str:
        return self.title
