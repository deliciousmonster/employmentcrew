#!/usr/bin/env python3
"""Check a document against Pangram's AI-text detector, and keep the result beside the document.

Pangram (pangram.com) scores text segment by segment as human or AI with a confidence. The check
runs in the owner's own signed-in account in Chrome (flows/pangram.md); this tool does the parts
that need no browser:

  prepare <doc.md> [--out FILE]    strip every HTML comment (earlier markers included) and the
                                   contact line, write the text to paste (default: beside the
                                   document's run reports, as <stem>.pangram.txt), print the word
                                   count and the credits it costs (one per 100 words)
  report <segments.jsonl> --run LABEL [--verdict TEXT] [--doc FILE]
                                   the run's markdown report (verdict, then a table of the AI
                                   segments) on stdout, for <application>/pangram-<doc>-<date>-<run>.md
  mark <doc.md> <segments.jsonl> --run LABEL
                                   replace the document's pangram markers with this run's: each AI
                                   segment wrapped in <!--pangram LABEL AI <confidence> <N>w-->
                                   ... <!--/pangram-->, invisible when rendered; prints what it
                                   could not place
  strip <doc.md>                   remove every pangram marker, leaving the text

segments.jsonl holds one JSON object per segment as Pangram lists it, read off the result page:
{"n": 6, "label": "AI", "confidence": "high", "words": 73, "text": "..."}. `label` is AI or
Human (Pangram's "Mixed" segments count as AI here); a `text` Pangram cut short with "…" is placed
by its opening words and extended to its word count.

Usage: uv run --project <crew> python <crew>/src/employmentcrew/tools/pangram.py <command> ...
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

COMMENT = re.compile(r"<!--.*?-->", re.S)
MARK = re.compile(r"<!--\s*/?pangram\b.*?-->", re.S)
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}|linkedin\.com/in/", re.I)
GREETING = re.compile(r"^\s*(?:dear|hello|hi|to whom)\b", re.I)
QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "})


def words(text: str) -> int:
    return len(re.findall(r"\S+", text))


def prepare(md: str) -> str:
    """The text to paste: no comments, no contact line anywhere, and for a letter no header above its
    greeting (the name and title lines), single blank lines."""
    text = COMMENT.sub("", md)
    lines = [l for l in text.splitlines() if not CONTACT.search(l)]
    greet = next((i for i, l in enumerate(lines[:15]) if GREETING.match(l)), None)
    lines = lines[greet:] if greet is not None else lines
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def strip(md: str) -> str:
    return MARK.sub("", md)


def _norm(md: str) -> tuple:
    """md with whitespace runs collapsed and quotes and dashes plain, and the index in md of each kept character."""
    out, idx, space = [], [], False
    for i, ch in enumerate(md):
        ch = ch.translate(QUOTES)
        if ch.isspace():
            if not space and out:
                out.append(" ")
                idx.append(i)
            space = True
            continue
        space = False
        out.append(ch)
        idx.append(i)
    return "".join(out), idx


def _find(md: str, seg: dict) -> tuple | None:
    """(start, end) in md of one segment, or None."""
    norm, idx = _norm(md)
    text = re.sub(r"\s+", " ", str(seg.get("text", "")).translate(QUOTES)).strip()
    cut = text.endswith(("…", "...")) or not text
    text = text.rstrip("…").rstrip(".").strip() if cut else text
    if not text:
        return None
    probe = text if not cut else " ".join(text.split()[:8])
    at = norm.find(probe)
    if at < 0:
        return None
    if not cut:
        return idx[at], idx[at + len(probe) - 1] + 1
    want = int(seg.get("words") or words(text))  # extend to the segment's word count
    m = list(re.finditer(r"\S+", norm[at:]))
    last = m[min(want, len(m)) - 1]
    return idx[at], idx[at + last.end() - 1] + 1


def ai(segs: list) -> list:
    return [s for s in segs if str(s.get("label", "")).lower() in ("ai", "mixed", "ai-generated", "ai generated")]


def mark(md: str, segs: list, run: str) -> tuple:
    """(md with this run's markers, the AI segments it could not place)."""
    md = strip(md)
    spans, missed = [], []
    for s in ai(segs):
        found = _find(md, s)
        (spans.append((found, s)) if found else missed.append(s))
    for (a, b), s in sorted(spans, key=lambda x: -x[0][0]):
        tag = f"<!--pangram {run} AI {s.get('confidence', '')} {s.get('words', words(md[a:b]))}w-->".replace("  ", " ")
        md = md[:a] + tag + md[a:b] + "<!--/pangram-->" + md[b:]
    return md, missed


def report(segs: list, run: str, verdict: str = "", doc: str = "") -> str:
    flagged = ai(segs)
    total = sum(int(s.get("words") or 0) for s in segs)
    lines = [f"# Pangram {run}" + (f": {doc}" if doc else ""), ""]
    if verdict:
        lines += [f"**Verdict: {verdict}.** {len(flagged)} of {len(segs)} segments AI, "
                  f"{sum(int(s.get('words') or 0) for s in flagged)} of {total} words.", ""]
    lines += ["| # | conf | words | text |", "|---|---|---|---|"]
    for s in flagged:
        t = re.sub(r"\s+", " ", str(s.get("text", ""))).replace("|", "/")
        lines.append(f"| {s.get('n', '')} | {s.get('confidence', '')} | {s.get('words', '')} | {t[:140]}{'…' if len(t) > 140 else ''} |")
    return "\n".join(lines) + "\n"


def _segs(path: str) -> list:
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["prepare", "report", "mark", "strip"])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--run", default="run")
    ap.add_argument("--verdict", default="")
    ap.add_argument("--doc", default="")
    a = ap.parse_args(argv)
    if a.command == "prepare":
        doc = Path(a.paths[0])
        text = prepare(doc.read_text())
        out = Path(a.out) if a.out else doc.with_suffix(".pangram.txt")
        out.write_text(text)
        n = words(text)
        print(json.dumps({"text": str(out), "words": n, "credits": math.ceil(n / 100)}))
    elif a.command == "report":
        print(report(_segs(a.paths[0]), a.run, a.verdict, a.doc), end="")
    elif a.command == "mark":
        doc = Path(a.paths[0])
        md, missed = mark(doc.read_text(), _segs(a.paths[1]), a.run)
        doc.write_text(md)
        print(json.dumps({"marked": len(ai(_segs(a.paths[1]))) - len(missed),
                          "missed": [s.get("n") for s in missed]}))
        return 1 if missed else 0
    else:
        doc = Path(a.paths[0])
        doc.write_text(strip(doc.read_text()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
