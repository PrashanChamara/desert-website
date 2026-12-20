import unittest
from pathlib import Path

import app as site


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()

    def test_discovery(self):
        page = self.client.get('/').get_data(as_text=True)
        self.assertIn('href="#main-content"', page)
        for centre in site.WEEKLY_TRAINING_SCHEDULE:
            self.assertIn(f'href="/?centre={centre["id"]}#weekly-schedule"', page)
        for post in site.get_blog_posts()[:3]:
            self.assertIn(f'href="/blog/{post["slug"]}"', page)

    def test_business_verification(self):
        proof = next(Path(site.app.root_path).glob('openai-business-profile-*.html'))
        with self.client.get('/' + proof.name) as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data, proof.read_bytes())

    def test_schedule_is_selected_before_scripts_load(self):
        for centre in site.WEEKLY_TRAINING_SCHEDULE:
            code = centre['id']
            with self.subTest(code=code):
                page = self.client.get('/', query_string={'centre': code}).get_data(as_text=True)
                panel = page.split(f'id="schedule-{code}"', 1)[1].split('>', 1)[0]
                self.assertNotIn('hidden', panel)
                self.assertEqual(page.count('aria-selected="true"'), 1)
