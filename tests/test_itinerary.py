import unittest
from datetime import date, timedelta
from decimal import Decimal

from support import sample
from validate_data import budget_totals, validate

class ItineraryTests(unittest.TestCase):
    def test_chengdu_relative_dates_and_budget(self):
        data = validate(sample())
        self.assertEqual(len(data['days']), 3)
        group, daily, total = budget_totals(data)
        self.assertEqual(total, Decimal(2820))
        self.assertEqual(group['住宿'], Decimal(1000))
        self.assertEqual(daily, [240, 490, 160])

    def test_bangkok_new_year_window_and_unconfirmed_event(self):
        data = sample()
        data['trip'].update(region='TH', destination='曼谷', stay='Bangkok City Rama 9 Hotel')
        data['days'].append(data['days'][-1].copy())
        for i, day in enumerate(data['days']):
            day['date'] = str(date(2026, 12, 31) + timedelta(days=i))
        data['events'] = [{'title':'跨年活动测试条目', 'status':'historical', 'text':'正式公告待查'}]
        validate(data)
        data['days'][0]['items'][0]['event'] = 0
        with self.assertRaisesRegex(ValueError, '官方已确认'):
            validate(data)
        data['days'][0]['items'][0].pop('event')
        data['days'][-1]['date'] = '2026-01-03'
        with self.assertRaisesRegex(ValueError, '连续'):
            validate(data)

    def test_tokyo_seasonal_forecast_is_not_fixed_event(self):
        data = sample()
        data['trip'].update(region='JP', destination='东京')
        data['events'] = [{'title':'樱花季观测', 'status':'seasonal', 'text':'日期待定'}]
        validate(data)
        data['days'][0]['items'][0]['event'] = 0
        with self.assertRaisesRegex(ValueError, '官方已确认'):
            validate(data)

    def test_overlapping_slot(self):
        data = sample()
        data['days'][0]['items'][1]['start'] = '14:15'
        with self.assertRaisesRegex(ValueError, '重叠'):
            validate(data)
