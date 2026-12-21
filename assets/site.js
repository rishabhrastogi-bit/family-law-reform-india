/* FLRN site script. One file for every page. Nothing a visitor types or saves leaves their device. */
(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement;
const EXT = root.dataset.ext || '';
const is = name => document.body.classList.contains('p-' + name);
const BASE = is('404') && !EXT ? '/' : '';
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const phone = matchMedia('(max-width: 760px)');

/* 'judgments#id' -> the address this copy of the site uses */
const link = u => /^https?:|^tel:/.test(u) ? u
  : EXT ? u.replace(/^[\w-]+/, m => m + EXT)
  : /^index(?=$|[?#])/.test(u) ? (BASE || './') + u.slice(5) : BASE + u;
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const norm = s => s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f’‘']/g, '').replace(/[^\p{L}\p{N}₹]+/gu, ' ').trim();
const tokens = s => norm(s).split(' ').filter(t => t && !['v', 'vs', 'versus', 'and', 'the', 'of', 'in'].includes(t));

const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('flrn.' + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem('flrn.' + k, JSON.stringify(v)); return true; } catch { return false; } },
};

let toastTimer;
function toast(text, action, href) {
  let t = $('.toast');
  if (!t) { t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status'); document.body.append(t); }
  t.innerHTML = '<span>' + esc(text) + '</span>' + (action ? '<a href="' + esc(link(href)) + '">' + esc(action) + '</a>' : '');
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, action ? 5000 : 2600);
}

async function copy(text, done = 'Copied') {
  try { await navigator.clipboard.writeText(text); }
  catch {
    const a = document.createElement('textarea');
    a.value = text; a.style.cssText = 'position:fixed;opacity:0'; document.body.append(a); a.select();
    const ok = document.execCommand('copy'); a.remove();
    if (!ok) { toast('Copying is blocked here. Select the text and copy it.'); return; }
  }
  toast(done);
}

/* ------------------------------------------------ header, menus, dialogs */
/* A page opened from a link to one of its sections jumps straight there, instead of gliding down from the top. */
if (location.hash.length > 1) addEventListener('load', () => {
  const to = document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (to && !to.matches('.ruling, .step, .need')) to.scrollIntoView({block: 'start', behavior: 'instant'});
});
const onScroll = () => root.classList.toggle('scrolled', scrollY > 8);
addEventListener('scroll', onScroll, {passive: true}); onScroll();

const menus = $$('.nav details');
menus.forEach(d => d.addEventListener('toggle', () => { if (d.open) menus.forEach(o => { if (o !== d) o.open = false; }); }));
document.addEventListener('click', e => {
  menus.forEach(d => { if (d.open && (!d.contains(e.target) || e.target.closest('.drop a'))) d.open = false; });
});

const openDialog = id => {
  const d = document.getElementById(id);
  if (!d || d.open) return;
  menus.forEach(m => { m.open = false; });
  d.showModal();
  if (id === 'search') startSearch();
};
$$('[data-open]').forEach(b => b.addEventListener('click', () => openDialog(b.dataset.open)));
$$('dialog').forEach(d => d.addEventListener('click', e => {
  if (e.target === d || e.target.closest('[data-close]') || e.target.closest('a')) d.close();
}));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') menus.forEach(d => { if (d.open) { d.open = false; $('summary', d).focus(); } });
  if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest('input, textarea, select') && !$('dialog[open]')) {
    e.preventDefault(); openDialog('search');
  }
});

/* ------------------------------------------------ search across the whole site */
let index, courts, searchReady;
const box = $('#search input'), results = $('#results');
const GROUPS = [['Help', 'Get help', 4], ['Step', 'Steps', 4], ['Ruling', 'Rulings', 6], ['Court', 'Court video links', 5],
  ['Page', 'Pages', 4], ['Petition', 'Petitions', 3], ['Coalition', 'Coalition', 3], ['Advocate', 'Advocates', 3], ['Timeline', 'Timeline', 3]];
