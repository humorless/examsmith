#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Convert an exam paper in Markdown (**N.**（P 分） questions, (A)-(D) options, code, tables) to compact print-ready A4 HTML, optionally PDF via headless Chrome.
"""exam-md-to-print-html: exam Markdown -> compact A4 print HTML (and optional PDF)."""

import html
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from typing import NoReturn

PROG = "exam-md-to-print-html"

HELP = """usage: exam-md-to-print-html INPUT.md [-o OUTPUT.html] [--pdf OUTPUT.pdf] [options]

Use this to turn an exam paper written in Markdown into a paper-saving,
print-ready A4 HTML page (and optionally a PDF): no writing space by default
(answers go on a separate answer sheet; see --answer-space), question number + points in a left gutter,
multiple-choice options packed into 4, 2 or 1 columns by the widest option,
10pt type, tight spacing, two-column instructions. One step, no intermediate
HTML.

Expected input:
  # <title>
  總分 N 分
  ## 作答說明            (bullet list; rendered as the 2-column instructions)
  ## <section>          (e.g. 選擇, 填充, 問答／計算)
  **N.**（P 分）<stem>  (a question; runs to the next question or "## ")
The answer version (the same paper with answers and meta after each question)
prints too: "> ..." lines become a quote block, "**答案：** ..." lines stay as
bold-led paragraphs; pass --no-answer-note for it.

Inside a question: each prose line becomes its own paragraph (so part lines
like "(a)（4 分）..." and "I. ..." each start on their own line), fenced code
blocks (any language tag), `inline code`, **bold**, GitHub pipe tables, and
options as consecutive lines "(A) ...", "(B) ...".

Layout rules:
  options column class: widest option display width (CJK=2) <=18 -> c4,
    <=38 -> c2, else c1
  "q long" (may break across pages): every question in the last "## "
    section, and any question worth >= --long-points points
  <title> = h1 text + "（列印版）"

options:
  INPUT.md              Markdown exam file ("-" for stdin)
  -o, --output PATH     write HTML here (default: stdout)
  --pdf PATH            also render a PDF with headless Google Chrome/Chromium
                        and print its page count to stderr
  --chrome PATH         Chrome/Chromium binary (default: auto-detect, or
                        $CHROME)
  --font-size SIZE      body font size, any CSS length (default 10pt; e.g. 9.5pt)
  --margin MARGIN       @page margin, CSS shorthand (default "12mm 14mm";
                        e.g. "10mm 12mm"). Shrink margin first, then font
                        size, to pull a few stray lines back onto fewer pages.
  --long-points N       points threshold for "q long" (default 10)
  --answer-note TEXT    bullet inserted after the first instruction bullet
                        (default "所有答案請寫在答案卷上，本試題卷上的空格僅為示意。")
  --no-answer-note      do not insert that bullet
  --answer-key          for the answer version: print a grading copy with an
                        answer key table on top and, after each question, only
                        **答案** and **評分建議** (the "> ..." meta, 值得考,
                        誘答迷思 and 驗證 are left out); no name line, no note
  --no-name-field       leave out the 姓名 / 學號 line under the title
  --answer-space LINES  for students who answer on the paper itself: leave
                        LINES ruled lines after each question in the 問答 / 計算
                        sections, split over its parts ("(a) ...", "（1）...",
                        at least 2 per part) with each part's lines right after
                        it; put an answer box under the number of every
                        multiple-choice question; the default note becomes
                        "請直接在本試卷上作答。"
  -h, --help            show this help

Side effects: reads INPUT; writes only the -o and --pdf files you name
(overwriting them). Sends nothing, changes nothing else.

examples:
  exam-md-to-print-html final-exam-test.md -o final-exam-test-print.html
  exam-md-to-print-html final-exam-test.md -o out.html --pdf out.pdf
  exam-md-to-print-html exam.md -o out.html --margin "10mm 12mm" --pdf out.pdf
"""

