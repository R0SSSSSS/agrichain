import os
from unittest import TestCase
from unittest.mock import patch
from storage import options

class ServerStorage(TestCase):
    def test_secret_header(self):
        with patch.dict(os.environ,{'SUPABASE_URL':'https://example.invalid','SUPABASE_SECRET_KEY':'sb_secret_example'}, clear=True):
            url, headers = options()
            self.assertEqual(headers,{'apikey':'sb_secret_example'})
            self.assertTrue(url.endswith('/etabo-images/'))

    def test_legacy_header(self):
        with patch.dict(os.environ,{'SUPABASE_URL':'https://example.invalid','SUPABASE_SERVICE_ROLE_KEY':'test.legacy.value'}, clear=True):
            url, headers = options()
            self.assertEqual(headers['Authorization'],'Bearer test.legacy.value')
