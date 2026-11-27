"""Shared input and output primitives."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

def https_url(value):
    if not isinstance(value, str) or re.search(r'[\s\\\x00-\x1f\x7f]', value):
        return False
    try:
        url = urlsplit(value)
        return url.scheme == 'https' and bool(url.hostname) and not (
            url.username or url.password or '@' in url.netloc
        ) and (url.port in (443, None))
    except ValueError:
        return False

def read_json(path):
    def reject_constant(value):
        raise ValueError(f'JSON 不支持 {value}')
    return json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=reject_constant)
