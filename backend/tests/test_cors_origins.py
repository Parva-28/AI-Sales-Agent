"""The Android and iOS apps can reach a deployment whose CORS_ORIGINS lists only its website."""
import unittest

import test_billing_campaign_safety  # noqa: F401  (must load before any app module)

from app.config import NATIVE_APP_ORIGINS, Settings


class CorsOriginTests(unittest.TestCase):
    def test_the_app_origins_are_always_allowed(self):
        origins = Settings(cors_origins="https://khoj.example").cors_origin_list
        self.assertEqual(origins[0], "https://khoj.example")
        for origin in NATIVE_APP_ORIGINS:
            self.assertIn(origin, origins)

    def test_listing_them_explicitly_does_not_duplicate_them(self):
        origins = Settings(cors_origins="https://localhost,capacitor://localhost").cors_origin_list
        self.assertEqual(sorted(origins), sorted(NATIVE_APP_ORIGINS))
