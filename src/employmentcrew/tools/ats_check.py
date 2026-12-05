#!/usr/bin/env python3
"""Check a resume PDF the way an ATS parser reads it, and check its claims against the fact bank.

Gates (any FAIL exits 1):
  text        every word of the source survives pdftotext in raw and layout modes
              (catches dropped ligatures and spaces lost to kerning)
  ligatures   no ligature code points (U+FB00-FB06) in the extracted text
  headings    EXPERIENCE, SKILLS and EDUCATION each appear as their own line
  contact     email and phone are on the first lines of the raw text
  dates       every role header carries a Mon YYYY - Mon YYYY|Present range
  pages       two pages or fewer
  facts       every figure in the resume ($, %, x, M, K, ms, +) appears in the fact bank
  retired     no retired claim from the fact bank appears (its `patterns:`, or the claim itself)
  phrasing    no wording the bank's `phrasing:` list says to avoid (each entry: avoid, use, reason)
  summary     beyond its first sentence, the summary is not a base resume's summary word for word
              (resumes/base/ in the bank's workspace); a tailored summary adds a sentence for the posting
  record      when the workspace keeps a record (record/history.yaml), every summary sentence,
              bullet and line of the resume is one the record holds; new wording goes into the
              record first
  keywords    with --keywords FILE (one per line), report coverage; FAIL below --min-coverage

The fact bank defaults to the workspace that holds <resume.md> (facts/facts.yaml, found by
walking up from it); pass --facts for a resume outside a workspace.

Usage: uv run --project <crew> python <crew>/src/employmentcrew/tools/ats_check.py <resume.pdf> <resume.md> [--facts <ws>/facts/facts.yaml] [--keywords kw.txt] [--min-coverage 0.7]
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

import yaml

try:
    from employmentcrew.tools.guard import record_pass
except ImportError:  # run as a script, as the flows do
    from guard import record_pass

MONTH_RANGE = re.compile(r"[A-Z][a-z]{2} \d{4} - (?:Present|[A-Z][a-z]{2} \d{4})")
FIGURE = re.compile(r"(?<![\w.])(?:\$?\d[\d,.]*(?:\s?(?:M|K|MM|ms|x|%|\+))+|\$\d[\d,.]*)")

def summary_sentences(text):
    """The sentences of a resume source's SUMMARY section, whitespace-normalized."""
    out, on = [], False
    for line in text.splitlines():
        t = line.strip()
        if t == "SUMMARY":
            on = True
        elif on and t and t.isupper() and not re.search(r"[a-z]", t):
            break
        elif on and t:
            out.append(t)
    para = re.sub(r"\s+", " ", " ".join(out)).strip()
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])", para) if x]


def stock_summary(src, base_dir):
    """The base resume whose summary this one repeats past its first sentence, or None."""
    mine = summary_sentences(src)
    if len(mine) < 2:
        return None
    for path in sorted(glob.glob(os.path.join(base_dir, "*.md"))):
        with open(path, encoding="utf-8") as f:
            base = summary_sentences(f.read())
        if base and set(mine[1:]) <= set(base[1:]):
            return os.path.basename(path)
    return None


def phrasing_hits(src, facts):
    """'found -> use' for each `phrasing:` entry of the bank whose pattern the source matches."""
    hits = []
    for item in facts.get("phrasing", []) or []:
        m = re.search(item["avoid"], src)
        if m:
            hits.append(f"'{m.group(0)}' -> {item.get('use', 'rephrase')}")
    return hits


class MissingPoppler(RuntimeError):
    pass


def need_poppler():
    missing = [t for t in ("pdftotext", "pdfinfo") if not shutil.which(t)]
    if missing:
        raise MissingPoppler(f"ats_check needs poppler ({', '.join(missing)} not on PATH): "
                             "brew install poppler (macOS) or apt install poppler-utils (Linux)")


def pdftotext(pdf, mode):
    need_poppler()
    return subprocess.run(["pdftotext", mode, pdf, "-"], capture_output=True, text=True, check=True).stdout


def words(text):
    return re.findall(r"[A-Za-z][A-Za-z']{3,}", text)


def bank_for(source):
    """The fact bank of the workspace that holds source: the nearest facts/facts.yaml above it."""
    d = os.path.dirname(os.path.abspath(source))
    while True:
        if os.path.exists(os.path.join(d, "facts", "facts.yaml")):
            return os.path.join(d, "facts", "facts.yaml")
        if os.path.dirname(d) == d:
            raise SystemExit(f"no facts/facts.yaml above {source}; pass --facts")
        d = os.path.dirname(d)


