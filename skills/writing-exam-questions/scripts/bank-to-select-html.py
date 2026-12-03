#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bank-to-select-html: turn a question bank in the writing-exam-questions format
into one self-contained HTML page for keeping or dropping questions.

usage: python3 bank-to-select-html.py BANK.md [-o SELECT.html] [--title TITLE] [--lede TEXT]
           [--keep N] [--points P] [--total N] [--open-book]
           [--target CATEGORY=PERCENT|LOW-HIGH ...] [--type-target TYPE=PERCENT|LOW-HIGH ...]
           [--pick Q001,Q005,... --exam EXAM.md --answers ANSWERS.md]

  --keep N         how many questions the paper needs (default: a third of the bank)
  --points P       points per question: one number for all, or per question type,
                   e.g. --points 選擇=8,問答=18 (default: total / keep for all).
                   The page starts with these values and can change them.
  --total N        total score of the paper (default 100)
  --target         category target as a share of points, e.g. --target 'EOPL 課文=70' --target 'Lisp=5-10'
  --type-target    question-type target as a share of points, e.g. --type-target 選擇=70
  --minutes N      add "考試時間 N 分鐘。" to the exam instructions
  --instruction T  add the line T to the exam instructions; repeat for more lines
                   (e.g. accepted answer forms, partial credit, pseudo-code)
  --open-book      do not add "閉卷作答" to the exam instructions
  --pick IDS       build the paper from these question IDs (comma-separated) without
                   the page; writes --exam (student version) and --answers (with
                   answers and meta). The Markdown is the same as the page's copy
                   buttons give for the same choice, points and total. Without
                   --exam and --answers it writes nothing and prints the pick's
                   points, shares by category and type, and answer letters.

The bank must use the format in writing-exam-questions/SKILL.md: a "# title",
then one "### Qnnn" heading per question, a "- 欄位：值" meta list, the stem and
options, and bold fields "**答案：**", "**值得考：**", "**誘答迷思：**",
"**驗證：**", "**評分建議：**".

The page shows every question rendered (code, tables) with its answer and meta,
keep / drop buttons, filters (type, category, chapter, recommendation,
difficulty, state) and search. A tally on top shows kept / target, and bars for
type and category share against their targets (off by more than 5 points turns
red), chapters and answer letters. It copies two Markdown versions of the kept
questions: the exam version (the input format of reviewing-exam-papers'
exam-md-to-print-html.py) and the answer version. Choices are kept in the
browser's localStorage. The page is one self-contained file that uses system fonts
and makes no network requests, so it works offline; it can also be published
as an artifact as it is.

