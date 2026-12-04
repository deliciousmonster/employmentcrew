// LinkedIn people search: one results page. Append each person card to sessionStorage.__outreach
// (flows/outreach.md, "Relate"). Paste into javascript_tool after `navigate` to a
// /search/results/people/ URL and a 4 s wait; set LABEL to the search it was (first-degree,
// shared-employer, shared-school, leaders, name:<who>). Cards are LinkedIn's [role=listitem]s
// (2026-11-09: class names are hashed and change, roles and /in/ links don't). Query strings are
// stripped from every URL, since javascript_tool blocks a result holding one; the search's own
// parameters go in `filters`, decoded into an object, which holds no '?'. The return value is
// counts only; read the cards with dump.js (KEY '__outreach') once the searches are done.
// No cards and no "No results found" means the page hadn't rendered (a search
// read as empty while the company page showed connections): the script stores nothing and returns
// `retry: true`; wait 4 s and run it again on the same page. A second run stores the search either way.
// Set LABEL here, or set window.LABEL before running the script from sessionStorage (flows/outreach.md).
const LABEL = (typeof window.LABEL === 'string' && window.LABEL) || 'first-degree';
const items = [...document.querySelectorAll('main [role=listitem]')]
  .filter((e, i, a) => !a.some(o => o !== e && o.contains(e)));
const rows = items.map(li => {
  const a = li.querySelector('a[href*="/in/"]');
  if (!a) return null;
  const slug = (a.getAttribute('href').match(/\/in\/([^/?#]+)/) || [])[1];
  if (!slug) return null;
  const lines = li.innerText.split('\n').map(s => s.trim()).filter(Boolean);
  const degree = (li.innerText.match(/•\s*(1st|2nd|3rd\+?)/) || [])[1] || '';
  const rest = lines.filter(s => !/^[•·]/.test(s) && !/^(Message|Connect|Follow|Following|Pending|View my services)$/.test(s));
  const mutual = rest.find(s => /mutual connection/i.test(s)) || '';
  const snippet = rest.find(s => /^(Current|Past|Summary|Skills):/i.test(s)) || '';
  // url carries the search label, so dump.js keeps one card per (person, search): a person found by
  // two searches shows both, which is the evidence of a shared employer or school.
  return {kind: 'card', search: LABEL, url: `https://www.linkedin.com/in/${slug}/#${LABEL}`, slug,
          // The degree can share the name's line ("Pat Doe • 3rd+").
          name: (rest[0] || '').replace(/\s*[•·]\s*(1st|2nd|3rd\+?).*$/, ''), degree, headline: (rest[1] || '').slice(0, 160),
          location: (rest[2] && rest[2] !== mutual ? rest[2] : '').slice(0, 80),
          mutual: mutual.slice(0, 160), snippet: snippet.slice(0, 160)};
}).filter(Boolean);
const key = '__outreach', all = JSON.parse(sessionStorage.getItem(key) || '[]');
const text = document.body.innerText;
const total = (text.match(/(About )?[\d,]+ results?/) || [''])[0];
const filters = Object.fromEntries(new URLSearchParams(location.search));
const empty = /No results found/i.test(text);
const blocked = /security verification|let's do a quick security check|reached the (weekly|monthly) limit|commercial use limit/i.test(text);
// One retry per search: the marker holds the label of a search already retried once.
const RKEY = '__outreach_retry';
const retry = !rows.length && !empty && !blocked && sessionStorage.getItem(RKEY) !== LABEL;
if (retry) sessionStorage.setItem(RKEY, LABEL);
else {
  sessionStorage.removeItem(RKEY);
  // One record for the search itself, so a search that found no one still counts against the budget;
  // `cards: 0` with `empty: false` is a page that never rendered, not a search that found no one.
  const page = {kind: 'search', search: LABEL, slug: `search:${LABEL}`, url: `https://www.linkedin.com/search/#${LABEL}`,
                cards: rows.length, results: total, empty, filters};
  sessionStorage.setItem(key, JSON.stringify(all.concat([page].concat(rows).map(r => JSON.stringify(r)))));
}
JSON.stringify({search: LABEL, cards: rows.length, first: rows.slice(0, 3).map(r => `${r.name} (${r.degree})`),
                results: total, empty, retry, filters, stored: retry ? all.length : all.length + 1 + rows.length, blocked});
