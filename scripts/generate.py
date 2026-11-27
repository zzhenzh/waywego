"""Render a validated travel guide into one offline-capable HTML file."""
import argparse
from base64 import b64encode
from datetime import date
from html import escape
from pathlib import Path
from random import choice
from string import Template

from app_recommender import recommend
from helpers import ROOT, read_json
from map_links import map_links
from validate_data import EVENT_STATUS, MODES, PRICE_STATUS, transport_targets, validate

CHAPTERS = (
    ('overview', '行程总览', ''),
    ('preparation', '出行前准备', ''),
    ('hotels', '酒店住宿', ''),
    ('itinerary', '每日行程', '选择日期，展开每一站查看细节。'),
    ('food', '美食推荐', ''),
    ('shopping', '购物指南', ''),
    ('apps', '注意事项', ''),
    ('packing', '打包清单', '勾选后在当前浏览器保存进度。'),
    ('useful', '实用链接', ''),
)

def e(value):
    return escape(str(value), quote=True)

def highlight(text, kind='primary'):
    return f'<mark class="ink-highlight ink-highlight--{kind}">{e(text)}</mark>'

def highlight_prose(parts, marks, limit):
    """Apply ordered semantic spans to raw prose before HTML escaping."""
    result = []
    for field, text in parts:
        if not text:
            continue
        spans = []
        for mark in marks:
            if not limit or mark.get('field', 'text') != field:
                continue
            phrase = mark['phrase']
            start = text.find(phrase)
            end = start + len(phrase)
            if start < 0 or phrase.strip() == text.strip() or any(
                start < right and end > left for left, right, _ in spans
            ):
                continue
            spans.append((start, end, mark['kind']))
            limit -= 1
        fragments = []
        cursor = 0
        for start, end, kind in sorted(spans):
            fragments.extend((e(text[cursor:start]), highlight(text[start:end], kind)))
            cursor = end
        fragments.append(e(text[cursor:]))
        result.append(''.join(fragments))
    return ' '.join(result)

def link(title, url, *, arrow=False):
    title = title.rstrip(' ↗→↑➜➔⤴️')
    if arrow:
        title += ' ↗'
    return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(title)}</a>'

def icon(name):
    return f'<svg class="inline-icon" viewBox="0 0 32 32" aria-hidden="true"><use href="#icon-{name}"/></svg>'

PREPARATION_ICONS = (
    ('packing', ('入境卡', 'tdac', '预约', '订单')),
    ('preparation', ('护照', '证件', '签证', '免签')),
    ('budget', ('现金', '换汇', '货币')),
    ('card', ('银行卡', '支付')),
    ('apps', ('流量', '手机', '通信', 'app', 'esim', '网络')),
    ('plug', ('插头', '电压', '电源')),
    ('sun', ('天气', '穿衣', '气候')),
    ('transport', ('交通', '接驳', '枢纽', '机场')),
)

def preparation_icon(title):
    title = title.lower()
    return next((name for name, words in PREPARATION_ICONS if any(word in title for word in words)), 'preparation')

def place_link(item, data, route=False):
    place = data['places'].get(item.get('place'))
    if not place:
        return None
    region = place.get('region', data['trip']['region'])
    origin = data['places'].get(item.get('from')) if route else None
    if origin and (origin.get('status') == 'pending' or origin.get('region', data['trip']['region']) != region):
        origin = None
    pending = place.get('status') == 'pending'
    if pending:
        place = {key: place[key] for key in ('title', 'local_name', 'city') if key in place}
        origin = None
    links = map_links(region, {**place, 'route_url': item.get('route_url')}, origin, item.get('mode', 'transit'))
    return links.get('路线入口', links['地点搜索'])

def reference_links(data, refs, exclude=()):
    seen = set(exclude)
    links = []
    for key in refs:
        source = data['sources'][key]
        if source['url'] not in seen:
            links.append(link(f"{source['title']} · {source['checked_at']}", source['url']))
            seen.add(source['url'])
    return f'<div class="sources ink-links">{"".join(links)}</div>' if links else ''