const START = [['Police are at my door', 'police-at-your-door'], ['I can’t see my child', 'legal-roadmap#husband-3'],
  ['Find my court’s video link', 'court-vc-links'], ['Free legal help near me', 'legal-roadmap#free-legal-help'],
  ['Arnesh Kumar ruling on arrests', 'judgments#arnesh-kumar-v-state-of-bihar']];

function startSearch() {
  box.select();
  if (!searchReady) {
    searchReady = fetch(BASE + 'assets/search.json').then(r => r.json()).then(d => {
      index = d.map(x => ({...x, a: norm(x.n), b: norm(x.s + ' ' + (x.k || ''))}));
    }).catch(() => { index = []; });
  }
  searchReady.then(search);
}

const judgesFrom = csv => {
  const rows = csv.split(/\r?\n/).map(l => (l.match(/("([^"]|"")*"|[^,]*)(,|$)/g) || []).map(v => v.replace(/,$/, '').replace(/^"|"$/g, '').replace(/""/g, '"')));
  const [n, r, d] = ['Judge Name', 'Designation', 'District/Complex'].map(h => rows[0].indexOf(h));
  return rows.slice(1).filter(x => x[n]).map(x => ({t: 'Court', n: x[n], s: x[r] + '. ' + x[d] + ', Delhi', u: 'court-vc-links?q=' + encodeURIComponent(x[n]), a: norm(x[n]), b: norm(x[d] + ' ' + x[r] + ' delhi judge')}));
};

/* The court list changes every week, so it is read from the live data files, never copied into the search index. */
function loadCourts() {
  courts ??= Promise.all([
    fetch(BASE + 'data/india-district-courts.json').then(r => r.json()).then(d => d.courts),
    fetch(BASE + 'data/delhi-court-vc-links.csv').then(r => r.text()),
  ]).then(([list, csv]) => [
    ...list.map(c => ({t: 'Court', n: c.court, s: c.state, u: 'court-vc-links?q=' + encodeURIComponent(c.court), a: norm(c.court), b: norm(c.state)})),
    ...judgesFrom(csv),
  ]).catch(() => []);
  return courts;
}

const rank = (x, q) => {
  let score = 0;
  for (const t of q) {
    const i = x.a.indexOf(t);
    if (i === 0 || (i > 0 && x.a[i - 1] === ' ')) score += 6;
    else if (i > 0) score += 3;
    else if (x.b.includes(t)) score += 1;
    else return 0;
  }
  return score;
};

async function search() {
  const raw = box.value.trim(), q = tokens(raw);
  if (!index) return;
  if (!q.length) {
    results.innerHTML = '<h3>Start here</h3>' + START.map(([n, u]) => '<a href="' + esc(link(u)) + '"><b>' + esc(n) + '</b></a>').join('');
    return;
  }
  let pool = index;
  if (raw.length > 2) { const list = await loadCourts(); if (box.value.trim() !== raw) return; pool = index.concat(list); }
  const hits = pool.map(x => [rank(x, q), x]).filter(h => h[0]).sort((a, b) => b[0] - a[0]);
  const best = t => Math.max(0, ...hits.filter(h => h[1].t === t).map(h => h[0]));
  const order = GROUPS.map((g, i) => [g, best(g[0]), i]).filter(g => g[1]).sort((a, b) => b[1] - a[1] || a[2] - b[2]);
  results.innerHTML = order.map(([[type, title, max]]) => {
    const mine = hits.filter(h => h[1].t === type).map(h => h[1]);
    return '<h3>' + title + '</h3>' + mine.slice(0, max).map(x => '<a href="' + esc(link(x.u)) + '"><b>' + esc(x.n) + '</b><small>' + esc(x.s || '') + '</small></a>').join('')
      + (type === 'Ruling' && mine.length > max ? '<a href="' + esc(link('judgments?q=' + encodeURIComponent(raw))) + '"><b>See all ' + mine.length + ' rulings</b></a>' : '');
  }).join('') || '<p class="none">Nothing matches “' + esc(raw) + '”. Try one word, such as ‘custody’, ‘bail’ or the name of your district.</p>';
  results.scrollTop = 0;
}
if (box) {
  box.addEventListener('input', search);
  $('#search').addEventListener('keydown', e => {
    const all = $$('a', results), at = all.findIndex(a => a.classList.contains('on'));
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      const to = all[Math.max(0, Math.min(all.length - 1, at + (e.key === 'ArrowDown' ? 1 : -1)))];
      all.forEach(a => a.classList.toggle('on', a === to));
      to?.scrollIntoView({block: 'nearest'});
    } else if (e.key === 'Enter' && e.target === box && all.length) { e.preventDefault(); (all[at] || all[0]).click(); }
  });
}

/* ------------------------------------------------ home: the climb */
const climb = $('#climb');
if (climb) {
  const img = $('.art-frame img', climb), frame = $('.art-frame', climb);
  const panels = $$('.climb-panel', climb), stairs = $$('.stairs button', climb);
  const upright = matchMedia('(max-width: 760px), (max-width: 1100px) and (orientation: portrait)');      // same rule as in site.css and the picture tag
  let at = 0;
  const place = jump => {
    const W = frame.clientWidth, H = frame.clientHeight, tall = upright.matches;
    const src = tall ? {x: 760, w: 700} : {x: 0, w: 1672}, h = 1020;      // the phone picture is a crop of the wide one
    const base = Math.max(W / src.w, H / h), p = panels[at].dataset;
    const zoom = at ? (tall ? 1.7 : 2.15) : 1, s = base * zoom;
    const hold = (v, size, view) => Math.min(0, Math.max(view - size * s, v));
    const floor = at && tall ? H * .58 : H;       // on a phone the words cover the lower part, so the picture may end behind them
    const x = at ? (tall ? .5 : .7) * W - (p.x - src.x) * s : tall ? W / 2 - (1120 - src.x) * s : W - src.w * s;
    const y = at ? (tall ? .3 : .5) * H - p.y * s : 0;
    if (jump) img.style.transition = 'none';
    img.style.setProperty('--w', src.w * base + 'px');
    img.style.setProperty('--h', h * base + 'px');
    img.style.setProperty('--tx', hold(x, src.w, W) + 'px');
    img.style.setProperty('--ty', hold(y, h, floor) + 'px');
    img.style.setProperty('--s', zoom);
    img.classList.add('ready');
    if (jump) { img.offsetWidth; img.style.transition = ''; }
  };
  const go = (i, focus) => {
    at = Math.max(0, Math.min(panels.length - 1, i));
    climb.classList.add('moved');
    panels.forEach((p, k) => { p.classList.toggle('on', k === at); p.inert = k !== at; });
    stairs.forEach((b, k) => { b.classList.toggle('done', k < at); k === at ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current'); });
    place(calm.matches);
    if (focus) ($('[data-next]', panels[at]) || $('.btn', panels[at]))?.focus({preventScroll: true});
  };
  panels.forEach((p, k) => { p.inert = k !== 0; });
  place(true);
  addEventListener('resize', () => place(true));
  stairs.forEach((b, i) => {
    b.addEventListener('click', () => go(i));
    b.addEventListener('keydown', e => {
      const d = {ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1}[e.key];
      if (d) { e.preventDefault(); go(at + d); stairs[at].focus(); }
    });
  });
  climb.addEventListener('click', e => { if (e.target.closest('[data-next]')) go(at + 1, true); });
  let sx = 0, sy = 0;
  climb.addEventListener('touchstart', e => { sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, {passive: true});
  climb.addEventListener('touchend', e => {
    const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 2) go(at + (dx < 0 ? 1 : -1));
  }, {passive: true});
}

/* ------------------------------------------------ home: what do you need */
const needs = $('#needs');
if (needs) {
  const btns = $$('.need-btn', needs), panel = b => document.getElementById(b.getAttribute('aria-controls'));
  const show = b => btns.forEach(x => { x.setAttribute('aria-expanded', x === b); panel(x).hidden = x !== b; });
  const fromHash = () => {
    const b = location.hash.startsWith('#need-') && $(location.hash + ' .need-btn');
    if (!b) return false;
    show(b);
    (phone.matches ? b : needs).scrollIntoView({block: 'start'});
    return true;
  };
  $$('[data-closed]', needs).forEach(p => p.removeAttribute('data-closed'));
  if (!fromHash()) show(phone.matches ? null : btns[0]);
  addEventListener('hashchange', fromHash);
  phone.addEventListener('change', () => { if (!phone.matches && !btns.some(b => b.getAttribute('aria-expanded') === 'true')) show(btns[0]); });
  btns.forEach(b => b.addEventListener('click', () => {
    const before = b.getBoundingClientRect().top;
    show(phone.matches && b.getAttribute('aria-expanded') === 'true' ? null : b);
    if (phone.matches) scrollBy({top: b.getBoundingClientRect().top - before, behavior: 'instant'});   // keep the tapped line under the finger
  }));
}

/* ------------------------------------------------ rulings: case file, search, filters */
const file = () => store.get('casefile', {title: '', items: []});
const badge = () => { const n = file().items.length, el = $('#cf-n'); if (el) { el.textContent = n; el.hidden = !n; } };
badge();
addEventListener('storage', badge);

const read = card => {
  const t = s => $(s, card)?.textContent.trim() || '', a = $('h3 a, h2 a', card);
  return {id: card.id, name: a.textContent.trim(), url: a.href, court: t('.ruling-meta b'), when: t('.ruling-meta time'), cite: t('.cite'), sum: t('.sum'), label: $('.ruling-links a', card).textContent.trim()};
};
const cite = r => [r.name, r.cite, r.court, r.when].filter(Boolean).join(', ') + '\n' + r.url;

const list = $('#rulings');
if (list) {
  const cards = $$('.ruling', list), form = $('#jtools form'), more = $('#jmore'), STEP = 20;
  const texts = new Map(cards.map(c => [c, norm($('.ruling-meta', c).textContent + ' ' + $('div + div', c).textContent)]));
  const chips = is('judgments') ? $$('#topics .chip') : [];
  const params = new URLSearchParams(location.search);
  let limit = STEP, topic = params.get('topic') || '';

  const paint = () => {
    const saved = new Set(file().items.map(i => i.id));
    cards.forEach(c => { const b = $('.save', c), on = saved.has(c.id); b.setAttribute('aria-pressed', on); $('span', b).textContent = on ? 'Saved' : 'Save'; });
  };
  const apply = sync => {
    const q = tokens(form.q.value), court = form.court.value, year = form.year.value, lm = form.landmark.checked;
    const hits = cards.filter(c => (!topic || c.dataset.t.split(' ').includes(topic)) && (!year || c.dataset.y === year) && (!lm || c.dataset.l)
      && (!court || c.dataset.c === court || $('.ruling-meta b', c).textContent === court) && q.every(t => texts.get(c).includes(t)));
    const shown = new Set(hits.slice(0, limit));
    cards.forEach(c => { c.hidden = !shown.has(c); });
    list.classList.add('ready');
    const all = hits.length === cards.length;
    $('#jcount').textContent = all ? cards.length + ' rulings, newest first' : hits.length + (hits.length === 1 ? ' ruling matches' : ' rulings match');
    more.hidden = hits.length <= limit;
    more.textContent = 'Show ' + Math.min(STEP, hits.length - limit) + ' more';
    $('#jempty').hidden = hits.length > 0;
    chips.forEach(a => a.dataset.topic === topic ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    if (sync) {
      const p = new URLSearchParams();
      if (form.q.value.trim()) p.set('q', form.q.value.trim());
      if (topic) p.set('topic', topic);
      if (court) p.set('court', court);
      if (year) p.set('year', year);
      if (lm) p.set('landmark', '1');
      try { history.replaceState(null, '', location.pathname + (String(p) && '?' + p)); } catch { /* some previews do not allow it */ }
    }
    return hits;
  };
  const reset = () => { form.q.value = form.court.value = form.year.value = ''; form.landmark.checked = false; topic = ''; limit = STEP; };
  const jump = () => {
    const c = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!c || !c.matches('.ruling')) return false;
    reset();
    limit = Math.ceil((cards.indexOf(c) + 1) / STEP) * STEP;
    apply();
    cards.forEach(x => x.classList.toggle('hit', x === c));
    const seek = () => c.scrollIntoView({block: 'start', behavior: 'instant'});
    seek(); requestAnimationFrame(() => { seek(); requestAnimationFrame(seek); });
    return true;
  };

  form.q.value = params.get('q') || '';
  form.court.value = params.get('court') || ''; if (form.court.selectedIndex < 0) form.court.value = '';
  form.year.value = params.get('year') || ''; if (form.year.selectedIndex < 0) form.year.value = '';
  form.landmark.checked = params.has('landmark');
  if (!jump()) apply();
  paint();
  addEventListener('hashchange', jump);
  addEventListener('pageshow', paint);
  form.addEventListener('input', () => { limit = STEP; apply(true); });
  form.addEventListener('submit', e => { e.preventDefault(); form.q.blur(); });
  form.addEventListener('reset', e => { e.preventDefault(); reset(); apply(true); });
  $('#jclear').addEventListener('click', () => { reset(); apply(true); form.q.focus(); });
  more.addEventListener('click', () => {
    const last = cards.filter(c => !c.hidden).pop();
    limit += STEP; apply();
    let next = last; do { next = next?.nextElementSibling; } while (next && next.hidden);
    $('h3 a', next || last)?.focus({preventScroll: true});
  });
  chips.forEach(a => a.addEventListener('click', e => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault(); topic = a.dataset.topic; limit = STEP; apply(true);
  }));
  list.addEventListener('click', e => {
    const card = e.target.closest('.ruling');
    if (e.target.closest('[data-cite]')) copy(cite(read(card)), 'Citation copied');
    if (!e.target.closest('.save')) return;
    const f = file(), had = f.items.some(i => i.id === card.id);
    f.items = had ? f.items.filter(i => i.id !== card.id) : [...f.items, {...read(card), note: ''}];
    if (!store.set('casefile', f)) { toast('This browser does not allow saving.'); return; }
    paint(); badge();
    had ? toast('Removed from your case file') : toast('Saved to your case file', 'Open it', 'case-file');
  });
}

/* ------------------------------------------------ the case file page */
if ($('#cf')) {
  let f = file(), undo;
  const ol = $('#cf-list'), title = $('#cf-title');
  const draw = () => {
    $('#cf').hidden = !f.items.length; $('#cf-empty').hidden = !!f.items.length;
    $('#cf-count').textContent = f.items.length + (f.items.length === 1 ? ' ruling' : ' rulings') + ' saved on this device';
    title.value = f.title || '';
    ol.innerHTML = f.items.map((r, i) => '<li class="cf-item" data-id="' + esc(r.id) + '"><b>' + (i + 1) + '</b><div><h3><a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.name) + '</a></h3>'
      + '<p class="mute">' + esc([r.court, r.when, r.cite].filter(Boolean).join(' · ')) + '</p><p style="margin-top:.5rem">' + esc(r.sum) + '</p>'
      + (r.gone ? '<p class="old">This ruling is no longer on our site. Check it before you use it.</p>' : '')
      + '<p class="cf-url small">' + esc(r.label) + ': ' + esc(r.url) + '</p>'
      + '<label class="field">Your note<textarea rows="3" placeholder="Why it helps my case">' + esc(r.note || '') + '</textarea></label>'
      + '<div class="no-print"><button class="linkbtn" type="button" data-up' + (i ? '' : ' hidden') + '>Move up</button> &nbsp; <button class="linkbtn" type="button" data-del>Remove</button></div></div></li>').join('');
    badge();
  };
  const save = () => store.set('casefile', f);
  title.addEventListener('input', () => { f.title = title.value; save(); });
  ol.addEventListener('input', e => { const r = f.items.find(i => i.id === e.target.closest('li').dataset.id); r.note = e.target.value; save(); });
  ol.addEventListener('click', e => {
    const li = e.target.closest('li'), i = li && f.items.findIndex(r => r.id === li.dataset.id);
    if (e.target.closest('[data-del]')) { f.items.splice(i, 1); save(); draw(); toast('Removed'); }
    if (e.target.closest('[data-up]')) { f.items.splice(i - 1, 0, f.items.splice(i, 1)[0]); save(); draw(); }
  });
  $('#cf-copy').addEventListener('click', () => copy((f.title ? f.title + '\n\n' : '') + f.items.map((r, i) => (i + 1) + '. ' + cite(r) + (r.note ? '\nNote: ' + r.note : '')).join('\n\n'), 'List copied'));
  $('#cf-clear').addEventListener('click', e => {
    if (!undo) { undo = setTimeout(() => { undo = 0; e.target.textContent = 'Empty it'; }, 4000); e.target.textContent = 'Press again to empty it'; return; }
    clearTimeout(undo); undo = 0; e.target.textContent = 'Empty it'; f = {title: '', items: []}; save(); draw();
  });
  draw();
  /* Refresh what was saved from today's page, in case a summary or link has been corrected since. */
  if (f.items.length) fetch(link('judgments')).then(r => r.ok ? r.text() : Promise.reject()).then(h => {
    const d = new DOMParser().parseFromString(h, 'text/html');
    if (!$('.ruling', d)) return;
    f.items = f.items.map(r => { const c = d.getElementById(r.id); return c ? {...read(c), note: r.note} : {...r, gone: true}; });
    save();
    if (!document.activeElement.closest('#cf')) draw();
  }).catch(() => {});
}

/* ------------------------------------------------ legal roadmap */
const paths = $$('[role=tabpanel]');
if (paths.length) {
  const tabs = $$('[role=tab]'), all = $('#all-steps');
  const open = who => {
    tabs.forEach(t => { const on = t.id === 'tab-' + who; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; });
    paths.forEach(p => { p.hidden = p.id !== 'path-' + who; });
  };
  const step = (id, move) => {
    const s = document.getElementById(id);
    if (!s || !s.matches('.step')) return false;
    const p = s.closest('[role=tabpanel]');
    open(p.id.slice(5));
    $$('.step', p).forEach(x => x.classList.toggle('on', x === s));
    $$('.rail a', p).forEach(a => a.hash === '#' + id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    const ul = $('.rail ul', p), cur = $('.rail [aria-current]', p);
    if (ul.scrollWidth > ul.clientWidth) ul.scrollTo({left: cur.offsetLeft - ul.clientWidth / 2 + cur.offsetWidth / 2, behavior: 'instant'});
    if (move) (phone.matches && !$('.steps', p).classList.contains('all') ? p : s).scrollIntoView({block: 'start', behavior: 'instant'});
    return true;
  };
  open('husband');
  step(location.hash.slice(1), true);
  addEventListener('hashchange', () => step(location.hash.slice(1), true));
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => open(t.id.slice(4)));
    t.addEventListener('keydown', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { const o = tabs[1 - i]; open(o.id.slice(4)); o.focus(); } });
  });
  all.addEventListener('click', () => {
    const on = all.getAttribute('aria-pressed') !== 'true';
    all.setAttribute('aria-pressed', on); all.textContent = on ? 'One step at a time' : 'Show every step';
    $$('.steps').forEach(s => s.classList.toggle('all', on));
  });
}