Reads BANK.md; writes only the -o, --exam and --answers files (the page to stdout
when none is given). Sends nothing.
"""

import html
import json
import re
import sys
from typing import NoReturn

FIELDS = ["答案", "值得考", "誘答迷思", "驗證", "評分建議"]
FIELD_RE = re.compile(r"^\*\*(%s)：?\*\*：?\s*(.*)$" % "|".join(FIELDS))
META_RE = re.compile(r"^- ([^：:]+)[：:]\s*(.*)$")


def die(msg: str, code: int = 2) -> NoReturn:
    sys.stderr.write("bank-to-select-html: %s\n" % msg)
    sys.exit(code)


def parse_bank(md: str) -> dict:
    title_m = re.search(r"^# (.+)$", md, re.M)
    title = title_m.group(1).strip() if title_m else "題庫"
    parts = re.split(r"^### (Q\d+)\s*$", md, flags=re.M)
    questions = []
    for i in range(1, len(parts), 2):
        qid, chunk = parts[i], parts[i + 1]
        chunk = re.split(r"^## ", chunk, flags=re.M)[0]
        lines = chunk.strip("\n").split("\n")
        meta: dict = {}
        j = 0
        while j < len(lines) and (lines[j].strip() == "" or META_RE.match(lines[j])):
            m = META_RE.match(lines[j])
            if m:
                meta[m.group(1).strip()] = m.group(2).strip()
            j += 1
        body: list = []
        fields: dict = {}
        current = None
        in_fence = False
        for line in lines[j:]:
            if line.startswith("```"):
                in_fence = not in_fence
            m = None if in_fence else FIELD_RE.match(line)
            if m:
                current = m.group(1)
                fields[current] = [m.group(2)] if m.group(2) else []
            elif current is None:
                body.append(line)
            else:
                fields[current].append(line)
        q = {
            "id": qid,
            "meta": meta,
            "body": "\n".join(body).strip(),
            "fields": {k: "\n".join(v).strip() for k, v in fields.items()},
        }
        ans = q["fields"].get("答案", "")
        letter = re.match(r"^\(?([A-E])\)?(\s|$|[，。,.])", ans)
        q["letter"] = letter.group(1) if letter else ""
        questions.append(q)
    if not questions:
        die("no questions found. Each question must start with a '### Q001' heading.")
    return {"title": title, "questions": questions}


PAGE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<style>
/* An exam-drafting desk for one instructor: the live tally (kept count, type and
   category mix against targets) sits on top of the bank; brick marks "kept". */
:root{color-scheme:light dark;--bg:light-dark(#e7e4df,#171513);--ink:light-dark(#141210,#ece8e2);--panel:light-dark(#ffffff,#211e1b);--rule:light-dark(#cfcac2,#3a3531);--soft:light-dark(#6b645c,#a39b91);--brick:light-dark(#c8371e,#ef6a4f);--keep:light-dark(#fbe9e4,#3a211b);--code:light-dark(#f3f1ed,#1a1816)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.6 "Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,3.5vw,48px);padding-inline:max(5vw,16px)}
.wrap{max-width:1180px;margin:0 auto}
h1{font-size:clamp(32px,4.4vw,48px);line-height:1.05;letter-spacing:-.02em;margin:0 0 10px;text-wrap:balance}
.lede{margin:0;color:var(--soft);max-width:62ch}
.top{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:clamp(20px,4vw,48px);align-items:start}
.tally{background:var(--panel);border:1px solid var(--rule);padding:18px 20px}
.big{display:flex;align-items:baseline;gap:10px;margin-bottom:12px}
.big b{font-size:clamp(44px,6vw,64px);line-height:1;color:var(--brick);font-variant-numeric:tabular-nums}
.big span{color:var(--soft)}
.rows{display:grid;gap:7px}
.row{display:grid;grid-template-columns:8.5em minmax(0,1fr) 7.2em;gap:10px;align-items:center;font-size:14px}
.bar{position:relative;height:12px;background:color-mix(in srgb,var(--rule) 55%%,transparent)}
.bar i{position:absolute;inset:0 auto 0 0;background:var(--ink)}
.bar u{position:absolute;top:-3px;bottom:-3px;border-left:2px solid var(--brick)}
.bar s{position:absolute;top:0;bottom:0;background:color-mix(in srgb,var(--brick) 22%%,transparent)}
.row em{font-style:normal;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.row .off{color:var(--brick);font-weight:600}
.grp{font-size:13px;color:var(--soft);margin:12px 0 2px}
.sticky{position:sticky;top:0;z-index:5;background:var(--ink);color:var(--bg);padding:8px max(5vw,16px);font-size:14px;display:flex;flex-wrap:wrap;gap:4px 18px}
.sticky b{color:light-dark(#ffb4a5,#c8371e)}
.filters{display:grid;gap:10px;margin-top:4px}
.fl{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.fl>span{font-size:13px;color:var(--soft);width:4.2em}
.chip{font:inherit;font-size:14px;border:1px solid var(--rule);background:var(--panel);color:var(--ink);padding:6px 11px;min-height:36px;cursor:pointer}
.chip[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.chip:focus-visible,.btn:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid var(--brick);outline-offset:2px}
#q{font:inherit;font-size:16px;padding:8px 12px;border:1px solid var(--rule);background:var(--panel);color:var(--ink);width:min(100%%,360px);min-height:40px}
.count{font-size:14px;color:var(--soft);margin:18px 0 10px}
.card{background:var(--panel);border:1px solid var(--rule);padding:18px 20px;margin-bottom:14px}
.card.keep{background:var(--keep);border-color:var(--brick)}
.card.drop{opacity:.55}
.head{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline;margin-bottom:10px}
.head h2{font-size:20px;margin:0;letter-spacing:-.01em}
.meta{display:flex;flex-wrap:wrap;gap:4px 10px;font-size:13px;color:var(--soft)}
.meta b{color:var(--ink);font-weight:600}
.rec{color:var(--brick);white-space:nowrap}
.acts{margin-left:auto;display:flex;gap:6px}
.btn{font:inherit;font-size:14px;border:1px solid var(--ink);background:transparent;color:var(--ink);padding:6px 14px;min-height:40px;cursor:pointer}
.btn[aria-pressed=true].k{background:var(--brick);border-color:var(--brick);color:#fff}
.btn[aria-pressed=true].d{background:var(--ink);color:var(--bg)}
.stem p{margin:.5em 0}
.stem table,.ans table{border-collapse:collapse;font-size:14px;margin:.6em 0}
.stem th,.stem td,.ans th,.ans td{border:1px solid var(--rule);padding:5px 9px;text-align:left;vertical-align:top}
.tw{overflow-x:auto}
pre{background:var(--code);border-left:3px solid var(--rule);padding:10px 12px;overflow-x:auto;font:13.5px/1.5 ui-monospace,Menlo,monospace;margin:.6em 0}
code{font-family:ui-monospace,Menlo,monospace;font-size:.9em;overflow-wrap:anywhere}
blockquote{margin:.6em 0;padding-left:12px;border-left:3px solid var(--rule);color:var(--soft)}
.ans{border-top:1px solid var(--rule);margin-top:12px;padding-top:10px;display:grid;gap:6px}
.ans>div>b:first-child{display:inline-block;min-width:4.5em;color:var(--brick)}
.ans p{margin:.2em 0}
details summary{cursor:pointer;color:var(--soft);font-size:14px;min-height:32px;padding-top:4px}
.hideans .ans{display:none}
.exp{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
#msg{font-size:14px;color:var(--soft)}
#out{width:100%%;min-height:180px;font:13px/1.5 ui-monospace,monospace;margin-top:10px;background:var(--panel);color:var(--ink);border:1px solid var(--rule);padding:10px;display:none}
.note{font-size:13px;color:var(--soft)}
@media(max-width:820px){.top{grid-template-columns:minmax(0,1fr)}}
@media(max-width:600px){.row{grid-template-columns:6.5em minmax(0,1fr) 6.4em;font-size:13px}.acts{margin-left:0;width:100%%}.acts .btn{flex:1}.card{padding:14px}}
@media(prefers-reduced-motion:no-preference){.bar i{transition:width .25s ease}}

.score{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;margin-bottom:10px;font-size:14px}
.score input{font:inherit;width:5em;padding:4px 6px;border:1px solid var(--rule);background:var(--panel);color:var(--ink)}
</style>
</head>
<body>
<section class="band">
 <div class="wrap top">
  <div>
   <h1>%(title)s：%(n)d 選 %(keep)d</h1>
   <p class="lede">%(lede)s</p>
  </div>
  <div class="tally" aria-live="polite">
   <div class="big"><b id="nKeep">0</b><span>題已留，目標 %(keep)d 題</span></div>
   <div class="grp" id="gType"></div><div class="rows" id="tType"></div>
   <div class="grp" id="gCat"></div><div class="rows" id="tCat"></div>
   <div class="grp">章節</div><div class="rows" id="tChap"></div>
   <div class="grp">正確答案（選擇題）</div><div class="rows" id="tLetter"></div>
  </div>
 </div>
</section>
<div class="sticky" id="bar"></div>
<main class="band">
 <div class="wrap">
  <div class="filters" id="filters"></div>
  <div class="fl" style="margin-top:10px"><span>搜尋</span><input id="q" type="search" placeholder="題目、主題或答案裡的字" aria-label="搜尋題目"><button type="button" class="chip" id="toggleAns" aria-pressed="true">顯示答案與說明</button></div>
  <div class="count" id="count"></div>
  <div id="list"></div>
 </div>
</main>
<section class="band" style="background:var(--panel);border-top:1px solid var(--rule)">
 <div class="wrap">
  <h2 style="font-size:24px;margin:0 0 6px">匯出已留的題目</h2>
  <p class="note" style="margin:0 0 12px">依題型排序、重新編號，複製成 Markdown。「試卷版」可以直接交給 reviewing-exam-papers 的列印工具；「解答版」附答案與所有 meta，用來審卷。選擇狀態只存在這台瀏覽器裡。</p>
  <div class="score"><span id="ptsBox"></span><label>總分 <input id="total" type="number" min="0" step="1" value="%(total)s"></label><span id="sum"></span></div>
  <div class="exp">
   <button type="button" class="btn" id="cpPaper">複製試卷版</button>
   <button type="button" class="btn" id="cpFull">複製解答版</button>
   <button type="button" class="btn" id="reset">清除全部選擇</button>
   <span id="msg" role="status"></span>
  </div>
  <textarea id="out" readonly aria-label="匯出內容"></textarea>
 </div>
</section>
<script>
const BANK = %(data)s;
const CONF = %(conf)s;
%(logic)s
</script>
</body>
</html>
"""

