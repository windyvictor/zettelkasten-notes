#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""卡片机械自检（单卡；中英文）。

把永久笔记写作标准中可机械判定的部分写成阈值：指示代词与上下文指代、
来源依赖、模糊评价、摘抄嫌疑、多想法嫌疑、标题是否陈述主张、
是否有连接与关系标注、篇幅是否越界，以及 YAML 头（status/author/sources）。

用法：
    python3 check_card.py <卡片.md> [<卡片2.md> ...] [选项]

选项：
    --lang zh|en|auto   规则语言（默认 auto：按正文中文字符占比自动判断）
    --json              输出 JSON（多文件时为数组），便于程序处理
    --strict            WARN 也视为不通过（退出码 1）
    --demo              用内置中英文样例自检本脚本
    -h, --help          显示本说明

退出码：
    0  没有 ERROR（--strict 时：也没有 WARN）
    1  至少一张卡有 ERROR（--strict 时：有 ERROR 或 WARN）
    2  参数错误或文件无法读取

输出只报线索（行号 + 命中项 + 原文片段），不做终判；
术语与冗词的区分、语气是否恰当、能否单独读懂，须人工确认。
"""

import argparse
import datetime as dt
import json
import re
import sys

STATUSES = {"draft", "reviewed", "evergreen", "superseded"}
AUTHORS = {"human", "ai", "mixed", "external"}
TRUST_LEVELS = {"L1", "L2", "L3", "L4"}

# 每条规则：(级别, 名称, 正则, 提示, 正则标志)
RULES = {
    "zh": [
        ("WARN", "指示代词（依赖上下文）",
         r"这个观点|这个方法|这个理论|这个结论|这种做法|这种情况",
         "检查指代是否能在卡内解析；对象已明确时保留原句", 0),
        ("WARN", "来源依赖（以他人之口代替陈述）",
         r"作者认为|作者说|书中说|文章中提到|某某认为|正如上文|如前所述|上面提到",
         "检查卡片是否自足；争议主张和文献笔记中的来源归因应保留", 0),
        ("WARN", "模糊评价（缺论证）",
         r"很重要|非常关键|很有意思|有启发|值得注意|意义重大|至关重要",
         "补上机制或例子：它为什么重要、通过什么起作用", 0),
        ("WARN", "摘抄嫌疑（长段引文）",
         r"[\"“”「][^\"“”「」]{30,}[\"“”」]",
         "超过 30 字的连续引文多为摘抄；改成自己的话重述，原文留作来源", 0),
        ("WARN", "可能含多个想法",
         r"另外|此外|还有一点|另一方面|再比如",
         "一卡一想法；第二个想法应另起一张卡并连接过来", 0),
    ],
    "en": [
        ("WARN", "Demonstrative / context reference",
         r"\b(this (idea|point|method|theory|conclusion|approach)|as (mentioned|stated|noted|discussed) (above|earlier|before)|the above)\b",
         "检查指代对象是否已在卡内明确；可解析时无需改写", re.I),
        ("WARN", "Source dependence",
         r"\b(the author (argues|says|claims|thinks|believes|states)|according to the (author|book|article|paper)|the (book|article|paper) (says|argues|claims))\b",
         "检查卡片是否自足，保留判断所需的作者归因", re.I),
        ("WARN", "Vague evaluation",
         r"\b((very|really|extremely) (important|interesting|useful)|insightful|worth noting|fascinating)\b",
         "Add the mechanism or an example: why it matters and how it works", re.I),
        ("WARN", "Possible verbatim quote",
         r"[\"“][^\"“”]{120,}[\"”]",
         "Long quotes are usually copying; restate in your own words, keep the quote as source", 0),
        ("WARN", "May contain more than one idea",
         r"\b(additionally|in addition|another point|on the other hand|furthermore|moreover)\b",
         "One idea per card; split the second idea into its own card and link it", re.I),
    ],
}

TITLE_BAD = {
    "zh": re.compile(r"^#+\s*(关于.*的笔记|.*读书笔记|.*感想|笔记：.*|.*摘录|.*摘抄|读书笔记.*|.*总结)\s*$"),
    "en": re.compile(r"^#+\s*(notes? on .*|.*\bnotes|.*\bsummary|summary of .*|thoughts on .*|reading notes.*|highlights.*)\s*$", re.I),
}
MULTI_ROLE_RE = re.compile(r"(概念|观点|案例|方法|金句)\s*[+＋/／与和]\s*(概念|观点|案例|方法|金句)卡?")
SOURCE_IN_TITLE_RE = re.compile(r"第\s*\d+\s*页|[（(][^）)]*《[^》]+》[^）)]*[）)]")
TITLE_ADVICE = {
    "zh": "标题按角色写：观点卡直接写主张，概念卡写名称，案例卡写事实；来源放卡片末尾",
    "en": "Make the title a claim (or include its KISME role), e.g. 'Feedback frequency matters more than feedback quality'",
}

# 连接：[[双链]]、指向 .md 的相对链接、卢曼式编号（数字/数字+字母，如 21/3d5a；
# 纯数字的 2024/12、3/4 不算，以免把日期、分数误当连接）、带 § 前缀的编号、参见/see also
LINK_RE = re.compile(
    r"\[\[[^\]]+\]\]"
    r"|\]\([^)\s]+\.md\)"
    r"|(?<![\w/])\d{1,4}/\d+[a-z][0-9a-z]*(?![\w/])"
    r"|§\s?\d{1,4}(?:/[0-9a-z]+)+"
    r"|参见\s*\S+"
    r"|\bsee also\b\s*\S+", re.I)
RELATION_RE = {
    # 四维九链判断词+ 更替协议「修正」（不在九链之内）
    "zh": re.compile(r"证据|反例|前提|因果|上位|下位|同层|映射|同主题|修正"),
    "en": re.compile(r"\b(evidence|counter-?examples?|prerequisites?|caus(?:al|es?|ation)|superordinate|subordinate|parallel|analogy|same[- ]topic|qualifies|revises?|supersedes?)\b", re.I),
}
RELATION_ANY = re.compile(RELATION_RE["zh"].pattern + "|" + RELATION_RE["en"].pattern, re.I)
# 旧版六动词关系词及更早的「补充/矛盾」
LEGACY_VERB_RE = {
    "zh": re.compile(r"支持|反驳|补充|延伸|应用|类比|矛盾"),
    "en": re.compile(r"\b(supports?|contradicts?|refutes?|extends?|complements?|analogous)\b", re.I),
}
LEGACY_VERB_ANY = re.compile(LEGACY_VERB_RE["zh"].pattern + "|" + LEGACY_VERB_RE["en"].pattern, re.I)
LEGACY_LINK_RE = re.compile(r"向上看|横向看|向下看")
LINK_NECESSITY_RE = re.compile(r"不先.{0,12}悬空|不连会|不先交代.{0,12}悬空")
LINK_SCENE_RE = re.compile(r"写|讲|培训|分享|沟通|回答|铺底|论据|例证|对照|引语|手册|收尾|调用|场景|下钻|归拢|检索|开篇|佐证")
REF_HEAD_RE = re.compile(r"^(?:#{1,6}\s*|\*{2}\s*)?(?:参考资料|来源)(?:\s*\*{2})?\s*([:：]\s*(.+))?$")

# 连接、来源和标签行不算正文；篇幅只按正文统计
TAIL_HEAD_RE = re.compile(
    r"^(?:#{1,6}\s*|\*{2}\s*)?(?:连接|相关卡片|参考资料|来源|links?|related(?: cards)?|sources?|references?)"
    r"(?:\s*\*{2})?\s*(?:[:：].*)?$", re.I)
TAG_LINE_RE = re.compile(r"^(?:#[^\s#]+\s*)+$")

LIMITS = {"zh": (40, 500, "字"), "en": (15, 250, "words")}


def main_text(body_lines):
    """取正文：去掉标题和标签行，遇到「连接」「来源」等小标题即止。"""
    kept = []
    for line in body_lines:
        s = line.strip()
        if kept and any(k.strip() for k in kept) and TAIL_HEAD_RE.match(s):
            break
        if s.startswith("#") or TAG_LINE_RE.match(s) or s == "---":
            continue
        if re.match(r"^[-*]\s", s) and LINK_RE.search(s):
            continue
        kept.append(line)
    return "\n".join(kept)


def parse_frontmatter(lines):
    """返回 (字段 dict 或 None, 正文起始行下标)。只做简单 key: value 解析，不依赖 PyYAML。"""
    if not lines or lines[0].strip() != "---":
        return None, 0
    fm = {}
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            return fm, i + 1
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*$", line)
        if m:
            val = re.sub(r"\s+#.*$", "", m.group(2)).strip()
            fm[m.group(1)] = val
        elif line.startswith((" ", "\t", "-")) and fm:
            last = list(fm)[-1]
            fm[last] = (fm[last] + " " + line.strip()).strip()
    return None, 0  # 没有闭合的 ---，当作普通正文


def empty_value(v):
    return v is None or v.strip() in ("", "[]", "''", '""', "~", "null")


def has_body_sources(body_lines):
    """检查正文是否存在非空的「参考资料」或「来源」块。"""
    for idx, raw in enumerate(body_lines):
        s = raw.strip()
        m = REF_HEAD_RE.match(s)
        if not m:
            continue
        if m.group(2) and m.group(2).strip():
            return True
        for nxt in body_lines[idx + 1:]:
            ns = nxt.strip()
            if not ns:
                continue
            if ns == "---" or ns.startswith("#"):
                break
            return True
    return False


def detect_lang(text):
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if cjk == 0 and latin == 0:
        return "zh"
    # 一个汉字约等于一个英文单词的信息量，英文字母按 5 个折算 1 个词
    return "zh" if cjk >= latin / 5 else "en"


def check_text(text, name="<stdin>", lang="auto"):
    lines = text.split("\n")
    fm, start = parse_frontmatter(lines)
    body_lines = lines[start:]
    body_text = "\n".join(l for l in body_lines if not l.lstrip().startswith("#"))
    if lang == "auto":
        lang = detect_lang(body_text)
    issues = []

    def add(line_no, level, label, frag, advice):
        issues.append({"line": line_no, "level": level, "rule": label,
                       "fragment": frag, "advice": advice})

    body_has_src = has_body_sources(body_lines)

    # YAML 头
    if fm is None:
        add(0, "INFO", "无 YAML 头", "",
            "数字卡片建议加 tags/date（最小集）或 status/author/sources（AI/治理库）；纸笔或无元数据库可忽略")
    else:
        minimal_obs = (
            "status" not in fm and "author" not in fm and "sources" not in fm
            and ("tags" in fm or "date" in fm)
        )
        if minimal_obs:
            add(1, "INFO", "极简属性头（tags/date）", "",
                "自己手写的卡这样就够；AI 参与起草时补 status/author/sources")
            if not body_has_src:
                add(0, "INFO", "未见参考资料或来源", "",
                    "纯原创可不标；非原创写到以后查得到，说不清标「来源待补」")
        else:
            status = fm.get("status", "").strip().lower()
            author = fm.get("author", "").strip().lower()
            if not status:
                add(1, "WARN", "缺少 status", "", "填 draft / reviewed / evergreen / superseded")
            elif status not in STATUSES:
                add(1, "WARN", "status 取值不规范", status, "只用 draft / reviewed / evergreen / superseded")
            if author and author not in AUTHORS:
                add(1, "WARN", "author 取值不规范", author, "只用 human / ai / mixed / external")
            if not author:
                add(1, "WARN", "缺少 author", "", "填 human / ai / mixed / external，区分谁写的")
            if empty_value(fm.get("sources")):
                if author in ("ai", "external") or "sources" in fm or not body_has_src:
                    add(1, "WARN", "缺少 sources", "",
                        "写明来源（文献卡、原件路径、URL 或五类参考资料；原创写「原创 YYYY-MM-DD」）")
            if author in ("ai", "external") and status and status != "draft":
                add(1, "ERROR", "AI/外部卡未经人审就升级", f"author: {author}, status: {status}",
                    "AI 或外部导入的卡只能是 draft；人改写确认后改 author: mixed 再升级")
            if status == "superseded" and empty_value(fm.get("superseded_by")):
                add(1, "WARN", "被更替却未指向新卡", "", "填 superseded_by：指向推翻它的修正卡")

        # 可选：防污染与时效元数据（v3.2.0）
        trust_raw = fm.get("trust", "").strip().strip("\"'")
        if trust_raw:
            trust_code = trust_raw.upper()
            if trust_code not in TRUST_LEVELS:
                add(1, "WARN", "trust 取值不规范", trust_raw, "只用 L1（一手）/ L2（可靠）/ L3（二手）/ L4（不可信）")
            elif trust_code == "L4":
                add(1, "INFO", "低信任信源（L4）", trust_code, "匿名爆料或无证据截图禁止作为事实引用，不建永久卡")
            elif trust_code == "L3" and fm.get("type", "").strip().lower() not in ("literature", "lit"):
                add(1, "INFO", "二手信源（L3）", trust_code, "关键数字须回溯 L1/L2 一手来源核验，避免以二手转述充当硬事实")
        ext_untrusted = fm.get("external_untrusted", "").strip().lower()
        if ext_untrusted in ("true", "yes", "1"):
            if empty_value(fm.get("published_at")) and empty_value(fm.get("captured_at")):
                add(1, "INFO", "外部剪藏建议标双日期", "external_untrusted: true",
                    "建议区分 published_at（发布日，不知填 unknown）与 captured_at（抓取日），防把旧文写成最新")
        valid_until = fm.get("valid_until", "").strip().strip("\"'")
        if valid_until:
            m_vu = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", valid_until)
            if m_vu:
                try:
                    vu_date = dt.date(int(m_vu.group(1)), int(m_vu.group(2)), int(m_vu.group(3)))
                    if vu_date < dt.date.today():
                        add(1, "INFO", "卡片已过 valid_until", valid_until,
                            "时效数据已到期：核验更新日期，或标注 stale 仅作历史对照")
                except ValueError:
                    add(1, "WARN", "valid_until 日期无效", valid_until, "使用 YYYY-MM-DD 格式")

    # 标题
    title_found = False
    for i, line in enumerate(body_lines[:3], start + 1):
        if line.startswith("#"):
            title_found = True
            if TITLE_BAD[lang].search(line):
                add(i, "WARN", "标题未陈述主张", line.lstrip("#").strip(), TITLE_ADVICE[lang])
            if MULTI_ROLE_RE.search(line):
                add(i, "WARN", "标题含多个角色", line.lstrip("#").strip(),
                    "KISME 要求一卡一角色；拆成两张卡，不写「概念+观点卡」")
            if SOURCE_IN_TITLE_RE.search(line):
                add(i, "WARN", "标题混入来源信息", line.lstrip("#").strip(),
                    "标题只写内容，把作者、书名或页码移到卡片末尾的来源")
            break
    if not title_found:
        add(start + 1, "WARN", "缺少标题", "", "卡片应有标题（Obsidian 中可用文件名作标题，否则加 # 标题行）")

    # 逐行规则
    for i, line in enumerate(body_lines, start + 1):
        if line.lstrip().startswith("#"):
            continue
        for level, label, pattern, advice, flags in RULES[lang]:
            m = re.search(pattern, line, flags)
            if m:
                frag = line[max(0, m.start() - 12):m.end() + 12].strip()
                add(i, level, label, frag, advice)

    # 篇幅与连接
    if lang == "zh":
        n_len = len(re.sub(r"\s", "", main_text(body_lines)))
    else:
        n_len = len(re.findall(r"[A-Za-z0-9\u4e00-\u9fff][\w'’-]*", main_text(body_lines)))
    lo, hi, unit = LIMITS[lang]
    n_links = len(LINK_RE.findall("\n".join(body_lines)))
    if n_len < lo:
        add(0, "INFO", "内容过短", f"{n_len} {unit}", f"少于参考值 {lo} {unit}：核对主张是否完整；简短且自足的卡片无需扩写")
    elif n_len > hi:
        add(0, "INFO", "篇幅过长", f"{n_len} {unit}", f"超过参考值 {hi} {unit}：检查是否影响复用；必要的论证无需为字数拆分")
    if n_links == 0:
        add(0, "INFO", "无连接", "0", "查找真实相关旧卡；新库或暂无匹配时可保留无连接草稿，不编造链接"
            if lang == "zh" else "Look for related existing cards; an unlinked draft is valid when none fit. Do not invent links.")
    elif not RELATION_ANY.search(body_text):
        add(0, "INFO", "关系未标注", f"{n_links} 条连接", "连接应写全四段：九链判断词 + [[相关卡片]] + 关系说明 + 未来怎么用（具体使用场景）；写不出就不加"
            if lang == "zh" else "Label each link with one of the nine judgment words (evidence / counterexample / prerequisite / causal / superordinate / subordinate / parallel / analogy / same-topic), a relation note, and a concrete future-use scene")
    if n_links > 0 and LEGACY_LINK_RE.search(body_text):
        add(0, "INFO", "旧版分类链接（待重判）", "向上看/横向看/向下看",
            "旧版分类链接没有说明具体关系；处理这张卡时用九个判断词重写，判不出就建议删除，由用户确认")
    if n_links > 0:
        for i, line in enumerate(body_lines, start + 1):
            if not LINK_RE.search(line):
                continue
            if LEGACY_VERB_ANY.search(line) and not RELATION_ANY.search(line):
                add(i, "INFO", "旧版关系词（待重判）", line.strip()[:48],
                    "支持、反驳、补充、延伸等是旧版关系词；处理这张卡时换成九个判断词之一，取代旧卡用「修正」"
                    if lang == "zh" else
                    "Supports/extends/complements are the retired six-verb set; re-judge with the nine link words and rewrite, or remove the link")
            if LINK_NECESSITY_RE.search(line) and not LINK_SCENE_RE.search(line):
                add(i, "INFO", "链接理由偏向必要性", line.strip()[:48],
                    "写明以后在哪里用、当什么用，不只写「不连会悬空」")
    if "来源待补" in text:
        add(0, "INFO", "来源待补", "来源待补",
            "后续回顾时按五类来源补齐，不硬编")

    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    issues.sort(key=lambda x: (order[x["level"]], x["line"]))
    return {
        "file": name, "lang": lang, "length": n_len, "length_unit": unit,
        "links": n_links, "frontmatter": fm,
        "errors": sum(1 for x in issues if x["level"] == "ERROR"),
        "warnings": sum(1 for x in issues if x["level"] == "WARN"),
        "issues": issues,
    }


def report(res):
    print(f"\n=== {res['file']} ===")
    print(f"语言 {res['lang']}｜正文 {res['length']} {res['length_unit']}｜连接 {res['links']} 条")
    if not res["errors"] and not res["warnings"]:
        for x in res["issues"]:
            print(f"[INFO] {x['rule']} → {x['advice']}")
        print("✅ 未发现机械问题。仍须人工确认：遮住来源重读，看是否读得懂。")
        return
    for x in res["issues"]:
        loc = f"L{x['line']}" if x["line"] else "全文"
        print(f"[{x['level']}] {loc} {x['rule']}" + (f"｜{x['fragment']}" if x["fragment"] else "")
              + f"\n        → {x['advice']}")
    print(f"\n合计 {len(res['issues'])} 条线索（ERROR {res['errors']}，WARN {res['warnings']}）")


DEMOS = [
    ("坏例（中文，应报多条 ERROR/WARN）", """# 关于反馈的笔记

