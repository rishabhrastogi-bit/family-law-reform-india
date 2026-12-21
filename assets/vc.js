/* Court video link finder. Reads the files in data/, which are refreshed every week. */
(() => {
'use strict';
const $ = s => document.querySelector(s);
const stateSel = $('#vc-state'), courtSel = $('#vc-court'), judgeSel = $('#vc-judge'), q = $('#vc-q');
const out = $('#vc-results'), panel = $('#vc-panel'), status = $('#vc-status'), more = $('#vc-more');
if (!stateSel) return;
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const norm = s => String(s).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const safe = u => /^https?:\/\//i.test(u || '') ? u : '';
const a = (u, text, cls) => '<a' + (cls ? ' class="' + cls + '"' : '') + ' href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(text) + '</a>';
const day = iso => { const d = new Date(iso + 'T00:00'); return isNaN(d) ? iso : d.toLocaleDateString('en-IN', {day: 'numeric', month: 'long', year: 'numeric'}); };
const PAGE = 60;
let courts = [], judges = [], oldBefore = '', limit = PAGE;

function csv(text) {
  const rows = []; let row = [], cell = '', quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') quoted = false; else cell += c; }
    else if (c === '"') quoted = true;
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\n') { row.push(cell.replace(/\r$/, '')); rows.push(row); row = []; cell = ''; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows;
}

Promise.all([
  fetch('data/india-district-courts.json').then(r => r.json()),
  fetch('data/delhi-court-vc-links.csv').then(r => r.text()),
  fetch('data/vc-links-manifest.json').then(r => r.json()).catch(() => ({})),
]).then(([india, text, manifest]) => {
  const year = new Date(india.checked); year.setFullYear(year.getFullYear() - 1); oldBefore = year.toISOString().slice(0, 10);
  /* Delhi: one entry for each court building, with the judges from the courts' own lists. */
  const [head, ...rows] = csv(text), col = n => head.indexOf(n);
  const [NAME, ROLE, PLACE, MAIL, LINK, SRC] = ['Judge Name', 'Designation', 'District/Complex', 'Email', 'VC Link', 'Source Page (official)'].map(col);
  const plainName = n => n.replace(/^(sh|shri|ms|mr|dr|smt|mrs)\s*\.?\s+/i, '').toLowerCase();
  const delhi = {};
  rows.filter(r => r[NAME] && !r[NAME].startsWith('(')).forEach(r => {
    const d = r[PLACE], m = manifest[d] || {}, [zone, place] = d.split(' - '), src = safe(r[SRC]), home = src && new URL(src).origin + '/';
    const c = delhi[d] ??= {id: 'dl-' + d.toLowerCase().replace(/[^a-z0-9]+/g, '-'), court: place ? place + ' (' + zone + ' District)' : zone + ' District', state: 'Delhi', site: home, vc_page: src,
      vc_file: safe(m.pdf_url), vc_file_date: m.pdf_date, search: home + '?s=video+conferencing', judges: []};
    c.judges.push({key: (r[MAIL] || r[NAME]).toLowerCase(), name: r[NAME], sort: plainName(r[NAME]), role: r[ROLE], email: r[MAIL], url: safe(r[LINK]), source: src, court: c.court, courtId: c.id,
      k: norm([c.court, r[NAME], r[ROLE], 'Delhi'].join(' '))});
  });
  courts = [...india.courts.filter(c => c.state !== 'Delhi').map(c => ({...c, id: c.site.replace('https://', '').split('.')[0]})), ...Object.values(delhi)]
    .map(c => ({...c, k: norm(c.court + ' ' + c.state)})).sort((x, y) => x.state.localeCompare(y.state) || x.court.localeCompare(y.court));
  courts.forEach(c => c.judges?.sort((x, y) => x.sort.localeCompare(y.sort)));
  judges = courts.flatMap(c => c.judges || []);
  const states = [...new Set(courts.map(c => c.state))].sort((x, y) => x.localeCompare(y));
  stateSel.innerHTML = '<option value="">Choose a state</option>' + states.map(s => '<option>' + esc(s) + '</option>').join('');
  const found = courts.filter(c => c.vc_file || c.vc_page).length;
  status.dataset.ready = courts.length + ' courts in ' + states.length + ' states and union territories. We have found a video list on ' + found + ' of their websites so far, and direct links for ' + judges.length
    + ' Delhi judges. Last checked ' + day(india.checked.slice(0, 10)) + '.';
  const p = new URLSearchParams(location.search);
  if (p.get('state') && states.includes(p.get('state'))) { stateSel.value = p.get('state'); fillCourts(); }
  if (p.get('court')) { const old = {'dl-west': 'dl-west-tis-hazari'}, c = courts.find(x => x.id === (old[p.get('court')] || p.get('court'))); if (c) { stateSel.value = c.state; fillCourts(); courtSel.value = c.id; fillJudges(); } }
  if (p.get('judge')) { judgeSel.value = p.get('judge'); if (judgeSel.selectedIndex < 0) judgeSel.value = ''; }
  if (p.get('q')) q.value = p.get('q');
  draw();
}).catch(() => {
  status.innerHTML = 'The list did not load. Check your connection and try again, or open the ' + a('https://ecommitteesci.gov.in/service/district-courts-portal/', 'official district courts portal') + '.';
});

function fillCourts() {
  const list = courts.filter(c => c.state === stateSel.value);
  courtSel.disabled = !list.length;
  courtSel.innerHTML = '<option value="">' + (list.length ? 'All ' + list.length + ' courts' : 'Choose a state first') + '</option>' + list.map(c => '<option value="' + esc(c.id) + '">' + esc(c.court) + '</option>').join('');
  if (list.length === 1) courtSel.value = list[0].id;
  fillJudges();
}
function fillJudges() {
  const c = courts.find(x => x.id === courtSel.value), mine = c?.judges || [];
  judgeSel.disabled = !mine.length;
  judgeSel.innerHTML = '<option value="">' + (mine.length ? 'All ' + mine.length + ' judges' : c ? 'This court publishes one list' : 'Choose a court first') + '</option>'
    + mine.map(j => '<option value="' + esc(j.key) + '">' + esc(j.name + ', ' + j.role) + '</option>').join('');
}

const stale = d => d && d < oldBefore;
const courtRow = c => {
  const links = [c.vc_file && a(c.vc_file, 'Open the video links', 'btn btn-ink'), !c.vc_file && c.vc_page && a(c.vc_page, 'Open the court’s video page', 'btn btn-ink'),
    !c.vc_file && !c.vc_page && c.search && a(c.search, 'Search the court’s site', 'btn btn-line'), c.vc_file && c.vc_page && a(c.vc_page, 'Court’s video page'), c.site && a(safe(c.site), 'Court website')];
  const date = c.vc_file_date ? '<p class="' + (stale(c.vc_file_date) ? 'old' : 'mute') + '">List dated ' + day(c.vc_file_date) + (stale(c.vc_file_date) ? '. It may be out of date, so confirm it first.' : '') + '</p>' : '';
  return '<article class="court"><div><h3>' + esc(c.court) + '</h3><p class="mute">' + esc(c.state) + '</p></div><div>' + date
    + (c.judges ? '<p><button class="linkbtn" type="button" data-court="' + esc(c.id) + '"><u>See ' + c.judges.length + ' judges, each with a link</u></button></p>' : !c.vc_file && !c.vc_page ? '<p class="mute">We have not found a video list on this court’s site yet.</p>' : '')
    + '</div><div class="court-links">' + links.filter(Boolean).join('') + '</div></article>';
};
const judgeRow = (j, open) => '<details class="judge"' + (open ? ' open' : '') + '><summary><b>' + esc(j.name) + '</b><span>' + esc(j.role) + '</span></summary><div>'
  + '<p class="mute">' + esc(j.role) + ', ' + esc(j.court) + (j.email ? ' · <a href="mailto:' + esc(j.email) + '">' + esc(j.email) + '</a>' : '') + '</p><p class="court-links">'
  + (j.url ? a(j.url, 'Join the video court', 'btn btn-gold') : '<span class="old">No working link in the court’s list</span>') + (j.source ? a(j.source, 'Official list') : '') + '</p></div></details>';

function draw() {
  const words = norm(q.value).split(' ').filter(Boolean), c = courts.find(x => x.id === courtSel.value);
  const fits = x => words.every(w => x.k.includes(w));
  let js = [], cs = [];
  panel.innerHTML = '';
  if (c?.judges) {
    js = c.judges.filter(j => (!judgeSel.value || j.key === judgeSel.value) && fits(j));
    panel.innerHTML = '<div class="court-panel"><h2>' + esc(c.court) + '</h2><p>' + (c.vc_file_date ? 'From the court’s list dated ' + day(c.vc_file_date) + '. ' : '') + 'Confirm your link with the court on the day.</p><p class="btn-row">'
      + (c.vc_file ? a(c.vc_file, 'Open the official list (PDF)', 'btn btn-ink') : '') + (c.vc_page ? a(c.vc_page, 'Court’s page', 'btn btn-line') : '') + '</p></div>';
  } else if (c) cs = [c].filter(fits);
  else {
    cs = courts.filter(x => (!stateSel.value || x.state === stateSel.value) && fits(x));
    if (words.length) js = judges.filter(j => (!stateSel.value || stateSel.value === 'Delhi') && fits(j));
    if (!words.length && !stateSel.value) cs = [];
  }
  const rows = js.map(j => [0, j]).concat(cs.map(x => [1, x]));
  if (words.length) rows.sort((x, y) => y[0] - x[0]);
  out.innerHTML = rows.slice(0, limit).map(([k, x]) => k ? courtRow(x) : judgeRow(x, js.length === 1)).join('');
  more.hidden = rows.length <= limit;
  const any = words.length || stateSel.value;
  status.innerHTML = !any ? esc(status.dataset.ready) : rows.length ? rows.length + (rows.length === 1 ? ' result' : ' results')
    : 'Nothing matches. Try the district name, or open the ' + a('https://ecommitteesci.gov.in/service/district-courts-portal/', 'official district courts portal') + '.';
  const p = new URLSearchParams();
  if (stateSel.value) p.set('state', stateSel.value);
  if (c) p.set('court', c.id);
  if (c?.judges && judgeSel.value) p.set('judge', judgeSel.value);
  if (q.value.trim()) p.set('q', q.value.trim());
  try { history.replaceState(null, '', location.pathname + (String(p) && '?' + p)); } catch { /* some previews do not allow it */ }
}

const again = () => { limit = PAGE; draw(); };
stateSel.addEventListener('change', () => { fillCourts(); again(); });
courtSel.addEventListener('change', () => { fillJudges(); again(); });
judgeSel.addEventListener('change', again);
q.addEventListener('input', again);
$('#vc-form').addEventListener('submit', e => { e.preventDefault(); q.blur(); });
$('#vc-form').addEventListener('reset', e => { e.preventDefault(); stateSel.value = ''; q.value = ''; fillCourts(); again(); });
more.addEventListener('click', () => { limit += PAGE; draw(); });
out.addEventListener('click', e => {
  const b = e.target.closest('[data-court]');
  if (!b) return;
  const c = courts.find(x => x.id === b.dataset.court);
  stateSel.value = c.state; fillCourts(); courtSel.value = c.id; fillJudges(); q.value = ''; again();
  panel.scrollIntoView({block: 'start'});
});
})();