LOGIC = r"""
const Q = BANK.questions;
const SECTION_ORDER = ['選擇', '填充', '問答', '計算'];
const sectionOf = q => (q.type === '問答' || q.type === '計算') ? '問答／計算' : (q.type || '選擇');
const sectionRank = q => { const i = SECTION_ORDER.indexOf(sectionOf(q).split('／')[0]); return i < 0 ? 99 : i; };
const keptOf = pick => Q.filter(q => pick[q.id] === 'keep');
// pts is one number for every question, or an object: question type -> points ('*' for the rest).
const ptsOf = (pts, q) => (pts && typeof pts === 'object') ? (q.type in pts ? pts[q.type] : pts['*']) : pts;
function fixRefs(text, map) {
  return text.replace(/\bQ\d{3,}\b/g, id => (id in map ? '第 ' + map[id] + ' 題' : id));
}
// Python twin: build_exam(); keep the two in step.
function buildExam(pick, pts, total, withAnswers) {
  const kept = [...keptOf(pick)].sort((a, b) => sectionRank(a) - sectionRank(b));
  const map = {};
  kept.forEach((q, i) => { map[q.id] = i + 1; });
  const out = ['# ' + CONF.examTitle + (withAnswers ? '（解答）' : ''), '', '總分 ' + total + ' 分', '', '## 作答說明', '',
    '- 本試卷共 ' + kept.length + ' 題。', ...(CONF.minutes ? ['- 考試時間 ' + CONF.minutes + ' 分鐘。'] : []),
    ...(CONF.closedBook ? ['- 閉卷作答。'] : []), ...(CONF.instructions || []).map(s => '- ' + s), ''];
  let section = null;
  for (const q of kept) {
    const s = sectionOf(q);
    if (s !== section) { section = s; out.push('## ' + s, ''); }
    const body = fixRefs(q.stem, map).split('\n');
    const head = '**' + map[q.id] + '.**（' + ptsOf(pts, q) + ' 分）';
    if (body[0].startsWith('```')) out.push(head, '', ...body, '');
    else out.push(head + body[0], ...body.slice(1), '');
    if (withAnswers) {
      out.push('> 題庫編號：' + q.id + '｜' + q.cat + '｜' + q.topic + '｜難度 ' + q.diff + '｜推薦 ' + q.rec, '>', '> 出處：' + q.src, '');
      for (const [label, key] of [['答案', 'answer'], ['值得考', 'why'], ['誘答迷思', 'distractors'], ['驗證', 'verify'], ['評分建議', 'grading']]) {
        const v = q[key];
        // Renumber references only where they point at the paper (answer, grading); the other
        // fields talk about the bank, so they keep the bank IDs (e.g. to match verify scripts).
        const text = (key === 'answer' || key === 'grading') ? fixRefs(v, map) : v;
        if (v) out.push('**' + label + '：**' + (v.includes('\n') ? '\n\n' : '') + text, '');
      }
    }
  }
  return out.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
}
function counts(pick, key) {
  return keptOf(pick).reduce((acc, q) => { const k = q[key] || '（未標）'; acc[k] = (acc[k] || 0) + 1; return acc; }, {});
}
if (typeof module !== 'undefined') module.exports = { buildExam, counts, BANK, CONF };

if (typeof document !== 'undefined') {
  const KEY = 'pick:' + CONF.storageKey;
  let pick = {}, showAns = true;
  try { pick = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch { pick = {}; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(pick)); } catch { /* storage full or blocked */ } };
  const F = { type: [], cat: [], chap: [], rec: [], diff: [], st: [] };
  const DIM = [['type', '題型'], ['cat', '分類'], ['chap', '章節'], ['rec', '推薦'], ['diff', '難度'], ['st', '狀態']];
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const inl = s => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  const md = src => {
    const L = String(src).split('\n'), out = []; let i = 0, para = [];
    const flush = () => { if (para.length) { out.push('<p>' + para.map(inl).join('<br>') + '</p>'); para = []; } };
    while (i < L.length) {
      const l = L[i];
      if (/^```/.test(l)) { flush(); const b = []; i++; while (i < L.length && !/^```/.test(L[i])) b.push(L[i++]); i++; out.push('<pre><code>' + esc(b.join('\n')) + '</code></pre>'); continue; }
      if (/^\|/.test(l)) {
        flush(); const rows = []; while (i < L.length && /^\|/.test(L[i])) rows.push(L[i++]);
        const cells = r => r.replace(/^\||\|$/g, '').split('|').map(c => c.trim());
        const body = rows.filter(r => !/^\|[\s:|-]+\|$/.test(r));
        out.push('<div class="tw"><table><thead><tr>' + cells(body[0]).map(c => '<th>' + inl(c) + '</th>').join('') + '</tr></thead><tbody>' +
          body.slice(1).map(r => '<tr>' + cells(r).map(c => '<td>' + inl(c) + '</td>').join('') + '</tr>').join('') + '</tbody></table></div>');
        continue;
      }
      if (/^>/.test(l)) { flush(); const b = []; while (i < L.length && /^>/.test(L[i])) b.push(L[i++].replace(/^>\s?/, '')); out.push('<blockquote>' + b.map(inl).join('<br>') + '</blockquote>'); continue; }
      if (!l.trim()) { flush(); i++; continue; }
      para.push(l); i++;
    }
    flush(); return out.join('');
  };
  const st = q => pick[q.id] === 'keep' ? '已留' : pick[q.id] === 'drop' ? '不留' : '未決定';
  const val = (q, k) => k === 'st' ? st(q) : q[k];
  const opts = k => k === 'st' ? ['未決定', '已留', '不留'] : [...new Set(Q.map(q => q[k]).filter(Boolean))];
  const shown = () => {
    const t = $('q').value.trim().toLowerCase();
    return Q.filter(q => DIM.every(([k]) => !F[k].length || F[k].includes(val(q, k))) &&
      (!t || [q.id, q.topic, q.stem, q.answer, q.src].join(' ').toLowerCase().includes(t)));
  };
  const pct = (n, d) => d ? Math.round(n * 100 / d) : 0;
  // n questions; the share is of points when pv (points) is given, else of question counts.
  const rowH = (label, n, total, range, pv) => {
    const p = pct(pv ?? n, total);
    const off = range && total && (p < range[0] - 5 || p > range[1] + 5);
    const band = range ? '<s style="left:' + range[0] + '%;width:' + Math.max(range[1] - range[0], 1) + '%"></s>' : '';
    return '<div class="row"><span>' + esc(label) + '</span><span class="bar">' + band + '<i style="width:' + p + '%"></i></span><em class="' + (off ? 'off' : '') + '">' + n + ' 題' + (pv != null ? '・' + pv + ' 分' : '') + '・' + p + '%</em></div>';
  };
  const targetText = (obj) => Object.entries(obj).map(([k, r]) => k + ' ' + (r[0] === r[1] ? r[0] : r[0] + '–' + r[1]) + '%').join('、');
  const readPts = () => {
    const P = {};
    document.querySelectorAll('#ptsBox input').forEach(i => { P[i.dataset.type] = Number(i.value) || 0; });
    return P;
  };
  const tally = () => {
    const K = keptOf(pick), n = K.length, P = readPts();
    const sum = K.reduce((s, q) => s + (ptsOf(P, q) || 0), 0);
    $('nKeep').textContent = n;
    const group = (key, targets, el, gEl, title) => {
      const c = counts(pick, key), pv = {};
      K.forEach(q => { const k = q[key] || '（未標）'; pv[k] = (pv[k] || 0) + (ptsOf(P, q) || 0); });
      const names = [...new Set([...Object.keys(targets), ...opts(key)])];
      if (gEl) $(gEl).textContent = title + '（按分數' + (Object.keys(targets).length ? '；目標：' + targetText(targets) : '') + '）';
      $(el).innerHTML = names.map(v => rowH(v, c[v] || 0, sum, targets[v], pv[v] || 0)).join('');
    };
    group('type', CONF.typeTargets, 'tType', 'gType', '題型');
    group('cat', CONF.catTargets, 'tCat', 'gCat', '分類');
    group('chap', {}, 'tChap', null, '');
    const L = counts(pick, 'letter');
    const mc = K.filter(q => q.letter).length;
    $('tLetter').innerHTML = ['A', 'B', 'C', 'D'].map(x => rowH(x, L[x] || 0, mc, null)).join('');
    const dropN = Q.filter(q => pick[q.id] === 'drop').length;
    const total = Number($('total').value) || 0;
    const typeC = counts(pick, 'type');
    $('bar').innerHTML = '<span>已留 <b>' + n + '</b> / ' + CONF.keep + '</span><span>' + Object.entries(typeC).map(([k, v]) => esc(k) + ' ' + v).join('・') + '</span>' +
      '<span>分數 ' + sum + ' / ' + total + '</span><span>不留 ' + dropN + '・未決定 ' + (Q.length - n - dropN) + '</span>';
    $('sum').textContent = '已留題目合計 ' + sum + ' 分' + (total && sum !== total ? '，和總分不符' : '');
    $('sum').className = total && sum !== total ? 'note off' : 'note';
  };
  const card = q => {
    const s = pick[q.id] || '';
    const sec = (lab, txt) => txt ? '<div><b>' + lab + '</b>' + md(txt) + '</div>' : '';
    return '<article class="card ' + s + '" id="' + esc(q.id) + '"><div class="head"><h2>' + esc(q.id) + '・' + esc(q.topic) + '</h2>' +
      '<div class="meta"><b>' + esc(q.type) + '</b><span>' + esc(q.cat) + '</span><span>' + esc(q.chap) + '</span><span>難度 ' + esc(q.diff) + '</span><span class="rec">推薦 ' + esc(q.rec) + '</span></div>' +
      '<div class="acts"><button type="button" class="btn k" data-id="' + esc(q.id) + '" data-v="keep" aria-pressed="' + (s === 'keep') + '" aria-label="留 ' + esc(q.id) + '">留</button>' +
      '<button type="button" class="btn d" data-id="' + esc(q.id) + '" data-v="drop" aria-pressed="' + (s === 'drop') + '" aria-label="不留 ' + esc(q.id) + '">不留</button></div></div>' +
      '<div class="stem">' + md(q.stem) + '</div>' +
      '<div class="ans">' + sec('答案', q.answer) + sec('值得考', q.why) +
      '<details><summary>誘答迷思、驗證、評分建議與出處</summary>' + sec('誘答迷思', q.distractors) + sec('驗證', q.verify) + sec('評分建議', q.grading) + sec('出處', q.src) + '</details></div></article>';
  };
  const render = () => {
    const S = shown();
    $('count').textContent = '顯示 ' + S.length + ' 題（共 ' + Q.length + ' 題）';
    const list = $('list'); list.className = showAns ? '' : 'hideans';
    list.innerHTML = S.length ? S.map(card).join('') : '<p class="note">沒有符合條件的題目。清掉一些篩選試試看。</p>';
    tally();
  };
  const filters = () => {
    $('filters').innerHTML = DIM.map(([k, lab]) => '<div class="fl"><span>' + lab + '</span>' +
      opts(k).map(v => '<button type="button" class="chip" data-k="' + k + '" data-v="' + esc(v) + '" aria-pressed="' + F[k].includes(v) + '">' + esc(v) + '</button>').join('') + '</div>').join('');
  };
  const copy = async full => {
    const msg = $('msg'), o = $('out');
    if (!keptOf(pick).length) { msg.textContent = '還沒有留下任何題目。'; return; }
    const t = buildExam(pick, readPts(), Number($('total').value) || 0, full);
    o.value = t; o.style.display = 'block';
    try { await navigator.clipboard.writeText(t); msg.textContent = '已複製到剪貼簿；下方也列出全文。'; }
    catch { msg.textContent = '瀏覽器不允許寫入剪貼簿，請從下方全選複製。'; o.select(); }
  };
  document.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.k) { const k = b.dataset.k, v = b.dataset.v; F[k] = F[k].includes(v) ? F[k].filter(x => x !== v) : [...F[k], v]; filters(); render(); return; }
    if (b.dataset.id) {
      const id = b.dataset.id; pick[id] = pick[id] === b.dataset.v ? undefined : b.dataset.v; if (!pick[id]) delete pick[id]; save();
      const el = $(id); if (el) el.outerHTML = card(Q.find(q => q.id === id));
      tally(); document.querySelector('[data-id="' + id + '"][data-v="' + b.dataset.v + '"]')?.focus(); return;
    }
    if (b.id === 'toggleAns') { showAns = !showAns; b.setAttribute('aria-pressed', showAns); $('list').className = showAns ? '' : 'hideans'; return; }
    if (b.id === 'cpPaper') copy(false);
    if (b.id === 'cpFull') copy(true);
    if (b.id === 'reset') {
      if (b.dataset.armed) { pick = {}; save(); delete b.dataset.armed; b.textContent = '清除全部選擇'; render(); }
      else { b.dataset.armed = '1'; b.textContent = '再按一次確認清除'; }
    }
  });
  $('q').addEventListener('input', render);
  $('ptsBox').innerHTML = CONF.pointTypes.map(t => '<label>' + esc(t) + ' 每題 <input type="number" min="0" step="0.5" data-type="' + esc(t) + '" value="' + esc(CONF.points[t]) + '"> 分</label>').join('');
  $('ptsBox').addEventListener('input', tally);
  $('total').addEventListener('input', tally);
  filters(); render();
}
"""