这个观点很有意思。作者认为反馈很重要，但我觉得不止是反馈本身，反馈的频率也很关键。就像上文说的，如果反馈太慢，调整就来不及了。
"""),
    ("好例（中文，应干净；2024/12 不算连接）", """---
status: reviewed
author: human
sources: [[刻意练习-第78页]]
updated: 2026-11-01
---
# 反馈的频率比反馈的质量更重要

很多人讨论反馈时，关注的是反馈是否准确、是否有建设性。但在技能习得中，更关键的因素是反馈的频率。如果反馈太慢——比如 2024/12 交的作业一个月后才收到批改——你在等待期间会反复重复错误的动作，错误会固化成习惯。即时反馈让「尝试—调整」的循环周期尽可能短，让错误在成为习惯之前就被纠正。

- **前提**：[[即时反馈缩短纠错周期]]——本卡机制建立在纠错周期缩短上；写技能习得主题时先用它铺底，再引出频率判断
- **反例**：[[过度反馈抑制自主探索]]——为本卡划出适用边界；讨论反馈频率时作对照段素材，避免绝对化
"""),
    ("坏例（英文，应报 ERROR/WARN）", """# Notes on feedback

This idea is very important. The author argues that feedback matters, and as mentioned above, slow feedback is bad. Moreover, frequency matters too.
"""),
    ("好例（英文，应干净）", """---
