// Google Careers: one results page. Append each card as a posting object to sessionStorage.__cards.
// Paste into javascript_tool after `navigate` + a 4 s wait. Query strings are stripped from URLs
// (the tool blocks a result holding one); the place list keeps only "City, ST, USA"-shaped lines,
// since the card's innerText after "place" also holds the qualification bullets.
const rows = [...document.querySelectorAll('a[href*="jobs/results/"]')].map(a => {
  const li = a.closest('li');
  if (!li || !li.querySelector('h3')) return null;
  const text = li.innerText.split('\n').map(s => s.trim()).filter(Boolean), at = text.indexOf('place');
  return {title: li.querySelector('h3').innerText, company: 'Google', source: 'google',
          url: 'https://www.google.com/about/careers/applications/' + a.getAttribute('href').split('?')[0],
          locations: (at < 0 ? [] : text.slice(at + 1)).map(s => s.replace(/^;\s*/, ''))
                       .filter(s => /, (USA|[A-Z]{2})$|^Remote/i.test(s)).slice(0, 8)};
}).filter(Boolean);
const all = JSON.parse(sessionStorage.getItem('__cards') || '[]');
sessionStorage.setItem('__cards', JSON.stringify(all.concat(rows.map(r => JSON.stringify(r)))));
JSON.stringify({q: new URL(location.href).searchParams.get('q'), cards: rows.length, total: all.length + rows.length});
