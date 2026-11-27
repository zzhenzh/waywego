"""Provider-specific web navigation and place search."""
from urllib.parse import quote, urlencode
from helpers import https_url

GOOGLE = 'https://www.google.com/maps/'
AMAP = 'https://uri.amap.com/'
NAVER = 'https://map.naver.com/p/'

def provider_for(region):
    return {'CN': 'amap', 'KR': 'naver'}.get(region.upper(), 'google')

def label(place):
    name = place.get('local_name', place['title'])
    return ' '.join(dict.fromkeys(filter(None, (name, place.get('address'), place.get('city')))))

def map_links(region, destination, origin=None, mode='transit'):
    provider = provider_for(region)
    place = label(destination)
    if provider == 'amap':
        params = {'keyword': destination.get('local_name', destination['title'])}
        if destination.get('city'):
            params['city'] = destination['city']
        links = {'地点搜索': AMAP + 'search?' + urlencode(params, quote_via=quote)}
        if origin and origin.get('gcj02') and destination.get('gcj02'):
            amap_mode = {'transit': 'bus', 'walking': 'walk', 'driving': 'car'}[mode]
            def endpoint(point):
                return ','.join(map(str, point['gcj02'])) + ',' + point['title']
            links['路线入口'] = AMAP + 'navigation?' + urlencode({
                'from': endpoint(origin), 'to': endpoint(destination), 'mode': amap_mode,
                'coordinate': 'gaode', 'callnative': 0,
            })
        return links
    if provider == 'naver':
        links = {'地点搜索': NAVER + 'search/' + quote(place, safe='')}
        route = destination.get('route_url')
        if origin and https_url(route) and route.startswith(NAVER + 'directions/'):
            links['路线入口'] = route
        return links
    search = {'api': 1, 'query': place}
    if destination.get('google_place_id'):
        search['query_place_id'] = destination['google_place_id']
    links = {'地点搜索': GOOGLE + 'search/?' + urlencode(search)}
    if origin:
        params = {'api': 1, 'origin': label(origin), 'destination': place, 'travelmode': mode}
        for key, point in [('origin', origin), ('destination', destination)]:
            if point.get('google_place_id'):
                params[key + '_place_id'] = point['google_place_id']
        links['路线入口'] = GOOGLE + 'dir/?' + urlencode(params)
    return links