/* ------------------------------------------------ timeline */
const time = $('#timeline');
if (time) {
  const lanes = $$('#lane-filter .chip'), all = $('#open-all');
  const draw = () => {
    let col = 2;
    const on = lanes.filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.lane);
    time.style.setProperty('--n', on.length || 1);
    lanes.forEach((b, i) => {
      const k = b.dataset.lane, show = on.includes(k);
      time.style.setProperty('--c-' + k, show ? col++ : 2);
      $$('.lane[data-lane="' + k + '"]', time).forEach(l => { l.hidden = !show; });
      $$('.lane-heads > div', time)[i].hidden = !show;
    });
    $$('.yr', time).forEach(y => { y.hidden = !$$('.lane', y).some(l => !l.hidden); });
  };
  lanes.forEach(b => b.addEventListener('click', () => {
    b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true');
    if (!lanes.some(x => x.getAttribute('aria-pressed') === 'true')) lanes.forEach(x => x.setAttribute('aria-pressed', 'true'));
    draw();
  }));
  all.addEventListener('click', () => {
    const on = all.getAttribute('aria-pressed') !== 'true';
    all.setAttribute('aria-pressed', on); all.textContent = on ? 'Close everything' : 'Open everything';
    $$('.ev', time).forEach(d => { d.open = on; });
  });
}

