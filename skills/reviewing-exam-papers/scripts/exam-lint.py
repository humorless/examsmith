#!/usr/bin/env python3
"""Mechanical checks for an assembled exam paper in Markdown.

Reads the format produced by writing-exam-questions (answers version or
student version): questions start with **N.**（P 分）, options are lines
starting with (A) to (D), answers are **答案：**X. Prints a Markdown report.
It never edits the file and does not use the network. Exit status is 0
unless the file cannot be read.

Checks:
  - answer letters: count per letter and the longest run of one letter
  - longest option: questions whose correct option is (or ties for) the
    longest, and the score of always picking the longest option
  - absolute words in options, and questions where only distractors carry one
  - simplified Chinese characters in a Traditional Chinese paper, found two
    ways: a list of common simplified-only characters, and any Han character
    that cannot be encoded in Big5 (cp950); each catches what the other misses
  - every "第 N 題" reference, with what question N is now, so a reference
    that survived a renumbering or a swap can be spotted
"""
import argparse
import re
import sys

HEADER = re.compile(r"^\*\*(\d+)\.\*\*（([\d.]+)\s*分）(.*)$")
OPTION = re.compile(r"^\(([A-D])\)\s*(.*?)\s*$")
ANSWER = re.compile(r"^\*\*答案：\*\*\s*\(?([A-D])\b")
META = re.compile(r"^>\s*題庫編號：(Q\d+)｜([^｜]*)｜([^｜]*)")
REF = re.compile(r"第\s*(\d+)\s*(\([a-z]\)|[①-⑩])?\s*題")

ABSOLUTE = ["一定", "所有", "完全", "不必", "自動", "只能", "只有", "任何",
            "每一個", "從不", "永遠", "絕對", "必定", "總是", "全部", "唯一", "都不"]

# Characters that are simplified-only: none of them is a standard
# Traditional character in Taiwan. Characters valid in both (只, 台, 制,
# 后, 里, 范, 准 ...) are deliberately left out.
SIMPLIFIED = dict(zip(
    "数们这说时对发会个来为与应问题实现将学关动点开经过还进样种类计设认让读写语词错误确选项给结构统总线级约组细终绑编网页显处历变换节简单双杂归递环储态义从达运输检测试验证规则观视图书课讲码执释参资质务际并无闭条树层传调册档维护库圆号两万亿产业东乐么买乱争亏亚优体侦兑军农减击刚创删别剧办劳势区医华协卖卫却厂压县叙吗启员响团园围国圣场坏块坚报声备头夺奋妇妈娱婴孙宝宁审宪宽寻导属岁岛币师带帮广庄庆废异张弹录彻忆怀恶惊惯愿戏战扩扫拟拥择挥损据掷摄敌断旧晓术机杀权极标栈桥梦欢毕气汇汉浏济滚灭灵炼热爱状独电画疗盘离称积稳穷竞笔签纠红纯纸练绍络继续综缓罗习职联肃脑获虑补装览觉触订讨记讯许论识诉译询该详请谁谈谓负败购贵费赛赵车转软轮载较辑边远连迟针钟键长门间队阶难须顺顾预领频额风飞饭馆鱼鸟齐闻亲仅价众伤儿兴养净凤刘卢厅吴听",
    "數們這說時對發會個來為與應問題實現將學關動點開經過還進樣種類計設認讓讀寫語詞錯誤確選項給結構統總線級約組細終綁編網頁顯處歷變換節簡單雙雜歸遞環儲態義從達運輸檢測試驗證規則觀視圖書課講碼執釋參資質務際並無閉條樹層傳調冊檔維護庫圓號兩萬億產業東樂麼買亂爭虧亞優體偵兌軍農減擊剛創刪別劇辦勞勢區醫華協賣衛卻廠壓縣敘嗎啟員響團園圍國聖場壞塊堅報聲備頭奪奮婦媽娛嬰孫寶寧審憲寬尋導屬歲島幣師帶幫廣莊慶廢異張彈錄徹憶懷惡驚慣願戲戰擴掃擬擁擇揮損據擲攝敵斷舊曉術機殺權極標棧橋夢歡畢氣匯漢瀏濟滾滅靈煉熱愛狀獨電畫療盤離稱積穩窮競筆簽糾紅純紙練紹絡繼續綜緩羅習職聯肅腦獲慮補裝覽覺觸訂討記訊許論識訴譯詢該詳請誰談謂負敗購貴費賽趙車轉軟輪載較輯邊遠連遲針鐘鍵長門間隊階難須順顧預領頻額風飛飯館魚鳥齊聞親僅價眾傷兒興養淨鳳劉盧廳吳聽",
))


def is_han(ch):
    o = ord(ch)
    return 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0x20000 <= o <= 0x2FA1F


def in_big5(ch):
    try:
        ch.encode("cp950")
        return True
    except UnicodeEncodeError:
        return False


def display_len(s):
    s = re.sub(r"\*\*|\x60", "", s)
    return len(s.strip())


def parse(lines):
    questions = []
    q = None
    in_code = False
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("\x60\x60\x60"):
            in_code = not in_code
            if q is not None:
                q["body"].append((i, line))
            continue
        if not in_code:
            if line.startswith("## "):
                q = None
                continue
            m = HEADER.match(line)
            if m:
                q = {"n": int(m.group(1)), "points": m.group(2), "line": i,
                     "stem": m.group(3).strip(), "options": {}, "answer": None,
                     "topic": "", "bank": "", "body": [(i, line)]}
                questions.append(q)
                continue
        if q is None:
            continue
        q["body"].append((i, line))
        if in_code:
            continue
        m = OPTION.match(line)
        if m and m.group(1) not in q["options"]:
            q["options"][m.group(1)] = m.group(2)
            continue
        m = ANSWER.match(line)
        if m and q["options"]:
            q["answer"] = m.group(1)
            continue
        m = META.match(line)
        if m:
            q["bank"], q["topic"] = m.group(1), m.group(3).strip()
    return questions


