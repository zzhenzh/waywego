"""Validate the guide data contract before rendering."""
import argparse
from datetime import date, timedelta
from decimal import Decimal
import math
import re

from helpers import https_url, read_json

EVENT_STATUS = {
    'confirmed': '官方已确认', 'historical': '往年举办 · 本届待公布',
    'seasonal': '季节性预测', 'cancelled': '已取消或结束', 'pending': '待核实',
}
PRICE_STATUS = {
    'verified': '已核实实际价格', 'reference': '公开参考价',
    'estimate': '规划估算', 'pending': '待确认',
}
MODES = {'transit': '公共交通', 'walking': '步行', 'driving': '驾车'}
HIGHLIGHT_KINDS = ('primary', 'important', 'price')
CARD_GROUPS = ('preparation', 'hotels', 'attractions', 'events', 'food', 'shopping', 'transport', 'notes')

def transport_targets(days, routes):
    """Resolve older standalone transport entries to unique itinerary nodes."""
    for index, route in enumerate(routes):
        field = f'transport[{index}]'
        day_number = route.get('day')
        if 'day' in route:
            require(type(day_number) is int and 1 <= day_number <= len(days),
                    field + '.day', '需要有效的行程序号')
        matches = [
            (i, j) for i, day in enumerate(days, 1) if day_number is None or day_number == i
            for j, node in enumerate(day['items'])
            if route.get('place') and node.get('place') == route['place']
            and (not route.get('from') or node.get('from') == route['from'])
        ]
        require(len(matches) == 1, field, '交通须归入唯一的每日行程节点，请将路线移入对应节点的 transport_text')
        yield matches[0], route
ID = re.compile(r'[a-zA-Z0-9_-]{1,80}\Z')
CLOCK = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]\Z')

def require(condition, field, message):
    if not condition:
        raise ValueError(f'{field}：{message}')

def obj(value, field):
    require(isinstance(value, dict), field, '需要对象')
    return value

def array(value, field, minimum=0):
    require(isinstance(value, list) and len(value) >= minimum, field, '列表格式或数量不符')
    return value

def string(value, field):
    require(isinstance(value, str) and value.strip(), field, '需要非空文本')
    return value

def identifier(value, field):
    require(ID.fullmatch(string(value, field)), field, '只接受字母、数字、下划线和连字符')
    return value

def iso(value, field):
    require(isinstance(value, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value), field, '需要 YYYY-MM-DD')
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f'{field}：无效日期') from None

def money(value, field):
    require(type(value) in (int, float) and 0 <= value <= 10**12, field, '需为范围内的非负数字')
    return Decimal(str(value))

def budget_totals(data):
    rows = data['budget']['items']
    totals = {}
    for row in rows:
        group = row['category']
        totals[group] = totals.get(group, Decimal(0)) + Decimal(str(row.get('amount') or 0))
    daily = [sum((Decimal(str(row.get('amount') or 0)) for row in rows if row.get('day') == i), Decimal(0))
             for i in range(1, len(data['days']) + 1)]
    return totals, daily, sum(totals.values(), Decimal(0))

