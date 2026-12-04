"""The title gate of `screen()`, as a page script for a Chrome board's collected cards.

A Chrome board collects thousands of cards into the page's `sessionStorage.__cards`, and the only way
out of the page is `get_page_text`, which (2026-11-04) returns at most 50,000 characters inline with no
saved-file route. Glassdoor's 1,859 cards were about 1 MB; HiringCafe's dump came back cut. Most cards
fail the title gate (1,817 of Glassdoor's 1,859), so the gate runs in the page first: `scouts gate
<source> --ws <ws>` prints a script built from the owner's targets.yaml that keeps the cards passing
the same `company_exclude`, `title_include`, `title_exclude`, `levels` (with `levels_by_company` and
`level_implied`) and `title_require` rules `screen()` applies, writes them to `sessionStorage.__gated`
and returns the counts by reason. `dump.js` with `KEY = '__gated'` dumps those, and `scouts filter
<source> <file> --gated '<counts>'` runs the full filter on them and folds the page's counts into its
summary line. The Python filter still decides every card that reaches it.

The script also carries the role keys (company and title) this source kept in earlier runs, hashed
(`seen_hashes`), and drops those cards in the page as `seen`, so a run loads only new cards
(2026-11-04). `scouts gate <source> --rescore` leaves them in.
"""
import json

from employmentcrew.tools.scouts import TITLE_ABBR, words


def _js(pattern) -> str | None:
    """A `words()` pattern as a JS RegExp source (Chrome supports the lookbehind)."""
    return pattern.pattern if pattern is not None else None


def rules(targets: dict, source: str = "", seen: list | None = None) -> dict:
    by_company = [[_js(words([c])), _js(words(lv))] for c, lv in (targets.get("levels_by_company") or {}).items()]
    require = (targets.get("title_require") or {}).get(source)
    return {"blocked": _js(words(targets.get("company_exclude"))),
            "include": _js(words(targets.get("title_include"))),
            "exclude": _js(words(targets.get("title_exclude"))),
            "levels": _js(words(targets.get("levels"))),
            "implied": _js(words(targets.get("level_implied"))),
            "byCompany": by_company,
            "require": _js(words(require)) if require else None,
            "abbr": [[pat, rep] for pat, rep in TITLE_ABBR],
            "seen": list(seen or [])}


SCRIPT = r"""// scouts gate: keep the cards passing the owner's title rules; the rest never leave the page
const R = %s;
const re = s => s ? new RegExp(s, 'i') : null;
const blocked = re(R.blocked), include = re(R.include), exclude = re(R.exclude), levels = re(R.levels),
      implied = re(R.implied), require = re(R.require), byCompany = R.byCompany.map(([c, l]) => [re(c), re(l)]);
const all = JSON.parse(sessionStorage.getItem('__cards') || '[]'), seen = new Set(), kept = [], dropped = {};
const drop = why => { dropped[why] = (dropped[why] || 0) + 1; };
// the same role key and FNV-1a hash as scouts/__init__.py (_role_key, fnv1a), for the cards kept before
const seenBefore = new Set(R.seen), abbr = R.abbr.map(([p, r]) => [new RegExp(p, 'g'), r]);
const part = x => String(x || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
const roleKey = (c, t) => { t = String(t || '').toLowerCase(); for (const [p, r] of abbr) t = t.replace(p, r); return part(c) + '|' + part(t); };
const fnv = s => { let h = 0x811c9dc5; for (const b of new TextEncoder().encode(s)) h = Math.imul(h ^ b, 0x01000193) >>> 0; return h.toString(36); };
for (const s of all) {
  const o = JSON.parse(s), k = o.href || o.url;
  if (seen.has(k)) { drop('duplicate'); continue; }
  seen.add(k);
  let title = o.title, company = o.company || '';
  if (title === undefined) {  // a MyGreenhouse card: its innerText, title then company
    const text = o.text || '';
    const lines = (text.includes('\n') ? text.split('\n') : text.split(' | ')).map(l => l.trim()).filter(Boolean);
    if (lines.length && /^[A-Z]$/.test(lines[0])) lines.shift();
    title = lines[0] || ''; company = lines[1] || '';
  }
  const gate = (byCompany.find(([c]) => c && c.test(company)) || [null, levels])[1];
  if (blocked && blocked.test(company)) drop('blocked');
  else if (include && !include.test(title)) drop('title');
  else if (exclude && exclude.test(title)) drop('excluded');
  else if (gate && !gate.test(title) && !(implied && implied.test(title))) drop('level');
  else if (require && !require.test(title)) drop('title');
  else if (seenBefore.size && seenBefore.has(fnv(roleKey(company, title)))) drop('seen');
  else kept.push(s);
}
sessionStorage.setItem('__gated', JSON.stringify(kept));
JSON.stringify({cards: all.length, distinct: seen.size, kept: kept.length, dropped});
"""


def script(targets: dict, source: str = "", seen: list | None = None) -> str:
    return SCRIPT % json.dumps(rules(targets, source, seen))