def render_card(item, data, slot=False, status='', photo='', group='', related=()):
    place = data['places'].get(item.get('place'), {})
    origin = data['places'].get(item.get('from'))
    links = dict(item.get('links', {}))
    navigation = place_link(item, data, route=slot)
    inline = group in ('hotels', 'shopping') or slot
    nav = link('导航', navigation, arrow=True) if navigation and inline else ''
    if group == 'hotels':
        website_key = next((key for key in ('官网', '酒店官网') if key in links), None)
        if website_key:
            nav += link('酒店官网', links.pop(website_key), arrow=True)
    address = f'<p class="address ink-links">{e(place["address"])} {nav}</p>' if place else ''
    if place.get('status') == 'pending':
        address += '<p class="muted">地点信息待核实</p>'
    transport = item.get('transport_text')
    if slot and not transport and origin and place:
        transport = f"可从{origin['title']}前往{place['title']}（{MODES[item.get('mode', 'transit')]}）。"
    price_status = item.get('price_status')
    show_price = slot and (item.get('price') or price_status) and not item.get('free')
    limit = 1 if slot or item.get('tag') else 2
    if slot and (item.get('tag') or show_price):
        limit = 0
    marks = [mark for mark in item.get('highlights', []) if mark['phrase'] != item.get('tag')]
    text = highlight_prose((('transport_text', transport if slot else None), ('text', item['text'])),
                           marks, limit)
    prose = f'<p>{text}</p>{photo}'
    details = address + prose if slot or group == 'hotels' else prose + address
    if navigation and not inline:
        links.setdefault('地点搜索', navigation)
    if links:
        details += '<div class="ink-links">' + ''.join(
            link(title, url) for title, url in links.items()) + '</div>'
    if item.get('tag'):
        tag = highlight(item['tag'], item.get('tag_kind', 'primary'))
        if group == 'preparation':
            details += f'<p class="prep-tag">{tag}</p>'
        else:
            details += f'<p class="key-tag">{tag}</p>'
    if show_price:
        price = item.get('price')
        label = PRICE_STATUS.get(price_status, '待确认')
        amount = highlight(price, 'price') if price else ''
        details += f'<p class="price-callout">{amount}{" · " if amount else ""}{e(label)}</p>'
    elif price_status and not slot:
        details += f'<p class="muted">{e(PRICE_STATUS[price_status])}</p>'
    refs = [*item.get('sources', []), *place.get('sources', []), *(origin or {}).get('sources', [])]
    excluded = [*item.get('links', {}).values(), navigation]
    details += reference_links(data, refs, excluded)
    for extra in related:
        details += render_card(extra, data, status=EVENT_STATUS.get(extra.get('status'), ''))
    if slot:
        return (f'<div class="slot"><time class="muted number">{e(item["start"])}–{e(item["end"])}</time>'
                f'<details><summary>{e(item["title"])}</summary>{details}</details></div>')
    title = item['title']
    stay = ''
    if group == 'hotels' and place:
        alternate = item.get('name_en') or place.get('local_name')
        if alternate and alternate not in title:
            title += ' · ' + alternate
        if 'check_in' in item:
            start, end = (date.fromisoformat(item[k]) for k in ('check_in', 'check_out'))
            stay = f'<p class="stay">{start:%Y-%m-%d} 入住 · {end:%Y-%m-%d} 退房 · {(end-start).days} 晚</p>'
        else:
            stay = '<p class="stay muted">入住及退房日期待确认</p>'
    marker = f'<p class="status">{e(status)}</p>' if status else ''
    title_html = e(title)
    if group == 'preparation':
        title_html = f'{icon(preparation_icon(title))}<span>{title_html}</span>'
    return f'<article class="entry">{marker}<h3>{title_html}</h3>{stay}{details}</article>'

def render_days(days, data, figures):
    tabs, panels = [], []
    legacy_routes = {}
    for target, route in transport_targets(days, data.get('transport', [])):
        legacy_routes.setdefault(target, []).append(route)
    for i, day in enumerate(days, 1):
        date = f'<span class="tab-date">{e(day["date"])}</span>' if 'date' in day else ''
        tabs.append(f'<button id="tab-{i}" role="tab" type="button" aria-selected="false" '
                    f'aria-controls="day-{i}"><span class="hand">Day {i:02d}</span>{date}</button>')
        slots = []
        for j, original in enumerate(day['items']):
            item = dict(original)
            for route in legacy_routes.get((i, j), []):
                description = ' '.join(dict.fromkeys(filter(None, (route.get('transport_text'), route['text']))))
                existing = item.get('transport_text', '')
                if description not in existing and description not in item['text']:
                    item['transport_text'] = ' '.join(filter(None, (existing, description)))
                if route.get('price') and route['price'] != item.get('price'):
                    status = PRICE_STATUS.get(route.get('price_status'), '待确认')
                    cost = f"{route['price']}（{status}）"
                    if cost not in item.get('transport_text', ''):
                        item['transport_text'] = ' '.join(filter(None, (item.get('transport_text'), cost)))
                item['links'] = {**route.get('links', {}), **item.get('links', {})}
                item['sources'] = [*item.get('sources', []), *route.get('sources', [])]
                if 'route_url' in route:
                    item.setdefault('route_url', route['route_url'])
            place = item.get('place')
            related = [
                attraction for attraction in data['attractions']
                if place and attraction.get('place') == place
            ]
            if 'event' in item:
                related.append(data['events'][item['event']])
            related.extend(data['events'][index] for index in item.get('optional_events', []))
            slots.append(render_card(item, data, slot=True, photo=figures.get(place, ''), related=related))
        panels.append(f'<div class="day" id="day-{i}" role="tabpanel" aria-labelledby="tab-{i}">'
                      f'<h3>{e(day["title"])}</h3><div class="timeline">{"".join(slots)}</div></div>')
    return '<div class="tabs" role="tablist" aria-label="按日查看" hidden>' + ''.join(tabs) + '</div>' + ''.join(panels)

