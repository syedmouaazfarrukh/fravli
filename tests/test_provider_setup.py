"""Credential preservation and metadata-only provider connection contracts."""
import importlib.util
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
from fravli.provider_check import check_gemini

spec = importlib.util.spec_from_file_location('connect_gemini', Path(__file__).resolve().parents[1] / 'scripts/connect_gemini.py')
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
KEY = 'synthetic_test_key_not_a_real_key_1234'


class KeyStorageTests(unittest.TestCase):
    def test_noninteractive_and_echo_fallback_refuse_to_save(self):
        output = io.StringIO()
        with patch.object(setup.sys, 'argv', ['connect_gemini.py']), patch.object(setup, 'save_key') as save, redirect_stdout(output):
            with patch.object(setup.sys.stdin, 'isatty', return_value=False):
                self.assertEqual(setup.main(), 2)
            with patch.object(setup.sys.stdin, 'isatty', return_value=True), patch.object(setup.getpass, 'getpass', side_effect=setup.getpass.GetPassWarning(KEY)):
                self.assertEqual(setup.main(), 1)
            save.assert_not_called()
        self.assertNotIn(KEY, output.getvalue())

    def test_atomic_private_update_preserves_other_settings_and_removes_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env'
            path.write_text('# private\nGEMINI_API_KEY=old\nexport GEMINI_API_KEY=duplicate\nENABLE_LIVE_AI=false\nOTHER=unchanged\n')
            setup.save_key(path, KEY)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.read_text(), f'# private\nGEMINI_API_KEY={KEY}\nENABLE_LIVE_AI=false\nOTHER=unchanged\n')
            self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_invalid_keys_and_symlinks_cannot_change_configuration(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env'
            path.write_text('OTHER=unchanged')
            for key in ['bad\nENABLE_LIVE_AI=true', '$' * 30, 'short']:
                with self.assertRaises(ValueError):
                    setup.save_key(path, key)
                self.assertEqual(path.read_text(), 'OTHER=unchanged')
            link = Path(folder) / 'link'
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                setup.save_key(link, KEY)
            self.assertEqual(path.read_text(), 'OTHER=unchanged')


class ProviderCheckTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'GEMINI_API_KEY': KEY, 'GEMINI_MODEL': 'gemini-3.8-flash'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_missing_key_or_invalid_model_never_connects(self):
        with patch('fravli.provider_check.httpx.Client') as client:
            for overrides, status in [({'GEMINI_API_KEY': ''}, 'missing_key'), *[({'GEMINI_MODEL': model}, 'invalid_model') for model in ['../other', '.', '..']]]:
                with patch.dict(os.environ, overrides):
                    self.assertEqual(check_gemini()['status'], status)
            client.assert_not_called()

    def test_only_metadata_get_and_no_redirects(self):
        with patch('fravli.provider_check.httpx.Client') as client:
            connection = client.return_value.__enter__.return_value
            connection.get.return_value = httpx.Response(200, json={'supportedGenerationMethods': ['generateContent']})
            self.assertEqual(check_gemini()['status'], 'metadata_ok')
            client.assert_called_once_with(timeout=20, trust_env=False, follow_redirects=False)
            connection.get.assert_called_once_with('https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash', headers={'x-goog-api-key': KEY})
            connection.post.assert_not_called()

    def test_provider_errors_and_malformed_responses_never_disclose_bodies_or_keys(self):
        with patch('fravli.provider_check.httpx.Client') as client:
            get = client.return_value.__enter__.return_value.get
            malformed = [None, 'generateContent', {'generateContent': True}]
            for response in [httpx.Response(403, text=KEY), httpx.Response(302, headers={'location': 'https://untrusted.invalid'}), httpx.Response(200, text=KEY), httpx.Response(200, json=[]), *[httpx.Response(200, json={'supportedGenerationMethods': methods}) for methods in malformed]]:
                get.return_value = response
                result = check_gemini()
                self.assertNotEqual(result['status'], 'metadata_ok')
                self.assertNotIn(KEY, json.dumps(result))
            get.side_effect = httpx.ConnectError(KEY)
            self.assertEqual(check_gemini()['status'], 'check_failed')
            self.assertNotIn(KEY, json.dumps(check_gemini()))
