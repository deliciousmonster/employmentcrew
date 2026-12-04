// HiringCafe: one query (https://hiringcafe.com/classic?searchState={"searchQuery":"<query>"}), in the
// owner's signed-in session; the account's own location filter (United States) applies. The page
// shows 40 cards and numbered page links under them; clicking one swaps the cards in place and
// sets &page=N (from 0). Collect each page's cards, click the next number, repeat up to 5 pages
// (200 cards). Paste into javascript_tool after `navigate` + a 5 s wait (open the URL with &page=0 and `+` for spaces in searchState: the bare form reloads itself to that mid-script and the tool reports "Inspected target navigated"). A card is the rounded box
// around a link to /job/<slug> and one to /org/<domain>; its lines are the age ("3w", "2mo"), the
// title, the places, the pay ("$200k-$240k/yr"), the work type (Remote, Hybrid, Onsite), the
// commitment, then "<Company>: <what it does>" (read 2026-10-28). The tool blocks a result holding
// a query string, so nothing returned carries one.
const AGE = {h: 0, d: 1, w: 7, mo: 30, y: 365};
const isoAgo = s => { const m = (s || '').match(/^(\d+)(h|d|w|mo|y)$/); if (!m) return '';
  return new Date(Date.now() - Number(m[1]) * AGE[m[2]] * 864e5).toISOString().slice(0, 10); };
const cardOf = a => { let c = a; while (c && c.innerText.length < 150) c = c.parentElement; return c; };
const cards = () => [...document.querySelectorAll('a[href^="/job/"]')].map(a => {
  const slug = a.getAttribute('href').split('?')[0].replace(/^\/job\//, ''), c = cardOf(a);
  if (!slug || !c) return null;
  const lines = c.innerText.split('\n').map(s => s.trim()).filter(Boolean);
  const age = /^\d+(h|d|w|mo|y)$/.test(lines[0]) ? lines.shift() : '';
  const title = lines.shift() || '';
  const stop = lines.findIndex(l => /^\$|^(Remote|Hybrid|Onsite)$|^(Full|Part) Time$|^Contract/i.test(l));
  const places = lines.slice(0, stop < 0 ? 1 : stop).filter(l => !l.includes(': '));
  const about = lines.find(l => /^[^:]{2,80}: /.test(l)) || '';
  const org = (c.querySelector('a[href^="/org/"]') || {getAttribute: () => ''}).getAttribute('href').replace(/^\/org\//, '');
  // a listed company's name carries its exchange as a badge: "Acme Platforms, Inc.Nasdaq"
  return {title, company: (about.split(': ')[0] || org).replace(/\s*(Nasdaq|NYSE American|NYSE|LSE|TSX|ASX|Euronext|XETRA|HKEX|OTC|TSE|SIX)$/, ''), source: 'hiringcafe', id: slug,
          url: 'https://hiringcafe.com/job/' + slug, locations: places,
          remote: lines.includes('Remote'), salary: lines.find(l => /^\$[\d.,]+k?/.test(l)) || '',
          posted: isoAgo(age)};
}).filter(Boolean);
// The list fills in over 6-12 s after load (2026-10-29: 10, then 17, then 40 cards): wait until the
// card count holds for three one-second looks, or the page says 0 jobs, rather than for the first card.
const settle = async () => { let n = -1, same = 0;
  for (let t = 0; t < 40 && same < 3; t++) { await new Promise(r => setTimeout(r, 1000));
    const m = cards().length; if (/\b0 jobs\b/.test(document.body.innerText) && !m) break; same = m && m === n ? same + 1 : 0; n = m; } };
await settle();
const said = () => { const m = document.body.innerText.match(/([\d,]+)\s+jobs?\s*·/); return m ? Number(m[1].replace(/,/g, '')) : null; };
const rows = [...cards()];
let pages = 1;
for (let n = 2; n <= 5; n++) {
  const b = [...document.querySelectorAll('a, button')].find(x => !x.children.length && x.innerText.trim() === String(n));
  if (!b) break;
  const first = (document.querySelector('a[href^="/job/"]') || {}).href;
  b.click();
  for (let t = 0; t < 20 && (document.querySelector('a[href^="/job/"]') || {}).href === first; t++) await new Promise(r => setTimeout(r, 300));
  await settle();
  rows.push(...cards()); pages++;
}
const seen = new Set(), uniq = rows.filter(r => !seen.has(r.id) && seen.add(r.id));
const all = JSON.parse(sessionStorage.getItem('__cards') || '[]');
sessionStorage.setItem('__cards', JSON.stringify(all.concat(uniq.map(r => JSON.stringify(r)))));
JSON.stringify({said: said(), pages, cards: uniq.length, total: all.length + uniq.length});
