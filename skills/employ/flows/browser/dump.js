// Replace the page with one slice of the collected cards between markers, then read it with
// get_page_text. Set SLICE to 0, 1, 2... until the result says `last: true`. KEY is the storage the
// cards come from: '__gated' after `scouts gate` (flows/scout.md, Chrome step 2), '__cards' for all.
// get_page_text has two behaviours: with `max_chars`, a result over about 50 KB is saved to a file
// (set PAD 15000 so even a short slice lands in one); without it (2026-11-04), the result is inline
// and cut at 50,000 characters, and PAD must stay 0 or the padding comes back as text. SIZE 80 keeps a slice under that cut for every
// board's cards; check each result holds CARDSEND, and halve SIZE if one doesn't.
// Deduplicates by href/url. Uses createElement + textContent, never innerHTML: google.com
// enforces Trusted Types and rejects innerHTML. javascript_tool truncates its own result, so the
// data goes through the page, not the return value.
// Each may also be set on window before a run from sessionStorage (window.SLICE = 1); CLEAR true
// removes KEY after the last slice.
const W = k => window[k] !== undefined ? window[k] : undefined;
const SLICE = W('SLICE') ?? 0, SIZE = W('SIZE') ?? 80, KEY = W('KEY') ?? '__gated', PAD = W('PAD') ?? 0;
const all = JSON.parse(sessionStorage.getItem(KEY) || '[]'), seen = new Set(), u = [];
for (const s of all) { const o = JSON.parse(s), k = o.href || o.url; if (!seen.has(k)) { seen.add(k); u.push(s); } }
const part = u.slice(SLICE * SIZE, (SLICE + 1) * SIZE);
const pre = document.createElement('pre');
pre.textContent = 'CARDSDUMP\n' + part.join('\n') + '\nCARDSEND\n' + 'PAD '.repeat(PAD);
document.body.replaceChildren(pre);
const last = (SLICE + 1) * SIZE >= u.length;
// CLEAR (outreach, 2026-11-10): drop the key after the last slice, so no navigation is spent clearing it.
if (last && W('CLEAR')) sessionStorage.removeItem(KEY);
JSON.stringify({key: KEY, distinct: u.length, slice: SLICE, inSlice: part.length, last, cleared: !!(last && W('CLEAR'))});