CSS = """
@page{size:A4;margin:12mm 14mm}
body{font-family:'Noto Sans TC','PingFang TC','Microsoft JhengHei',sans-serif;font-size:10pt;max-width:52em;margin:1.5em auto;padding:0 1em;line-height:1.45;color:#000}
header{display:flex;align-items:baseline;justify-content:space-between;border-bottom:1.5px solid #000;padding-bottom:.2em}
h1{font-size:1.35em;margin:0}
.who{margin:.45em 0 .1em;text-align:right}
.who .blank{display:inline-block;width:9em;border-bottom:.6pt solid #000;margin:0 1.5em 0 .3em}
.total{margin:0;font-weight:700}
.instr{margin:.5em 0 .3em;font-size:.92em}
.instr h2{display:none}
.instr ul{margin:0;padding-left:1.2em;columns:2;column-gap:2em}
.instr li{margin:0 0 .1em;break-inside:avoid}
h2{font-size:1.05em;margin:.9em 0 .3em;padding:.1em 0;border-bottom:1px solid #666;break-after:avoid}
.q{position:relative;padding-left:5.6em;margin:.45em 0;break-inside:avoid}
.q.long{break-inside:auto}
.num{position:absolute;left:0;top:0;font-weight:700;white-space:nowrap}
.q p{margin:0 0 .15em}
pre{border:1px solid #ccc;border-radius:3px;padding:.25em .6em;margin:.2em 0 .3em;font-size:.86em;line-height:1.35;white-space:pre-wrap;break-inside:avoid}
code{font-family:Menlo,Consolas,monospace;font-size:.92em}
pre code{font-size:1em}
code.nb{white-space:nowrap}
ol.opts{margin:.1em 0 0;padding-left:1.8em;display:grid;column-gap:1.6em;row-gap:.05em}
ol.opts li{margin:0;padding-left:.15em}
ol.opts.c1{grid-template-columns:1fr}
ol.opts.c2{grid-template-columns:repeat(2,1fr)}
ol.opts.c4{grid-template-columns:repeat(4,auto);justify-content:start;column-gap:3.2em}
.q.long p{margin-bottom:.25em}
.space{margin:.3em 0 .2em}
.ln{height:1.8em;border-bottom:.6pt solid #999;break-inside:avoid}
.part{break-inside:avoid}
.abox{display:block;width:2.6em;height:1.6em;border:.6pt solid #000;margin-top:.3em}
blockquote{margin:.15em 0 .25em;padding-left:.6em;border-left:2px solid #999;color:#333;font-size:.92em}
@media print{body{margin:0;max-width:none;padding:0}}
"""
TABLE_CSS = """
table{border-collapse:collapse;margin:.15em 0 .3em;font-size:.92em;line-height:1.3;break-inside:avoid}
th,td{border:1px solid #888;padding:.05em .5em;text-align:left;vertical-align:top}
th{font-weight:700;background:#f2f2f2}
table.key{margin:.4em 0 .6em}
table.key td{text-align:center;min-width:2.2em}
"""


def squash(css):
    return "".join(line.strip() for line in css.strip().splitlines())


def die(msg, code=2) -> NoReturn:
    sys.stderr.write(PROG + ": " + msg + "\n")
    sys.exit(code)


def esc(s):
    return html.escape(s, quote=False)


def inline(text):
    """Render inline Markdown (code spans, **bold**); escape everything else."""
    out = []
    parts = re.split(r"(\x60+)(.+?)\1", text)
    i = 0
    while i < len(parts):
        s = esc(parts[i])
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        out.append(s)
        if i + 2 < len(parts):
            code = parts[i + 2]
            if code.startswith(" ") and code.endswith(" ") and code.strip():
                code = code[1:-1]
            # Keep short code (an AST, an expression) on one line; long code may wrap at spaces.
            nb = ' class="nb"' if width(esc(code)) <= 36 else ""
            out.append("<code%s>" % nb + esc(code) + "</code>")
        i += 3
    return "".join(out)


def width(fragment):
    text = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells, cur, in_code, i = [], "", False, 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            cur += "|"
            i += 2
            continue
        if ch == "\x60":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
        i += 1
    cells.append(cur.strip())
    return cells


SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
OPT_RE = re.compile(r"^\(([A-Z])\)\s+(.*)$")
Q_RE = re.compile(r"^\*\*(\d+)\.\*\*\s*[（(]\s*(\d+(?:\.\d+)?)\s*分\s*[）)]\s*(.*)$")
FENCE_RE = re.compile(r"^(\x60{3,}|~{3,})(.*)$")
PART_RE = re.compile(r"^[（(]([a-z]|\d{1,2})[)）]")


def split_parts(lines):
    """Split a question's lines at part lines like "(a) ..." or "（1）..." outside code fences.
    Returns [stem_lines, part1_lines, ...]; a question without parts gives [lines]."""
    segs = [[]]
    in_fence = None
    for line in lines:
        s = line.strip()
        if in_fence is None and PART_RE.match(s) and not OPT_RE.match(s):
            segs.append([])
        segs[-1].append(line)
        in_fence = track_fence(s, in_fence)
    return segs


