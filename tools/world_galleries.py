"""Build data/world-galleries.json: every art gallery on Wikidata that has coordinates.

    python3 tools/world_galleries.py [out]

Galleries are items that are an instance of "art gallery" (Q1007870) or any of its subclasses. Wikidata is CC0.
Runs weekly in GitHub Actions (.github/workflows/world-galleries.yml); the sandbox this was written in
could not reach Wikidata, so the first run there is the first real test.
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date

# Closed, or no longer a place you can visit, though Wikidata does not say so yet (Om, 2026-12-10). Same list in all four walls.
CLOSED = {'Q7433553',    # Science Gallery Dublin, closed 2022
          'Q124618436'}  # Science Gallery Atlanta, now pop-ups only, no gallery

UA = {'User-Agent': 'wall-of-galleries-data/1.0 (open data project)', 'Accept': 'application/sparql-results+json'}
ROOT = 'Q1007870'
KINDS = [('science', r'science gallery|sciart'), ('photo', r'photo'), ('outdoor', r'sculpture|park|garden|outdoor|open-air'), ('artistrun', r'artist-run|artist run|cooperative|community|alternative|project space'),
         ('commercial', r'commercial|dealer|private|auction'), ('biennale', r'biennial|biennale|triennial|festival'), ('contemporary', r'contemporary|modern|kunsthalle|kunstverein'),
         ('national', r'national|public|state|municipal|city|regional|provincial|university')]


def sparql(query, tries=6):
    for attempt in range(tries):
        try:
            body = urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql', urllib.parse.urlencode({'query': query}).encode(), UA), timeout=120).read()
            return json.loads(body)['results']['bindings']
        except Exception as error:  # 429s and timeouts: back off
            print('retry', error, file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    raise SystemExit('Wikidata did not answer')


def qid(uri):
    return uri.rsplit('/', 1)[1]


def kind_of(label):
    for kind, pattern in KINDS:
        if re.search(pattern, label or '', re.I):
            return kind
    return 'gallery'


def main(out):
    classes = {qid(b['c']['value']): b.get('cLabel', {}).get('value', '') for b in sparql(
        f'SELECT ?c ?cLabel WHERE {{ ?c wdt:P279* wd:{ROOT} . SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}')}
    seen = {}
    for c, label in classes.items():
        rows = sparql(f'''SELECT ?a ?aLabel ?coord ?countryLabel WHERE {{ ?a wdt:P31 wd:{c} ; wdt:P625 ?coord .
          FILTER NOT EXISTS {{ ?a wdt:P576|wdt:P3999 [] }} OPTIONAL {{ ?a wdt:P17 ?country }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fr,es,de,it,pt,ru,ja,zh,hi". }} }}''')
        for b in rows:
            point = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b['coord']['value'])
            key = qid(b['a']['value'])
            name = b.get('aLabel', {}).get('value', key)
            if not point or key in seen or key in CLOSED or re.fullmatch(r'Q\d+', name):
                continue
            seen[key] = [name, round(float(point[2]), 4), round(float(point[1]), 4), b.get('countryLabel', {}).get('value', ''), key, kind_of(label)]
        time.sleep(0.3)
    assert len(seen) > 500, f'only {len(seen)} galleries: refusing to overwrite'
    json.dump({'source': 'Wikidata (CC0)', 'retrieved': date.today().isoformat(), 'count': len(seen), 'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind'],
               'galleries': sorted(seen.values())}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(seen), 'galleries from', len(classes), 'classes')


if __name__ == '__main__':
    assert kind_of('photography gallery') == 'photo' and kind_of('commercial art gallery') == 'commercial' and kind_of('art gallery') == 'gallery'
    main(sys.argv[1] if len(sys.argv) > 1 else 'data/world-galleries.json')
