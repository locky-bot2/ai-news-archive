#!/usr/bin/env python3
"""Parser for AI News Digest memory files -> items.json / days.json / parse-report.txt

Stdlib only. Idempotent (overwrites outputs cleanly).

Input : ../memory/*.md (override with MEMORY_DIR env var)
Output: items.json, days.json, parse-report.txt next to this script.

Rules:
 - Skip '# Session:' transcripts and any file without a '# AI News Digest — DATE' title.
 - Only numbered items inside a "## Reported items" / "## Items reported..." section
   become items. Files with no such heading (early-Oct plain-text preamble style)
   are parsed from the "Items reported in today's digest" preamble, up to the first
   "## " heading or the "Also-noted" / "Already covered" / "Seen-but" block.
 - "## Also noted" sections are captured as low-priority items (section="also_noted").
"""

import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
MEM = os.environ.get("MEMORY_DIR", os.path.join(os.path.dirname(HERE), "memory"))

# Early-October files are bare headline + URL lists with no body prose.
SPARSE_DATES = {"2026-10-01", "2026-10-02", "2026-10-03", "2026-10-04",
                "2026-10-05", "2026-10-06", "2026-10-07"}

TITLE_RE = re.compile(r"^#\s+AI News Digest\s+[\u2014\-\u2013]\s*(\d{4}-\d{2}-\d{2})", re.I)
# "## " heading at line start (column 0, optional stray spaces). NOT '# Title' / '###'.
HEADING_RE = re.compile(r"^\s{0,3}##(?!#)\s*(.*)$")
ITEM_RE = re.compile(r"^(\d{1,3})\.\s+(\S.*)$")
URL_RE = re.compile(r"https?://[^\s<>\"']+")
HN_RE = re.compile(r"\bHN\s+([0-9]+(?:\s*/\s*[0-9\u2014\u2013\-\u2212]+)?)")
PAREN_RE = re.compile(r"\(([^()]*)\)")
DATE_TOKEN = re.compile(
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b"
    r"|\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b", re.I)

INLINE_URL_RE = re.compile(r"(?P<pre>[\s(\[;:]|^)(?P<url>(?:[\w-]+\.)+[A-Za-z]{2,}/[^\s()\[\]]*)")
REPORTED_RE = re.compile(r"^reported items", re.I)
ALSO_RE = re.compile(r"^also noted", re.I)
IGNORE_RE = re.compile(
    r"^(not included|already covered|spotted|radar only|watchlist|still unwritten|"
    r"still running|notes for tomorrow|mentioned briefly|conversation summary|current status)", re.I)
# end-of-reported markers for preamble-style files
END_RE = re.compile(r"^(also-noted|already covered|seen-but|watchlist|radar only|spotted|"
                    r"notes for tomorrow|## )", re.I)
PRE_TEXT = re.compile(r"items reported", re.I)


def clean_md(s):
    return s.replace("**", "").replace("__", "").replace("`", "")


def split_head_body(rest):
    """rest = item text after the number. -> (head, body)."""
    m = re.search(r"\s+[\u2014\u2013]\s+", rest)
    if m:
        return rest[:m.start()].strip(), rest[m.end():].strip()
    um = URL_RE.search(rest)
    if um:
        return rest[:um.start()].strip(), rest[um.start():].strip()
    return rest.strip(), ""


def extract_company(head):
    """Best-effort: text inside trailing parentheses before the date, e.g. '(WSJ, HN 46 only)'."""
    for m in reversed(list(PAREN_RE.finditer(head))):
        keep = []
        for p in (x.strip() for x in m.group(1).split(",")):
            if not p or URL_RE.search(p) or re.search(r"\bHN\b", p):
                continue
            if DATE_TOKEN.search(p) or re.fullmatch(r"[\d\s./\u2014\u2013\-]+", p):
                continue
            if ":" in p or p.lower() in ("open-weight", "headline only", "paywalled"):
                continue
            if p[0].islower() and not any(w in p.lower() for w in ("the ", "a ", "hf")):
                continue
            keep.append(p)
        if keep:
            return ", ".join(keep)
    return None


def first_sentence(body):
    b = re.sub(r"https?://\S+", "", body).strip()
    b = b.lstrip("*_ `").strip()
    b = re.sub(r"^(?:NOTE:|NEW\b)[\s:]*", "", b).strip()
    if not b:
        return ""
    m = re.search(r"(?<=[.!?])\s+(?=[A-Z(\"'`\u00a7\u201c*])", b)
    b = re.sub(r"^\)?\s*[\u2014\u2013]\s*", "", b).strip()
    m = re.search(r"(?<=[.!?])\s+(?=[A-Z(\"'`\u00a7\u201c*])", b)
    sent = b[:m.start()] if m else b
    if m and m.start() < 20 and m.end() < len(b):
        m2 = re.search(r"(?<=[.!?])\s+(?=[A-Z(\"'`\u00a7\u201c*])", b[m.end():])
        if m2:
            sent = b[:m.end() + m2.start()]
    return sent.strip()


