// LinkedIn profile: one page of one person (flows/outreach.md, "Relate", step 4). Run after
// `navigate` and a 4 s wait on either
//   https://www.linkedin.com/in/<slug>/                     the header, About, followers, latest post
//   https://www.linkedin.com/in/<slug>/details/experience/  every position with its dates
//   https://www.linkedin.com/in/<slug>/details/education/   schools with their dates
// The main page lazy-loads Experience and Education (2026-11-09), so they are read from the details
// pages, which render whole. Appends one record to sessionStorage.__outreach (read with dump.js,
// KEY '__outreach') and returns a short summary. Lines over 110 characters (descriptions) are
// dropped; the reader needs titles, employers and dates. Query strings are stripped.
const key = '__outreach', path = location.pathname;
const slug = (path.match(/\/in\/([^/]+)/) || [])[1] || '';
const main = document.querySelector('main') || document.body;
const short = el => el.innerText.split('\n').map(s => s.trim()).filter(s => s && s.length <= 110);
// The details pages carry LinkedIn's sidebar inside main; everything from its heading on is other
// people (2026-11-09: "More profiles for you" filled the 90 lines with strangers).
const SIDEBAR = /^(More profiles for you|People also viewed|People you may know|Explore (Premium )?profiles|You might like|Explore collaborative articles)/i;
const untilSidebar = L => { const i = L.findIndex(s => SIDEBAR.test(s)); return i < 0 ? L : L.slice(0, i); };
// Header lines that are neither headline nor place: pronouns, the degree, badges.
const NOISE = /^((He|She|They|Xe|Ze)(\/(He|She|They|Him|Her|Them|His|Hers|Theirs|Xe|Ze|Xem|Zir))+|[·•]\s*(1st|2nd|3rd\+?)|1st|2nd|3rd\+?|Verified|Premium|Contact info|\d[\d,]*\+? (connections|followers)|.*mutual connections?)$/i;
let rec;
if (/\/details\/(experience|education)/.test(path)) {
  // The page's lines in order, not its list items: a single position is a plain block and only a
  // company's several roles are nested list items (2026-11-09), so item-wise reading drops the
  // employer of a grouped role and every ungrouped one. Read as: title, then "Company · Full-time",
  // then "Mon YYYY - Mon YYYY · n yrs", then location; a company line with only a duration heads a
  // group whose titles and dates follow.
  const what = path.includes('education') ? 'education' : 'experience';
  const entries = untilSidebar(short(main)).filter(s => s.length <= 90 && !/^(Show all|…|see more|Skills:|Experience|Education)$/i.test(s)
                                       && !/^(Skills|Media):/i.test(s)
                                       && !/\.(png|jpe?g|gif|svg|webp)$|^(logo|image)\b/i.test(s)).slice(0, 90);
  rec = {kind: what, url: `https://www.linkedin.com/in/${slug}/#${what}`, slug, lines: entries};
} else {
  const top = main.querySelector('section');
  const L = top ? short(top) : [];
  const H = L.slice(1).filter(s => !NOISE.test(s));
  const text = main.innerText, hdr = text.split(/\n(About|Activity|Experience)\n/)[0];
  const act = [...main.querySelectorAll('section')].find(s => /^Activity/.test(s.innerText.trim()));
  const actLines = act ? short(act) : [];
  const age = actLines.find(s => /^\d+(h|d|w|mo|yr)s?$/.test(s.replace(/\s|•.*/g, ''))) || '';
  const about = [...main.querySelectorAll('section')].find(s => /^About/.test(s.innerText.trim()));
  // The degree, connections and followers come from the header alone: a sidebar card's follower
  // count was read as theirs, and a sidebar card's "2nd" doubled a 3rd-degree founder's base.
  rec = {kind: 'profile', url: `https://www.linkedin.com/in/${slug}/#profile`, slug,
         name: L[0] || '', degree: (hdr.match(/[·•]\s*(1st|2nd|3rd\+?)/) || [])[1] || '',
         headline: H[0] || '',
         location: H.slice(1).find(s => /, [A-Z][a-z]+|United States|United Kingdom|Area$/.test(s)) || '',
         connections: (hdr.match(/([\d,]+\+?)\s*\n?\s*connections/) || [])[1] || '',
         followers: (hdr.match(/([\d,]+) followers/) || [])[1] || '',
         mutual: L.find(s => /mutual connection/i.test(s)) || '',
         about: about ? about.innerText.replace(/^About\s*/, '').replace(/https?:\S+/g, '').slice(0, 400) : '',
         latest_post: age};
}
const all = JSON.parse(sessionStorage.getItem(key) || '[]');
sessionStorage.setItem(key, JSON.stringify(all.concat([JSON.stringify(rec)])));
JSON.stringify({slug, kind: rec.kind, name: rec.name, degree: rec.degree, lines: rec.lines ? rec.lines.length : undefined,
                dated: rec.lines ? rec.lines.filter(s => /\b(19|20)\d{2}\b.*[-–]/.test(s)).length : undefined,
                latest_post: rec.latest_post, stored: all.length + 1,
                blocked: /security verification|quick security check|profile is not available|page doesn.t exist/i.test(main.innerText)});
