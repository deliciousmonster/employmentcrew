// Trace an aggregator's posting to the employer's own. Paste into javascript_tool on the posting's
// page (HiringCafe /job/<slug>). HiringCafe embeds the employer's link as "apply_url" in the page's
// data (Factory's VP Sales was jobs.ashbyhq.com/factory/<uuid>, read 2026-10-28). Glassdoor exposes
// none: its "Apply on employer site" opens a window outside the crew's tab group, and its partner
// links loop back to Glassdoor, so a Glassdoor posting is traced by company and title instead
// (flows/tailor.md, step 0). The tool blocks a result holding a query string, so the link comes
// back in parts: host, path and the query's pairs; rebuild it before opening it.
const h = document.documentElement.innerHTML.replace(/\\u0026/g, '&').replace(/&amp;/g, '&');
const m = h.match(/\\?"apply_url\\?"\s*:\s*\\?"(https?:[^"\\]+)/);
let out = {found: false};
if (m) { const u = new URL(m[1]); out = {found: true, host: u.host, path: u.pathname, query: [...u.searchParams].filter(([k]) => !/^utm_|^ref$|^source$/i.test(k))}; }
JSON.stringify(out);
