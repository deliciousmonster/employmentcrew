export const meta = {
  name: 'employ-outreach',
  description: 'Outreach at companies the owner applied to: map each org from the web, research and verify each person Relate found, then draft to each person the owner picked',
  whenToUse: '/employ outreach: stage "map" for every company at once, then (after the Lead runs Relate through Agent) stage "people" per company; after the owner picks one person per company (or names more), stage "write"; stage "revise" re-drafts what a newer check fails',
  phases: [
    { title: 'Map', detail: 'the org around each role, from the web; every company at once' },
    { title: 'Research', detail: 'each person beyond LinkedIn' },
    { title: 'Verify', detail: 'a second reader tries to break each record' },
    { title: 'Write', detail: 'stage "write": each picked person\'s draft, and the introduction note when a contact leads to one' },
    { title: 'Company', detail: 'the drafts at one company read together, when there are two or more' },
    { title: 'Critique', detail: 'test runs only: a reviewer reads the folder, the case after the people stage and the drafts after the write stage' },
    { title: 'Revise', detail: 'stage "revise": one writer per draft a newer check fails, then the company pass when there are two or more' },
  ],
}

// args: {stage: 'map' | 'people' | 'write' | 'revise', ws, crew, date, apps: [{folder, company, role, url, also}],
//        targets: {<folder>: [{slug, name, title}]}, relate: {<folder>: 'ok'|'blocked'},
//        picks: {<folder>: '<slug>' | ['<slug>', ...] | <what `outreach pick` printed> | targets.json's {picks, intros}},
//        max_people: 3, roles: true, critique: false,
//        revise: {<folder>: {<slug>: '<the failing gates, as check printed them>'}},
//        variants: {<folder>: {<slug>: '<short-name>'}}}
// One person per application (owner, 2026-11-10: "Sending 3 people a form letter feels like a footgun"),
// or each one they name (owner, 2026-11-10: two people named at one company): the people stage researches and
// verifies each target and writes nothing; the owner picks from targets.md, the Lead runs `outreach
// pick`, and the write stage drafts to each pick alone, with the introduction contact's note where a
// pick has an `intro`. Whatever shape `picks` takes, the folder's picks and their intros are read back
// from `outreach render` before anything is written: a printed object or a targets.json older than
// the last `outreach pick` would draft to someone they dropped, and a slug pick.json doesn't name is
// refused. The write stage drafts to the picks passed (a subset redrafts those alone); the company
// pass and the folder's `outreach check` read every draft the folder's picks hold whenever that makes
// two or more (review, 2026-11-10). The revise stage revises the drafts of every pick pick.json names
// and their introduction notes, and nothing at a folder with no pick: there only `outreach pick`
// settles one-per-application (review, 2026-11-10).
// variants names each pick's A/B arm (the Lead's draw, balanced across the run's picks): Write sets
// `variant:` on the draft it names, and a company pass keeps each named approach. A revise run with
// variants and nothing failing sets `variant:` on a lone draft, or runs the pass where there are two or more.
// Stage "revise" re-drafts what a newer `outreach check` fails, without new research: a gate added
// after a run (2026-11-10: unresolved, position-met, limits) would otherwise leave old drafts failing.
// The people stage runs for a folder only when its Relate is 'ok': web-only targets were a
// provisional list that render then counted as done (critique, 2026-11-09).
// Relate is not here: a Workflow agent can't reach Chrome (2026-11-09, list_connected_browsers
// returns [] inside a workflow), so the Lead runs Relate as an employ-outreach through Agent, one
// company at a time, between the two stages. roles false: default agents told to read the brief.
const A = args || {}
const ws = A.ws, crew = A.crew, day = A.date
const MAX = A.max_people || 3
const useRoles = A.roles !== false
const FLOW = `${crew}/skills/employ/flows/outreach.md`
const apps = (A.apps || []).map(a => typeof a === 'string' ? JSON.parse(a) : a)
const stage = A.stage || 'people'

