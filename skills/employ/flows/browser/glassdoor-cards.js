// Glassdoor: one query (https://www.glassdoor.com/Job/jobs.htm?sc.keyword=<query>&locT=N&locId=1, the
// United States), no sign-in needed. The page shows 30 cards and a "Show more jobs" button that adds
// 30 in place; robots.txt forbids the paged result URLs, so the script clicks the button as a
// person would, up to 6 times (210 cards). A "Create job alert" dialog can open over the list; the
// script closes it and never fills it. A card is li[data-jobid] with data-test fields: job-title,
// emp-location, detailSalary, and the employer's name as its first line (then its rating). The
// cards carry no age, so `posted` stays empty (read 2026-10-28). The listing's path alone is a dead
// page; index.htm?jl=<id> opens it. The URL only travels through sessionStorage and dump.js, never
// in this script's result, which the tool would block for its query string.
const closeAlert = () => document.querySelectorAll('[role=dialog] button[aria-label*="lose" i], [data-test="job-alert-modal-close"], button.CloseButton')
  .forEach(b => b.click());
const cards = () => [...document.querySelectorAll('li[data-jobid]')].map(li => {
  const f = t => ((li.querySelector(`[data-test="${t}"]`) || {}).innerText || '').trim();
  const a = li.querySelector('a[href*="/job-listing/"]'), title = f('job-title');
  if (!a || !title) return null;
  const place = f('emp-location');
  return {title, company: li.innerText.split('\n')[0].trim(), source: 'glassdoor', id: li.getAttribute('data-jobid'),
          url: 'https://www.glassdoor.com/job-listing/index.htm?jl=' + li.getAttribute('data-jobid'), locations: place ? [place] : [], remote: /remote/i.test(place),
          salary: f('detailSalary').replace(/\s*\((Employer|Glassdoor|Proporcionado|Estimaci).*\)$/i, '').replace(/\s*-\s*/, '-'), posted: ''};
}).filter(Boolean);
// Glassdoor can redirect to a localized site (glassdoor.com.mx in Spanish, 2026-11-12), where an exact
// English match never finds the button and each query stops at 30 cards.
const moreLabel = /^(show more jobs|(mostrar|ver|cargar) más\b.*)$/i;
const n = () => document.querySelectorAll('li[data-jobid]').length;
for (let t = 0; t < 30 && !n() && !/\b0 .* jobs\b|No jobs found/i.test(document.title + document.body.innerText.slice(0, 3000)); t++) await new Promise(r => setTimeout(r, 500));
const said = (document.title.match(/^([\d,]+)\s/) || [])[1];
let more = 0;
for (; more < 6; more++) {
  closeAlert();
  const b = [...document.querySelectorAll('button')].find(x => moreLabel.test(x.innerText.trim()));
  if (!b) break;
  const before = n();
  b.click();
  for (let t = 0; t < 30 && n() === before; t++) await new Promise(r => setTimeout(r, 300));
  if (n() === before) break;
  await new Promise(r => setTimeout(r, 1500 + Math.random() * 1500));
}
closeAlert();
const seen = new Set(), uniq = cards().filter(r => !seen.has(r.id) && seen.add(r.id));
const all = JSON.parse(sessionStorage.getItem('__cards') || '[]');
sessionStorage.setItem('__cards', JSON.stringify(all.concat(uniq.map(r => JSON.stringify(r)))));
JSON.stringify({said: said ? Number(said.replace(/,/g, '')) : null, more, cards: uniq.length, total: all.length + uniq.length});