KEEP_FIELD_RE = re.compile(r"^\*\*(答案|評分建議)[：:]?\*\*")
DROP_FIELD_RE = re.compile(r"^\*\*(值得考|誘答迷思|驗證)[：:]?\*\*")
LETTER_RE = re.compile(r"^\(?([A-E])\)?(\s|$|[，。,.、])")


def grading_copy(md):
    """For --answer-key: drop the bank meta (> lines, 值得考, 誘答迷思, 驗證) from an answer
    version, keep 答案 and 評分建議, and collect each question's answer for the key table."""
    out, key = [], []
    skip = False
    in_fence = None
    want_answer = False
    for line in md.replace("\r\n", "\n").split("\n"):
        s = line.strip()
        if in_fence is None:
            qm = Q_RE.match(s)
            if qm or s.startswith("## ") or KEEP_FIELD_RE.match(s):
                skip = False
            if qm:
                key.append([qm.group(1), ""])
            if DROP_FIELD_RE.match(s):
                skip = True
            if s.startswith(">") and not skip:
                in_fence = track_fence(s, in_fence)
                continue
            am = re.match(r"^\*\*答案[：:]?\*\*[：:]?\s*(.*)$", s)
            if am and key:
                want_answer = not am.group(1)
                key[-1][1] = am.group(1)
            elif want_answer and s and key:
                key[-1][1] = s
                want_answer = False
        if not skip:
            out.append(line)
        in_fence = track_fence(s, in_fence)
    cells = []
    for num, ans in key:
        m = LETTER_RE.match(ans)
        cells.append((num, m.group(1) if m else "見題後"))
    return "\n".join(out), cells


def ruled(n):
    return '<div class="space">' + '<div class="ln"></div>' * n + "</div>"


def render_body(lines, where):
    """Render the lines of one question (or section intro) to HTML blocks."""
    out = []
    i = 0
    n = len(lines)
    while i < n:
        s = lines[i].strip()
        m = FENCE_RE.match(s)
        if m:
            fence = m.group(1)
            j = i + 1
            buf = []
            while j < n and not lines[j].strip().startswith(fence):
                buf.append(lines[j])
                j += 1
            if j >= n:
                die("unclosed code fence in %s: %r. Close it with %s." % (where, s, fence))
            out.append("<pre><code>" + esc("\n".join(buf)) + "</code></pre>")
            i = j + 1
            continue
        if not s:
            i += 1
            continue
        if s.startswith(">"):
            quote = []
            while i < n and lines[i].strip().startswith(">"):
                q = re.sub(r"^>\s?", "", lines[i].strip())
                if q:
                    quote.append(inline(q))
                i += 1
            out.append("<blockquote>" + "<br>".join(quote) + "</blockquote>")
            continue
        om = OPT_RE.match(s)
        if om and om.group(1) == "A":
            items = []
            expect = ord("A")
            while i < n:
                mm = OPT_RE.match(lines[i].strip())
                if not mm or ord(mm.group(1)) != expect:
                    break
                items.append(inline(mm.group(2).rstrip()))
                expect += 1
                i += 1
            widest = max(width(it) for it in items)
            cols = "c4" if widest <= 18 else "c2" if widest <= 38 else "c1"
            out.append('<ol class="opts %s" type="A">' % cols + "".join("<li>%s</li>" % it for it in items) + "</ol>")
            continue
        if s.startswith("|") and i + 1 < n and SEP_RE.match(lines[i + 1]):
            head = split_row(s)
            j = i + 2
            rows = []
            while j < n and lines[j].strip().startswith("|"):
                rows.append(split_row(lines[j]))
                j += 1
            t = "<table><thead><tr>" + "".join("<th>%s</th>" % inline(c) for c in head) + "</tr></thead><tbody>"
            for r in rows:
                r = r + [""] * (len(head) - len(r))
                t += "<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>"
            out.append(t + "</tbody></table>")
            i = j
            continue
        out.append("<p>" + inline(s) + "</p>")
        i += 1
    return "".join(out)


def track_fence(s, in_fence):
    fm = FENCE_RE.match(s)
    if fm:
        if in_fence is None:
            return fm.group(1)
        if s.startswith(in_fence):
            return None
    return in_fence


