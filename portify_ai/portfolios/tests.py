import io
import json
import shutil
import tempfile
import zipfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import UserProfile
from portfolios.models import Achievement, Certification, Education, Experience, Portfolio, Project

VALID_PNG_BYTES = (
    b'\x89PNG\r\n\x1a\n'
    b'\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde'
    b'\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0'
    b'\x00\x00\x00\x00IEND\xaeB`\x82'
)


class PortifyAITestCase(TestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.client = Client()

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def _create_user(self, username='alice', email='alice@example.com', password='StrongPassword!23', plan='free'):
        user = User.objects.create_user(username=username, email=email, password=password, first_name='Alice Example')
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.plan = plan
        profile.save()
        return user

    def _post_json(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type='application/json')

    def test_landing_and_pricing_pages_render(self):
        res = self.client.get(reverse('landing'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Your Professional Portfolio,')
        self.assertContains(res, 'Minimal Professional')
        self.assertContains(res, 'Modern Developer')
        self.assertContains(res, 'Creative Designer')
        self.assertContains(res, 'Data Scientist / AI Engineer')

        pricing = self.client.get(reverse('pricing'))
        self.assertEqual(pricing.status_code, 200)
        self.assertContains(pricing, 'No fake billing')

    def test_registration_login_logout_and_protected_dashboard(self):
        # Dashboard requires auth
        resp = self.client.get(reverse('portfolios:dashboard'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login/', resp['Location'])

        # Register new user
        reg = self.client.post(reverse('accounts:register'), {
            'username': 'newuser',
            'first_name': 'Sam Taylor',
            'email': 'sam@example.com',
            'password1': 'ComplexPass#2026',
            'password2': 'ComplexPass#2026',
        })
        self.assertRedirects(reg, reverse('portfolios:dashboard'))
        user = User.objects.get(username='newuser')
        self.assertTrue(user.check_password('ComplexPass#2026'))
        self.assertEqual(user.profile.plan, UserProfile.PLAN_FREE)

        # Logout requires POST
        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)
        out = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(out, reverse('landing'))

        # Login again
        login = self.client.post(reverse('accounts:login'), {
            'username': 'newuser',
            'password': 'ComplexPass#2026',
        })
        self.assertRedirects(login, reverse('portfolios:dashboard'))

    def test_freemium_limits_and_premium_template_gate(self):
        user = self._create_user(plan='free')
        self.client.force_login(user)

        # Free user trying to create with premium template gets downgraded to minimal
        self.client.post(reverse('portfolios:create'), {'title': 'First Portfolio', 'template_key': 'designer'})
        self.assertEqual(user.portfolios.count(), 1)
        p = user.portfolios.first()
        self.assertEqual(p.template_key, 'minimal')

        # Free user cannot create a second portfolio
        resp = self.client.post(reverse('portfolios:create'), {'title': 'Second Portfolio', 'template_key': 'minimal'})
        self.assertRedirects(resp, reverse('portfolios:dashboard'))
        self.assertEqual(user.portfolios.count(), 1)

        # Free user cannot switch to premium template or custom hex via API
        bad_tpl = self._post_json(reverse('portfolios:api_autosave', kwargs={'pk': p.pk}), {'template_key': 'ai_engineer'})
        self.assertEqual(bad_tpl.status_code, 400)

        bad_hex = self._post_json(reverse('portfolios:api_autosave', kwargs={'pk': p.pk}), {'custom_accent_color': '#123456'})
        self.assertEqual(bad_hex.status_code, 400)

        # Premium user can create multiple portfolios and use premium templates + custom hex
        user.profile.plan = UserProfile.PLAN_PREMIUM
        user.profile.save()
        self.client.post(reverse('portfolios:create'), {'title': 'AI Portfolio', 'template_key': 'ai_engineer'})
        self.assertEqual(user.portfolios.count(), 2)
        p2 = user.portfolios.get(title='AI Portfolio')
        self.assertEqual(p2.template_key, 'ai_engineer')

    def test_ownership_protection_blocks_other_users(self):
        alice = self._create_user('alice', 'alice@example.com')
        bob = self._create_user('bob', 'bob@example.com')
        portfolio = Portfolio.objects.create(owner=alice, title='Alice Private')

        self.client.force_login(bob)
        self.assertEqual(self.client.get(reverse('portfolios:questionnaire', kwargs={'pk': portfolio.pk})).status_code, 404)
        self.assertEqual(self.client.get(reverse('portfolios:editor', kwargs={'pk': portfolio.pk})).status_code, 404)
        self.assertEqual(self.client.get(reverse('portfolios:preview', kwargs={'pk': portfolio.pk})).status_code, 404)
        self.assertEqual(self.client.get(reverse('portfolios:export', kwargs={'pk': portfolio.pk})).status_code, 404)
        self.assertEqual(
            self._post_json(reverse('portfolios:api_autosave', kwargs={'pk': portfolio.pk}), {'full_name': 'Hacked'}).status_code,
            404,
        )
        self.assertEqual(self.client.post(reverse('portfolios:delete', kwargs={'pk': portfolio.pk})).status_code, 404)
        self.assertTrue(Portfolio.objects.filter(pk=portfolio.pk).exists())

    def test_questionnaire_autosave_validation_and_items_crud(self):
        user = self._create_user()
        self.client.force_login(user)
        portfolio = Portfolio.objects.create(owner=user, title='Dev Portfolio')

        # Reject javascript: URL XSS attempt
        bad_url = self._post_json(
            reverse('portfolios:api_autosave', kwargs={'pk': portfolio.pk}),
            {'github_url': 'javascript:alert(1)'},
        )
        self.assertEqual(bad_url.status_code, 400)

        # Valid autosave
        ok = self._post_json(
            reverse('portfolios:api_autosave', kwargs={'pk': portfolio.pk}),
            {
                'full_name': 'Alice Example',
                'professional_title': 'Python Developer',
                'location': 'Chennai',
                'contact_email': 'alice.public@example.com',
                'phone': '+91 90000 00000',
                'short_bio': 'Building reliable Django web applications.',
                'programming_languages': 'Python, JavaScript, SQL',
                'frameworks': 'Django',
                'github_url': 'https://github.com/alice-example',
                'section_order': ['projects', 'skills', 'about', 'contact'],
            },
        )
        self.assertEqual(ok.status_code, 200)
        portfolio.refresh_from_db()
        self.assertEqual(portfolio.full_name, 'Alice Example')
        self.assertFalse(portfolio.show_phone_publicly)  # Private by default

        # Add repeatable items
        edu_res = self._post_json(
            reverse('portfolios:api_save_item', kwargs={'pk': portfolio.pk, 'item_type': 'education'}),
            {'institution': 'Example University', 'degree': 'B.Tech', 'department': 'CSE', 'graduation_year': '2026'},
        )
        self.assertEqual(edu_res.status_code, 200)
        self.assertEqual(portfolio.educations.count(), 1)

        proj_res = self._post_json(
            reverse('portfolios:api_save_item', kwargs={'pk': portfolio.pk, 'item_type': 'project'}),
            {
                'name': 'Task API',
                'description': 'RESTful task tracker.',
                'technologies': 'Django, MySQL',
                'github_url': 'https://github.com/alice-example/task-api',
                'live_demo_url': 'https://task-api.example.com',
            },
        )
        self.assertEqual(proj_res.status_code, 200)
        proj_id = proj_res.json()['item']['id']
        self.assertEqual(portfolio.projects.count(), 1)

        # Reject invalid URL in project
        bad_proj = self._post_json(
            reverse('portfolios:api_save_item', kwargs={'pk': portfolio.pk, 'item_type': 'project'}),
            {'name': 'Bad', 'live_demo_url': 'data:text/html,<script>alert(1)</script>'},
        )
        self.assertEqual(bad_proj.status_code, 400)

        # Delete project
        del_res = self.client.post(
            reverse('portfolios:api_delete_item', kwargs={'pk': portfolio.pk, 'item_type': 'project', 'item_id': proj_id})
        )
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(portfolio.projects.count(), 0)

    def test_profile_image_upload_validation(self):
        user = self._create_user()
        self.client.force_login(user)
        portfolio = Portfolio.objects.create(owner=user, title='Photo Test')

        with override_settings(MEDIA_ROOT=self.temp_media):
            # Reject disguised SVG/text file
            fake_img = SimpleUploadedFile('evil.png', b'<svg><script>alert(1)</script></svg>', content_type='image/png')
            res_bad = self.client.post(
                reverse('portfolios:api_upload_avatar', kwargs={'pk': portfolio.pk}),
                {'profile_image': fake_img},
            )
            self.assertEqual(res_bad.status_code, 400)

            # Accept genuine PNG
            real_img = SimpleUploadedFile('me.png', VALID_PNG_BYTES, content_type='image/png')
            res_ok = self.client.post(
                reverse('portfolios:api_upload_avatar', kwargs={'pk': portfolio.pk}),
                {'profile_image': real_img},
            )
            self.assertEqual(res_ok.status_code, 200)
            portfolio.refresh_from_db()
            self.assertTrue(bool(portfolio.profile_image))

    def test_publish_privacy_non_fabrication_and_zip_export(self):
        user = self._create_user(username='secret_username_xyz', email='private_account@example.com')
        self.client.force_login(user)
        portfolio = Portfolio.objects.create(
            owner=user,
            title='Public Test',
            full_name='Jordan Lee',
            professional_title='Data Analyst',
            contact_email='jordan.public@example.com',
            phone='+1 555 0199',
            show_email_publicly=True,
            show_phone_publicly=False,
            short_bio='Analyzing datasets cleanly.',
        )
        Project.objects.create(portfolio=portfolio, name='Sales Dashboard', description='Interactive analytics.', technologies='Python, SQL')
        # Leave Experience, Certifications, Achievements, Education intentionally empty!

        # Unpublished portfolio returns 404
        public_url = reverse('public_portfolio', kwargs={'slug': portfolio.slug})
        self.assertEqual(self.client.get(public_url).status_code, 404)

        # Publish portfolio
        pub = self.client.post(reverse('portfolios:toggle_publish', kwargs={'pk': portfolio.pk}), {'next': 'dashboard'})
        self.assertRedirects(pub, reverse('portfolios:dashboard'))
        portfolio.refresh_from_db()
        self.assertTrue(portfolio.is_published)

        # Public page renders real data and hides private data & empty sections
        live = self.client.get(public_url)
        self.assertEqual(live.status_code, 200)
        self.assertContains(live, 'Jordan Lee')
        self.assertContains(live, 'Sales Dashboard')
        self.assertContains(live, 'jordan.public@example.com')
        self.assertNotContains(live, '+1 555 0199')
        self.assertNotContains(live, 'secret_username_xyz')
        self.assertNotContains(live, 'private_account@example.com')
        self.assertNotContains(live, 'id="sec-experience"')
        self.assertNotContains(live, 'id="sec-certifications"')
        self.assertNotContains(live, 'id="sec-education"')

        # Preview allows same-origin framing while global X_FRAME_OPTIONS is DENY
        prev = self.client.get(reverse('portfolios:preview', kwargs={'pk': portfolio.pk}))
        self.assertEqual(prev.status_code, 200)
        self.assertEqual(prev['X-Frame-Options'], 'SAMEORIGIN')
        self.assertEqual(live['X-Frame-Options'], 'DENY')

        # Export ZIP contains index.html, CSS, JS, README and respects privacy
        with override_settings(MEDIA_ROOT=self.temp_media):
            real_img = SimpleUploadedFile('avatar.png', VALID_PNG_BYTES, content_type='image/png')
            self.client.post(reverse('portfolios:api_upload_avatar', kwargs={'pk': portfolio.pk}), {'profile_image': real_img})

            exp = self.client.get(reverse('portfolios:export', kwargs={'pk': portfolio.pk}))
            self.assertEqual(exp.status_code, 200)
            self.assertEqual(exp['Content-Type'], 'application/zip')
            raw_zip = b''.join(exp.streaming_content)
            with zipfile.ZipFile(io.BytesIO(raw_zip), 'r') as zf:
                names = set(zf.namelist())
                self.assertIn('index.html', names)
                self.assertIn('assets/portfolio_templates.css', names)
                self.assertIn('assets/portfolio.js', names)
                self.assertIn('assets/profile.png', names)
                self.assertIn('README.txt', names)
                html = zf.read('index.html').decode('utf-8')
                self.assertIn('Jordan Lee', html)
                self.assertIn('assets/profile.png', html)
                self.assertNotIn('+1 555 0199', html)
                self.assertNotIn('secret_username_xyz', html)

        # Unpublish returns 404 again
        self.client.post(reverse('portfolios:toggle_publish', kwargs={'pk': portfolio.pk}))
        self.assertEqual(self.client.get(public_url).status_code, 404)
