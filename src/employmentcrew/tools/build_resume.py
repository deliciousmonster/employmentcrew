#!/usr/bin/env python3
"""Build an ATS-safe PDF from a resume in the crew's plain-text format.

Format (one resume per .md file):
  line 1            name
  line 2            target title
  line 3            contact line
  ALL-CAPS line     section heading (SUMMARY, EXPERIENCE, SKILLS, ...)
  "A | B | ... "    role or sub-role header (bold if it carries a date range or company)
  "- text"          bullet
  "Label: text"     inside SKILLS, a labelled line
  anything else     paragraph

With --letter, the same three header lines open a cover letter: a rule like a section heading's
runs under the contact line, the side margins double, paragraphs are separated by a blank line,
and consecutive lines inside a paragraph (the signature block) stay together. A contact line
closing the letter is dropped, since the header carries it. --signature <png> places the owner's
signature image between the closing line ("Kindest regards,") and the printed name.

The PDF is printed by headless Chrome from generated HTML with ligatures off and a plain
sans-serif font, so pdftotext gets every letter and every space back.

Usage: uv run --project <crew> python <crew>/src/employmentcrew/tools/build_resume.py <resume.md> [-o out.pdf] [--letter]
"""
import argparse
import base64
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
HEADING = re.compile(r"^[A-Z][A-Z &/,]+$")

CSS = """
@page { size: Letter; margin: 0.5in 0.6in; }
* { font-variant-ligatures: none; font-feature-settings: "liga" 0, "clig" 0, "dlig" 0; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 9.8pt; line-height: 1.28; color: #000; margin: 0; }
h1 { font-size: 17pt; margin: 0; letter-spacing: 0; text-align: center; }
.title { text-align: center; font-size: 11pt; font-weight: bold; margin: 2px 0; }
.contact { text-align: center; margin-bottom: 6px; }
h2 { font-size: 10.5pt; margin: 14.7pt 0 7.35pt;  /* a full body line (9.8pt x 1.5) above, half a line under the rule (owner, 2026-10-20) */ border-bottom: 1px solid #000; padding-bottom: 1px; }
.role { font-weight: bold; margin: 6px 0 1px; }
.subrole { font-style: italic; margin: 0; }
p { margin: 1px 0 2px; }
ul { margin: 1px 0 3px 0; padding-left: 14px; }
li { margin: 0 0 1px; }
p, li { line-height: 1.5; }  /* breathing room for summary, context lines and bullets (owner, 2026-10-20) */
"""

LETTER_CSS = """
@page { margin: 0.5in 1.2in; }
.contact { margin-bottom: 0; border-bottom: 1px solid #000; padding-bottom: 1px; }
.letter { margin-top: 3em; }
.letter p { margin: 0 0 1.5em; }  /* the resume's 1.5 line height, a blank line between paragraphs (owner, 2026-10-20) */
.signature { display: block; height: 0.45in; margin: 2px 0 2px 4px; }
"""


def find_chrome() -> str:
    """$EMPLOYMENTCREW_CHROME, then a Chrome or Chromium name on PATH, then the macOS app."""
    env = os.environ.get("EMPLOYMENTCREW_CHROME")
    if env:
        if os.path.isfile(env) and os.access(env, os.X_OK):
            return env
        raise SystemExit(f"build_resume: EMPLOYMENTCREW_CHROME={env} is not an executable file")
    for name in CHROME_NAMES:
        found = shutil.which(name)
        if found:
            return found
    if os.path.isfile(MAC_CHROME) and os.access(MAC_CHROME, os.X_OK):
        return MAC_CHROME
    raise SystemExit("build_resume: no Chrome or Chromium found. Install Google Chrome or Chromium, "
                     "or set EMPLOYMENTCREW_CHROME to the browser binary.")


