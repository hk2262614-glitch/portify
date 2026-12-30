"""Registry of templates, themes, fonts, layouts, and plan rules for Portify AI."""

DEFAULT_SECTION_ORDER = [
    'about',
    'skills',
    'projects',
    'experience',
    'education',
    'certifications',
    'achievements',
    'contact',
]

SECTION_LABELS = {
    'about': 'About & Objective',
    'skills': 'Skills & Stack',
    'projects': 'Featured Projects',
    'experience': 'Experience',
    'education': 'Education',
    'certifications': 'Certifications',
    'achievements': 'Achievements',
    'contact': 'Contact',
}

TEMPLATES = [
    {
        'key': 'minimal',
        'name': 'Minimal Professional',
        'tagline': 'Clean editorial hierarchy for consultants, analysts, and graduates.',
        'tier': 'free',
        'is_premium': False,
        'accent': '#2563eb',
        'surface': '#ffffff',
        'ink': '#0f172a',
        'badge': 'Free',
    },
    {
        'key': 'developer',
        'name': 'Modern Developer',
        'tagline': 'Crisp dark-navy engineering aesthetic with monospace accents and project cards.',
        'tier': 'free',
        'is_premium': False,
        'accent': '#6366f1',
        'surface': '#0b1120',
        'ink': '#f8fafc',
        'badge': 'Free',
    },
    {
        'key': 'designer',
        'name': 'Creative Designer',
        'tagline': 'Expressive studio layout with bold typography and generous gallery framing.',
        'tier': 'premium',
        'is_premium': True,
        'accent': '#9333ea',
        'surface': '#faf7ff',
        'ink': '#1e1b4b',
        'badge': 'Premium',
    },
    {
        'key': 'ai_engineer',
        'name': 'Data Scientist / AI Engineer',
        'tagline': 'Technical research layout highlighting models, pipelines, and metrics.',
        'tier': 'premium',
        'is_premium': True,
        'accent': '#0284c7',
        'surface': '#061325',
        'ink': '#e0f2fe',
        'badge': 'Premium',
    },
]

TEMPLATE_MAP = {t['key']: t for t in TEMPLATES}
TEMPLATE_CHOICES = [(t['key'], t['name']) for t in TEMPLATES]

COLOR_THEMES = {
    'indigo': {'label': 'Royal Indigo', 'primary': '#4f46e5', 'secondary': '#2563eb', 'soft': '#eef2ff'},
    'ocean': {'label': 'Ocean Blue', 'primary': '#0284c7', 'secondary': '#06b6d4', 'soft': '#e0f2fe'},
    'violet': {'label': 'Electric Violet', 'primary': '#7c3aed', 'secondary': '#3b82f6', 'soft': '#f5f3ff'},
    'emerald': {'label': 'Slate Emerald', 'primary': '#059669', 'secondary': '#0d9488', 'soft': '#ecfdf5'},
    'graphite': {'label': 'Graphite Mono', 'primary': '#334155', 'secondary': '#475569', 'soft': '#f1f5f9'},
}
COLOR_THEME_CHOICES = [(k, v['label']) for k, v in COLOR_THEMES.items()]

FONT_CHOICES_DICT = {
    'inter': {
        'label': 'Inter (Modern Sans)',
        'heading': "'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif",
        'body': "'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif",
    },
    'space': {
        'label': 'Space Grotesk (Tech)',
        'heading': "'Space Grotesk', 'Segoe UI', system-ui, sans-serif",
        'body': "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
    'serif': {
        'label': 'Playfair & Source Sans (Editorial)',
        'heading': "'Playfair Display', Georgia, Cambria, serif",
        'body': "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
    'mono': {
        'label': 'JetBrains Mono (Developer)',
        'heading': "'JetBrains Mono', ui-monospace, SFMono-Regular, Consolas, monospace",
        'body': "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
}
FONT_CHOICES = [(k, v['label']) for k, v in FONT_CHOICES_DICT.items()]

LAYOUT_CHOICES_DICT = {
    'standard': {'label': 'Centered Flow', 'description': 'Balanced vertical sections with generous whitespace.'},
    'split': {'label': 'Split Hero & Grid', 'description': 'Two-column hero with structured card grids below.'},
    'compact': {'label': 'Executive Compact', 'description': 'Tighter spacing ideal for resume-style scanning.'},
}
LAYOUT_CHOICES = [(k, v['label']) for k, v in LAYOUT_CHOICES_DICT.items()]

QUESTIONNAIRE_STEPS = [
    {'num': 1, 'key': 'personal', 'title': 'Personal Info', 'subtitle': 'Your name, headline, photo, and contact basics'},
    {'num': 2, 'key': 'education', 'title': 'Education', 'subtitle': 'Degrees, institutions, and academic honors'},
    {'num': 3, 'key': 'skills', 'title': 'Skills', 'subtitle': 'Languages, frameworks, tools, and soft skills'},
    {'num': 4, 'key': 'projects', 'title': 'Projects', 'subtitle': 'Showcase the work you are proud of'},
    {'num': 5, 'key': 'experience', 'title': 'Experience', 'subtitle': 'Internships, roles, certifications, and achievements'},
    {'num': 6, 'key': 'career', 'title': 'Career & Links', 'subtitle': 'Career goals, interests, and privacy preferences'},
]

FREE_FEATURES = [
    '1 active portfolio',
    '2 free templates (Minimal Professional & Modern Developer)',
    '6-step guided questionnaire with autosave',
    'Real-time desktop & mobile live preview',
    'Standard HTML / CSS / JS ZIP export',
    'Unique public URL publishing (/p/your-slug/)',
]

PREMIUM_FEATURES = [
    'Multiple portfolios for different roles',
    'All 4 templates including Creative Designer & Data Scientist / AI',
    'Custom accent hex color picker',
    'Custom domain configuration (requires DNS setup)',
    'Advanced layout & section ordering controls',
    'Priority export presets',
]