def parse_range(s: str) -> list:
    lo, _, hi = s.partition("-")
    return [float(lo), float(hi or lo)]


def to_page_question(q: dict) -> dict:
    m, f = q["meta"], q["fields"]
    return {
        "id": q["id"], "topic": m.get("主題", ""), "type": m.get("題型", ""), "cat": m.get("分類", ""),
        "chap": m.get("章節", ""), "diff": m.get("難度", ""), "rec": m.get("推薦", ""), "src": m.get("出處", ""),
        "stem": q["body"], "answer": f.get("答案", ""), "why": f.get("值得考", ""),
        "distractors": f.get("誘答迷思", ""), "verify": f.get("驗證", ""), "grading": f.get("評分建議", ""),
        "letter": q["letter"],
    }


SECTION_ORDER = ["選擇", "填充", "問答", "計算"]
QREF_RE = re.compile(r"\bQ\d{3,}\b", re.ASCII)


def pick_summary(picked: list, each: list, total_n: float) -> str:
    """--pick without --exam/--answers: the shares a pick would give, without writing files."""
    lines = ["題號\t題型\t分類\t分數\t答案"]
    for q, p in zip(picked, each):
        lines.append("%s\t%s\t%s\t%s\t%s" % (q["id"], q["type"], q["cat"], js_num(p), q["letter"] or "-"))
    got = sum(each)
    for label, key in (("分類", "cat"), ("題型", "type")):
        sums: dict = {}
        for q, p in zip(picked, each):
            sums[q[key]] = sums.get(q[key], 0) + p
        lines.append(label + "：" + "，".join("%s %s 分（%g%%）" % (k, js_num(v), round(100 * v / got, 1) if got else 0)
                                               for k, v in sums.items()))
    letters = [q["letter"] for q in picked if q["letter"]]
    lines.append("答案字母：" + "，".join("%s %d" % (c, letters.count(c)) for c in "ABCD")
                 + "（順序 " + ("".join(letters) or "-") + "）")
    lines.append("合計 %s 分，總分 %s 分%s" % (js_num(got), js_num(total_n), "" if got == total_n else "（不相等）"))
    return "\n".join(lines) + "\n"


