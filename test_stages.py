"""No network access or real credentials required."""
import os
from unittest import TestCase
from unittest.mock import patch

with patch.dict(os.environ, {"DATABASE_URL": "sqlite://"}, clear=True):
    from backend.storage import database_url


class TestStage(TestCase):
    def test_storage_isolation(self):
        with patch.dict(os.environ, {"DATABASE_URL": "prod"}, clear=True):
            for stage in ("preview", "development"):
                os.environ["VERCEL_ENV"] = stage
                for value in ("", "prod"):
                    os.environ["ISOLATED_DATABASE_URL"] = value
                    with self.assertRaisesRegex(RuntimeError, "separate"):
                        database_url()
                os.environ["ISOLATED_DATABASE_URL"] = "test"
                self.assertEqual(database_url(), "test")
            os.environ["VERCEL_ENV"] = "production"
            self.assertEqual(database_url(), "prod")
