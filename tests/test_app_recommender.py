import unittest

from support import ROOT
from app_recommender import assess, recommend, SEEDS

class AppTests(unittest.TestCase):
    def test_seed_candidates(self):
        self.assertIn('美团', SEEDS['CN'])
        self.assertIn('Papago', SEEDS['KR'])
        self.assertIn('T-money', SEEDS['KR'])
        self.assertIn('Bolt', SEEDS['TH'])
        self.assertIn('Suica', SEEDS['JP'])

    def test_korean_tourist_without_local_credentials(self):
        profile = dict(local_phone=False, local_card=False, local_id=False)
        rules = dict(local_phone=False, local_card=False, local_id=False)
        mapping = dict(title='地图候选', availability='verified', requirements=rules, priority='必备')
        taxi = dict(title='打车候选', availability='verified',
                    requirements={**rules, 'local_phone': True, 'local_card': True}, alternative='出租车站')
        pending = dict(title='通信候选', availability='pending', requirements={})
        inactive = dict(title='停止运营', availability='inactive', requirements={})
        results = recommend([inactive, pending, taxi, mapping], profile)
        self.assertEqual([r['level'] for r in results], ['必备', '使用有限制', '待核实'])
        self.assertIn('当地手机号', results[1]['reason'])
        self.assertEqual(results[1]['alternative'], '出租车站')

    def test_unknown_is_not_false(self):
        app = dict(availability='verified', requirements={'local_phone': True})
        self.assertEqual(assess(app, {})[0], '待核实')
