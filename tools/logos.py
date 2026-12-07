"""Fetch each wall gallery's logo from its own website into assets/logos/ and list them in data/logos.json.

    python3 tools/logos.py

For each gallery with a `url`, the largest icon the site's home page declares (apple-touch-icon, then icon), else /favicon.ico.
Logos stay their owners' marks; they are shown only to identify each gallery. Runs in GitHub Actions
(.github/workflows/logos.yml), because the sandbox this was written in cannot reach gallery websites.
"""
import html.parser, json, os, re, sys, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; wall-of-galleries-logos/1.0)'}
TYPES = {'image/png': 'png', 'image/x-icon': 'ico', 'image/vnd.microsoft.icon': 'ico', 'image/svg+xml': 'svg', 'image/jpeg': 'jpg', 'image/webp': 'webp', 'image/gif': 'gif'}
MAX = 300_000
# Their `url` is a page about them on another site, so that site's icon would be the wrong logo.
NOT_THEIR_SITE = set()


class Icons(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.found = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        rel = (a.get('rel') or '').lower()
        if tag == 'link' and a.get('href') and ('icon' in rel.split() or 'apple-touch-icon' in rel or 'shortcut' in rel):
            size = max([int(n) for n in re.findall(r'(\d+)x\d+', a.get('sizes') or '')] or [0])
            # apple-touch-icon is usually a clean square logo; svg scales; then the largest stated size
            rank = (2 if 'apple-touch-icon' in rel else 1 if (a.get('type') == 'image/svg+xml' or a['href'].endswith('.svg')) else 0, size)
            self.found.append((rank, a['href']))


def get(url, limit=MAX * 4):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.geturl(), r.headers.get_content_type(), r.read(limit + 1)


def candidates(page_url, page):
    p = Icons(); p.feed(page.decode('utf-8', 'replace'))
    return [urllib.parse.urljoin(page_url, h) for _, h in sorted(p.found, reverse=True)] + [urllib.parse.urljoin(page_url, '/favicon.ico')]


def kind_of(ctype, body, url):
    if ctype in TYPES:
        return TYPES[ctype]
    if body[:8] == b'\x89PNG\r\n\x1a\n': return 'png'
    if body[:4] == b'\x00\x00\x01\x00': return 'ico'
    if body.lstrip()[:5] in (b'<svg ', b'<?xml') and b'<svg' in body[:2000]: return 'svg'
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lstrip('.').lower()
    return ext if ext in TYPES.values() else None


def main():
    galleries = json.load(open('data/galleries.json'))['galleries']
    os.makedirs('assets/logos', exist_ok=True)
    out, failed = {}, []
    for a in galleries:
        if not a.get('url') or a['id'] in NOT_THEIR_SITE:
            continue
        try:
            final, _, page = get(a['url'])
        except Exception as e:
            failed.append((a['id'], 'page', str(e)[:60])); continue
        for icon in candidates(final, page):
            try:
                url, ctype, body = get(icon, MAX)
            except Exception:
                continue
            ext = kind_of(ctype, body, url)
            if not ext or len(body) > MAX or len(body) < 100 or (ext == 'svg' and re.search(rb'<script|on\w+=', body, re.I)):
                continue
            path = f"assets/logos/{a['id']}.{ext}"
            for old in os.listdir('assets/logos'):
                if old.startswith(a['id'] + '.'): os.remove('assets/logos/' + old)
            open(path, 'wb').write(body)
            out[a['id']] = {'src': path, 'from': url}
            break
        else:
            failed.append((a['id'], 'icon', 'none usable'))
    json.dump(out, open('data/logos.json', 'w'), indent=0, sort_keys=True)
    print(len(out), 'logos;', len(failed), 'without:', ', '.join(f[0] for f in failed))


if __name__ == '__main__':
    main()
