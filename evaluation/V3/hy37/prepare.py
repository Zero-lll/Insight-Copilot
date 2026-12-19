"""Reuse frozen scanner with this protocol and carry scope for restricted supplement."""
from pathlib import Path
src=(Path(__file__).resolve().parents[1]/'hy36/prepare.py').read_text('utf8')
assert 'dict(primary=primary' in src
exec(compile(src.replace('dict(primary=primary','dict(scope=s,primary=primary'),__file__,'exec'))
