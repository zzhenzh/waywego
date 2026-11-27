"""Rank researched app candidates against explicit traveler constraints."""
import argparse
import json

from helpers import read_json

# Search leads only. A candidate needs current evidence before a positive recommendation.
SEEDS = {
    'CN': ('高德地图', '微信支付', '支付宝', '大众点评', '美团', '滴滴', '铁路12306'),
    'HK': ('Google Maps', 'MTR Mobile', '八达通', 'OpenRice'),
    'TW': ('Google Maps', '悠游卡', '台铁', '台湾高铁'),
    'KR': ('NAVER Map', 'KakaoMap', 'Kakao T', 'T-money', 'Papago', 'CatchTable'),
    'JP': ('Google Maps', 'NAVITIME', 'Suica', 'PASMO', 'ICOCA', 'Tabelog', 'TableCheck'),
    'TH': ('Google Maps', 'Grab', 'Bolt', 'LINE MAN', 'LINE'),
    'SG': ('Google Maps', 'Grab', 'SimplyGo', 'foodpanda'),
    'MY': ('Google Maps', 'Grab'),
    'VN': ('Google Maps', 'Grab'),
}

def assess(app, profile):
    if app['availability'] == 'inactive':
        return None
    if app['availability'] != 'verified':
        return ('待核实', '覆盖范围或游客资格待核实')
    blocked, unknown = [], []
    for key, description in [
        ('local_phone', '当地手机号'), ('local_card', '当地银行卡'), ('local_id', '当地身份认证')
    ]:
        required = app['requirements'].get(key)
        if required is None or (required and profile.get(key) is None):
            unknown.append(description)
        elif required and profile.get(key) is False:
            blocked.append(description)
    if profile.get('device') and app.get('platforms') and profile['device'] not in app['platforms']:
        blocked.append('设备系统')
    if profile.get('international_card') is True and app.get('international_card') is False:
        blocked.append('国际银行卡不受支持')
    if blocked:
        return ('使用有限制', '、'.join(blocked))
    if unknown:
        return ('待核实', '待核实：' + '、'.join(unknown))
    return (app.get('priority', '推荐'), app.get('notes', ''))

def recommend(apps, profile, limit=8):
    ranks = {'必备': 0, '推荐': 1, '按需使用': 2, '使用有限制': 3, '待核实': 4}
    results = []
    for app in apps:
        result = assess(app, profile)
        if result:
            level, reason = result
            results.append({**app, 'level': level, 'reason': reason})
    return sorted(results, key=lambda app: ranks[app['level']])[:limit]

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', nargs='?')
    parser.add_argument('--seeds', metavar='REGION')
    args = parser.parse_args()
    if args.seeds:
        result = {'status': 'research_only', 'candidates': SEEDS.get(args.seeds.upper(), ())}
    elif args.input:
        data = read_json(args.input)
        result = recommend(data['apps'], data.get('profile', {}))
    else:
        parser.error('提供攻略 JSON 或 --seeds REGION')
    print(json.dumps(result, ensure_ascii=False, indent=2))
