// MyGreenhouse: one search page. Scroll the list's own container until the card count stops
// growing, then append every card as {"href","text"} (innerText, newlines kept) to
// sessionStorage.__cards. Paste into javascript_tool after `navigate` + a 6 s wait (catalog.yaml's
// recipe; a 4 s wait left the list on "Loading..." at 12 cards on 2026-10-27). Rounds are 2 s and it
// stops after three without growth, since the list's next page can take more than a second to load.
const cards = () => [...document.querySelectorAll('a[href*="/jobs/"]')]
  .filter(a => /\/jobs\/[^/]+\/\d+/.test(a.getAttribute('href') || ''));
let n = cards().length, same = 0;
for (let i = 0; i < 15 && same < 3; i++) {
  for (const el of document.querySelectorAll('*')) {
    const s = getComputedStyle(el);
    if ((s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight) el.scrollTop = el.scrollHeight;
  }
  window.scrollTo(0, document.body.scrollHeight);
  await new Promise(r => setTimeout(r, 2000));
  const m = cards().length; same = m === n ? same + 1 : 0; n = m;
}
const out = cards().map(a => JSON.stringify({href: a.href, text: a.innerText}));
const all = JSON.parse(sessionStorage.getItem('__cards') || '[]');
sessionStorage.setItem('__cards', JSON.stringify(all.concat(out)));
JSON.stringify({q: new URL(location.href).searchParams.get('query'), signedIn: !/sign in|log in/i.test(document.title),
                cards: n, total: all.length + out.length});