def norm_url(u):
    return u.rstrip(".,;:")


def parse_file(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().split("\n")
    first = next((l.strip() for l in lines if l.strip()), "")
    if first.startswith("# Session:"):
        return {"status": "skipped", "reason": "session transcript"}
    tm = TITLE_RE.match(first)
    if not tm:
        return {"status": "skipped", "reason": "no '# AI News Digest' title"}
    date = tm.group(1)
    base = os.path.basename(path)

    has_reported_heading = any(
        HEADING_RE.match(l) and REPORTED_RE.match(HEADING_RE.match(l).group(1)) for l in lines)

    # day notes = text between title and first '## ' heading. Files without any
    # '## ' heading (early-Oct style) have no day-notes block: the preamble is
    # just the "Items reported..." line plus the items themselves.
    has_headings = any(HEADING_RE.match(l) for l in lines[1:])
    notes_lines = []
    if has_headings:
        for ln in lines[1:]:
            if HEADING_RE.match(ln):
                break
            notes_lines.append(ln)
    day_notes = " ".join(x.strip() for x in notes_lines if x.strip()) or None

    items, warnings = [], []
    current = None
    section = None

    def extract_urls(body):
        out = []
        # Full URLs, plus scheme-less links inside parentheses e.g. "(blog.google/x)"
        # Note: the ' — ' separator lives in the head, and the head may carry the
        # only scheme-less link hint, so item['raw'] is searched too.
        src = body + " " + (current.get("raw", "") if current else "")
        cands = URL_RE.findall(src) + ["https://" + u for _, u in INLINE_URL_RE.findall(src)]
        for u in cands:
            u = norm_url(u)
            if re.match(r"https?://[\w.-]+\.[A-Za-z]{2,}(?:[/?#]|$)", u) and u not in out:
                out.append(u)
        return out

    def flush():
        nonlocal current
        if current is not None and current["section"] in ("reported", "also_noted"):
            bu = extract_urls(current["body"])
            if bu:
                current["urls"] = bu
            if not current["urls"]:
                warnings.append("item %d has 0 URLs: %s" % (current["index"], current["headline"][:70]))
            items.append(current)
        current = None

    # state for preamble-style files (no '## ' headings at all): items follow the
    # "Items reported in today's digest" line directly.
    preamble = (not has_headings) and PRE_TEXT.search(" ".join(lines[1:4])) is not None
    # no meta paragraph in heading-less files (they carry no '## ' sections)
    section = "reported" if preamble else None
    start = 1 + len(notes_lines)

    for raw in lines[start:]:
        hm = HEADING_RE.match(raw)
        if hm:
            flush()
            title = hm.group(1).strip()
            if REPORTED_RE.match(title):
                section = "reported"
            elif ALSO_RE.match(title):
                section = "also_noted"
            else:
                section = "ignore"
            preamble = False
            continue
        if preamble:
            if END_RE.match(raw.strip()) or END_RE.match(raw):
                if re.match(r"^also-noted", raw.strip(), re.I):
                    section = "also_noted"
                    preamble = False
                    continue
                section = "ignore"
                flush()
                preamble = False
                continue
        if section not in ("reported", "also_noted"):
            continue
        stripped = raw.strip()
        m = ITEM_RE.match(stripped)
        if m:
            idx = int(m.group(1))
            rest = m.group(2).strip()
            # only plausible item numbers (lists restart per section; avoid refs in prose)
            if idx <= 40 and len(rest) > 8:
                flush()
                head, body = split_head_body(rest)
                body = body.lstrip("*_ `").strip()
                head_clean = re.sub(r"\s+", " ", clean_md(head)).strip(" -\u2014\u2013:")
                if not head_clean:
                    # unclosed ** so the ' — ' separator was never seen: the
                    # bold title is the first dash-separated chunk of the text
                    head_clean = re.sub(r"\s+", " ", clean_md(rest.split("\u2014")[0])).strip(" -*_:")
                    body = rest.split("\u2014", 1)[1].strip() if "\u2014" in rest else ""
                headline = head_clean
                hn = HN_RE.search(rest)
                current = {
                    "date": date,
                    "section": section,
                    "index": idx,
                    "headline": headline,
                    "company": extract_company(head_clean),
                    "summary": "",
                    "body": body,
                    "urls": [],
                    "hn": re.sub(r"\s*", "", hn.group(1)).replace("\u2212", "\u2014") if hn else None,
                    "raw": rest,
                    "sparse": date in SPARSE_DATES,
                    "day_notes": day_notes,
                }
                continue
        # continuation line of current item
        if current is not None and stripped and not current.get("_stop"):
            # a blank line at column 0 ends the block (bullets/lists after a blank
            # line belong to the next section, not this item)
            if raw == "":
                current["_stop"] = True
                continue
            if stripped.startswith(("- ", "* ", "\u2022 ")) and not current["body"]:
                current["body"] = stripped
                continue
            current["body"] = (current["body"] + "\n" + stripped).strip()
    flush()

    for it in items:
        it.pop("raw", None)
        b = re.sub(r"https?://\S+", "", it["body"])
        it["body"] = re.sub(r"[ \t]{2,}", " ", b).strip()
        if it["sparse"]:
            it["summary"] = it["headline"]
        else:
            it["summary"] = first_sentence(it["body"]) or it["headline"]
        if not it["headline"]:
            warnings.append("empty headline on item %d" % it["index"])

    rep = [x for x in items if x["section"] == "reported"]
    alt = [x for x in items if x["section"] == "also_noted"]
    return {
        "status": "parsed",
        "date": date,
        "file": base,
        "items": items,
        "reported_count": len(rep),
        "also_noted_count": len(alt),
        "sparse": date in SPARSE_DATES,
        "has_notes": day_notes is not None,
        "warnings": warnings,
    }


def main():
    files = sorted(f for f in os.listdir(MEM) if f.endswith(".md"))
    skipped, all_items, days, all_warnings = [], [], [], []
    parsed_files = []
    for fn in files:
        p = os.path.join(MEM, fn)
        if not os.path.isfile(p):
            continue
        r = parse_file(p)
        if r["status"] == "skipped":
            skipped.append((fn, r["reason"]))
            continue
        parsed_files.append(fn)
        all_items.extend(r["items"])
        days.append({
            "date": r["date"],
            "reported_count": r["reported_count"],
            "also_noted_count": r["also_noted_count"],
            "sparse": r["sparse"],
            "has_notes": r["has_notes"],
        })
        all_warnings.extend("%s: %s" % (fn, w) for w in r["warnings"])

    all_items.sort(key=lambda x: (x["date"], x["section"] != "reported", x["index"]))
    days.sort(key=lambda x: x["date"])

    with open(os.path.join(HERE, "items.json"), "w", encoding="utf-8") as f:
        json.dump(all_items, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "days.json"), "w", encoding="utf-8") as f:
        json.dump(days, f, ensure_ascii=False, indent=1)

    months = Counter(x["date"][:7] for x in all_items)
    rep_months = Counter(x["date"][:7] for x in all_items if x["section"] == "reported")
    sparse_days = [d["date"] for d in days if d["sparse"]]
    zero_days = [d["date"] for d in days if d["reported_count"] == 0]
    n_rep = sum(1 for x in all_items if x["section"] == "reported")
    n_alt = len(all_items) - n_rep

    out = []
    out.append("PARSE REPORT \u2014 AI News Archive")
    out.append("=" * 44)
    out.append("memory dir: %s" % MEM)
    out.append("files seen: %d | parsed: %d | skipped: %d" % (len(files), len(parsed_files), len(skipped)))
    out.append("")
    out.append("SKIPPED")
    for fn, why in skipped:
        out.append("  - %s: %s" % (fn, why))
    out.append("")
    out.append("TOTAL ITEMS: %d  (reported: %d, also_noted: %d)" % (len(all_items), n_rep, n_alt))
    out.append("DAYS: %d" % len(days))
    out.append("")
    out.append("ITEMS PER MONTH (all / reported)")
    for k in sorted(months):
        out.append("  %s: %4d / %4d" % (k, months[k], rep_months[k]))
    out.append("")
    out.append("SPARSE DAYS (%d): %s" % (len(sparse_days), ", ".join(sparse_days) or "none"))
    out.append("DAYS WITH 0 REPORTED ITEMS (%d): %s" % (len(zero_days), ", ".join(zero_days) or "none"))
    out.append("DAYS WITH NOTES: %d" % sum(1 for d in days if d["has_notes"]))
    out.append("")
    out.append("SUSPICIOUS (%d)" % len(all_warnings))
    for w in all_warnings:
        out.append("  ! %s" % w)
    acct = set(f for f, _ in skipped) | set(parsed_files)
    missing = [f for f in files if f not in acct]
    if missing:
        out.append("FILES NOT ACCOUNTED FOR: %s" % missing)
    out.append("")
    out.append("PER-DAY TABLE")
    for d in days:
        out.append("  %s  reported=%2d  also_noted=%2d  notes=%s%s" % (
            d["date"], d["reported_count"], d["also_noted_count"],
            "y" if d["has_notes"] else "n", "  [sparse]" if d["sparse"] else ""))
    txt = "\n".join(out) + "\n"
    with open(os.path.join(HERE, "parse-report.txt"), "w", encoding="utf-8") as f:
        f.write(txt)
    sys.stdout.write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
