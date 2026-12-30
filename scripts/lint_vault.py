#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""卡片库只读体检（库级 lint）。只读不写：不修改、不移动、不删除任何文件。

检查项：
    orphans            孤岛卡：既无出链也无入链
    broken_links       断链：[[目标]] 找不到对应卡片（按文件名、标题、id、路径匹配；带路径的目标还会到上级目录找原件，如 [[raw/…]]）
    near_duplicates    近似重名：标题规范化后相同或高度相似
    stale_drafts       超期草稿：status: draft 且超过 --stale-days 天未更新
    missing_sources    有 YAML 头但 sources 为空（人类极简属性头且正文有参考资料块除外）
    unreviewed_ai      author 为 ai/external 却不是 draft（未经人审就升级）
    superseded_issues  status: superseded 但缺 superseded_by，或指向不存在的卡
    legacy_links       旧版链接（向上看/横向看/向下看，或六动词：支持/反驳/补充/延伸/应用/类比/矛盾）：视为待重判线索
    expired_valid_until 已过 valid_until 的时效卡（v3.2.0，仅检查填了该字段的卡）
另给出指标：卡片总数、各 status 数量、KISME 角色分布、信源信任分布（L1–L4，填了才计）、四维九链维度分布（选题仪表盘）、单次出现标签（每周维护参考）、平均每卡连接数、孤岛比例、无 YAML 头卡数。

用法：
    python3 lint_vault.py <卡片目录> [选项]

选项：
    --json              输出 JSON
    --stale-days N      草稿超期天数（默认 30）
    --exclude GLOB      排除匹配的相对路径，可重复（如 --exclude 'raw/*' --exclude 'templates/*'）
    --review N          另列最值得先审的 N 张草稿（按被其他卡引用的次数排序；不含文献卡）
    --similarity R      近似重名阈值 0–1（默认 0.9；卡片数 >3000 时只做精确规范化比对）
    --fail-on-issues    发现任何问题时退出码为 1（默认总是 0，体检只出报告）
    -h, --help          显示本说明

退出码：
    0  体检完成（未加 --fail-on-issues 时，无论是否有问题）
    1  加了 --fail-on-issues 且发现问题
    2  参数错误或目录不存在