def check(pdf, source, facts=None, keywords=None, min_coverage=0.7):
    """Run every gate; returns (name, ok, detail) per gate."""
    facts = facts or bank_for(source)
    a = argparse.Namespace(pdf=pdf, source=source, facts=facts, keywords=keywords, min_coverage=min_coverage)
    with open(a.source, encoding="utf-8") as f:
        src = f.read()
    raw = pdftotext(a.pdf, "-raw")
    layout = pdftotext(a.pdf, "-layout")
    results = []

    def gate(name, ok, detail=""):
        results.append((name, ok, detail))

    # text: every source word must come back, in both extraction modes
    raw_words, layout_words = set(words(raw)), set(words(layout))
    missing = sorted({w for w in words(src) if w not in raw_words or w not in layout_words})
    gate("text", not missing, ", ".join(missing[:15]))

    lig = [c for c in raw if "ﬀ" <= c <= "ﬆ"]
    gate("ligatures", not lig, f"{len(lig)} ligature characters")

    lines = [l.strip() for l in raw.splitlines()]
    need = [h for h in ("EXPERIENCE", "SKILLS", "EDUCATION") if h not in lines]
    gate("headings", not need, "missing: " + ", ".join(need))

    head = "\n".join(lines[:6])
    ok_contact = bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", head)) and bool(re.search(r"\d{3}\D?\d{3}\D?\d{4}", head))
    gate("contact", ok_contact, "email or phone not in the first lines")

    exp = src.split("EXPERIENCE", 1)[-1].split("SKILLS", 1)[0]
    headers = [l.strip() for l in exp.splitlines() if l.count("|") >= 2]
    bad = [h for h in headers if not MONTH_RANGE.search(h)]
    gate("dates", not bad, "; ".join(bad))

    info = subprocess.run(["pdfinfo", a.pdf], capture_output=True, text=True).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    gate("pages", pages <= 2, f"{pages} pages")

    with open(a.facts, encoding="utf-8") as f:
        facts_text = f.read()
    facts = yaml.safe_load(facts_text)
    norm_facts = re.sub(r"\s+", " ", facts_text)
    figures = sorted(set(m.group(0).strip() for m in FIGURE.finditer(src)))
    unsourced = [f for f in figures if f not in norm_facts]
    gate("facts", not unsourced, "figures not in the fact bank: " + ", ".join(unsourced))

    hits = []
    for item in facts.get("retired", []):
        for pat in item.get("patterns") or [re.escape(item["claim"])]:
            if re.search(pat, src):
                hits.append(item["claim"])
    gate("retired", not hits, "; ".join(sorted(set(hits))))

    hits = phrasing_hits(src, facts)
    gate("phrasing", not hits, "; ".join(hits))

    base_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(a.facts))), "resumes", "base")
    is_base = os.path.dirname(os.path.abspath(a.source)) == base_dir
    stock = None if is_base else stock_summary(src, base_dir)
    gate("summary", not stock, f"repeats {stock}'s summary; add a sentence that meets this posting")

    ws = os.path.dirname(os.path.abspath(a.facts))
    if os.path.exists(os.path.join(ws, "record", "history.yaml")):
        from pathlib import Path
        from employmentcrew.tools import record
        loose = record.contained(record.Record(Path(ws)), src)
        gate("record", not loose, "; ".join(loose[:5]) + (f" (+{len(loose) - 5} more)" if len(loose) > 5 else ""))

    if a.keywords:
        kws = [k.strip() for k in open(a.keywords, encoding="utf-8") if k.strip() and not k.startswith("#")]
        low = re.sub(r"\s+", " ", raw.lower())
        found = [k for k in kws if k.lower() in low]
        cov = len(found) / len(kws) if kws else 1.0
        gate("keywords", cov >= a.min_coverage,
             f"{len(found)}/{len(kws)} ({cov:.0%})" + ("; missing: " + ", ".join(k for k in kws if k not in found) if len(found) < len(kws) else ""))

    return results


def report(results):
    """One line per gate, as the CLI prints them."""
    width = max(len(n) for n, _, _ in results)
    # keywords prints its count and misses even on a pass, so a keyword below the bar is still seen
    shown = lambda name, ok, detail: detail if (not ok or name == "keywords") else ""
    return [f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {shown(name, ok, detail)}".rstrip() for name, ok, detail in results]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("source")
    ap.add_argument("--facts")
    ap.add_argument("--keywords")
    ap.add_argument("--min-coverage", type=float, default=0.7)
    a = ap.parse_args()
    try:
        results = check(a.pdf, a.source, a.facts, a.keywords, a.min_coverage)
    except MissingPoppler as e:
        print(e, file=sys.stderr)
        return 2
    for line in report(results):
        print(line)
    if not all(ok for _, ok, _ in results):
        return 1
    record_pass(a.pdf, a.source)  # the upload hook (guard.py) lets this exact file go out
    return 0


if __name__ == "__main__":
    sys.exit(main())