def letter_html(lines: list[str], contact: str = "", signature: str | None = None) -> str:
    """Body paragraphs split on blank lines; lines inside one paragraph keep their breaks. The
    signature image goes before the last line of the last paragraph (the printed name)."""
    blocks, cur = [], []
    for raw in lines + [""]:
        line = raw.strip()
        if line:
            cur.append(html.escape(line))
        elif cur:
            blocks.append(cur)
            cur = []
    head = {html.escape(f.strip()) for f in contact.split("|") if f.strip()}
    if blocks and len(blocks[-1]) > 1 and head:
        tail = {f.strip() for f in blocks[-1][-1].split("|") if f.strip()}
        if tail and tail <= head:  # the header's contact line, whole or without its city
            blocks[-1].pop()
    if signature and blocks and len(blocks[-1]) > 1:
        with open(signature, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        img = f'<img class="signature" alt="" src="data:image/png;base64,{data}">'
        blocks[-1][-1] = img + blocks[-1][-1]
    paras = ["<p>" + "<br>".join(b).replace("<br><img", "<img") + "</p>" for b in blocks]
    return '<div class="letter">' + "".join(paras) + "</div>"


def bold_title(item: str) -> str:
    """Bold what leads a publication line: a talk or podcast's venue (the text before its quoted
    title), otherwise a book's title (the text before its year, or its publisher and year:
    "(O'Reilly, 2025)")."""
    m = re.search(r"&quot;.+?&quot;", item)
    if m and item[:m.start()].strip():
        lead = item[:m.start()].rstrip()
        return f"<b>{lead}</b>{item[len(lead):]}"
    m = re.match(r"^(.+?)( \((?:[^()]+, )?\d{4}\))", item)
    return f"<b>{m.group(1)}</b>{item[m.end(1):]}" if m else item


def to_html(text: str, letter: bool = False, signature: str | None = None) -> str:
    lines = [l.rstrip() for l in text.splitlines()]
    lines = [l for l in lines if not l.startswith("#")]  # tolerate markdown comments
    while lines and not lines[0].strip():
        lines.pop(0)
    name, title, contact, rest = lines[0], lines[1], lines[2], lines[3:]
    out = [f"<h1>{html.escape(name)}</h1>", f'<div class="title">{html.escape(title)}</div>',
           f'<div class="contact">{html.escape(contact)}</div>']
    if letter:
        doc_title = html.escape(f"{name.title()} Cover Letter")
        return ("<!doctype html><html><head><meta charset='utf-8'>"
                f"<title>{doc_title}</title><style>{CSS}{LETTER_CSS}</style></head>"
                f"<body>{''.join(out)}{letter_html(rest, contact, signature)}</body></html>")
    in_list = False
    section = ""

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for raw in rest:
        line = raw.strip()
        if not line:
            close_list()
            continue
        if HEADING.match(line) and len(line) < 40:
            close_list()
            section = line
            out.append(f"<h2>{html.escape(line)}</h2>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            item = html.escape(line[2:])
            if section == "PUBLICATIONS AND SPEAKING":
                item = bold_title(item)
            out.append(f"<li>{item}</li>")
        elif " | " in line and section == "EXPERIENCE":
            close_list()
            cls = "role" if line.count("|") >= 2 else "subrole"
            out.append(f'<div class="{cls}">{html.escape(line)}</div>')
        else:
            close_list()
            m = re.match(r"^([A-Za-z][A-Za-z /&]+):\s+(.*)$", line)
            if section == "SKILLS" and m:
                out.append(f"<p><b>{html.escape(m.group(1))}:</b> {html.escape(m.group(2))}</p>")
            else:
                out.append(f"<p>{html.escape(line)}</p>")
    close_list()
    doc_title = html.escape(f"{name.title()} Resume, {title}")
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{doc_title}</title>"
            f"<style>{CSS}</style></head><body>{''.join(out)}</body></html>")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("resume")
    ap.add_argument("-o", "--out")
    ap.add_argument("--letter", action="store_true", help="lay the file out as a cover letter")
    ap.add_argument("--signature", help="with --letter, a PNG of the owner's signature")
    a = ap.parse_args()
    chrome = find_chrome()
    src = os.path.abspath(a.resume)
    out = os.path.abspath(a.out or os.path.splitext(src)[0] + ".pdf")
    with open(src, encoding="utf-8") as f:
        page = to_html(f.read(), letter=a.letter, signature=a.signature)
    tmp = tempfile.mkdtemp(prefix="employ-build-")
    try:
        html_path = os.path.join(tmp, "resume.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(page)
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
               f"--user-data-dir={os.path.join(tmp, 'profile')}",
               f"--print-to-pdf={out}", "file://" + html_path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if not os.path.exists(out):
            sys.stderr.write(r.stderr)
            return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