"""

import argparse
import datetime as dt
import difflib
import fnmatch
import json
import os
import re
import sys

WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
MDLINK = re.compile(r"\]\(([^)\s]+\.md)\)")
PREFIX = re.compile(r"^(文献|闪念|结构|索引|项目|概念卡|观点卡|方法卡|行动卡|案例卡|金句卡|人物卡|结构卡|索引卡)\s*[｜|:：]\s*")
ROLE_PREFIX = re.compile(r"^(概念卡|观点卡|案例卡|方法卡|金句卡|人物卡|行动卡|结构卡|索引卡)\s*[｜|:：]")
LEGACY_LINK_RE = re.compile(r"向上看|横向看|向下看")
# 旧版关系词；仅在含链接且本行无九链词/「修正」时计入，避免误伤正文
LEGACY_VERB_RE = re.compile(r"支持|反驳|补充|延伸|应用|类比|矛盾")
DIM_PATTERNS = [
    ("逻辑", re.compile(r"(?:^|[\s\-*•【\[：:])(证据|反例|前提|因果)(?:[\s\*：:+\-—])")),
    ("层级", re.compile(r"(?:^|[\s\-*•【\[：:])(上位|下位|同层)(?:[\s\*：:+\-—])")),
    ("结构", re.compile(r"(?:^|[\s\-*•【\[：:])(映射)(?:[\s\*：:+\-—])")),
    ("主题", re.compile(r"(?:^|[\s\-*•【\[：:])(同主题)(?:[\s\*：:+\-—])")),
]
INLINE_TAG_RE = re.compile(r"(?<!\S)#([^\s#\[\](),，。；;]+)")
REF_HEAD_RE = re.compile(r"^(?:#{1,6}\s*|\*{2}\s*)?(?:参考资料|来源)(?:\s*\*{2})?\s*([:：]\s*(.+))?$")


def parse_frontmatter(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    fm = {}
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            return fm, "\n".join(lines[i + 1:])
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*$", line)
        if m:
            fm[m.group(1)] = re.sub(r"\s+#.*$", "", m.group(2)).strip()
        elif line.startswith((" ", "\t", "-")) and fm:
            last = list(fm)[-1]
            fm[last] = (fm[last] + " " + line.strip()).strip()
    return None, text


def empty(v):
    return v is None or v.strip() in ("", "[]", "''", '""', "~", "null")


def has_body_sources(body):
    lines = body.split("\n")
    for idx, raw in enumerate(lines):
        m = REF_HEAD_RE.match(raw.strip())
        if not m:
            continue
        if m.group(2) and m.group(2).strip():
            return True
        for nxt in lines[idx + 1:]:
            ns = nxt.strip()
            if not ns:
                continue
            if ns == "---" or ns.startswith("#"):
                break
            return True
    return False


def detect_role(title, stem, fm):
    for s in (title, stem):
        m = ROLE_PREFIX.match(s.strip())
        if m:
            return m.group(1)
    if fm and not empty(fm.get("kind")):
        k = fm["kind"].strip().strip("\"'")
        return k if k.endswith("卡") else f"{k}卡"
    return None


def norm(s):
    s = PREFIX.sub("", s.strip())
    s = s.lower()
    return re.sub(r"[\s\W_]+", "", s)


def parse_date(s):
    if not s:
        return None
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def extract_tags(fm, body):
    tags = set()
    if fm and not empty(fm.get("tags")):
        raw = fm["tags"].strip()
        raw = re.sub(r"^\[|\]$", "", raw)
        for tok in re.split(r"[\s,，]+", raw):
            t = tok.strip(" -\"'#")
            if t:
                tags.add(t)
    for line in body.split("\n"):
        if line.lstrip().startswith("# ") or line.lstrip().startswith("##"):
            continue
        for m in INLINE_TAG_RE.findall(line):
            t = m.strip()
            if t and not t.isdigit():
                tags.add(t)
    return tags


def load(root, excludes):
    cards = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fn in filenames:
            if not fn.endswith(".md") or fn.startswith("._") or fn.startswith("."):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            if any(fnmatch.fnmatch(rel, g) for g in excludes):
                continue
            try:
                with open(full, encoding="utf-8") as f:
                    text = f.read()
            except (OSError, UnicodeDecodeError):
                continue
            fm, body = parse_frontmatter(text)
            title = None
            for line in body.split("\n"):
                if line.startswith("# "):
                    title = line[2:].strip()
                    break
            stem = os.path.splitext(fn)[0]
            links = [m.strip() for m in WIKILINK.findall(text)]
            links += [os.path.splitext(os.path.basename(m))[0] for m in MDLINK.findall(text)]
            legacy = []
            dim_hits = {"逻辑": 0, "层级": 0, "结构": 0, "主题": 0}
            for ln_no, line in enumerate(body.split("\n"), 1):
                if WIKILINK.search(line) or MDLINK.search(line):
                    has_dim = any(pat.search(line) for _, pat in DIM_PATTERNS)
                    if LEGACY_LINK_RE.search(line) or (
                        LEGACY_VERB_RE.search(line) and not has_dim and "修正" not in line
                    ):
                        legacy.append({"card": rel, "line": ln_no, "text": line.strip()[:60]})
                    for dim, pat in DIM_PATTERNS:
                        if pat.search(line):
                            dim_hits[dim] += 1
                            break
            cards.append({
                "path": rel, "stem": stem, "title": title or stem, "fm": fm,
                "links": links, "mtime": dt.date.fromtimestamp(os.path.getmtime(full)),
                "body_has_src": has_body_sources(body),
                "role": detect_role(title or "", stem, fm),
                "legacy_links": legacy,
                "dim_hits": dim_hits,
                "tags": extract_tags(fm, body),
            })
    return cards


def file_near(root, target):
    """带路径的双链可能指向卡片目录之外的原件：从体检目录起向上找三级。"""
    base = os.path.abspath(root)
    for _ in range(4):
        path = os.path.join(base, target)
        if os.path.isfile(path) or os.path.isfile(path + ".md"):
            return True
        parent = os.path.dirname(base)
        if parent == base:
            break
        base = parent
    return False


def lint(root, stale_days=30, excludes=(), similarity=0.9, today=None, review=0):
    today = today or dt.date.today()
    cards = load(root, excludes)
    index = {}
    for i, c in enumerate(cards):
        keys = {norm(c["stem"]), norm(c["title"])}
        if c["fm"] and c["fm"].get("id"):
            keys.add(norm(c["fm"]["id"]))
        for k in keys:
            if k:
                index.setdefault(k, set()).add(i)

    paths = {}
    for i, c in enumerate(cards):
        parts = os.path.splitext(c["path"])[0].split(os.sep)
        for k in range(len(parts) - 1):  # 「目录/文件名」的各种后缀，与 Obsidian 的路径链接一致
            paths.setdefault("/".join(parts[k:]), set()).add(i)

    def resolve(target):
        return index.get(norm(target), set()) or paths.get(target, set())

    inbound = [set() for _ in cards]
    outbound = [set() for _ in cards]
    broken = []
    for i, c in enumerate(cards):
        for t in c["links"]:
            t = t.replace('\\"', '"')
            hits = resolve(t) - {i}
            if not resolve(t) and not ("/" in t and file_near(root, t)):
                broken.append({"card": c["path"], "target": t})
            for j in hits:
                outbound[i].add(j)
                inbound[j].add(i)

    orphans = [c["path"] for i, c in enumerate(cards) if not inbound[i] and not outbound[i]]

    dups = []
    groups = {}
    for c in cards:
        groups.setdefault(norm(c["title"]), []).append(c["path"])
    for k, paths in groups.items():
        if k and len(paths) > 1:
            dups.append({"titles": [next(x["title"] for x in cards if x["path"] == p) for p in paths],
                         "cards": paths, "similarity": 1.0})
    if len(cards) <= 3000:
        normed = [(norm(c["title"]), c) for c in cards]
        for a in range(len(normed)):
            for b in range(a + 1, len(normed)):
                na, ca = normed[a]
                nb, cb = normed[b]
                if not na or not nb or na == nb:
                    continue
                r = difflib.SequenceMatcher(None, na, nb).ratio()
                if r >= similarity:
                    dups.append({"titles": [ca["title"], cb["title"]],
                                 "cards": [ca["path"], cb["path"]], "similarity": round(r, 2)})

    stale, missing_src, unreviewed_ai, superseded, legacy_links, expired_vu = [], [], [], [], [], []
    status_count = {}
    role_count = {}
    trust_count = {}
    dim_totals = {"逻辑": 0, "层级": 0, "结构": 0, "主题": 0}
    tag_card_count = {}
    no_fm = 0
    for c in cards:
        if c["role"]:
            role_count[c["role"]] = role_count.get(c["role"], 0) + 1
        for dim, cnt in c["dim_hits"].items():
            dim_totals[dim] += cnt
        for t in c["tags"]:
            tag_card_count[t] = tag_card_count.get(t, 0) + 1
        legacy_links.extend(c["legacy_links"])
        fm = c["fm"]
        if fm is None:
            no_fm += 1
            status_count["(无 YAML 头)"] = status_count.get("(无 YAML 头)", 0) + 1
            continue
        trust_val = fm.get("trust", "").strip().strip("\"'").upper()
        if trust_val in ("L1", "L2", "L3", "L4"):
            trust_count[trust_val] = trust_count.get(trust_val, 0) + 1
        vu = parse_date(fm.get("valid_until"))
        if vu and vu < today:
            expired_vu.append({"card": c["path"], "valid_until": vu.isoformat(), "days": (today - vu).days})
        minimal_obs = (
            "status" not in fm and "author" not in fm and "sources" not in fm
            and ("tags" in fm or "date" in fm)
        )
        if minimal_obs:
            status_count["(极简属性头)"] = status_count.get("(极简属性头)", 0) + 1
            continue
        st = fm.get("status", "").lower() or "(缺 status)"
        status_count[st] = status_count.get(st, 0) + 1
        author = fm.get("author", "").lower()
        if empty(fm.get("sources")):
            if author in ("ai", "external") or "sources" in fm or not c["body_has_src"]:
                missing_src.append(c["path"])
        if author in ("ai", "external") and st != "draft":
            unreviewed_ai.append({"card": c["path"], "author": author, "status": st})
        if st == "draft":
            d = (parse_date(fm.get("updated")) or parse_date(fm.get("imported"))
                 or parse_date(fm.get("created")) or parse_date(fm.get("date")) or c["mtime"])
            age = (today - d).days
            if age > stale_days:
                stale.append({"card": c["path"], "days": age})
        if st == "superseded":
            sb = fm.get("superseded_by")
            if empty(sb):
                superseded.append({"card": c["path"], "problem": "缺 superseded_by"})
            else:
                targets = WIKILINK.findall(sb) or [sb.strip("[]\"' ")]
                if not any(resolve(t) for t in targets):
                    superseded.append({"card": c["path"], "problem": f"superseded_by 指向不存在的卡：{sb}"})

    queue = []
    for i, c in enumerate(cards):
        fm = c["fm"] or {}
        if fm.get("status", "").lower() == "draft" and fm.get("type", "").lower() not in ("literature", "lit") \
                and not re.search(r"(?:^|\s)文献\s*[｜|:：]", c["title"]):
            queue.append({"card": c["path"], "cited": len(inbound[i])})
    queue.sort(key=lambda x: (-x["cited"], x["card"]))

    n = len(cards)
    edges = sum(len(o) for o in outbound)
    single_use_tags = sorted(t for t, cnt in tag_card_count.items() if cnt == 1)
    metrics = {
        "cards": n,
        "status": status_count,
        "role_distribution": role_count,
        "trust_distribution": trust_count,
        "link_dimensions": {k: v for k, v in dim_totals.items() if v > 0},
        "single_use_tags": single_use_tags,
        "no_frontmatter": no_fm,
        "avg_links_per_card": round(2 * edges / n, 2) if n else 0,
        "orphan_ratio": round(len(orphans) / n, 3) if n else 0,
    }
    findings = {
        "orphans": orphans, "broken_links": broken, "near_duplicates": dups,
        "stale_drafts": stale, "missing_sources": missing_src,
        "unreviewed_ai": unreviewed_ai, "superseded_issues": superseded,
        "legacy_links": legacy_links, "expired_valid_until": expired_vu,
    }
    return {"root": os.path.abspath(root), "date": today.isoformat(),
            "metrics": metrics, "findings": findings,
            "review_queue": queue[:max(review, 0)],
            "issue_count": sum(len(v) for v in findings.values()),
            "note": "只读体检：本脚本不修改任何文件；处理方式由人决定"}


LABELS = {
    "orphans": "孤岛卡（无入链也无出链）",
    "broken_links": "断链",
    "near_duplicates": "近似重名",
    "stale_drafts": "超期草稿",
    "missing_sources": "缺 sources",
    "unreviewed_ai": "AI/外部卡未经人审就升级",
    "superseded_issues": "更替缺指向",
    "legacy_links": "旧版链接（待重判：上/横/下或六动词）",
    "expired_valid_until": "时效过期（已过 valid_until）",
}


def fmt(item):
    if isinstance(item, str):
        return item
    if "valid_until" in item:
        return f"{item['card']}（valid_until: {item['valid_until']}，已过 {item['days']} 天）"
    if "target" in item:
        return f"{item['card']} → [[{item['target']}]]"
    if "titles" in item:
        return " ≈ ".join(item["titles"]) + f"（{item['similarity']}）：" + "，".join(item["cards"])
    if "days" in item:
        return f"{item['card']}（{item['days']} 天）"
    if "author" in item:
        return f"{item['card']}（author: {item['author']}, status: {item['status']}）"
    if "text" in item:
        return f"{item['card']}（正文第 {item['line']} 行）：{item['text']}"
    return f"{item['card']}：{item['problem']}"


def report(res):
    m = res["metrics"]
    print(f"卡片库体检 {res['date']}｜{res['root']}")
    print(f"卡片 {m['cards']}｜平均每卡连接 {m['avg_links_per_card']}｜孤岛比例 {m['orphan_ratio']:.1%}｜无 YAML 头 {m['no_frontmatter']}")
    print("状态分布：" + "，".join(f"{k} {v}" for k, v in sorted(m["status"].items())))
    if m.get("role_distribution"):
        print("角色分布：" + "，".join(f"{k} {v}" for k, v in sorted(m["role_distribution"].items())))
    if m.get("trust_distribution"):
        print("信源等级分布：" + "，".join(f"{k} {v}" for k, v in sorted(m["trust_distribution"].items())))
    if m.get("link_dimensions"):
        print("链接维度（仪表盘）：" + "，".join(f"{k} {v}" for k, v in m["link_dimensions"].items()))
    if m.get("single_use_tags"):
        shown = "、".join(m["single_use_tags"][:12])
        extra = f" 等 {len(m['single_use_tags'])} 个" if len(m["single_use_tags"]) > 12 else ""
        print(f"单次标签（每周维护参考）：{shown}{extra}")
    if res.get("review_queue"):
        print(f"\n[建议先审] {len(res['review_queue'])}")
        for it in res["review_queue"]:
            print(f"  - {it['card']}（被 {it['cited']} 张卡引用）")
    for key, label in LABELS.items():
        items = res["findings"][key]
        print(f"\n[{label}] {len(items)}")
        for it in items[:50]:
            print("  - " + fmt(it))
        if len(items) > 50:
            print(f"  …另有 {len(items) - 50} 条（用 --json 查看全部）")
    print(f"\n合计 {res['issue_count']} 条线索。{res['note']}。")


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("root", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--stale-days", type=int, default=30)
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--review", type=int, default=0)
    ap.add_argument("--similarity", type=float, default=0.9)
    ap.add_argument("--fail-on-issues", action="store_true")
    ap.add_argument("--today", help=argparse.SUPPRESS)
    ap.add_argument("-h", "--help", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    if a.help:
        print(__doc__)
        return 0
    if not a.root or not os.path.isdir(a.root):
        print(__doc__ if not a.root else f"目录不存在：{a.root}", file=sys.stderr)
        return 2
    today = dt.date.fromisoformat(a.today) if a.today else None
    res = lint(a.root, a.stale_days, a.exclude, a.similarity, today, a.review)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        report(res)
    return 1 if (a.fail_on_issues and res["issue_count"]) else 0


if __name__ == "__main__":
    sys.exit(main())
