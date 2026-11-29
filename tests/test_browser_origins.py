"""Regression: local numeric-loopback uploads must retain strict CSRF boundaries."""
import unittest

from fravli.api import browser_origins


class BrowserOriginTests(unittest.TestCase):
    def test_local_aliases_keep_the_configured_scheme_and_port(self):
        expected = {'http://localhost:18730', 'http://127.0.0.1:18730'}
        for configured in expected:
            with self.subTest(configured=configured):
                self.assertEqual(browser_origins(configured), expected)
        self.assertEqual(browser_origins('https://localhost:18732'),
                         {'https://localhost:18732', 'https://127.0.0.1:18732'})

    def test_foreign_and_malformed_origins_are_not_local_aliases(self):
        allowed = browser_origins('http://localhost:18730')
        for foreign in (None, '', 'null', 'https://localhost:18730',
                        'http://127.0.0.1:18731', 'http://localhost.evil:18730',
                        'http://localhost:18730.evil', 'http://attacker.invalid',
                        'http://attacker@localhost:18730', 'http://127.0.0.2:18730'):
            with self.subTest(origin=foreign):
                self.assertNotIn(foreign, allowed)

    def test_hosted_deployment_remains_exact_origin_only(self):
        for configured in ('https://fravli.example', 'http://192.168.1.20:18730',
                           'https://localhost.example', 'http://attacker@localhost:18730'):
            with self.subTest(configured=configured):
                self.assertEqual(browser_origins(configured), {configured})
