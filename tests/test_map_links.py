import unittest
from urllib.parse import parse_qs, unquote, urlsplit

from support import ROOT
from map_links import map_links, provider_for

class MapTests(unittest.TestCase):
    def test_chengdu_search_and_gcj02_route(self):
        start = dict(title='酒店', gcj02=[104.1, 30.1])
        end = dict(title='太古里', address='中纱帽街8号', city='成都', gcj02=[104.2, 30.2])
        links = map_links('CN', end, start, 'walking')
        url = urlsplit(links['地点搜索'])
        self.assertEqual(url.netloc, 'uri.amap.com')
        self.assertEqual(parse_qs(url.query)['city'], ['成都'])
        self.assertEqual(parse_qs(url.query)['keyword'], ['太古里'])
        self.assertEqual(parse_qs(urlsplit(links['路线入口']).query)['mode'], ['walk'])
        self.assertNotIn('路线入口', map_links('CN', end, {'title': '机场'}))

    def test_bangkok_and_tokyo_search_and_route(self):
        for region, city, name in [('TH','Bangkok','ศูนย์การค้า & Café'), ('JP','東京','上野公園')]:
            end = dict(title=name, local_name=name, city=city, google_place_id='place-id')
            links = map_links(region, end, {'title':'Hotel'}, 'transit')
            directions = urlsplit(links['路线入口'])
            self.assertEqual(directions.netloc, 'www.google.com')
            params = parse_qs(directions.query)
            self.assertEqual(params['api'], ['1'])
            self.assertEqual(params['destination'], [f'{name} {city}'])
            self.assertEqual(params['destination_place_id'], ['place-id'])

    def test_seoul_search_then_optional_verified_route(self):
        end = dict(title='景福宫', local_name='경복궁', city='서울')
        links = map_links('KR', end, {'title':'호텔'})
        self.assertIn('경복궁 서울', unquote(links['地点搜索']))
        self.assertNotIn('路线入口', links)
        end['route_url'] = 'https://map.naver.com/p/directions/test'
        self.assertEqual(map_links('KR', end, {'title':'호텔'})['路线入口'], end['route_url'])

    def test_international_region_boundaries(self):
        self.assertEqual(provider_for('hk'), 'google')
        self.assertEqual(provider_for('TW'), 'google')
        self.assertEqual(provider_for('ZA'), 'google')