const str = { type: 'string' }
const MAP = {
  type: 'object',
  properties: {
    domain: str, email_pattern: str, email_status: { type: 'string', enum: ['inferred', 'weak', 'none'] },
    headcount: str, search_words: { type: 'array', items: str },
    leaders: { type: 'array', items: { type: 'object', properties: { name: str, title: str, why: str, source: str }, required: ['name', 'title'] } },
    notes: str,
  },
  required: ['domain', 'leaders', 'search_words'],
}
const RESEARCH = {
  type: 'object',
  properties: { slug: str, interests: { type: 'integer' }, email_status: { type: 'string', enum: ['published', 'inferred', 'weak', 'none'] }, opener: str,
    opener_read: { type: 'string', enum: ['page', 'summary', 'title'] }, notes: str },
  required: ['slug', 'email_status'],
}
const VERIFY = {
  type: 'object',
  properties: { verdict: { type: 'string', enum: ['pass', 'fix', 'drop'] }, changes: { type: 'array', items: str }, notes: str },
  required: ['verdict'],
}
const WRITE = {
  type: 'object',
  properties: { check_ok: { type: 'boolean' }, channel: str, email_words: { type: 'integer' }, failures: { type: 'array', items: str },
    outliers: { type: 'array', items: str }, notes: str },
  required: ['check_ok'],
}
const CRITIQUE = {
  type: 'object',
  properties: {
    render: str, check_failures: { type: 'array', items: str },
    issues: { type: 'array', items: { type: 'object', properties: {
      stage: { type: 'string', enum: ['Map', 'Relate', 'Research', 'Verify', 'Write', 'Scoring', 'Tooling'] },
      severity: { type: 'string', enum: ['high', 'medium', 'low'] }, problem: str, evidence: str, fix: str },
      required: ['stage', 'severity', 'problem', 'fix'] } },
    best_draft: str, weakest_draft: str, outliers: { type: 'array', items: str }, overall: str,
  },
  required: ['issues', 'overall'],
}

function head(role, section, app) {
  const who = useRoles ? '' :
    `You are the employment crew's ${role} role (employ-${role}). Read your brief first, ${crew}/skills/employ/roles/${role}.md, and hold to it.\n`
  return `${who}Workspace <ws>: ${ws}\nCrew <crew>: ${crew}\nToday: ${day}\n` +
    `Company: ${app.company}. Application folder: ${ws}/applications/${app.folder}/ (role: ${app.role}; posting: ${app.url})` +
    ((app.also || []).length ? `; also applied there for: ${app.also.map(x => x.role).join('; ')}` : '') + '.\n' +
    `Your recipe is the "${section}" section of ${FLOW}; print it with \`employmentcrew flow outreach "${section}"\`, ` +
    `and "Person record" when you write a person's record. Every crew command is \`employmentcrew <tool> ... --ws "${ws}"\`, ` +
    `written out in full. Write only under ${ws}/applications/${app.folder}/outreach/ (and evidence/ where the recipe says). ` +
    `Never message, connect, follow or endorse anyone, and never send anything. You have no browser: LinkedIn is not yours to read.\n`
}
function opts(role, phase, label, schema) {
  const o = { phase, label, schema }
  if (useRoles) o.agentType = role === 'writer' ? 'employ-writer' : 'employ-outreach'
  else if (role !== 'writer') o.model = 'sonnet'
  return o
}

// The company pass's word on A/B arms: keep the ones the Lead named for the picks.
function arms(app, picked) {
  const v = (A.variants || {})[app.folder] || {}
  const named = Object.keys(v).filter(slug => picked.includes(slug)).map(slug => `drafts/${slug}.md as \`${v[slug]}\``)
  return named.length ? `The Lead keeps these as A/B arms: ${named.join('; ')}. Leave each one's approach alone, set ` +
      `\`variant: <its name>\` in its front matter, and resolve collisions in the other drafts. ` : ''
}

// A writer never settles one-per-application: only `outreach pick` archives a draft.
const ONE_PER = `A failing one-per-application is the Lead's, settled by \`outreach pick\`: never move, delete or empty a draft ` +
  `to pass it; say so in your notes. `