def js_num(x: float) -> str:
    """Format a number the way JavaScript's String(Number) does for ordinary values."""
    return str(int(x)) if x == int(x) else repr(x)


def section_of(q: dict) -> str:
    return "問答／計算" if q["type"] in ("問答", "計算") else (q["type"] or "選擇")


def section_rank(q: dict) -> int:
    head = section_of(q).split("／")[0]
    return SECTION_ORDER.index(head) if head in SECTION_ORDER else 99


def build_exam(questions: list, picked: set, pts: dict, total: str, exam_title: str,
               closed: bool, with_answers: bool, minutes: str = "", notes: "list[str] | tuple[str, ...]" = ()) -> str:
    """Python twin of buildExam() in LOGIC; keep the two in step. pts maps a question type
    to its points, with "*" for every other type."""
    kept = sorted([q for q in questions if q["id"] in picked], key=section_rank)
    num = {q["id"]: i + 1 for i, q in enumerate(kept)}

    def fix_refs(text: str) -> str:
        return QREF_RE.sub(lambda m: "第 %d 題" % num[m.group(0)] if m.group(0) in num else m.group(0), text)

    out = ["# " + exam_title + ("（解答）" if with_answers else ""), "", "總分 " + total + " 分", "",
           "## 作答說明", "", "- 本試卷共 %d 題。" % len(kept)] + (["- 考試時間 %s 分鐘。" % minutes] if minutes else []) + \
        (["- 閉卷作答。"] if closed else []) + ["- " + s for s in notes] + [""]
    section = None
    for q in kept:
        s = section_of(q)
        if s != section:
            section = s
            out += ["## " + s, ""]
        body = fix_refs(q["stem"]).split("\n")
        head = "**%d.**（%s 分）" % (num[q["id"]], pts.get(q["type"], pts.get("*")))
        if body[0].startswith("```"):
            out += [head, ""] + body + [""]
        else:
            out += [head + body[0]] + body[1:] + [""]
        if with_answers:
            out += ["> 題庫編號：%s｜%s｜%s｜難度 %s｜推薦 %s" % (q["id"], q["cat"], q["topic"], q["diff"], q["rec"]),
                    ">", "> 出處：" + q["src"], ""]
            for label, key in [("答案", "answer"), ("值得考", "why"), ("誘答迷思", "distractors"),
                               ("驗證", "verify"), ("評分建議", "grading")]:
                v = q[key]
                if v:
                    text = fix_refs(v) if key in ("answer", "grading") else v
                    out += ["**" + label + "：**" + ("\n\n" if "\n" in v else "") + text, ""]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


