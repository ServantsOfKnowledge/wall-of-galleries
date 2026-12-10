"""Build data/iima.json: the places on IIMA Archives' "Archives on India" list that belong to this guide
and are not already on its wall or world layer.

    python3 tools/iima.py archives|museums|libraries|galleries

Same file in all four wall-of-* guides. Names, types and links come from the list's table; coordinates come
from the list's Google My Maps (IIMA geocoded each address there). Rows with no place on that map are left out.
"""
import html, json, math, re, sys, unicodedata, urllib.request

PAGE = 'https://archives.iima.ac.in/archives_on_india.html'
MAP = 'https://www.google.com/maps/d/viewer?mid=1Yg8bVeEaQbxxKYhUAzlKG3uAhdTK2-4'
KIND = {  # first IIMA type word that matches picks the archives guide's kind; others leave it to app.js kindOf
    'archives': [('national', r'national archives|state archives|district|government|defence|diplomatic'), ('film', r'film|audiovisual|video'),
                 ('sound', r'music|sound'), ('science', r'science|health|technology'), ('art', r'\bart\b|photo|architect|literature'),
                 ('library', r'manuscript'), ('community', r'community|family|oral|business|private|newspaper|magazine'), ('digital', r'digital')],
}
OTHER = {'archives': 'archive', 'museums': 'museum', 'libraries': 'library', 'galleries': 'gallery'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'wall-guides/1.0'}), timeout=60).read().decode('utf-8', 'replace')


def norm(s, keep=False):
    s = s if keep else re.sub(r'\([^)]*\)', ' ', s)  # keep: "Government Museum (Jhansi)" and "(Karur)" are different places
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return ' '.join(w for w in re.sub(r'[^a-z0-9]+', ' ', s).split() if w not in {'the', 'of', 'and', 'a', 'an', 'in', 'at', 'for', 'de', 'la', 'du'})


def guide_of(name, typ):
    n = name.lower()
    if 'archiv' in n: return 'archives'
    if re.search(r'museum|sangrahalaya', n) or 'museum' in typ.lower(): return 'museums'
    if re.search(r'librar|pustakalaya|granthalaya|bibliot', n): return 'libraries'
    if re.search(r'galler', n): return 'galleries'
    return 'archives'


def rows():
    s = get(PAGE); tb = s[s.find('<tbody'):s.find('</tbody>')]
    t = lambda h: ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', h)).split())
    for tr in re.findall(r'<tr>(.*?)</tr>', tb, re.S):
        td = re.findall(r'<td>(.*?)</td>', tr, re.S)
        a = re.search(r'href="([^"]+)"', td[0])
        yield dict(name=t(td[0]), type=t(td[1]), place=t(td[2]), state=t(td[3]), country=t(td[4]), url=html.unescape(a.group(1)).strip() if a else '')


def points():
    """name -> (lat, lon) from the My Maps page data: features look like ["<16 hex>", [[[lat, lon]]], ..., [["Name of Archives", [name], 1], ...]]."""
    v = get(MAP); m = re.search(r'var _pageData = "(.*?)";</script>', v, re.S)
    out = {}
    def walk(x):
        if not isinstance(x, list): return
        if len(x) > 5 and isinstance(x[0], str) and re.fullmatch(r'[0-9A-F]{16}', x[0]):
            try:
                lat, lon = x[1][0][0]; name = next(kv[1][0] for kv in x[5] if isinstance(kv, list) and kv[0] == 'Name of Archives')
                out.setdefault(norm(name, True), (round(lat, 4), round(lon, 4))); return
            except (TypeError, IndexError, StopIteration, ValueError): pass
        for y in x: walk(y)
    walk(json.loads(json.loads('"' + m.group(1) + '"')))
    return out


def km(a, b, c, d):
    p = math.pi / 180
    return 12742 * math.asin(math.sqrt(math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2))


def same(n1, ll1, n2, ll2):
    """Same place: the same name within 50 km (or no coordinates to check), or mostly the same words close by."""
    d = km(*ll1, *ll2) if ll2[0] is not None else None
    if n1 == n2: return d is None or d <= 50
    a, b = set(n1.split()), set(n2.split())
    j = len(a & b) / len(a | b) if a and b else 0
    return d is not None and (j >= .75 and d <= 25 or j >= .6 and d <= 2)


COUNTRY = {'United Kingdom (UK)': 'United Kingdom', 'United States of America (USA)': 'United States', 'USA': 'United States', 'Hong Kong (China)': 'Hong Kong'}


def main(guide):
    wall = json.load(open(f'data/{guide}.json'))[guide]
    world = json.load(open(f'data/world-{guide}.json'))[guide]
    known = [(norm(a['name']), (a.get('lat'), a.get('lon'))) for a in wall] + [(norm(w[0]), (w[1], w[2])) for w in world]
    by_name = {}
    for n, ll in known: by_name.setdefault(n, []).append(ll)
    pts, city = points(), {}
    all_rows = list(rows())
    for r in all_rows:  # a row missing from the map borrows the point of another row in the same city
        ll = pts.get(norm(r['name'], True))
        if ll and r['place']: city.setdefault((r['place'], r['country']), ll)
    out, skipped, dupes = [], 0, []
    for i, r in enumerate(all_rows):
        if guide_of(r['name'], r['type']) != guide: continue
        n = norm(r['name']); ll = pts.get(norm(r['name'], True)) or city.get((r['place'], r['country']))
        if not ll: skipped += 1; continue
        hit = next((k for k, kll in known if same(n, ll, k, kll)), None)
        if hit: dupes.append((r['name'], hit)); continue
        kind = next((k for k, rx in KIND.get(guide, []) if re.search(rx, r['type'], re.I)), OTHER[guide])
        out.append([r['name'], ll[0], ll[1], COUNTRY.get(r['country'], r['country']), f'iima{i}', kind, r['place'], r['state'], '', r['url'], r['type']])
    json.dump({'source': 'IIMA Archives, Archives on India', 'link': PAGE, 'count': len(out),
               'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind', 'city', 'state', 'image', 'url', 'type'], guide: out},
              open('data/iima.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{guide}: {len(out)} added, {len(dupes)} already on the guide, {skipped} with no place on the map', file=sys.stderr)
    for d in dupes: print('  dupe:', *d, sep=' | ', file=sys.stderr)


if __name__ == '__main__':
    assert norm('The Asiatic Society (Mumbai)') == 'asiatic society' and guide_of('Adyar Library and Research Centre', 'Institutional Archives') == 'libraries'
    main(sys.argv[1])