def render_food(data, figures):
    menu = ''.join(f'<article class="ink-card"><h3>{e(dish["title"])}</h3>'
                   f'<p>{e(dish["price"])} · {PRICE_STATUS[dish["price_status"]]}</p></article>'
                   for dish in data.get('dishes', []))
    rows = []
    for item in data['food']:
        navigation = place_link(item, data)
        nav = (f'<a class="map-icon" href="{e(navigation)}" title="导航到餐厅" aria-label="导航到{e(item["title"])}"'
               f' target="_blank" rel="noopener noreferrer">{icon("itinerary")}</a>') if navigation else ''
        price = highlight(item['price'], 'price') if 'price' in item else '待核实'
        if 'price' in item:
            price += f'<small class="price-status">{e(PRICE_STATUS[item.get("price_status", "pending")])}</small>'
        labels = ('区域', '店名', '特色菜', '参考价')
        values = (e(item.get('area', data['places'].get(item.get('from'), {}).get('title', '行程附近'))),
                  f'<span>{e(item["title"])}</span>{nav}{figures.get(item.get("place"), "")}',
                  e(item.get('dish', item['text'])), price)
        rows.append('<tr>' + ''.join(f'<td><span class="cell-label" aria-hidden="true">{label}</span>{value}</td>'
                                      for label, value in zip(labels, values)) + '</tr>')
    menu_html = (
        '<div class="menu-heading"><h3>特色美食</h3>'
        '<span class="hand menu-note" lang="en" aria-hidden="true">Must try!'
        '<svg viewBox="0 0 72 35"><path d="M69 4C62 16 47 19 32 20S15 25 7 28m0 0 14-14M7 28l19 1"/></svg>'
        f'</span></div><div class="ink-grid menu-grid">{menu}</div>'
    ) if menu else ''
    table = ('<h3>附近餐厅</h3><table class="restaurant-table"><thead><tr>'
             '<th scope="col">区域</th><th scope="col">店名</th><th scope="col">特色菜</th>'
             '<th scope="col">参考价</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>') if rows else ''
    return menu_html + table

def render_apps(data):
    groups = {}
    for app in recommend(data['apps'], data.get('profile', {})):
        if app['level'] in ('使用有限制', '待核实'):
            continue
        url = app.get('links', {}).get('官网') or app.get('links', {}).get('官方下载')
        if url:
            groups.setdefault(app['category'], []).append(link(app['title'], url))
    if not groups:
        return ''
    rows = ''.join(f'<div class="app-row"><dt>{e(category)}</dt>'
                   f'<dd class="ink-links">{"".join(links)}</dd></div>'
                   for category, links in groups.items())
    return (f'<article class="entry app-card"><h3>{icon("apps")}<span>当地常用 App</span></h3>'
            f'<dl>{rows}</dl></article>')


def render_resources(data):
    links = ''.join(link(resource['title'], data['sources'][resource['source']]['url'])
                    for resource in data.get('useful_links', []))
    return f'<div class="links resource-links">{links}</div>' if links else ''

def render_notes(data):
    items = []
    for i, item in enumerate(data['notes'], 1):
        avoid = f'<del>{e(item["avoid"])}</del>' if item.get('avoid') else ''
        refs = reference_links(data, item.get('sources', []), item.get('links', {}).values())
        direct = ''.join(link(title, url) for title, url in item.get('links', {}).items())
        lead, separator, rest = item['text'].partition('。')
        if item.get('highlights'):
            advice = highlight_prose((('text', item['text']),), item['highlights'], 2)
        else:
            advice = (f'{highlight(lead)}{separator}{e(rest)}'
                      if rest and len(lead) <= 26 else e(item['text']))
        items.append(f'<li><span class="hand note-number" aria-hidden="true">{i}</span><div>'
                     f'<h3>{e(item["title"])}</h3>{avoid}<p>{advice}</p>'
                     f'<div class="ink-links">{direct}</div>{refs}</div></li>')
    return f'<ol class="notes-list">{"".join(items)}</ol>' if items else ''

