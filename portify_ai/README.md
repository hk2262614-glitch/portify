# Portify AI

A modern, no-code SaaS portfolio website generator built with **Python, Django, MySQL, HTML5, CSS3, and JavaScript**.

Portify AI guides users through a structured 6-step questionnaire, lets them pick and customize responsive portfolio templates in real time, and generates a truthful personal portfolio site ready to **publish to a unique URL** or **export as a standalone static ZIP** (HTML, CSS, JavaScript, and profile assets).

---

## Key Features

- **Marketing Landing Page** — Hero, illustrative builder preview, 4 portfolio template previews, features, how-it-works, freemium pricing, FAQ accordion, and responsive navigation.
- **Secure Authentication** — Registration, login, POST-only logout, Django password hashing & validators, protected dashboard, and account settings.
- **6-Step Guided Questionnaire with Autosave** —
  1. Personal information (name, title, profile image upload, location, email, optional phone with opt-in privacy toggle, short biography)
  2. Education (multiple entries)
  3. Skills (languages, frameworks, tools, technical skills, soft skills)
  4. Projects (multiple entries with GitHub & live demo URLs)
  5. Experience (internships, work roles, certifications, achievements)
  6. Career information & social links (objective, preferred role, interests, contact preferences, privacy controls)
- **4 Portfolio Templates** —
  - *Minimal Professional* (Free)
  - *Modern Developer* (Free)
  - *Creative Designer* (Premium tier)
  - *Data Scientist / AI Engineer* (Premium tier)
- **Real-Time Generator & Live Preview** — Edit headlines, switch templates, change color themes, fonts, and layouts, reorder sections via drag-and-drop or buttons, and toggle Desktop / Mobile (390px) preview modes with instant sync and backend autosave.
- **Truthful Portfolio Generation** — Never fabricates qualifications, experience, metrics, or project details. Empty sections are automatically hidden.
- **Dashboard & Lifecycle Management** — Create, edit, preview, publish, unpublish, copy public link, export ZIP, and delete portfolios.
- **Static ZIP Export** — Bundles `index.html`, `assets/portfolio_templates.css`, `assets/portfolio.js`, your profile photo (`assets/profile.<ext>`), and `README.txt` for free hosting on Netlify Drop, GitHub Pages, Vercel, or Cloudflare Pages.
- **Freemium Architecture (No Fake Payments)** — Free plan includes 1 portfolio and 2 basic templates. Premium unlocks multiple portfolios, all 4 templates, custom hex colors, and custom domain metadata. Paid checkout remains disabled until a legitimate payment gateway is configured.
- **Security & Privacy Hardening** —
  - Secrets and database credentials read exclusively from environment variables / `.env`.
  - CSRF protection with `CSRF_COOKIE_HTTPONLY = True` and `<meta name="csrf-token">`.
  - Global `X_FRAME_OPTIONS = 'DENY'` (`SAMEORIGIN` scoped only to the private live-preview iframe).
  - Strict owner authorization (`owner=request.user`) on every private view & API endpoint (IDOR protection).
  - Profile image validation checking extension, MIME type, 2 MB limit, **and binary magic bytes** (JPEG/PNG/WebP), stored with random UUID filenames.
  - Safe URL validation (`http://` and `https://` only) blocking `javascript:` / `data:` URLs.
  - Public portfolio pages never expose owner usernames, account emails, or phone numbers unless explicitly opted in.

---

## Architecture Overview

```text
portify_ai/
├── manage.py
├── requirements.txt
├── .env.example
├── portify_ai/
│   ├── __init__.py          # PyMySQL shim for MySQLdb
│   ├── env.py               # Dependency-free .env loader
│   ├── settings.py          # Env-driven MySQL default + security hardening
│   └── urls.py              # Root routing + /p/<slug>/ public URLs
├── accounts/                # Auth, registration, settings, UserProfile (plan tier)
├── portfolios/
│   ├── constants.py         # Templates, themes, fonts, layouts, plan features
│   ├── validators.py        # Safe URL, hex color, domain, section order, image magic bytes
│   ├── models.py            # Portfolio, Education, Project, Experience, Certification, Achievement
│   ├── generator.py         # Single-source-of-truth non-fabricating context builder
│   ├── exporter.py          # In-memory HTML/CSS/JS + image ZIP exporter
│   ├── views.py             # Pages & JSON autosave/CRUD/upload/publish endpoints
│   └── tests.py             # End-to-end tests for auth, privacy, IDOR, uploads, export
├── static/
│   ├── css/app.css          # SaaS UI design system
│   ├── css/portfolio_templates.css  # 4 responsive portfolio templates
│   └── js/                  # app.js, questionnaire.js, editor.js
└── templates/               # Base, landing, pricing, auth, dashboard, wizard, editor, renderer
```

### Why Django Templates + JSON Views instead of DRF?
Server-rendered Django templates combined with CSRF-protected `JsonResponse` endpoints deliver real-time autosave, dynamic item CRUD, and instant live preview without adding Django REST Framework boilerplate or extra token-auth complexity.

### Publishing Architecture
- **Built-in dynamic hosting:** Clicking **Publish Live** makes the portfolio publicly accessible immediately at `/p/<slug>/`. Unpublishing immediately returns HTTP `404`.
- **External static hosting & custom domains:** Export the ZIP bundle and deploy directly to Netlify, GitHub Pages, Vercel, or Cloudflare Pages for CDN performance and custom DNS routing.

---

## Local Setup (MySQL)

### 1. Create a virtual environment & install dependencies

```powershell
cd portify_ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Create the MySQL database and user

```sql
CREATE DATABASE portify_ai_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'portify_user'@'localhost' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON portify_ai_db.* TO 'portify_user'@'localhost';
FLUSH PRIVILEGES;
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and update your secret key and MySQL credentials:

```powershell
Copy-Item .env.example .env
```

Generate a strong Django secret key:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### 4. Run migrations and start the server

```powershell
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

### Optional: Running tests without a local MySQL instance

MySQL is the default database engine. For isolated automated testing when MySQL is unavailable, set `DB_ENGINE=sqlite` temporarily:

```powershell
$env:DB_ENGINE="sqlite"
$env:DJANGO_DEBUG="True"
python manage.py test
```