def main(argv: list) -> int:
    inp = out = title = lede = None
    total = "100"
    pts = ""
    keep = 0
    closed = True
    cat_t: dict = {}
    type_t: dict = {}
    pick: list = []
    exam_out = answers_out = None
    minutes = ""
    notes: list = []
    it = iter(argv)
    for a in it:
        if a in ("-h", "--help"):
            sys.stdout.write(__doc__ or "")
            return 0
        try:
            if a in ("-o", "--output"):
                out = next(it)
            elif a == "--title":
                title = next(it)
            elif a == "--lede":
                lede = next(it)
            elif a == "--total":
                total = next(it)
            elif a == "--points":
                pts = next(it)
            elif a == "--keep":
                keep = int(next(it))
            elif a == "--pick":
                pick = [s.strip() for s in next(it).split(",") if s.strip()]
            elif a == "--exam":
                exam_out = next(it)
            elif a == "--answers":
                answers_out = next(it)
            elif a == "--minutes":
                minutes = str(int(next(it)))
            elif a == "--instruction":
                notes.append(next(it).strip())
            elif a == "--open-book":
                closed = False
            elif a in ("--target", "--type-target"):
                k, _, v = next(it).partition("=")
                (cat_t if a == "--target" else type_t)[k] = parse_range(v)
            elif a.startswith("-"):
                die("unknown option %s. See --help." % a, 1)
            elif inp is None:
                inp = a
            else:
                die("only one BANK.md allowed.", 1)
        except StopIteration:
            die("%s needs a value." % a, 1)
        except ValueError:
            die("bad value for %s. --target and --type-target want NAME=PERCENT or NAME=LOW-HIGH; --keep and --minutes want whole numbers." % a, 1)
    if inp is None:
        die("missing BANK.md. See --help.", 1)
    if (exam_out or answers_out) and not pick:
        die("--exam and --answers need --pick Q001,Q002,...", 1)
    try:
        md = open(inp, encoding="utf-8").read()
    except OSError as e:
        die("cannot read %s: %s" % (inp, e.strerror))
    bank = parse_bank(md)
    title = title or re.sub(r"[（(].*$", "", bank["title"]).strip()
    n = len(bank["questions"])
    ids = [q["id"] for q in bank["questions"]]
    unknown = [p for p in pick if p not in ids]
    if unknown:
        die("not in the bank: %s" % ", ".join(unknown), 1)
    keep = keep or len(pick) or max(1, n // 3)
    try:
        total_n = float(total)
        if "=" in pts:
            pmap = {}
            for part in pts.split(","):
                k, _, v = part.partition("=")
                pmap[k.strip()] = js_num(float(v))
        else:
            pmap = {"*": js_num(float(pts)) if pts else js_num(total_n / keep)}
    except ValueError:
        die("--total wants a number; --points wants a number or TYPE=P,TYPE=P (e.g. 選擇=8,問答=18).", 1)
    total = js_num(total_n)
    types = []
    for q in sorted(bank["questions"], key=lambda q: section_rank(to_page_question(q))):
        t = q["meta"].get("題型", "")
        if t not in types:
            types.append(t)
    default_pts = pmap.get("*", js_num(total_n / keep))
    page_points = {t: pmap.get(t, default_pts) for t in types}
    exam_title = re.sub(r"題庫$", "", title).strip() or title
    if not lede:
        parts = []
        if type_t:
            parts.append("題型目標：" + "、".join("%s %g%%" % (k, v[0]) for k, v in type_t.items()) + "。")
        parts.append("每題附答案、值得考的理由、推薦程度、難度、誘答迷思與驗證。按「留」或「不留」，上方的配比即時更新，選好後複製成 Markdown。")
        lede = "".join(parts)
    conf = {"keep": keep, "catTargets": cat_t, "typeTargets": type_t, "examTitle": exam_title,
            "closedBook": closed, "storageKey": title, "points": page_points, "pointTypes": types,
            "minutes": minutes, "instructions": notes}
    data = json.dumps({"title": title, "questions": [to_page_question(q) for q in bank["questions"]]},
                      ensure_ascii=False).replace("</", "<\\/")
    page = PAGE % {
        "title": html.escape(title), "n": n, "keep": keep, "lede": html.escape(lede),
        "data": data, "conf": json.dumps(conf, ensure_ascii=False).replace("</", "<\\/"),
        "logic": LOGIC, "total": html.escape(total),
    }
    if pick:
        page_qs = [to_page_question(q) for q in bank["questions"]]
        picked = [q for q in page_qs if q["id"] in pick]
        missing = sorted({q["type"] for q in picked if q["type"] not in pmap and "*" not in pmap})
        if missing:
            die("--points gives no points for %s. Add them, e.g. --points %s" % (
                "、".join(missing), ",".join("%s=P" % t for t in sorted({q["type"] for q in picked}))), 1)
        each = [float(pmap.get(q["type"], pmap.get("*", "0"))) for q in picked]
        if not (exam_out or answers_out):
            sys.stdout.write(pick_summary(picked, each, total_n))
        for path, full in ((exam_out, False), (answers_out, True)):
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(build_exam(page_qs, set(pick), pmap, total, exam_title, closed, full, minutes, notes))
                sys.stderr.write("bank-to-select-html: wrote %s (%d questions, %s points, total %s)\n"
                                 % (path, len(pick), js_num(sum(each)), total))
        if js_num(sum(each)) != total:
            sys.stderr.write("bank-to-select-html: warning: the questions add up to %s points, not the total %s\n"
                             % (js_num(sum(each)), total))
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
        sys.stderr.write("bank-to-select-html: wrote %s (%d questions)\n" % (out, n))
    elif not pick:
        sys.stdout.write(page)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
