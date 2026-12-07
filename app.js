{
const KINDS = { national: 'Public and national', contemporary: 'Modern and contemporary', biennale: 'Biennials and festivals', photo: 'Photography', outdoor: 'Sculpture parks', artistrun: 'Artist-run and community', commercial: 'Commercial galleries', gallery: 'Other galleries' };
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const NE_NAME = { 'United States': 'United States of America', 'Vatican City': 'Vatican' };
const ANY = [['free', 'Free to visit, and free days'], ['tour', 'Tours, talks, residencies and late openings'], ['online', 'Explore online'], ['', 'Exhibitions through the year']];
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const col = k => `var(--${KINDS[k] ? k : 'gallery'})`;
const px = lon => (lon + 180) / 360 * GEO.W, py = lat => (GEO.N - Math.max(GEO.S, Math.min(GEO.N, lat))) / (GEO.N - GEO.S) * GEO.H;
const state = { kind: '', q: '', view: 'wall' };
let A = [], DAYS = [], WORLD = [], byId = {}, LOGOS = {};

const matches = a => (!state.kind || a.kind === state.kind || a.own === state.kind) && (!state.q || [a.name, a.city, a.country, a.about, ...a.events.map(e => e.t)].join(' ').toLowerCase().includes(state.q));
const shown = () => A.filter(matches);
const nextMonth = a => { const now = new Date().getMonth() + 1, ms = a.events.map(e => e.m).filter(Boolean); return ms.length ? ms.sort((x, y) => ((x - now + 12) % 12) - ((y - now + 12) % 12))[0] : null; };
const place = a => a.city === a.country ? esc(a.country) : `${esc(a.city)}, ${esc(a.country)}`;
const logo = (a, cls) => LOGOS[a.id] ? `<img class="${cls}" src="${esc(LOGOS[a.id].src)}" alt="" loading="lazy">` : '';
const ownTag = a => a.own === 'private' ? ' · private' : ' · public';
const kindTag = k => `<span class="kindtag"><i class="dot" style="background:${col(k)}"></i>${esc(KINDS[k] || 'Gallery')}</span>`;

function chips() {
  const counts = {}; for (const a of A) counts[a.kind] = (counts[a.kind] || 0) + 1;
  $('kinds').innerHTML = `<button type="button" class="fchip" data-k="" aria-pressed="${!state.kind}">All <small>${A.length}</small></button>` +
    ['public', 'private'].map(o => `<button type="button" class="fchip own" data-k="${o}" aria-pressed="${state.kind === o}">${o === 'public' ? 'Public' : 'Private'} <small>${A.filter(a => a.own === o).length}</small></button>`).join('') +
    Object.keys(KINDS).filter(k => counts[k]).map(k => `<button type="button" class="fchip" data-k="${k}" aria-pressed="${state.kind === k}"><i style="background:${col(k)}"></i>${esc(KINDS[k])} <small>${counts[k]}</small></button>`).join('');
}

function wall() {
  const list = shown(), regions = [...new Set(A.map(a => a.region))];
  const events = list.reduce((n, a) => n + a.events.length, 0);
  $('kpis').innerHTML = [[WORLD.length ? WORLD.length.toLocaleString() : '—', WORLD.length ? 'galleries on the world map' : 'world map layer: refreshed weekly'], [list.length, 'galleries on the wall'], [new Set(list.map(a => a.country)).size, 'countries'], [events, 'events and ways to visit']]
    .map(([b, s]) => `<div class="kpi"><b>${esc(b)}</b><span>${esc(s)}</span></div>`).join('');
  const box = a => { const m = nextMonth(a);
    return `<button type="button" class="box" data-id="${esc(a.id)}"><span class="lbl">${logo(a, 'lg')}<span class="nm">${esc(a.name)}</span><span class="pl">${place(a)}${a.founded ? ' · since ' + esc(a.founded) : ''}</span></span><span class="ft">${kindTag(a.kind)}<span class="nx">${m ? esc(MONTHS[m - 1].slice(0, 3)) : esc(a.events.length + ' way' + (a.events.length > 1 ? 's' : '') + ' in')}</span></span></button>`; };
  $('boxes').innerHTML = list.length ? regions.map(r => {
    const rs = list.filter(a => a.region === r).sort((x, y) => x.country.localeCompare(y.country) || x.name.localeCompare(y.name));
    return rs.length ? `<h2 class="region">${esc(r)} <small>${rs.length}</small></h2><div class="shelf">${rs.map(box).join('')}</div>` : '';
  }).join('') : '<p class="empty">No gallery matches. Clear the search or pick All.</p>';
}

function events() {
  const now = new Date().getMonth() + 1, list = shown(), q = state.q;
  const dayOk = d => !state.kind && (!q || d.t.toLowerCase().includes(q));
  const row = (e, a) => `<div class="ev${a ? '' : ' day'}"><span class="what">${e.u ? `<a href="${esc(e.u)}">${esc(e.t)}</a>` : esc(e.t)}${a ? `<button type="button" class="who" data-id="${esc(a.id)}">${esc(a.name)}, ${esc(a.city)}</button>` : '<span class="who">Galleries everywhere</span>'}</span>${e.when ? `<span class="when">${esc(e.when)}</span>` : ''}${a ? '' : '<span class="badge">Global</span>'}</div>`;
  $('months').innerHTML = Array.from({ length: 12 }, (_, i) => (now - 1 + i) % 12 + 1).map(m => {
    const rows = [...DAYS.filter(d => d.m === m && dayOk(d)).map(d => row(d)), ...list.flatMap(a => a.events.filter(e => e.m === m).map(e => row(e, a)))];
    return rows.length ? `<section class="month"><h3>${MONTHS[m - 1]}<small>${m === now ? 'this month' : ''}</small></h3><div>${rows.join('')}</div></section>` : '';
  }).join('') || '<p class="empty">No dated events match.</p>';
  $('anytime').innerHTML = ANY.map(([k, title]) => {
    const rows = list.flatMap(a => a.events.filter(e => !e.m && (k ? e.k === k : !ANY.some(([x]) => x && x === e.k))).map(e => row(e, a)));
    return rows.length ? `<div class="anyk"><h3>${esc(title)}</h3>${rows.join('')}</div>` : '';
  }).join('');
}

function detail(id) {
  const a = byId[id]; if (!a) return;
  const ev = a.events.map(e => `<li><span>${e.u ? `<a href="${esc(e.u)}">${esc(e.t)}</a>` : esc(e.t)}</span><span class="when">${esc(e.when || (e.m ? 'Usually ' + MONTHS[e.m - 1] : 'Any time'))}</span></li>`).join('');
  $('detail-content').innerHTML = `${logo(a, 'dlg')}${kindTag(a.kind)}<h2 id="d-name">${esc(a.name)}</h2><p class="meta">${place(a)}${a.founded ? ' · since ' + esc(a.founded) : ''}${ownTag(a)}${a.approx ? ` · on the map at ${esc(a.approx)} level` : ''}</p><p>${esc(a.about)}</p><h5 class="vh">When to visit</h5><ul>${ev}</ul>
    <div class="links">${a.url ? `<a href="${esc(a.url)}">Official site ›</a>` : ''}<a href="https://en.wikipedia.org/wiki/Special:Search?search=${encodeURIComponent(a.name)}">Wikipedia ›</a>${a.lat != null ? `<a href="#map" data-focus="${esc(a.id)}">Show on map ›</a>` : ''}</div>`;
  if (!$('detail').open) $('detail').showModal();
}

/* ---- map ---- */
const svg = $('svg'), NS = 'http://www.w3.org/2000/svg';
let vb = { x: 0, y: 0, w: GEO.W, h: GEO.H }, built = false, worldPath, dotLayer, raf = 0;
const node = (tag, attrs) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };
function buildMap() {
  built = true;
  const has = new Set(A.map(a => NE_NAME[a.country] || a.country));
  const g = node('g', {});
  for (const [name, d] of Object.entries(GEO.countries)) { const p = node('path', { d, class: 'land' + (has.has(name) ? ' has' : '') }); p.append(node('title', {})); p.firstChild.textContent = name; g.append(p); }
  worldPath = node('path', { class: 'w', d: '', fill: 'none', 'stroke-linecap': 'round', 'vector-effect': 'non-scaling-stroke' });
  worldPath.style.stroke = 'currentColor';
  dotLayer = node('g', {});
  svg.append(g, worldPath, dotLayer);
  if (WORLD.length) worldPath.setAttribute('d', WORLD.map(w => `M${px(w[2]).toFixed(1)} ${py(w[1]).toFixed(1)}h0`).join(''));
  setVB();
}
function dots() {
  if (!built) return;
  dotLayer.replaceChildren(...shown().filter(a => a.lat != null).map(a => { const c = node('circle', { class: 'c', cx: px(a.lon).toFixed(2), cy: py(a.lat).toFixed(2), r: 1, fill: col(a.kind), tabindex: 0, 'data-id': a.id, role: 'button', 'aria-label': `${a.name}, ${a.city}` }); return c; }));
  setVB();
}
function setVB() {
  vb.w = Math.max(GEO.W / 40, Math.min(GEO.W, vb.w)); vb.h = vb.w * GEO.H / GEO.W;
  vb.x = Math.max(-vb.w / 2, Math.min(GEO.W - vb.w / 2, vb.x)); vb.y = Math.max(-vb.h / 2, Math.min(GEO.H - vb.h / 2, vb.y));
  svg.setAttribute('viewBox', `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
  cancelAnimationFrame(raf); raf = requestAnimationFrame(afterMove);
}
function afterMove() {
  const k = GEO.W / vb.w, r = Math.min(6, 2.6 + k * .5) / (svg.getScreenCTM()?.a || 1);
  for (const c of dotLayer.children) c.setAttribute('r', r.toFixed(3));
  worldPath.style.strokeWidth = Math.min(4, 1.6 + k * .25) + 'px';
  worldPath.style.display = $('world-toggle').checked ? '' : 'none';
  const inside = (lat, lon) => { const x = px(lon), y = py(lat); return x >= vb.x && x <= vb.x + vb.w && y >= vb.y && y <= vb.y + vb.h; };
  const here = shown().filter(a => a.lat != null && inside(a.lat, a.lon)).sort((x, y) => x.name.localeCompare(y.name));
  const w = $('world-toggle').checked ? WORLD.filter(p => inside(p[1], p[2])).length : 0;
  $('inview-title').textContent = `In view: ${here.length} on the wall${w ? `, ${w.toLocaleString()} on Wikidata` : ''}`;
  $('inview').innerHTML = here.slice(0, 80).map(a => `<li><button type="button" data-id="${esc(a.id)}"><i class="dot" style="background:${col(a.kind)}"></i>${esc(a.name)}<span>${esc(a.city)}</span></button></li>`).join('') || '<li class="empty">Zoom out or move the map.</li>';
}
const toSvg = (cx, cy) => { const m = svg.getScreenCTM().inverse(); return { x: m.a * cx + m.c * cy + m.e, y: m.b * cx + m.d * cy + m.f }; };
function zoomAt(f, cx, cy) {
  const p = cx == null ? { x: vb.x + vb.w / 2, y: vb.y + vb.h / 2 } : toSvg(cx, cy);
  const w = Math.max(GEO.W / 40, Math.min(GEO.W, vb.w / f)), s = w / vb.w;
  vb = { x: p.x - (p.x - vb.x) * s, y: p.y - (p.y - vb.y) * s, w }; setVB();
}
function focus(a) { vb = { x: px(a.lon) - GEO.W / 16, y: py(a.lat) - GEO.H / 16, w: GEO.W / 8 }; setVB(); }
const ptrs = new Map(); let moved = 0, pinch = 0;
svg.addEventListener('wheel', e => { e.preventDefault(); zoomAt(Math.pow(1.0018, -e.deltaY), e.clientX, e.clientY); }, { passive: false });
svg.addEventListener('pointerdown', e => { svg.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY }); moved = 0; pinch = 0; svg.classList.add('drag'); });
svg.addEventListener('pointermove', e => {
  const last = ptrs.get(e.pointerId); if (!last) return;
  if (ptrs.size === 2) {
    const [a, b] = [...ptrs.values()], d0 = Math.hypot(a.x - b.x, a.y - b.y);
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const [c, d] = [...ptrs.values()], d1 = Math.hypot(c.x - d.x, c.y - d.y);
    if (d0) zoomAt(d1 / d0, (c.x + d.x) / 2, (c.y + d.y) / 2); moved += 10; pinch = 1; return;
  }
  const s = 1 / (svg.getScreenCTM()?.a || 1); vb.x -= (e.clientX - last.x) * s; vb.y -= (e.clientY - last.y) * s;
  moved += Math.abs(e.clientX - last.x) + Math.abs(e.clientY - last.y); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY }); setVB();
});
const up = e => { ptrs.delete(e.pointerId); if (!ptrs.size) svg.classList.remove('drag'); };
svg.addEventListener('pointerup', e => {
  up(e); if (moved > 6 || pinch) return;
  const hit = document.elementFromPoint(e.clientX, e.clientY), id = hit?.dataset?.id; if (id) return detail(id);
  if (!$('world-toggle').checked || !WORLD.length) return ($('pop').hidden = true);
  const p = toSvg(e.clientX, e.clientY), tol = 12 / (svg.getScreenCTM()?.a || 1);
  let best = null, bd = tol * tol;
  for (const w of WORLD) { const dx = px(w[2]) - p.x, dy = py(w[1]) - p.y, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = w; } }
  $('pop').hidden = !best;
  if (best) $('pop').innerHTML = `<b>${esc(best[0])}</b><br>${esc(best[3] || '')} · ${esc(KINDS[best[5]] || 'Gallery')} · from Wikidata<br><a href="https://www.wikidata.org/wiki/${esc(best[4])}">Open on Wikidata ›</a>`;
});
svg.addEventListener('pointercancel', up);
svg.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset?.id) detail(e.target.dataset.id); });
$('zin').onclick = () => zoomAt(1.6); $('zout').onclick = () => zoomAt(1 / 1.6); $('zreset').onclick = () => { vb = { x: 0, y: 0, w: GEO.W }; setVB(); };
$('world-toggle').onchange = afterMove;
new ResizeObserver(() => built && afterMove()).observe($('mapwrap'));

/* ---- routing and events ---- */
function render() { chips(); wall(); events(); dots(); }
function route() {
  const h = location.hash.slice(1) || 'wall', open = h.startsWith('g-') && h.slice(2);
  state.view = ['wall', 'map', 'events', 'about'].includes(h) ? h : state.view;
  for (const v of ['wall', 'map', 'events', 'about']) $(v).hidden = v !== state.view;
  for (const a of document.querySelectorAll('.tabs a')) a.toggleAttribute('aria-current', a.getAttribute('href') === '#' + state.view);
  $('kinds').hidden = state.view === 'about';
  if (state.view === 'map' && !built) { buildMap(); dots(); }
  if (state.view === 'map') afterMove();
  if (open) detail(open); else if ($('detail').open) $('detail').close();
}
document.addEventListener('click', e => {
  const k = e.target.closest('.fchip'); if (k) { state.kind = k.dataset.k; render(); return; }
  const f = e.target.closest('[data-focus]'); if (f) { $('detail').close(); const a = byId[f.dataset.focus]; setTimeout(() => { if (!built) { buildMap(); dots(); } focus(a); }, 0); return; }
  const b = e.target.closest('button[data-id]'); if (b) { if (state.view === 'map' && b.closest('.inview')) focus(byId[b.dataset.id]); detail(b.dataset.id); }
});
$('q').addEventListener('input', e => { state.q = e.target.value.trim().toLowerCase(); render(); });
$('detail').addEventListener('click', e => { if (e.target === $('detail')) $('detail').close(); });
addEventListener('hashchange', route);
document.addEventListener('error', e => { if (e.target.tagName === 'IMG') e.target.remove(); }, true);

Promise.all([fetch('data/galleries.json').then(r => r.json()), fetch('data/world-galleries.json').then(r => r.ok ? r.json() : { galleries: [] }).catch(() => ({ galleries: [] })), fetch('data/logos.json').then(r => r.ok ? r.json() : {}).catch(() => ({}))]).then(([wallData, world, logos]) => {
  LOGOS = logos;
  A = wallData.galleries.map(a => ({ ...a, events: a.events || [] })); DAYS = wallData.days || []; WORLD = world.galleries || [];
  byId = Object.fromEntries(A.map(a => [a.id, a]));
  $('n-wall').textContent = A.length; $('n-countries').textContent = new Set(A.map(a => a.country)).size;
  $('n-world').textContent = WORLD.length ? `${WORLD.length.toLocaleString()} as of ${world.retrieved}` : 'filled in by the weekly refresh';
  $('world-toggle').parentElement.hidden = !WORLD.length;
  $('map-note').textContent = `Coloured dots are the ${A.filter(a => a.lat != null).length} galleries on the wall. ${WORLD.length ? `Grey dots are the ${WORLD.length.toLocaleString()} art galleries on Wikidata with a location.` : 'A grey layer with every art gallery on Wikidata appears after the weekly refresh.'} Scroll or pinch to zoom, drag to move, tap a dot to open it.`;
  $('loading').hidden = true; render(); route();
}).catch(() => { $('loading').textContent = 'Could not load the galleries. Check your connection and reload.'; });

const swap = document.querySelector('.swap');
setInterval(() => { swap.classList.add('out'); setTimeout(() => { swap.textContent = swap.textContent === 'Wall' ? 'World' : 'Wall'; swap.classList.remove('out'); }, 250); }, 3500);
// On phones the brand row scrolls away and the tabs and chips stay pinned.
const pin = () => { document.querySelector('.fbar').style.top = matchMedia('(max-width: 760px)').matches ? -(document.querySelector('.brand').offsetHeight + 6) + 'px' : ''; };
addEventListener('resize', pin); pin();
if ('serviceWorker' in navigator && window.top === window && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
}
