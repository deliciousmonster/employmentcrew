// LinkedIn company page (flows/outreach.md, "Relate", step 1). Run after `navigate` to
// https://www.linkedin.com/company/<slug>/ and a 4 s wait. Returns the company's LinkedIn id (read
// from the page's own people-search links, whose currentCompany parameter carries it), the size
// band, followers and the connections line ("Lindsay & 2 other connections work here", "Ana and Bo
// work here", "Lindsay works here"), split into the names it shows and its count, with the ids its
// own link searches (that link, the one with network=["F"], is LinkedIn's first-degree search for the
// page; an id there that differs from the one the searches use means a namesake's page). The same
// facts go into sessionStorage.__outreach as a `kind: company` record, which dump.js reads with the
// cards and `outreach merge` keeps, so `outreach relate ok` can hold the first-degree search to the
// count. Only ids and counts are returned; the tool blocks a result holding a
// query string. On a school page (/school/<slug>/) the id comes from the schoolFilter parameter.
const links = [...document.querySelectorAll('a[href*="/search/results/people/"]')].map(a => {
  try { return {text: (a.innerText || '').trim(), u: new URL(a.href)}; } catch (e) { return null; }
}).filter(Boolean);
const idOf = l => (l.u.searchParams.get('currentCompany') || l.u.searchParams.get('schoolFilter') || '').replace(/[^0-9,]/g, '');
const WORKS = /\b(?:works?|studied) here\b/i;
const own = links.find(l => /employees|alumni/i.test(l.text) && idOf(l)) || links.find(l => WORKS.test(l.text) && idOf(l));
const text = (document.querySelector('main') || document.body).innerText;
// The connections link: the one searching first-degree (network=["F"]), else the one whose text says
// someone works here; its own text first, the page's line as a fallback.
const connLink = links.find(l => /"F"/.test(l.u.searchParams.get('network') || '')) || links.find(l => WORKS.test(l.text));
const conn = ((connLink && WORKS.test(connLink.text) ? connLink.text : (text.match(/[^\n]*\b(?:works?|studied) here/i) || [''])[0])
  .split('\n').map(s => s.trim()).filter(Boolean).join(' ')).trim();
// "Ana & 2 other connections work here", "Ana, Bo & 5 other ...", "3 connections work here",
// "1 connection works here", "Ana and Bo work here", "Lindsay works here".
const nm = conn.match(/^(.*?)\s*(?:&|\band\b)\s*([\d,]+)\s+others?\b/i), bare = conn.match(/^([\d,]+)\s+connections?\b/i);
const named = !nm && !bare ? conn.match(/^(.+?)\s+(?:works?|studied) here\b/i) : null;
const split = s => s.split(/\s*,\s*|\s+(?:&|and)\s+/).map(x => x.trim()).filter(Boolean);
const connNames = nm ? split(nm[1]) : named ? split(named[1]) : [];
const connOthers = nm ? +nm[2].replace(/,/g, '') : bare ? +bare[1].replace(/,/g, '') : 0;
const slug = (location.pathname.match(/\/(company|school)\/([^/]+)/) || [])[2] || '';
const rec = {kind: 'company', slug: `company:${slug}`, url: `https://www.linkedin.com/company/${slug}/#company-page`,
             id: own ? idOf(own).split(',')[0] : '', name: ((document.querySelector('h1') || {}).innerText || '').trim(),
             connections: conn.slice(0, 160), connection_names: connNames, connection_count: connNames.length + connOthers,
             connection_ids: connLink ? idOf(connLink) : ''};
const key = '__outreach', all = JSON.parse(sessionStorage.getItem(key) || '[]')
  .filter(s => { try { return JSON.parse(s).url !== rec.url; } catch (e) { return true; } });
sessionStorage.setItem(key, JSON.stringify(all.concat([JSON.stringify(rec)])));
JSON.stringify({slug, name: rec.name, id: rec.id,
                size: (text.match(/[\d,.]+K?\s*-\s*[\d,.]+K?\s+employees|[\d,.]+K?\+\s+employees/i) || [''])[0],
                followers: (text.match(/([\d,.]+[KM]?) followers/) || [])[1] || '',
                connections: rec.connections, connection_names: connNames,
                connection_count: rec.connection_count, connection_ids: rec.connection_ids, stored: all.length + 1});
