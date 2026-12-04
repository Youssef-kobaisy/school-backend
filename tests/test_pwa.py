import unittest

from fastapi.testclient import TestClient

import main


class ProgressiveWebAppTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def tearDown(self):
        self.client.close()

    def test_manifest_has_installable_icons(self):
        response = self.client.get("/manifest.webmanifest")

        self.assertEqual(response.status_code, 200)
        self.assertIn("application/manifest+json", response.headers["content-type"])
        manifest = response.json()
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["scope"], "/")
        self.assertEqual(
            {icon["sizes"] for icon in manifest["icons"]},
            {"192x192", "512x512"},
        )
        for icon in manifest["icons"]:
            self.assertEqual(self.client.get(icon["src"]).status_code, 200)

    def test_service_worker_is_available_at_root_scope(self):
        response = self.client.get("/service-worker.js")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["service-worker-allowed"], "/")
        self.assertIn('request.mode === "navigate"', response.text)

    def test_homepage_links_to_the_install_flow(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('href="/manifest.webmanifest"', response.text)
        self.assertIn('data-action="install-app"', response.text)
        self.assertNotIn("studentInitials", response.text)


if __name__ == "__main__":
    unittest.main()