def validate(data):
    obj(data, '$')
    trip = obj(data.get('trip'), 'trip')
    identifier(trip.get('id'), 'trip.id')
    for key in ('destination', 'theme'):
        string(trip.get(key), 'trip.' + key)
    require(re.fullmatch(r'[A-Z]{2}', string(trip.get('region'), 'trip.region')), 'trip.region', '需要两位地区代码')
    require(type(trip.get('travelers')) is int and trip['travelers'] > 0, 'trip.travelers', '需要正整数')
    for key in ('dates', 'stay', 'roman_name', 'cover_credit', 'cover_alt'):
        if key in trip:
            string(trip[key], 'trip.' + key)
    if 'cover_source' in trip:
        require(https_url(trip['cover_source']), 'trip.cover_source', '需要有效 HTTPS 链接')
    for item in array(trip.get('assumptions', []), 'trip.assumptions'):
        string(item, 'trip.assumptions[]')
    sources = obj(data.get('sources'), 'sources')
    for key, source in sources.items():
        f = f'sources.{key}'
        identifier(key, f)
        obj(source, f)
        string(source.get('title'), f + '.title')
        require(https_url(source.get('url')), f + '.url', '需要有效 HTTPS 链接')
        iso(source.get('checked_at'), f + '.checked_at')

    def evidence(item, field, required=False):
        refs = array(item.get('sources', []), field + '.sources', int(required))
        for ref in refs:
            require(isinstance(ref, str) and ref in sources, field + '.sources', '引用了未知来源 ID')

    places = obj(data.get('places'), 'places')
    def place_ref(value, field):
        require(isinstance(value, str) and value in places, field, '引用了未知地点 ID')

    for key, item in places.items():
        f = 'places.' + key
        identifier(key, f)
        obj(item, f)
        for field in ('title', 'address'):
            string(item.get(field), f + '.' + field)
        for field in ('local_name', 'city', 'google_place_id', 'photo_credit'):
            if field in item:
                string(item[field], f + '.' + field)
        if 'region' in item:
            require(re.fullmatch(r'[A-Z]{2}', string(item['region'], f + '.region')), f, '无效地区代码')
        if 'gcj02' in item:
            coordinates = array(item['gcj02'], f + '.gcj02')
            require(len(coordinates) == 2 and all(type(x) in (int, float) and math.isfinite(x) and abs(x) <= limit
                    for x, limit in zip(coordinates, (180, 90))), f, 'GCJ-02 坐标需为经度、纬度')
        require(item.get('status', 'verified') in ('pending', 'verified'), f + '.status', '未知地点状态')
        evidence(item, f, item.get('status') != 'pending')

    def card(item, f):
        obj(item, f)
        for key in ('title', 'text'):
            string(item.get(key), f + '.' + key)
        for key in ('transport_text', 'area', 'dish', 'price', 'tag', 'avoid', 'name_en'):
            if key in item:
                string(item[key], f + '.' + key)
        if 'tag_kind' in item:
            require(item['tag_kind'] in HIGHLIGHT_KINDS, f + '.tag_kind', '未知高亮类型')
        for index, highlight in enumerate(array(item.get('highlights', []), f + '.highlights')):
            h = f'{f}.highlights[{index}]'
            obj(highlight, h)
            phrase = string(highlight.get('phrase'), h + '.phrase')
            field = highlight.get('field', 'text')
            require(highlight.get('kind') in HIGHLIGHT_KINDS, h + '.kind', '未知高亮类型')
            require(field in ('text', 'transport_text'), h + '.field', '未知正文高亮字段')
            require(len(phrase) <= 48 and phrase in item.get(field, ''), h + '.phrase',
                    '高亮短语须原样出现在指定正文中，最多 48 字符')
        if 'place' in item:
            place_ref(item['place'], f + '.place')
        if 'from' in item:
            place_ref(item['from'], f + '.from')
            require('place' in item, f + '.place', '有起点时需提供终点')
        mode = item.get('mode', 'transit')
        require(isinstance(mode, str) and mode in MODES, f + '.mode', '未知交通方式')
        for key, link in obj(item.get('links', {}), f + '.links').items():
            string(key, f + '.links')
            require(https_url(link), f + '.links', '需要有效 HTTPS 链接')
        if 'route_url' in item:
            require('from' in item and https_url(item['route_url']) and
                    item['route_url'].startswith('https://map.naver.com/p/directions/'),
                    f + '.route_url', '需为该起终点核实的 NAVER 网页路线')
        evidence(item, f, item.get('status') == 'confirmed' or item.get('price_status') in ('verified', 'reference'))
        if 'free' in item:
            require(type(item['free']) is bool, f + '.free', '需要布尔值')
        if 'check_in' in item or 'check_out' in item:
            start = iso(item.get('check_in'), f + '.check_in')
            end = iso(item.get('check_out'), f + '.check_out')
            require(end > start, f + '.check_out', '退房须晚于入住')
        if 'price_status' in item:
            require(item['price_status'] in PRICE_STATUS, f + '.price_status', '未知价格状态')

    for group in CARD_GROUPS:
        for i, item in enumerate(array(data.get(group, [] if group == 'transport' else None), group)):
            f = f'{group}[{i}]'
            card(item, f)
            if group == 'preparation':
                require(not any(key in item for key in ('from', 'transport_text', 'route_url')),
                        f, '具体交通请放入对应日期的每日行程')
            if group == 'events':
                require(item.get('status') in EVENT_STATUS, f + '.status', '未知活动状态')
                if item['status'] == 'confirmed':
                    start = iso(item.get('date'), f + '.date')
                    require(iso(item.get('end_date', item['date']), f + '.end_date') >= start, f, '结束日期早于开始')
    for key in ('season', 'preference'):
        if key in trip:
            string(trip[key], 'trip.' + key)
    for i, tip in enumerate(array(data.get('tips', []), 'tips')):
        string(tip, f'tips[{i}]')
    for i, dish in enumerate(array(data.get('dishes', []), 'dishes')):
        f = f'dishes[{i}]'
        obj(dish, f)
        string(dish.get('title'), f + '.title')
        string(dish.get('price'), f + '.price')
        require(dish.get('price_status') in PRICE_STATUS, f + '.price_status', '未知价格状态')
        evidence(dish, f, dish['price_status'] in ('verified', 'reference'))
    for i, resource in enumerate(array(data.get('useful_links', []), 'useful_links')):
        f = f'useful_links[{i}]'
        obj(resource, f)
        string(resource.get('title'), f + '.title')
        if 'text' in resource:
            string(resource['text'], f + '.text')
        ref = string(resource.get('source'), f + '.source')
        require(ref in sources, f + '.source', '引用了未知来源 ID')

    days = array(data.get('days'), 'days', 1)
    previous_date = None
    dated = None
    for i, day in enumerate(days):
        f = f'days[{i}]'
        obj(day, f)
        string(day.get('title'), f + '.title')
        string(day.get('summary'), f + '.summary')
        if 'route' in day:
            for stop in array(day['route'], f + '.route', 1):
                string(stop, f + '.route[]')
        dated = ('date' in day) if dated is None else dated
        require(('date' in day) == dated, f + '.date', '日期模式必须一致')
        if dated:
            current = iso(day['date'], f + '.date')
            require(previous_date is None or (current - previous_date) == timedelta(days=1), f + '.date', '日期需连续且递增')
            previous_date = current
        previous_end = ''
        for j, slot in enumerate(array(day.get('items'), f + '.items', 1)):
            s = f + f'.items[{j}]'
            card(slot, s)
            start = string(slot.get('start'), s + '.start')
            end = string(slot.get('end'), s + '.end')
            require(CLOCK.fullmatch(start) and (CLOCK.fullmatch(end) or end == '24:00') and previous_end <= start < end,
                    s, '行程时间无效、逆序或重叠。跨午夜项需拆到次日')
            previous_end = end
            for index in array(slot.get('optional_events', []), s + '.optional_events'):
                require(type(index) is int and 0 <= index < len(data['events']),
                        s + '.optional_events', '无效的活动索引')
            if 'event' in slot:
                n = slot['event']
                require(type(n) is int and 0 <= n < len(data['events']), s + '.event', '无效的活动索引')
                event = data['events'][n]
                require(dated and event['status'] == 'confirmed' and
                        event['date'] <= day['date'] <= event.get('end_date', event['date']),
                        s + '.event', '固定行程需匹配官方已确认的活动日期')
    list(transport_targets(days, data.get('transport', [])))
    if 'start_date' in trip or 'end_date' in trip:
        require(dated and trip.get('start_date') == days[0]['date'] and trip.get('end_date') == days[-1]['date'],
                'trip', '起止日期需匹配首末日')

    budget = obj(data.get('budget'), 'budget')
    require(re.fullmatch(r'[A-Z]{3}', string(budget.get('currency'), 'budget.currency')), 'budget.currency', '需要三位币种代码')
    if 'limit' in budget:
        money(budget['limit'], 'budget.limit')
    if 'notes' in budget:
        string(budget['notes'], 'budget.notes')
    if 'exchange' in budget:
        string(budget['exchange'], 'budget.exchange')
        iso(budget.get('exchange_date'), 'budget.exchange_date')
        evidence(budget, 'budget', True)
    for i, row in enumerate(array(budget.get('items'), 'budget.items', 1)):
        f = f'budget.items[{i}]'
        obj(row, f)
        string(row.get('category'), f + '.category')
        string(row.get('title'), f + '.title')
        require(row.get('status') in PRICE_STATUS, f + '.status', '未知价格状态')
        if row.get('amount') is not None or row['status'] != 'pending':
            money(row.get('amount'), f + '.amount')
        evidence(row, f, row['status'] in ('verified', 'reference'))
        if 'day' in row:
            require(type(row['day']) is int and 1 <= row['day'] <= len(days), f + '.day', '日序超出行程')

    profile = obj(data.get('profile', {}), 'profile')
    requirements = ('local_phone', 'local_card', 'local_id')
    if 'device' in profile:
        require(profile['device'] in ('iOS', 'Android'), 'profile.device', '未知设备')
    for key in (*requirements, 'international_card'):
        require(profile.get(key) is None or type(profile[key]) is bool, 'profile.' + key, '需要布尔值或 null')
    for i, app in enumerate(array(data.get('apps'), 'apps')):
        f = f'apps[{i}]'
        card(app, f)
        string(app.get('category'), f + '.category')
        string(app.get('alternative'), f + '.alternative')
        require(app.get('availability') in ('verified', 'pending', 'inactive'), f + '.availability', '未知服务状态')
        require(app.get('priority', '推荐') in ('必备', '推荐', '按需使用'), f + '.priority', '未知优先级')
        rules = obj(app.get('requirements'), f + '.requirements')
        for key in requirements:
            require(rules.get(key) is None or type(rules[key]) is bool, f + '.requirements.' + key, '需要布尔值或 null')
        require(app.get('international_card') is None or type(app['international_card']) is bool, f, '银行卡支持需为布尔值或 null')
        for platform in array(app.get('platforms', []), f + '.platforms'):
            require(platform in ('iOS', 'Android'), f + '.platforms', '未知设备')
        if 'notes' in app:
            string(app['notes'], f + '.notes')
        if app['availability'] == 'verified':
            require(https_url(app.get('links', {}).get('官网')), f + '.links', '已核实服务需提供官网')
        evidence(app, f, app['availability'] in ('verified', 'inactive'))

    seen = set()
    for entry in array(data.get('packing'), 'packing', 1):
        obj(entry, 'packing[]')
        key = identifier(entry.get('id'), 'packing.id')
        require(key not in seen, 'packing.id', '清单 ID 重复')
        seen.add(key)
        string(entry.get('category'), 'packing.category')
        string(entry.get('title'), 'packing.title')
    return data

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input')
    args = parser.parse_args()
    try:
        validate(read_json(args.input))
    except (ValueError, TypeError, OSError, OverflowError) as error:
        parser.exit(1, f'{error}\n')
    print('攻略数据校验通过')