/* ------------------------------------------------ small shared tools */
$$('[data-filter]').forEach(bar => {
  const items = $$(bar.dataset.filter + ' [data-k]');
  $$('.chip', bar).forEach(b => b.addEventListener('click', () => {
    $$('.chip', bar).forEach(x => x.setAttribute('aria-pressed', x === b));
    items.forEach(i => { i.hidden = b.dataset.f !== 'all' && !i.dataset.k.split(' ').includes(b.dataset.f); });
  }));
});
$$('[data-copy]').forEach(b => b.addEventListener('click', () => copy($(b.dataset.copy).innerText.trim())));
$$('[data-print]').forEach(b => b.addEventListener('click', () => print()));
$$('[data-share]').forEach(b => b.addEventListener('click', () => {
  const url = location.href.split('#')[0];
  navigator.share ? navigator.share({title: document.title, url}).catch(() => {}) : copy(url, 'Link copied. Paste it in a message.');
}));
$$('[data-big]').forEach(b => b.addEventListener('click', () => {
  const d = document.createElement('dialog');
  d.className = 'bigtext'; d.setAttribute('aria-label', 'What to say, in large letters');
  d.innerHTML = '<p>' + esc($(b.dataset.big).textContent.trim()) + '</p><button class="btn btn-ink" type="button">Close</button>';
  document.body.append(d); d.showModal();
  d.addEventListener('close', () => { d.remove(); b.focus(); });
  $('button', d).addEventListener('click', () => d.close());
}));
addEventListener('beforeprint', () => $$('details').forEach(d => { if (!d.open && !d.closest('.nav')) { d.open = true; d.dataset.was = '1'; } }));
addEventListener('afterprint', () => $$('details[data-was]').forEach(d => { d.open = false; delete d.dataset.was; }));

