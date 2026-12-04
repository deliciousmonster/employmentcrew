// Meta Careers: one query (https://www.metacareers.com/jobsearch/?q=<query>). The page shows ten
// of its "N Items" and pages them ("Page 1 of 15", with next/previous controls whose aria-labels
// say "Button to select next week"); a scripted click on the next control turns the page and
// adds &page=N to the URL. Collect each page's cards, turn the page, repeat until the last page
// or 15 pages (150 cards). Paste into javascript_tool after `navigate` + a 5 s wait. A card is a
// link to /profile/job_details/<id>; its first text line is the title, the places follow one per
// line with a "⋅" line between them, then the team tags (read 2026-10-26). The tool blocks a
// result holding a query string, so nothing returned carries one. The first query after a fresh
// load can still be rendering at 5 s (2026-10-28: a 330-character body, no count, 0 cards, where
// the settled page said "190 Items"), so wait up to 15 s more until a card shows or the page says
// "0 Items" before counting; `said` is that line's N, the page's word against the script's `cards`.
const cards = () => [...document.querySelectorAll('a[href*="/profile/job_details/"]')].map(a => {
  const m = (a.getAttribute('href') || '').match(/job_details\/(\d+)/);
  const text = a.innerText.split('\n').map(s => s.trim()).filter(s => s && s !== '⋅');
  if (!m || !text.length) return null;
  return {title: text[0], company: 'Meta', source: 'meta', id: m[1],
          url: 'https://www.metacareers.com/profile/job_details/' + m[1],
          locations: text.slice(1).filter(s => /, [A-Z]{2}$|^Remote|USA|United States/i.test(s)).slice(0, 8),
          remote: text.slice(1).some(s => /^Remote/i.test(s))};
}).filter(Boolean);
const said = () => { const m = document.body.innerText.match(/\b(\d[\d,]*)\s+Items?\b/); return m ? Number(m[1].replace(/,/g, '')) : null; };
for (let t = 0; t < 30 && !cards().length && said() !== 0; t++) await new Promise(r => setTimeout(r, 500));
const page = () => (document.body.innerText.match(/Page\s+(\d+)\s+of\s+(\d+)/i) || [0, 1, 1]).slice(1, 3).map(Number);
const rows = [...cards()];
let pages = 1;
for (let i = 1; i < 15; i++) {
  const [at, of] = page(), b = document.querySelector('[aria-label="Button to select next week"]');
  if (!b || at >= of) break;
  b.click();
  await new Promise(r => setTimeout(r, 2500));
  rows.push(...cards()); pages++;
}
const seen = new Set(), uniq = rows.filter(r => !seen.has(r.id) && seen.add(r.id));
const all = JSON.parse(sessionStorage.getItem('__cards') || '[]');
sessionStorage.setItem('__cards', JSON.stringify(all.concat(uniq.map(r => JSON.stringify(r)))));
JSON.stringify({q: new URL(location.href).searchParams.get('q'), said: said(), pages, items: page()[1], cards: uniq.length, total: all.length + uniq.length});
