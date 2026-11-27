import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from helpers import read_json

def sample():
    return read_json(ROOT / 'examples/chengdu.json')