$$('[data-ticks]').forEach(ul => {
  const key = 'ticks.' + ul.dataset.ticks, boxes = $$('input', ul), on = store.get(key, []);
  boxes.forEach((b, i) => { b.checked = on.includes(i); });
  ul.addEventListener('change', () => store.set(key, boxes.flatMap((b, i) => b.checked ? [i] : [])));
});

/* ------------------------------------------------ evidence: fingerprint a file, on this device */
const pick = $('#hash-file');
if (pick) pick.addEventListener('change', async () => {
  const f = pick.files[0], out = $('#hash-out');
  if (!f) return;
  out.hidden = false;
  const say = t => { out.innerHTML = '<p><strong>' + esc(t) + '</strong></p>'; };
  if (!window.crypto?.subtle) return say('This works only on the secure (https) version of the site.');
  if (f.size > 1.5e9) return say('This file is too big for a browser. Use a ‘SHA-256 checksum’ app instead.');
  say('Reading ' + f.name + '…');
  try {
    const sum = [...new Uint8Array(await crypto.subtle.digest('SHA-256', await f.arrayBuffer()))].map(b => b.toString(16).padStart(2, '0')).join('');
    const when = d => d.toLocaleString('en-IN', {dateStyle: 'long', timeStyle: 'long'});
    const rows = [['File', f.name], ['Size', f.size.toLocaleString('en-IN') + ' bytes'], ['SHA-256 fingerprint', sum], ['Made on', when(new Date())], ['File last changed', when(new Date(f.lastModified))]];
    const text = rows.map(r => r.join(': ')).join('\n') + '\nMade on this device with the FLRN fingerprint tool. The file was not uploaded or changed.';
    out.innerHTML = '<dl>' + rows.map(([k, v]) => '<div><dt>' + k + '</dt><dd' + (k.startsWith('SHA') ? ' class="mono"' : '') + '>' + esc(v) + '</dd></div>').join('') + '</dl>'
      + '<div class="btn-row"><button class="btn btn-ink" type="button" data-a="save">Save this record</button><button class="btn btn-line" type="button" data-a="copy">Copy it</button></div>'
      + '<p class="small">This is your own dated note. You still need the Section 63 certificate.</p>';
    $('[data-a=copy]', out).addEventListener('click', () => copy(text, 'Record copied'));
    $('[data-a=save]', out).addEventListener('click', () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([text], {type: 'text/plain'})); a.download = 'fingerprint-' + f.name.replace(/[^\w.-]+/g, '_') + '.txt'; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    });
  } catch { say('This file could not be read. Try again with the original file.'); }
  pick.value = '';
});