// A value the Lead passed as the line a command printed, as `apps` may be (review, 2026-11-10: the
// printed object passed as a string was taken for a slug). A slug never opens on a brace or bracket.
function parsed(x) {
  if (typeof x !== 'string' || !/^\s*[[{]/.test(x)) return x
  try {
    return JSON.parse(x)
  } catch (e) {
    return x
  }
}

// The picks the Lead passed for a folder, each {slug, name?}: a slug; a list of slugs (or of objects);
// the object `outreach pick` printed ({picks: [{slug, name, intro}], ...}), as it stands or as the
// line it printed; targets.json's {picks: [<slugs>], intros}; pick.json's {picks: [{slug, name}]}; or,
// from before they could name several, targets.json's {pick, intro}, {slug, name, intro} or pick.json's
// {slug, name, date, by}. An intro passed is not used: render's, read back from the folder, is.
function picksOf(app) {
  const p = parsed((A.picks || {})[app.folder])
  if (!p) return null
  const one = x => {
    x = parsed(x)
    if (typeof x === 'string') return { slug: x.trim() }
    return x && typeof x === 'object' ? { slug: x.slug || x.pick, name: x.name } : {}
  }
  const list = (typeof p === 'string' ? [one(p)] : Array.isArray(p) ? p.map(one) : Array.isArray(p.picks) ? p.picks.map(one)
    : [one(p)]).filter(x => typeof x.slug === 'string' && x.slug)
  return list.length ? list : null
}

const RESOLVED = {
  type: 'object',
  properties: {
    picks: { type: 'array', items: { type: 'object', properties: { slug: str, intro: str, name: str }, required: ['slug', 'intro'] } },
    drafts: { type: 'array', items: str },
  },
  required: ['picks', 'drafts'],
}
// Each pick, its introduction contact before it: the drafts a folder holds once its picks are written.
const draftsOf = ps => ps.flatMap(p => (p.intro ? [p.intro] : []).concat([p.slug]))

// The folder's picks as `outreach render` prints them, read back every time: pick.json's slugs in the
// case's order, each with the contact whose `intro_for` names them (review, 2026-11-10: a bare slug
// dropped the introduction note, and a printed object or targets.json older than the last `outreach
// pick` named someone they had dropped). Returns {all, mine, held}: every pick at the folder; those the
// Lead passed (every one when they passed none); and the slugs among the picks and their introduction
// contacts whose draft is on disk. A slug passed that pick.json doesn't name is no pick: nothing is
// written to anyone the owner didn't choose, and the others passed are written as usual.
async function resolvePicks(app, phase, need) {
  const p = picksOf(app)
  if (!p && !need) return null
  const out = `${ws}/applications/${app.folder}/outreach`
  const r = await agent(`Run \`employmentcrew outreach render "${app.folder}" --ws "${ws}"\` and return each slug under ` +
    `"picks" it printed, in that order, with the slug "intros" gives it (an empty string when it has none) and the "name" ` +
    `${out}/pick.json gives that slug (empty when it gives none); an empty list when it printed none. Under "drafts", return ` +
    `each of those slugs and intros that has a file at ${out}/drafts/<slug>.md. Change nothing else.`,
    { phase, label: `pick:${app.company}`, schema: RESOLVED, effort: 'low' })
  if (!r) {
    log(`${app.company}: the picks could not be read back from \`outreach render\`; nothing is ${phase === 'Write' ? 'written' : 'revised'} there`)
    return { all: [], mine: [], held: new Set() }
  }
  const given = new Map((p || []).map(x => [x.slug, x]))
  const all = (r.picks || []).filter(x => x && x.slug)
    .map(x => ({ slug: x.slug, name: x.name || (given.get(x.slug) || {}).name || '', intro: x.intro || null }))
  const ours = draftsOf(all)
  // A read-back that leaves `drafts` out counts every draft as held: a pass that finds one missing
  // costs less than a pass skipped where two picks share a sentence.
  const held = new Set(Array.isArray(r.drafts) ? r.drafts.filter(s => ours.includes(s)) : ours)
  if (!p) return { all, mine: all, held }
  const named = new Set(all.map(x => x.slug))
  const off = p.filter(x => !named.has(x.slug)).map(x => x.slug)
  if (off.length) {
    log(`${app.company}: picks names ${off.join(', ')}, but pick.json names ${all.map(x => x.slug).join(', ') || 'nobody'}; ` +
      `\`outreach pick\` records the owner's choice first, and nothing is written to ${off.join(', ')} until it does`)
  }
  return { all, mine: all.filter(x => given.has(x.slug)), held }
}

const whoOf = p => p.name ? `${p.name} (${p.slug})` : p.slug
const andOf = xs => xs.length < 3 ? xs.join(' and ') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`

async function person(app, t) {
  const who = `${t.name} (${t.slug})`
  const r = await agent(head('outreach', 'Research', app) +
    `\nResearch ${who}: read people/${t.slug}.json and map.md, research them beyond LinkedIn, fill the record ` +
    `and write people/${t.slug}.md. Record \`opener.read\` as far as you actually read its source (page, summary or title). ` +
    `An address the company's own page publishes for contacting them sets email.invited, and a published address map.md lacks ` +
    `goes under its Address format as \`published: <addr> (<url>), <name>\`. ` +
    `Return the slug, how many sourced interests you found, the address status, the opener and its read.`,
    opts('outreach', 'Research', `research:${t.slug}`, RESEARCH))
  if (!r) return { slug: t.slug, name: t.name, failed: 'research' }
  const v = await agent(head('outreach', 'Verify', app) +
    `\nVerify ${who}. Another researcher wrote people/${t.slug}.json and .md; assume something in them is wrong and find it. ` +
    `Open every source again; LinkedIn's is the saved linkedin.json. Correct what you can in place and set verify ` +
    `{verdict, notes, quotes}: when opener.read is page, quotes holds the sentence on the page behind the opener and each ` +
    `interest; a claim with none is rewritten from what the page says, or set specific: false and read: summary. ` +
    `A LinkedIn title that dated press contradicts, with no self-published page linking the profile, sets currency: unconfirmed. ` +
    `Every title qualifier carries its page's URL and date; a directory that relays press is marked secondary, with the ` +
    `first-party byline cited beside it. Drop only on evidence against the record (a namesake, a newer employer, a departure), never ` +
    `for a missing interest or opener.`,
    opts('outreach', 'Verify', `verify:${t.slug}`, VERIFY))
  return { slug: t.slug, name: t.name, research: r, verify: v }
}