def blessing(trip, days, events):
    destination = trip.get('roman_name', '').strip()
    if not any(character.isascii() and character.isalpha() for character in destination):
        destination = ''
    # Keep the sign-off short when a guide covers multiple destinations.
    if len(destination) > 30:
        destination = ''
    where = f' in {destination}' if destination else ''
    group = 'together' if trip['travelers'] > 1 else 'at your own pace'
    theme = f'{trip["theme"]} {trip.get("preference", "")}'.lower()
    event = next((events[item['event']]['title'] for day in days for item in day['items'] if 'event' in item), '')
    season = trip.get('season', '').lower()
    when = {'春': 'spring', '夏': 'summer', '秋': 'autumn', '冬': 'winter'}.get(season[:1], season)
    season_phrase = f' this {when}' if when in ('spring', 'summer', 'autumn', 'winter') else ''
    if not season_phrase and 'date' in days[0]:
        season_phrase = f' this {date.fromisoformat(days[0]["date"]):%B}'
    if any(word in event.lower() for word in ('跨年', 'new year', 'countdown')):
        return choice([f'New year, new memories. Enjoy every moment{where}.',
                       f'Here’s to a bright new year and good memories{where}.'])
    if event:
        return choice([f'Enjoy the celebration{where} and make a few memories {group}.',
                       f'Here’s to a special day{where} and a wonderful trip.'])
    if any(word in theme for word in ('美食', '餐饮', 'food', '吃')):
        return choice([f'Here’s to good food and unhurried days{where}{season_phrase}.',
                       f'Find something delicious{where}{season_phrase} and enjoy every bite.'])
    return choice([f'Enjoy the little moments{where}{season_phrase}, {group}.',
                   f'Here’s to new places and lovely days{where}{season_phrase}.'])

def render_packing(items):
    groups = {}
    for item in items:
        groups.setdefault(item['category'], []).append(item)
    intro = (f'<label id="packing-count" for="progress" aria-live="polite">0 / {len(items)} 已完成</label>'
             f'<progress id="progress" max="{len(items)}" value="0"></progress>'
             '<p id="storage-note" class="muted" hidden>浏览器暂时无法保存，当前页面内仍可勾选。</p>')
    return intro + ''.join(
        f'<div class="pack"><h3>{e(name)}</h3><div class="pack-items">' + ''.join(
            f'<label><input type="checkbox" value="{e(item["id"])}">'
            f'<span class="pack-copy"><span>{e(item["title"])}</span></span></label>'
            for item in group
        ) + '</div></div>' for name, group in groups.items()
    )

def render_image(path, alt):
    with Path(path).open('rb') as file:
        raw = file.read(6 * 1024 * 1024 + 1)
    if len(raw) > 6 * 1024 * 1024:
        raise ValueError('图片不得超过 6 MiB')
    if raw.startswith(b'\xff\xd8\xff'):
        kind = 'jpeg'
    elif raw.startswith(b'\x89PNG\r\n\x1a\n'):
        kind = 'png'
    elif raw[:4] == b'RIFF' and raw[8:12] == b'WEBP':
        kind = 'webp'
    else:
        raise ValueError('图片需为 JPEG、PNG 或 WebP')
    return f'<img alt="{e(alt)}" src="data:image/{kind};base64,{b64encode(raw).decode()}">'