/* ------------------------------------------------ draft with AI: prompt builder */
const pf = $('#prompt-form');
if (pf) {
  const STATES = 'Andaman and Nicobar Islands|Andhra Pradesh|Arunachal Pradesh|Assam|Bihar|Chandigarh|Chhattisgarh|Dadra and Nagar Haveli and Daman and Diu|Delhi|Goa|Gujarat|Haryana|Himachal Pradesh|Jammu and Kashmir|Jharkhand|Karnataka|Kerala|Ladakh|Lakshadweep|Madhya Pradesh|Maharashtra|Manipur|Meghalaya|Mizoram|Nagaland|Odisha|Puducherry|Punjab|Rajasthan|Sikkim|Tamil Nadu|Telangana|Tripura|Uttar Pradesh|Uttarakhand|West Bengal'.split('|');
  pf.state.innerHTML = '<option value="">Choose</option>' + STATES.map(s => '<option>' + s + '</option>').join('');
  const build = () => {
    const m = (v, blank) => '<mark>' + esc(v || '[' + blank + ']') + '</mark>';
    const d = (v, b) => m(v && new Date(v + 'T00:00').toLocaleDateString('en-IN', {day: 'numeric', month: 'long', year: 'numeric'}), b);
    $('#prompt-out').innerHTML = 'I need to draft this for filing in a Family Court in India: ' + m(pf.type.value) + ', under ' + m(pf.type.selectedOptions[0].dataset.law) + '.\n\nMy situation:\n- I am the ' + m(pf.role.value)
      + '\n- Date of marriage: ' + d(pf.married.value, 'date') + '\n- Date of separation: ' + d(pf.separated.value, 'date') + '\n- Children: ' + m(pf.children.value.trim(), 'number and ages, no names')
      + '\n- What has happened: ' + m(pf.facts.value.trim(), 'a short description') + '\n- What I want: ' + m(pf.want.value.trim(), 'the exact order you want') + '\n- State where I will file: ' + m(pf.state.value, 'state')
      + '\n\nPlease draft it in standard Indian Family Court format with:\n1. The correct heading and cause title\n2. Numbered paragraphs for the facts\n3. A grounds section\n4. A prayer clause\n5. A verification'
      + '\n\nWrite ‘the husband’, ‘the wife’ and ‘the child’ instead of names. I will fill those in myself.\n\nImportant: list every case you cite separately at the end, so I can check each one on Indian Kanoon before I file. If you are not certain a case exists, leave it out.';
  };
  pf.addEventListener('input', build); pf.addEventListener('submit', e => e.preventDefault()); build();
}
})();