// One draft: the pick's, or the introduction contact's note to it.
async function writeDraft(app, slug, brief) {
  const arm = ((A.variants || {})[app.folder] || {})[slug]
  const w = await agent(head('writer', 'Write', app) + `\n` + brief +
    (arm ? `The Lead keeps this draft as the A/B arm \`${arm}\`: set \`variant: ${arm}\` in its front matter. ` : '') +
    `Restate the bank's in-house terms (must-fix, binds, the base) in the reader's words unless the record shows an engineering ` +
    `title. To the hiring chain (relevance: hiring_manager), one clause ties the cited fact to the posting's core work, as their ` +
    `position, never as experience the bank lacks. ` +
    `Then run \`employmentcrew outreach check "${app.folder}" ${slug} --ws "${ws}"\` and revise until it passes. ` +
    `Return whether the check passed, the channel and the email's word count.`,
    opts('writer', 'Write', `write:${slug}`, WRITE))
  return { slug, write: w }
}

async function mapOne(app) {
  const m = await agent(head('outreach', 'Map', app) +
    `\nMap the org around this role from the web (no LinkedIn) and write outreach/map.md afresh: one already there is the last ` +
    `run's, a source to reread, not a result. An address the company's contact page reveals on a click is published: read it ` +
    `once, from the page's source where a script builds it, and write it under Address format as \`published: <addr> (<url>), <name>\`. ` +
    `Return the leaders, the search words, ` +
    `the headcount with its source, and the address format.`,
    opts('outreach', 'Map', `map:${app.company}`, MAP))
  return { folder: app.folder, company: app.company, map: m }
}

