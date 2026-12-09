# Wall of Galleries

[![Wall of Galleries: a world map of the galleries in the guide](assets/og.png)](https://servantsofknowledge.github.io/wall-of-galleries/)

**The world's art galleries on one wall and one map, with the biennials, art fairs, gallery weekends and free days when anyone can walk in.**

It is a sister of **[Wall of Archives](https://servantsofknowledge.github.io/wall-of-archives/)**, **[Wall of Museums](https://servantsofknowledge.github.io/wall-of-museums/)** and **[Wall of Libraries](https://servantsofknowledge.github.io/wall-of-libraries/)**, and is built the same way: one static site, no account, no ads, works offline after the first visit.

## What you can do with it

| You want to… | Where to go |
|---|---|
| Browse galleries by region, as a wall of frames | **Wall** |
| Filter by kind: public and national, modern and contemporary, biennials, photography, sculpture parks, artist-run, commercial; or public and private | The chips under the tabs |
| See every gallery on a world map, zoom into a city, see what's in view | **Map** |
| Find what's on this month and next: biennials, fairs, gallery weekends, world days | **Events** |
| Find free days, tours, late openings and online collections | **Events → Any time** |
| Open a gallery: what it shows, when to visit, its site | Tap a frame or a dot |

Links are shareable: `#map`, `#events`, and `#g-kmb` opens one gallery.

## Two layers

- **The wall** (`data/galleries.json`, built by `tools/galleries.py`): a hand-picked list of 83 galleries, biennials and sculpture parks in 41 countries, from NGMA, Kiran Nadar Museum of Art, Chitra Santhe and the Kochi-Muziris Biennale to the Uffizi, Tate Modern, documenta, Zeitz MOCAA, Inhotim and the Art Gallery of New South Wales. Event months are the usual month; biennials skip years.
- **The world map** (`data/world-galleries.json`, built by `tools/world_galleries.py`): every item on Wikidata that is an art gallery (Q1007870 or any subclass) and has coordinates, refreshed weekly by `.github/workflows/world-galleries.yml`. It ships empty: run the workflow once to fill it.

Logos are fetched from each gallery's own site by `.github/workflows/logos.yml`.

## Run it

Any static server: `python3 -m http.server` in this folder, then open http://localhost:8000. To publish, turn on GitHub Pages from the root of the main branch.

## Add a gallery or an event

Add a row to `A` (or an event to `DAYS`) in `tools/galleries.py`, run `python3 tools/galleries.py`, and open a pull request. Galleries added on Wikidata reach the map at the next weekly refresh.

## Licence

Code: MIT. Data: see [LICENSE-DATA.md](LICENSE-DATA.md).
