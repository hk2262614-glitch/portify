from django.contrib import admin

from .models import Achievement, Certification, Education, Experience, Portfolio, Project


class EducationInline(admin.TabularInline):
    model = Education
    extra = 0


class ProjectInline(admin.TabularInline):
    model = Project
    extra = 0


class ExperienceInline(admin.TabularInline):
    model = Experience
    extra = 0


class CertificationInline(admin.TabularInline):
    model = Certification
    extra = 0


class AchievementInline(admin.TabularInline):
    model = Achievement
    extra = 0


@admin.register(Portfolio)
class PortfolioAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'template_key', 'is_published', 'slug', 'updated_at')
    list_filter = ('template_key', 'is_published')
    search_fields = ('title', 'slug', 'full_name', 'owner__username')
    inlines = [EducationInline, ProjectInline, ExperienceInline, CertificationInline, AchievementInline]
