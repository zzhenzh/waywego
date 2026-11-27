from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from support import ROOT, sample
from generate import CHAPTERS, render

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids, self.anchors, self.chapters, self.images = [], [], [], []
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'a':
            self.anchors.append(attrs['href'])
        if tag == 'section':
            self.chapters.append(attrs['id'])
        if tag == 'img':
            self.images.append(attrs['src'])

class RenderTests(unittest.TestCase):
    def test_single_file_images_anchors_and_unique_ids(self):
        html = render(sample(), ROOT / 'examples/chengdu-cover.jpg')
        page = Page(html)
        self.assertEqual(page.chapters, [key for key, _, _ in CHAPTERS])
        self.assertEqual(len(page.chapters), 9)
        self.assertEqual(len(page.ids), len(set(page.ids)))
        self.assertTrue(all(anchor[1:] in page.ids for anchor in page.anchors if anchor.startswith('#')))
        self.assertTrue(all(image.startswith('data:image/') for image in page.images))
        self.assertEqual(len(page.images), 1)
        self.assertNotIn('href="#cover"', html.split('<nav id="toc"')[1].split('</nav>')[0])

    def test_escape_external_content_and_pending_status(self):
        data = sample()
        data['trip']['destination'] = '</title><script>alert(1)</script>'
        data['budget']['items'][0].update(status='pending', amount=None)
        html = render(data)
        self.assertNotIn('<script>alert(1)', html)
        self.assertIn('&lt;/title&gt;', html)
        self.assertNotIn('id="budget"', html)
        self.assertIn('原创旅行线稿', html)

    def test_stay_dates_cost_and_official_link_placement(self):
        data = sample()
        data['hotels'][1].update(check_in='2026-12-31', check_out='2027-01-03')
        data['days'][1]['items'][0].update(price='50 元 / 人', price_status='estimate')
        html = render(data)
        hotels = html.split('id="hotels"')[1].split('</section>')[0]
        self.assertIn('2026-12-31 入住 · 2027-01-03 退房 · 3 晚', hotels)
        self.assertRegex(hotels, r'class="address ink-links".*?导航 ↗</a><a[^>]*ihg\.com[^>]*>酒店官网 ↗</a>')
        itinerary = html.split('id="itinerary"')[1].split('</section>')[0]
        self.assertIn('ink-highlight--price">50 元 / 人</mark> · 规划估算', itinerary)
        self.assertNotIn('交通：</strong>', itinerary)
        self.assertIn('当地常用 App', html.split('id="preparation"')[1].split('</section>')[0])

    def test_cover_license_and_semantic_prose(self):
        data = sample()
        data['preparation'][0].update(
            text='护照建议有效期不少于 6 个月，购票预算 500 元。其余数字 2026 保留原样。',
            highlights=[
                {'phrase': '不少于 6 个月', 'kind': 'important'},
                {'phrase': '500 元', 'kind': 'price'},
            ],
        )
        data['preparation'][0].pop('tag', None)
        html = render(data, ROOT / 'examples/chengdu-cover.jpg')
        self.assertIn('护照建议有效期<mark class="ink-highlight ink-highlight--important">不少于 6 个月</mark>', html)
        self.assertIn('ink-highlight--price">500 元</mark>', html)
        self.assertIn('其余数字 2026 保留原样。', html)
        self.assertRegex(html, r'<p class="theme">[^<]+</p>')
        self.assertIn('alt="成都安顺廊桥夜景', html)
        self.assertRegex(html, r'<figcaption class="credit"><a href="https://commons.wikimedia.org/')
        data['preparation'][0]['highlights'][0]['phrase'] = '并不存在'
        with self.assertRaisesRegex(ValueError, '高亮短语'):
            render(data)

    def test_app_card_only_displays_eligible_app_links(self):
        data = sample()
        data['apps'][1]['requirements']['local_phone'] = True
        data['profile'] = {'local_phone': False}
        app_card = render(data).split('<article class="entry app-card">')[1].split('</article>')[0]
        self.assertIn('href="https://www.amap.com/"', app_card)
        self.assertIn('支付宝</a>', app_card)
        self.assertNotIn('微信支付', app_card)
        self.assertNotIn('滴滴出行', app_card)
        self.assertNotIn('备选', app_card)
        self.assertNotIn('↗', app_card)

    def test_transport_is_rendered_only_on_the_assigned_day(self):
        data = sample()
        data['transport'] = [{'day': 1, 'title': '旧版接驳', 'place': 'li', 'from': 'gulou',
                              'text': '保留独立条目中的接驳说明。'}]
        html = render(data)
        preparation = html.split('id="preparation"')[1].split('</section>')[0]
        itinerary = html.split('id="itinerary"')[1].split('</section>')[0]
        self.assertIn('当地常用 App', preparation)
        self.assertNotIn('接驳说明', preparation)
        self.assertEqual(itinerary.count('保留独立条目中的接驳说明。'), 1)
        self.assertIn('接驳说明', itinerary.split('id="day-2"')[0])
        self.assertIn('抵达枢纽 → 酒店', itinerary.split('id="day-2"')[0])
        self.assertIn('酒店 → 实际返程枢纽', itinerary.split('id="day-3"')[1])
        data['transport'][0]['day'] = 2
        with self.assertRaisesRegex(ValueError, '移入对应节点'):
            render(data)

    def test_pending_place_gets_only_name_based_search(self):
        data = sample()
        data['trip']['region'] = 'KR'
        data['places']['wu'] = {'title': '光化门广场', 'local_name': '광화문광장', 'city': '서울',
                                'address': '待核地址', 'status': 'pending'}
        html = render(data)
        self.assertIn('地点信息待核实', html)
        self.assertIn('https://map.naver.com/p/search/%EA%B4%91%ED%99%94%EB%AC%B8%EA%B4%91%EC%9E%A5%20%EC%84%9C%EC%9A%B8', html)

    def test_inline_photo_requires_credit(self):
        data = sample()
        photo = ROOT / 'examples/chengdu-cover.jpg'
        with self.assertRaisesRegex(ValueError, 'photo_credit'):
            render(data, photos={'photo':photo})
        data['places']['photo']['photo_credit'] = 'Travel Coffee Book / CC0'
        html = render(data, photos={'photo':photo})
        self.assertIn('<figure class="entry-photo">', html)
        self.assertEqual(len(Page(html).images), 1)

    def test_cli_no_accidental_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'guide.html'
            command = [sys.executable, str(ROOT / 'scripts/generate.py'), str(ROOT / 'examples/chengdu.json'), str(target)]
            subprocess.run(command, check=True, capture_output=True)
            actual = target.read_text(encoding='utf-8')
            # The footer selects a different blessing on each render.
            def without_blessing(html):
                return re.sub(r'<p class="hand blessing" lang="en">.*?</p>', '', html)
            self.assertEqual(without_blessing(actual), without_blessing(render(sample())))
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            subprocess.run(command + ['--overwrite'], check=True, capture_output=True)
