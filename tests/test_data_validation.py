import unittest

from support import sample
from helpers import https_url
from validate_data import validate

class ValidationTests(unittest.TestCase):
    def test_links_only_https_without_credentials(self):
        for url in ['javascript:alert(1)', 'https://good.example@evil.example', 'https://ok.example\\@bad.example',
                    '//example.com', 'https://x.invalid:abc']:
            with self.subTest(url=url):
                self.assertFalse(https_url(url))
        self.assertTrue(https_url('https://example.org/path?q=ok'))

    def test_unknown_place_source_and_bad_app(self):
        for key, value, field in [('place','missing','place'), ('sources',['missing'],'sources'),
                                  ('links',{'官网':'data:text/html,bad'},'links')]:
            data = sample()
            data['apps'][0][key] = value
            with self.assertRaisesRegex(ValueError, field):
                validate(data)

    def test_verified_price_requires_source(self):
        data = sample()
        data['budget']['items'][0]['status'] = 'verified'
        with self.assertRaisesRegex(ValueError, 'sources'):
            validate(data)

    def test_reject_wrong_party_and_duplicate_packing_id(self):
        data = sample()
        data['trip']['travelers'] = True
        with self.assertRaisesRegex(ValueError, 'travelers'):
            validate(data)
        data = sample()
        data['packing'].append(data['packing'][0])
        with self.assertRaisesRegex(ValueError, '重复'):
            validate(data)
