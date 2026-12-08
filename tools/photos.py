"""Add a photo of the building or site to every place in the guide's data files that has one on Wikimedia Commons.

    python3 tools/photos.py data/world-<things>.json data/<things>.json

World rows: the Commons file Wikidata gives as the item's image (P18), in a new "image" column.
Wall entries have no Wikidata id, so each name is searched on Wikidata and the first hit with an image
and coordinates within 25 km of the entry is taken; the entry gets "photo" (a Commons file name) and "wikidata".
Only file names are stored; pages load the pictures from Commons, which hosts them under their own free licences.
Runs in the weekly world-layer Action; when Wikidata can't be reached, the photos already in the files are kept.
"""
import json, math, re, sys, time, urllib.parse, urllib.request

UA = {'User-Agent': 'wall-of-guides-photos/1.1 (open data project)'}


def call(url, data=None, tries=5):
    for attempt in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, data, {**UA, 'Accept': 'application/json, application/sparql-results+json'}), timeout=120).read())
        except Exception as error:
            print('photos: retry', error, file=sys.stderr)
            wait = getattr(error, 'headers', None) and error.headers.get('Retry-After')  # 429s say how long to wait
            time.sleep(int(wait) if wait and wait.isdigit() else 20 * (attempt + 1))
    return None


def images(qids):
    """P18 file name per item, in batches; a batch that fails is skipped."""
    got = {}
    for i in range(0, len(qids), 1500):
        q = f"SELECT ?a ?img WHERE {{ VALUES ?a {{ {' '.join('wd:' + x for x in qids[i:i + 1500])} }} ?a wdt:P18 ?img . }}"
        res = call('https://query.wikidata.org/sparql', urllib.parse.urlencode({'query': q}).encode())
        if res is None and i == 0:
            return None  # Wikidata unreachable from here
        if res is None:
            print('photos: skipped a batch', file=sys.stderr)
        for b in (res or {}).get('results', {}).get('bindings', []):
            got.setdefault(b['a']['value'].rsplit('/', 1)[1], file_name(b['img']['value']))
        time.sleep(2)
    return got


def file_name(url):
    return urllib.parse.unquote(url.rsplit('/', 1)[1]).replace('_', ' ')


def km(la1, lo1, la2, lo2):
    r = math.pi / 180
    h = math.sin((la2 - la1) * r / 2) ** 2 + math.cos(la1 * r) * math.cos(la2 * r) * math.sin((lo2 - lo1) * r / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def match(entry, entities):
    """First search hit that has an image and sits within 25 km of the entry."""
    for e in entities:
        claims = e.get('claims', {})
        img = [c['mainsnak'].get('datavalue', {}).get('value') for c in claims.get('P18', [])]
        pos = [c['mainsnak'].get('datavalue', {}).get('value') for c in claims.get('P625', [])]
        if img and img[0] and any(p and km(entry['lat'], entry['lon'], p['latitude'], p['longitude']) < 25 for p in pos):
            return e['id'], img[0]
    return None


def wall_photos(rows):
    api = 'https://www.wikidata.org/w/api.php?'
    found = tried = 0
    for a in rows:
        if a.get('lat') is None or a.get('approx'):
            continue
        hits = call(api + urllib.parse.urlencode({'action': 'wbsearchentities', 'search': a['name'], 'language': 'en', 'limit': 5, 'format': 'json'}))
        tried += 1
        if hits is None:
            if tried == 1:
                return None  # Wikidata unreachable from here
            continue
        ids = [h['id'] for h in hits.get('search', [])]
        if not ids:
            continue
        ents = call(api + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(ids), 'props': 'claims', 'format': 'json'})) or {}
        m = match(a, [ents.get('entities', {}).get(i, {}) for i in ids])
        if m:
            a['wikidata'], a['photo'] = m
            found += 1
        time.sleep(1)
    return found


def annotate(path):
    data = json.load(open(path))
    key = next(k for k, v in data.items() if isinstance(v, list) and k not in ('fields', 'days'))
    rows = data[key]
    if not rows:
        return
    if isinstance(rows[0], list):
        fields = data['fields']
        if 'image' not in fields:
            fields.append('image')
            for r in rows:
                r.append('')
        ii, wi = fields.index('image'), fields.index('wikidata')
        got = images([r[wi] for r in rows])
        if got is None:
            return print(path, 'Wikidata unreachable: photos kept')
        for r in rows:
            r[ii] = got.get(r[wi], '')
        print(path, f'{len(got)} of {len(rows)} with a photo')
    else:
        found = wall_photos(rows)
        if found is None:
            return print(path, 'Wikidata unreachable: photos kept')
        print(path, f'{found} of {len(rows)} wall entries with a photo')
    json.dump(data, open(path, 'w'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    assert file_name('http://commons.wikimedia.org/wiki/Special:FilePath/National%20Archives_of%20India.jpg') == 'National Archives of India.jpg'
    near = {'claims': {'P18': [{'mainsnak': {'datavalue': {'value': 'a.jpg'}}}], 'P625': [{'mainsnak': {'datavalue': {'value': {'latitude': 28.62, 'longitude': 77.22}}}}]}, 'id': 'Q1'}
    far = {**near, 'id': 'Q2', 'claims': {**near['claims'], 'P625': [{'mainsnak': {'datavalue': {'value': {'latitude': 51.5, 'longitude': 0}}}}]}}
    assert match({'lat': 28.6143, 'lon': 77.2167}, [far, near]) == ('Q1', 'a.jpg')
    for p in sys.argv[1:]:
        annotate(p)