async function peopleOf(app) {
  const rel = (A.relate || {})[app.folder]
  if (rel !== 'ok') {
    log(`${app.company}: Relate is ${rel || 'not run'}; the people stage waits for it`)
    return { folder: app.folder, company: app.company, people: [], waiting: 'relate' }
  }
  let targets = (A.targets || {})[app.folder] || []
  if (targets.length > MAX) {
    log(`${app.company}: ${targets.length} targets, ${MAX} kept: ${targets.slice(MAX).map(t => t.name).join(', ')} left out`)
    targets = targets.slice(0, MAX)
  }
  if (!targets.length) {
    log(`${app.company}: no targets from Relate; nothing to research`)
    return { folder: app.folder, company: app.company, people: [] }
  }
  const people = (await parallel(targets.map(t => () => person(app, t)))).filter(Boolean)
  const critique = A.critique ? await critiqueOf(app, 'people', { people }) : null
  return { folder: app.folder, company: app.company, people, critique }
}

// The test runs' reviewer: after the people stage it judges the research and the case for one pick;
// after the write stage, the pick and its drafts (a test run picks nothing, so its critique is the first).
async function critiqueOf(app, after, returned) {
  const drafts = after === 'write'
  return agent(
    `You review a test run of the employment crew's outreach flow (${FLOW}) for ${app.company}, folder ` +
    `${ws}/applications/${app.folder}/outreach/. Workspace ${ws}, crew ${crew}, today ${day}.\n` +
    `What the ${after} stage returned: ${JSON.stringify(returned).slice(0, 7000)}\n` +
    `1. Run \`employmentcrew outreach render "${app.folder}" --ws "${ws}"\` and \`employmentcrew outreach check "${app.folder}" --ws "${ws}"\`.\n` +
    `2. Read every file under outreach/ (map.md, discovery.md, linkedin.json, people/, pick.json, drafts/, targets.md) and the flow. Judge each stage ` +
    `against its recipe: did Relate find the people who matter for this role (the hiring manager, the function's leaders) and the shared ` +
    `history that exists (their employers in the bank and state/outreach.yaml's related companies, against their careers)? ` +
    (drafts
      ? `Was each pick a person close to the hiring decision, the first the closest, then the one with the strongest shared ` +
        `history? Where they named more than one, do the drafts read as written to each person, not as one message twice? `
      : `Nothing is picked or drafted yet: which target would you recommend as the one pick (closest to the hiring decision, then the ` +
        `strongest shared history), and does targets.md make that case with its sources? `) +
    `Spot-check at least three research sources with WebFetch: right person, says what the record says? Did anything cross the privacy ` +
    `line (family, home, health, faith, politics, money)? Are the address claims sourced as the record says? ` +
    (drafts
      ? `Would a busy executive answer each draft, and does each read as the owner (their own letter draft in the folder is the ` +
        `reference) rather than as a template? `
      : '') +
    `Are the estimates plausible against each other?\n` +
    `3. Return issues ranked by severity, each with the evidence and a concrete fix to the flow, a page script, the outreach tool or the ` +
    `scoring. Don't fix anything yourself, and don't open LinkedIn.`,
    { phase: 'Critique', label: `critique:${after}:${app.company}`, schema: CRITIQUE })
}

// Why the drafts at one company are read together, of those `present` names: two picks there compare
// notes, and a contact may forward the note to the person it introduces, who then reads both.
function together(ps, present) {
  const why = []
  const here = ps.filter(p => present.includes(p.slug))
  if (here.length > 1) why.push(`${andOf(here.map(whoOf))} are each a pick at one company, and people in one org compare notes`)
  for (const p of here.filter(x => x.intro && present.includes(x.intro))) {
    why.push(`${p.intro} may forward the note to ${whoOf(p)}, who then reads both`)
  }
  return why.join('; ') || 'These drafts go to one company'
}

// The folder's picks with their intros, as the stage returns them; `pick` and `intro` name the first.
const summary = all => ({ picks: all.map(p => p.slug), intros: Object.fromEntries(all.filter(p => p.intro).map(p => [p.slug, p.intro])),
  pick: all[0].slug, intro: all[0].intro || null })