def render(data, cover=None, photos=None):
    validate(data)
    trip, days = data['trip'], data['days']
    assets = ROOT / 'assets'
    figures = {}
    for key, path in (photos or {}).items():
        if key not in data['places']:
            raise ValueError(f'照片引用了未知地点：{key}')
        place = data['places'][key]
        if not place.get('photo_credit'):
            raise ValueError(f'请填写 places.{key}.photo_credit')
        figures[key] = (f'<figure class="entry-photo">{render_image(path, place["title"])}'
                        f'<figcaption class="credit">{e(place["photo_credit"])}</figcaption></figure>')
    def cards(group, items=None):
        return ''.join(render_card(item, data, group=group, photo=figures.get(item.get('place'), '')
                                   if group == 'shopping' else '')
                       for item in (data[group] if items is None else items))
    def grid(items, extra_class=''):
        return f'<div class="ink-grid{extra_class}">{items}</div>' if items else ''
    overview = ''.join(
        f'<div class="summary-row"><span class="hand">Day {i:02d}</span><div><strong><mark class="ink-highlight">{e(day["title"])}</mark></strong>'
        f'<p>{e(" → ".join(day.get("route", [item["title"] for item in day["items"]])))}</p></div></div>'
        for i, day in enumerate(days, 1)
    )
    if trip.get('assumptions'):
        overview += '<h3>规划依据</h3><ul>' + ''.join(f'<li>{e(item)}</li>' for item in trip['assumptions']) + '</ul>'
    legacy_tips = ''.join(f'<li>{e(tip)}</li>' for tip in data.get('tips', []))
    if any(word in trip['theme'] for word in ('慢慢', '轻松', '慢游')):
        overview += (f'<p class="hand trip-note" lang="en">{icon("wandering")}'
                     'Take it slow.</p>')
    preparation = cards('preparation') + render_apps(data)
    content = {
        'overview': overview,
        'preparation': grid(preparation, ' prep-notes'),
        'hotels': cards('hotels'),
        'itinerary': render_days(days, data, figures),
        'food': render_food(data, figures),
        'shopping': grid(cards('shopping')),
        'apps': render_notes(data) + (f'<ul class="legacy-reminders">{legacy_tips}</ul>' if legacy_tips else ''),
        'packing': render_packing(data['packing']),
        'useful': render_resources(data),
    }
    toc, sections = [], []
    for i, (key, title, intro) in enumerate(CHAPTERS, 1):
        number = f'<span class="number">{i:02d}</span>'
        toc.append(f'<a href="#{key}">{number}<span>{title}</span></a>')
        description = f'<p class="intro">{intro}</p>' if intro else ''
        body = content[key] or '<p class="muted">本次行程暂无可用资料。</p>'
        chapter_icon = (f'<svg class="chapter-icon" aria-hidden="true" viewBox="0 0 32 32">'
                f'<use href="#icon-{key}"/></svg>')
        divider = ('<svg class="chapter-divider" aria-hidden="true">'
                   '<use href="#ink-divider" width="100%" height="100%"/></svg>')
        sections.append(f'<section class="chapter" id="{key}" aria-labelledby="{key}-title">'
                        f'<h2 class="heading" id="{key}-title">{chapter_icon}{number}<span>{title}</span></h2>'
                        f'{description}{body}{divider}</section>')
    dates = (f'{days[0]["date"]} — {days[-1]["date"]}' if 'date' in days[0]
             else trip.get('dates', '日期待定'))
    stay = f'<p class="muted"><span class="ink-underline">{e(trip["stay"])}</span></p>' if trip.get('stay') else ''
    credit = ''
    if cover and trip.get('cover_credit'):
        credit_text = (link(trip['cover_credit'], trip['cover_source'])
                       if trip.get('cover_source') else e(trip['cover_credit']))
        credit = f'<figcaption class="credit">{credit_text}</figcaption>'
    cover_image = (render_image(cover, trip.get('cover_alt', trip['destination'] + '旅行封面')) if cover
                   else (assets / 'illustrations/waypoint.svg').read_text(encoding='utf-8'))
    return Template((assets / 'template.html').read_text(encoding='utf-8')).substitute(
        title=e(trip['destination']), trip_id=e(trip['id']), roman=e(trip.get('roman_name', '')),
        theme=e(trip['theme']), dates=e(dates), duration=len(days), travelers=trip['travelers'],
        blessing=e(blessing(trip, days, data['events'])),
        cover_image=cover_image, stay=stay, credit=credit,
        toc=''.join(toc), sections=''.join(sections),
        chapter_symbols=(assets / 'illustrations/chapters.svg').read_text(encoding='utf-8'),
        css=(assets / 'styles.css').read_text(encoding='utf-8'),
        javascript=(assets / 'interactions.js').read_text(encoding='utf-8'),
    )

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cover', type=Path, help='已授权的本地封面图片')
    parser.add_argument('--photo', action='append', default=[], metavar='PLACE_ID=PATH',
                        help='附加已授权的地点照片，可重复')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != '.html' or args.output.resolve() == args.input.resolve():
            raise ValueError('输出需为不同于输入的 .html 文件')
        photos = {}
        for argument in args.photo:
            key, sign, path = argument.partition('=')
            if not (key and sign and path) or key in photos:
                raise ValueError('--photo 需要唯一的 PLACE_ID=PATH')
            photos[key] = path
        document = render(read_json(args.input), args.cover, photos)
        with args.output.open('w' if args.overwrite else 'x', encoding='utf-8') as file:
            file.write(document)
    except (ValueError, TypeError, OSError, OverflowError) as error:
        parser.exit(1, f'{error}\n')
    print(args.output.resolve())
