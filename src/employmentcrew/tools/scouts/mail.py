"""Job-alert mail as the scout saved it from Gmail: the messages, their text, and the links in them.

The scout reads alerts with Gmail's get_message and writes one JSON line per message,
{"id", "date", "subject", "body", "html"} (`html` only where a template keeps something the plain
text drops, as Indeed's single-job match does with its description). A get_message result Claude
Code persisted to a .json file, or the plain text of one message, reads the same way. Each reader
(linkedin, indeed, glassdoor_mail) takes the messages this returns.
"""
import base64
import gzip
import html as htmllib
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BODY = ("body", "plaintext_body", "plaintextBody")
HTML = ("html", "html_body", "htmlBody")


def messages_of(src) -> list:
    """[{"id", "date", "subject", "body", "html"}] from a saved file or string: JSON lines, one JSON
    message, a persisted tool result ([{"type": "text", "text": "<json>"}]), or plain text."""
    text = src.read_text(encoding="utf-8", errors="replace") if isinstance(src, Path) else src
    found = []

    def walk(x):
        if isinstance(x, dict):
            body = next((x[k] for k in BODY if isinstance(x.get(k), str)), None)
            page = next((x[k] for k in HTML if isinstance(x.get(k), str)), None)
            if body is not None or page is not None:
                found.append({"id": str(x.get("id", "")), "date": x.get("date", ""), "subject": x.get("subject", ""),
                              "sender": str(x.get("sender") or x.get("from") or ""),
                              "body": body if body is not None else html_text(page), "html": page or ""})
                return
            if isinstance(x.get("text"), str):
                try:
                    walk(json.loads(x["text"]))
                except ValueError:
                    found.append({"id": "", "date": "", "subject": "", "body": x["text"], "html": ""})
            for v in x.values():
                if isinstance(v, (list, dict)):
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    try:
        walk(json.loads(text))
    except ValueError:
        try:
            for line in text.splitlines():
                if line.strip():
                    walk(json.loads(line))
        except ValueError:
            found = []
    return found or [{"id": "", "date": "", "subject": "", "body": text, "html": ""}]


def html_text(page: str) -> str:
    """The visible text of an HTML mail, a line per block, with each link written `label: url`."""
    if not page:
        return ""
    t = re.sub(r"(?is)<(script|style|head)\b.*?</\1>|<!--.*?-->", "", page)
    t = re.sub(r"(?is)<div[^>]*display:\s*none[^>]*>.*?</div>", "", t)  # preheader text
    t = re.sub(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
               lambda m: f"\n{re.sub(r'<[^>]+>', '', m[2]).strip()}: {htmllib.unescape(m[1])}\n", t)
    t = re.sub(r"(?i)<br\s*/?>|</(?:p|div|tr|li|h\d|td|th|table)>", "\n", t)
    t = htmllib.unescape(re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"[​-‏͏­ ﻿]", "", t)
    return "\n".join(l.strip() for l in t.splitlines() if l.strip())


def query(url: str, key: str) -> str:
    return (parse_qs(urlparse(url).query).get(key) or [""])[0]


def cts_target(url: str) -> str:
    """Where an Indeed cts.indeed.com/v3/<gzip, base64url JSON>/<sig> link goes: its "u", or ""."""
    m = re.search(r"cts\.indeed\.com/v3/([A-Za-z0-9_-]+)", url or "")
    if not m:
        return ""
    try:
        data = json.loads(gzip.decompress(base64.urlsafe_b64decode(m[1] + "=" * (-len(m[1]) % 4))))
        return data.get("u", "") if isinstance(data, dict) else ""
    except Exception:  # a link in another shape stays as it is
        return ""