def convert(md, long_points, answer_note, font_size="10pt", margin="12mm 14mm", answer_space=0,
            name_field=True, key_cells=None):
    lines = md.replace("\r\n", "\n").split("\n")
    title = None
    pre = []
    sections = []
    in_fence = None
    for line in lines:
        s = line.strip()
        if in_fence is None and not sections and title is None and s.startswith("# "):
            title = s[2:].strip()
            continue
        if in_fence is None and s.startswith("## "):
            sections.append([s[3:].strip(), []])
            continue
        in_fence = track_fence(s, in_fence)
        (sections[-1][1] if sections else pre).append(line)
    if title is None:
        die("no '# <title>' line found. The first heading must be '# <exam title>'.")
    if not sections:
        die("no '## <section>' headings found. Expected '## 作答說明' then sections like '## 選擇'.")

    total = None
    extra = []
    for s in (l.strip() for l in pre):
        if not s:
            continue
        if total is None and "總分" in s:
            total = s
        else:
            extra.append("<p>" + inline(s) + "</p>")

    body = "<header><h1>%s</h1>" % inline(title)
    if total:
        body += '<p class="total">%s</p>' % inline(total)
    body += "</header>"
    if name_field:
        body += '<p class="who">姓名：<span class="blank"></span>學號：<span class="blank"></span></p>'
    body += "".join(extra)

    qsections = []
    for name, sl in sections:
        if name in ("作答說明", "注意事項") or name.lower() == "instructions":
            items, other = [], []
            for s in (l.strip() for l in sl):
                m = re.match(r"^[-*+]\s+(.*)$", s)
                if m:
                    items.append("<li>%s</li>" % inline(m.group(1)))
                elif s:
                    other.append(s)
            if answer_note and items:
                items.insert(1, "<li>%s</li>" % inline(answer_note))
            body += '<section class="instr"><h2>%s</h2>' % inline(name)
            if other:
                body += render_body(other, "instructions")
            body += "<ul>" + "".join(items) + "</ul></section>"
            if key_cells:
                body += ('<table class="key"><tr><th>題號</th>' + "".join("<td>%s</td>" % esc(n) for n, _ in key_cells)
                         + "</tr><tr><th>答案</th>" + "".join("<td>%s</td>" % esc(a) for _, a in key_cells) + "</tr></table>")
        else:
            qsections.append((name, sl))

    count = 0
    for k, (name, sl) in enumerate(qsections):
        last = k == len(qsections) - 1
        body += "<h2>%s</h2>" % inline(name)
        intro, qs = [], []
        in_fence = None
        for line in sl:
            s = line.strip()
            m = Q_RE.match(s) if in_fence is None else None
            if m:
                qs.append([m.group(1), m.group(2), [m.group(3)]])
            else:
                (qs[-1][2] if qs else intro).append(line)
            in_fence = track_fence(s, in_fence)
        body += render_body(intro, "section " + name)
        for num, pts, ql in qs:
            count += 1
            cls = "q long" if (last or float(pts) >= long_points) else "q"
            has_opts = any(OPT_RE.match(l.strip()) for l in ql)
            box = '<span class="abox"></span>' if answer_space and has_opts else ""
            body += '<section class="%s"><div class="num">%s.（%s 分）%s</div>' % (cls, num, pts, box)
            where = "question %s" % num
            if answer_space and re.search(r"問答|計算", name):
                segs = split_parts(ql)
                if len(segs) > 1:
                    per = max(2, -(-answer_space // (len(segs) - 1)))
                    body += render_body(segs[0], where)
                    for seg in segs[1:]:
                        body += '<div class="part">' + render_body(seg, where) + ruled(per) + "</div>"
                else:
                    body += render_body(ql, where) + ruled(answer_space)
            else:
                body += render_body(ql, where)
            body += "</section>"
    if count == 0:
        die("no questions found. Each question must start with a line like '**1.**（3 分）stem text'.")

    css = squash(CSS) + (squash(TABLE_CSS) if "<table" in body else "")
    css = css.replace("@page{size:A4;margin:12mm 14mm}", "@page{size:A4;margin:%s}" % margin, 1)
    css = css.replace("font-size:10pt;", "font-size:%s;" % font_size, 1)
    doc = (
        '<!DOCTYPE html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n'
        "<title>%s（列印版）</title>\n<style>%s</style>\n</head>\n<body>\n%s\n</body>\n</html>\n"
        % (esc(re.sub(r"\*\*|\x60", "", title)), css, body)
    )
    return doc, count


def find_chrome(explicit):
    cands = [explicit, os.environ.get("CHROME"),
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        for d in os.environ.get("PATH", "").split(os.pathsep):
            cands.append(os.path.join(d, name))
    for c in cands:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def pdf_pages(path):
    data = open(path, "rb").read()
    n = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", data))
    if n:
        return n
    counts = [int(x) for x in re.findall(rb"/Count\s+(\d+)", data)]
    return max(counts) if counts else None


def render_pdf(doc, pdf_path, chrome):
    exe = find_chrome(chrome)
    if not exe:
        die("--pdf needs Google Chrome or Chromium; none found. Install Chrome, or pass --chrome PATH / set $CHROME.")
    tmpdir = tempfile.mkdtemp(prefix="exam-md-to-print-html.")
    src = os.path.join(tmpdir, "exam.html")
    with open(src, "w", encoding="utf-8") as f:
        f.write(doc)
    pdf_abs = os.path.abspath(pdf_path)
    cmd = [exe, "--headless", "--disable-gpu", "--no-pdf-header-footer",
           "--user-data-dir=" + os.path.join(tmpdir, "profile"),
           "--print-to-pdf=" + pdf_abs, "file://" + src]
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    except subprocess.TimeoutExpired:
        die("Chrome timed out after 120 s rendering the PDF. Try again, or print the HTML from a browser.")
    if not os.path.isfile(pdf_abs) or os.path.getsize(pdf_abs) == 0:
        die("Chrome did not produce %s (exit %d): %s" % (pdf_abs, r.returncode, r.stderr.decode("utf-8", "replace")[-400:]))
    return pdf_abs, pdf_pages(pdf_abs)


def main(argv):
    inp = out = pdf = chrome = None
    long_points = 10.0
    font_size = "10pt"
    margin = "12mm 14mm"
    answer_note = "所有答案請寫在答案卷上，本試題卷上的空格僅為示意。"
    note_given = False
    answer_space = 0
    name_field = True
    answer_key = False
    it = iter(argv)
    for a in it:
        def val():
            try:
                return next(it)
            except StopIteration:
                die("%s needs a value. See --help." % a, 1)
        if a in ("-h", "--help"):
            sys.stdout.write(HELP)
            return 0
        elif a in ("-o", "--output"):
            out = val()
        elif a == "--pdf":
            pdf = val()
        elif a == "--chrome":
            chrome = val()
        elif a == "--long-points":
            v = val()
            try:
                long_points = float(v)
            except ValueError:
                die("--long-points wants a number, got %r." % v, 1)
        elif a == "--font-size":
            font_size = val().strip()
            if not re.match(r"^\d+(\.\d+)?(pt|px|mm|em|rem)$", font_size):
                die("--font-size wants a CSS length like 9.5pt, got %r." % font_size, 1)
        elif a == "--margin":
            margin = val().strip()
            if not re.match(r"^(\d+(\.\d+)?(mm|cm|in|pt|px)\s*){1,4}$", margin):
                die("--margin wants 1-4 CSS lengths like \"10mm 12mm\", got %r." % margin, 1)
        elif a == "--answer-note":
            answer_note = val()
            note_given = True
        elif a == "--no-answer-note":
            answer_note = None
            note_given = True
        elif a == "--answer-key":
            answer_key = True
        elif a == "--no-name-field":
            name_field = False
        elif a == "--answer-space":
            v = val()
            try:
                answer_space = int(v)
            except ValueError:
                die("--answer-space wants a whole number of lines, got %r." % v, 1)
        elif a.startswith("-") and a != "-":
            die("unknown option %s. See --help." % a, 1)
        elif inp is None:
            inp = a
        else:
            die("only one INPUT.md allowed (got %r and %r)." % (inp, a), 1)
    if inp is None:
        die("missing INPUT.md. Usage: exam-md-to-print-html INPUT.md [-o OUTPUT.html] [--pdf OUTPUT.pdf]", 1)
    try:
        md = sys.stdin.read() if inp == "-" else open(inp, encoding="utf-8").read()
    except OSError as e:
        die("cannot read %s: %s" % (inp, e.strerror))
    key_cells = None
    if answer_key:
        md, key_cells = grading_copy(md)
        name_field = False
        if not note_given:
            answer_note = None
    if answer_space and not note_given:
        answer_note = "請直接在本試卷上作答。"
    doc, count = convert(md, long_points, answer_note, font_size, margin, answer_space, name_field, key_cells)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(doc)
        sys.stderr.write("%s: wrote %s (%d questions)\n" % (PROG, os.path.abspath(out), count))
    else:
        sys.stdout.write(doc)
    if pdf:
        path, pages = render_pdf(doc, pdf, chrome)
        sys.stderr.write("%s: wrote %s (%s pages)\n" % (PROG, path, pages if pages is not None else "unknown"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
