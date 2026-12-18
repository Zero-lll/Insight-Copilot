"""Offline regression guard for the recruiter entry. No cloud calls in CI."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
readme = (root / 'README.md').read_text(encoding='utf-8')
intro = readme.split('</div>', 1)[0]
entry = re.search(r'\[立即在线体验[^\]]*\]\((https://[^)]+)\)', intro)
assert entry, 'Keep the live research link above the first screenshot'
url = entry[1]
assert urlsplit(url).hostname == 'insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com'
assert 'Every insight starts with a question.' in intro
assert re.search(r'\[!\[.*?\]\([^)]+\.png\)\]\(' + re.escape(url) + r'\)', intro)
for link in re.findall(r'\]\(([^)]+)\)', readme):
    path = urlsplit(link)
    if path.scheme or not path.path:
        continue
    assert (root / unquote(path.path)).is_file(), link
print('README entry and local links OK')