def report(path, text):
    lines = text.splitlines()
    qs = parse(lines)
    by_n = {q["n"]: q for q in qs}
    mc = [q for q in qs if len(q["options"]) >= 2]
    out = ["# exam-lint：" + path, ""]
    out.append("題目 %d 題，選擇題 %d 題。" % (len(qs), len(mc)))
    out.append("")

    answered = [q for q in mc if q["answer"]]
    out.append("## 答案字母")
    out.append("")
    if not answered:
        out.append("檔案裡沒有選擇題的答案（學生版？）。改用解答版再跑一次。")
    else:
        counts = {k: sum(1 for q in answered if q["answer"] == k) for k in "ABCD"}
        out.append("- 分佈：" + "／".join("%s%d" % (k, counts[k]) for k in "ABCD"))
        best, run, prev, start, best_start = 0, 0, None, None, None
        for q in answered:
            if q["answer"] == prev:
                run += 1
            else:
                run, prev, start = 1, q["answer"], q["n"]
            if run > best:
                best, best_start = run, start
        out.append("- 最長連續：%d 題（從第 %d 題起）" % (best, best_start))
        missing = [k for k in "ABCD" if counts[k] == 0]
        if missing:
            out.append("- 一題都沒有的字母：" + "、".join(missing))
    out.append("")

    out.append("## 最長選項")
    out.append("")
    if answered:
        score, flagged, codes, equal = 0.0, [], [], []
        for q in answered:
            lens = {k: display_len(v) for k, v in q["options"].items()}
            if max(lens.values()) <= 3:
                codes.append(q["n"])
                continue
            top = max(lens.values())
            tied = [k for k, v in lens.items() if v == top]
            if len(tied) == len(lens):
                equal.append(q["n"])
                continue
            if q["answer"] in tied:
                score += 1 / len(tied)
                flagged.append("第 %d 題：正解 %s 是最長%s（%s）" % (
                    q["n"], q["answer"], "" if len(tied) == 1 else "之一，並列 " + "".join(tied),
                    "、".join("%s=%d" % (k, lens[k]) for k in sorted(lens))))
        out.append("- 每題都選最長選項：答對 %g 題" % round(score, 2))
        out.extend("- " + f for f in flagged)
        if equal:
            out.append("- 選項一樣長、不列入：第 %s 題" % "、".join(map(str, equal)))
        if codes:
            out.append("- 選項是代號、內容在題幹裡，要手動量：第 %s 題" % "、".join(map(str, codes)))
    else:
        out.append("沒有答案，略過。")
    out.append("")

    out.append("## 絕對語")
    out.append("")
    hits_any = False
    for q in mc:
        hits = {k: [w for w in ABSOLUTE if w in v] for k, v in q["options"].items()}
        hits = {k: v for k, v in hits.items() if v}
        if not hits:
            continue
        hits_any = True
        note = ""
        if q["answer"] and q["answer"] not in hits:
            note = "：只有錯誤選項帶絕對語，學生可以直接刪掉"
        out.append("- 第 %d 題%s：%s" % (q["n"], note, "；".join(
            "(%s) %s" % (k, "、".join(v)) for k, v in sorted(hits.items()))))
    if not hits_any:
        out.append("沒有選項帶絕對語。")
    out.append("")

    out.append("## 簡體字")
    out.append("")
    found = []
    for i, line in enumerate(lines, 1):
        for col, ch in enumerate(line, 1):
            if ch in SIMPLIFIED:
                how = "字表：應為「%s」" % SIMPLIFIED[ch]
            elif is_han(ch) and not in_big5(ch):
                how = "不在 Big5：多半是簡體字，也可能是罕用字，請確認"
            else:
                continue
            found.append("- 第 %d 行第 %d 字「%s」，%s｜%s" % (
                i, col, ch, how, line.strip()[:60]))
    out.extend(found or ["沒有找到。字表只收常見字，Big5 也收了少數簡體字（例如「与」「体」），"
                         "兩者都沒抓到的仍可能存在。"])
    out.append("")

    out.append("## 題號引用")
    out.append("")
    out.append("每一筆都要對照：引用時說的內容，和第 N 題現在考的東西是否一致。")
    out.append("")
    refs = 0
    for q in qs:
        for i, line in q["body"]:
            for m in REF.finditer(line):
                n = int(m.group(1))
                refs += 1
                target = by_n.get(n)
                if target is None:
                    now = "**卷上沒有這一題**"
                else:
                    now = target["topic"] or target["stem"][:30]
                ctx = line[max(0, m.start() - 20):m.end() + 25].strip()
                out.append("- 第 %d 行（在第 %d 題）：「…%s…」→ 第 %d 題現在是：%s" % (
                    i, q["n"], ctx, n, now))
    if refs == 0:
        out.append("沒有題號引用。")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exam", help="考卷 Markdown（解答版最完整）")
    ap.add_argument("-o", "--output", help="把報告寫進這個檔案，而不是印到 stdout")
    args = ap.parse_args()
    try:
        with open(args.exam, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("讀不到考卷：%s" % e, file=sys.stderr)
        return 2
    rep = report(args.exam, text)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(rep)
    else:
        sys.stdout.write(rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