async function writeOne(app) {
  const res = await resolvePicks(app, 'Write', false)
  if (!res || !res.mine.length) {
    // A read-back that named picks but none of those passed has logged why already.
    if (!res || !res.all.length) log(`${app.company}: no pick; the owner chooses one person before anything is written`)
    return { folder: app.folder, company: app.company, waiting: 'pick' }
  }
  const { all, mine, held } = res
  const jobs = []
  for (const p of mine) {
    const who = whoOf(p)
    const rest = all.filter(x => x.slug !== p.slug)
    const now = rest.filter(x => mine.includes(x)).map(whoOf)
    const standing = rest.filter(x => !mine.includes(x))
    jobs.push(() => writeDraft(app, p.slug,
      (rest.length
        ? `The owner picked ${who} at this application, one of the ${all.length} people they named here (outreach/pick.json; owner, ` +
          `2026-11-10: each person they name is a pick). ` +
          (now.length ? `Other writers draft to ${andOf(now)}. ` : '') +
          (standing.length ? `The drafts to ${andOf(standing.map(whoOf))} are not yours: leave ` +
            `${andOf(draftsOf(standing).map(s => `drafts/${s}.md`))} as they stand. ` : '') +
          `The company pass reads the drafts together. `
        : `The owner picked ${who} as the one person to write to at this application (outreach/pick.json; owner, 2026-11-10). `) +
      `Draft the message from the owner to them: drafts/${p.slug}.md, following the recipe. ` +
      (p.intro ? `They are reached through an introduction from people/${p.intro}.json, whose note another writer drafts beside ` +
        `yours: yours carries \`## After the introduction\` and the fallback channel's section, which never names the contact. ` : '')))
    if (p.intro) {
      jobs.push(() => writeDraft(app, p.intro,
        `Draft the introduction request from the owner to the first-degree contact in people/${p.intro}.json, whose ` +
        `\`intro_for\` names ${who}, ${rest.length ? 'a person' : 'the one person'} the owner picked here: drafts/${p.intro}.md, ` +
        `the recipe's intro-path message, with the two-line note the contact can forward. Another writer drafts the message ` +
        `to ${who}. `))
    }
  }
  const drafts = (await parallel(jobs)).filter(Boolean)
  // Every draft the folder's picks hold after this run, not only the ones it wrote: a pick redrafted
  // alone still shares an org with the others (review, 2026-11-10).
  const wrote = new Set(drafts.filter(d => d.write).map(d => d.slug))
  const present = draftsOf(all).filter(s => wrote.has(s) || held.has(s))
  let company = null
  if (present.length > 1) {
    company = await agent(head('writer', 'Write', app) +
      `\nThe company pass (the end of the recipe): read ${present.map(s => `drafts/${s}.md`).join(', ')} together with ` +
      `each person's record. ${together(all, present)}, so no two share a sentence, subject, section's first words or ask's frame, ` +
      `and no fact is cited in more than two. Revise what collides, keeping each draft's reason for writing to that person. Then run ` +
      `\`employmentcrew outreach check "${app.folder}" --ws "${ws}"\` and revise until every row passes, (company) included. ` +
      ONE_PER +
      `Append \`## Company pass\` to discovery.md: each draft you changed and why. Refer to each person by name, never by ` +
      `pronoun. Never edit people/*.json. ` + arms(app, all.map(p => p.slug)) +
      `Return whether the check passed and what you changed.`,
      opts('writer', 'Company', `company:${app.company}`, WRITE))
  }
  const critique = A.critique ? await critiqueOf(app, 'write', { picks: all, written: mine.map(p => p.slug), drafts, company }) : null
  return { folder: app.folder, company: app.company, ...summary(all), written: mine.map(p => p.slug), drafts,
    company_pass: company, critique }
}