status: reviewed
author: human
sources: ["Ericsson 2016, p.78"]
---
# Feedback frequency matters more than feedback quality in skill acquisition

When feedback arrives weeks after an attempt, the learner keeps repeating the faulty movement in the meantime, and the error hardens into habit. Fast feedback shortens the try-adjust loop so mistakes are corrected before they become automatic, which is why frequent rough feedback often beats rare polished feedback.

- Prerequisite: [[Immediate feedback shortens error correction]] — the mechanism this card builds on; lay it out first when writing about skill acquisition.
- Counterexample: [[Too much feedback suppresses exploration]] — bounds the claim; use as a contrast paragraph to avoid absolutizing.
"""),
    ("AI 草稿却标 reviewed（应报 ERROR）", """---
status: reviewed
author: ai
sources: []
---
# 间隔重复利用遗忘曲线安排复习时机

在即将遗忘之前复习，提取难度适中，记忆巩固效果最好；间隔随每次成功提取而拉长，因此同样的复习次数能覆盖更长的保持期。

延伸：[[提取练习强化记忆]]
"""),
]


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=False, description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--lang", choices=["zh", "en", "auto"], default="auto")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("-h", "--help", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    if a.help:
        print(__doc__)
        return 0
    if a.demo:
        results = [check_text(t, n, a.lang) for n, t in DEMOS]
    elif not a.files:
        print(__doc__)
        return 2
    else:
        results = []
        for path in a.files:
            try:
                with open(path, encoding="utf-8") as f:
                    text = f.read()
            except (OSError, UnicodeDecodeError) as e:
                print(f"无法读取 {path}: {e}", file=sys.stderr)
                return 2
            results.append(check_text(text, path, a.lang))
    if a.json:
        print(json.dumps(results if len(results) != 1 else results[0], ensure_ascii=False, indent=2))
    else:
        for r in results:
            report(r)
    if a.demo:
        return 0
    failed = any(r["errors"] or (a.strict and r["warnings"]) for r in results)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