async function reviseOne(app) {
  const fails = (A.revise || {})[app.folder] || {}
  const v = (A.variants || {})[app.folder] || {}
  if (!Object.keys(fails).length && !Object.keys(v).length) return { folder: app.folder, company: app.company, revised: [] }
  // The drafts of every pick pick.json names and their introduction notes are revised, whichever picks
  // the Lead passed (owner, 2026-11-10; review, 2026-11-10: a pick left out of `picks` was logged as no
  // pick); a folder with no pick waits for one, since its drafts are alternates until they choose
  // (review, 2026-11-10: the six folders written before the ruling fail one-per-application, which no
  // writer can fix).
  const res = await resolvePicks(app, 'Revise', true)
  if (!res.all.length) {
    log(`${app.company}: no pick; Revise waits for the owner's pick (\`outreach pick\`), which archives the others' drafts`)
    return { folder: app.folder, company: app.company, revised: [], waiting: 'pick' }
  }
  const { all, held } = res
  const picked = all.map(p => p.slug)
  const mine = draftsOf(all)
  const off = Object.keys(fails).filter(slug => !mine.includes(slug)).concat(Object.keys(v).filter(slug => !picked.includes(slug)))
  if (off.length) log(`${app.company}: ${off.join(', ')} not revised: neither a pick (${picked.join(', ')}) nor the introduction to one`)
  const slugs = Object.keys(fails).filter(slug => mine.includes(slug))
  const named = Object.keys(v).filter(slug => picked.includes(slug))
  if (!slugs.length && !named.length) return { folder: app.folder, company: app.company, ...summary(all), revised: [] }
  const revised = await parallel(slugs.map(slug => () => agent(head('writer', 'Write', app) +
    `\nRevise drafts/${slug}.md. \`employmentcrew outreach check\` now fails it:\n${fails[slug]}\n` +
    `Read the recipe's Write section again (it changed today), the person's record and people/${slug}.md, then revise the draft ` +
    `so it passes, keeping its reason for writing to this person. A gate that fails on the record goes in your notes for the Lead, ` +
    `with its line; never edit people/*.json. ` +
    (v[slug] ? `The Lead keeps this draft as the A/B arm \`${v[slug]}\`: keep its approach and \`variant: ${v[slug]}\`. ` : '') +
    `Run \`employmentcrew outreach check "${app.folder}" ${slug} --ws "${ws}"\` until it ` +
    `passes. Return whether it passed and what you changed.`,
    opts('writer', 'Revise', `revise:${slug}`, WRITE))))
  // Two drafts or more on disk are the picks' and their introduction notes. A lone draft has nothing to
  // compare, so no pass runs, and a writer sets a named arm on it when nothing failed it.
  const present = mine.filter(s => held.has(s) || slugs.includes(s))
  const two = present.length > 1
  let company = null
  let tagged = []
  if (two) {
    company = await agent(head('writer', 'Write', app) +
      `\nThe company pass after a revision: read ${present.map(s => `drafts/${s}.md`).join(', ')} together (${together(all, present)}). ` +
      `Run \`employmentcrew outreach check "${app.folder}" --ws "${ws}"\` ` +
      `and revise until every row passes, (company) included; reword a shared sentence before swapping a fact. A (company) gate on ` +
      `map.md or discovery.md (map-sources) is fixed by removing the named source's name from that file and saying where the fact came ` +
      `from instead, or "unsourced". ` + ONE_PER + `Append \`## Company pass (revised ${day})\` to discovery.md, referring to each person by ` +
      `name, never by pronoun. Never edit people/*.json. ` + arms(app, picked) +
      `Return whether the check passed and what you changed.`,
      opts('writer', 'Revise', `revise-company:${app.company}`, WRITE))
  } else {
    tagged = await parallel(named.filter(slug => !slugs.includes(slug)).map(slug => () => agent(head('writer', 'Write', app) +
      `\nThe Lead keeps drafts/${slug}.md as the A/B arm \`${v[slug]}\`: set \`variant: ${v[slug]}\` in its front matter and ` +
      `change nothing else. Run \`employmentcrew outreach check "${app.folder}" ${slug} --ws "${ws}"\` and return whether it passed.`,
      opts('writer', 'Revise', `arm:${slug}`, WRITE))))
  }
  return { folder: app.folder, company: app.company, ...summary(all), revised: revised.filter(Boolean), arms: tagged.filter(Boolean),
    company_pass: company }
}

if (stage === 'revise') {
  const out = await parallel(apps.map(app => () => reviseOne(app)))
  return { stage, companies: out.filter(Boolean) }
}
if (stage === 'map') {
  const maps = await parallel(apps.map(app => () => mapOne(app)))
  return { stage, companies: maps.filter(Boolean) }
}
if (stage === 'write') {
  const out = await parallel(apps.map(app => () => writeOne(app)))
  return { stage, companies: out.filter(Boolean) }
}
const out = await pipeline(apps, peopleOf)
return { stage, companies: out.filter(Boolean) }
