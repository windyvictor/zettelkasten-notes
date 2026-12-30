"""验证无连接草稿、五块结构与极简属性头、角色与旧版链接检查、以及库级只读体检。"""

import datetime as dt
from pathlib import Path
import runpy
import tempfile
import unittest


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
CHECK = runpy.run_path(str(SCRIPTS_DIR / "check_card.py"))["check_text"]
LINT = runpy.run_path(str(SCRIPTS_DIR / "lint_vault.py"))["lint"]
CARD = '''---
status: draft
author: ai
sources: ["用户提供的课堂记录"]
---
# 延迟反馈可能增加纠错成本

课堂练习如果到期末才收到反馈，学生可能在后续练习中重复同一错误。及时反馈可以提供较早的纠错机会，实际效果还取决于反馈内容与练习安排。下一步检索主题：反馈时机与自主纠错。
'''


class CardTests(unittest.TestCase):
    def test_unlinked_draft_is_not_an_error(self):
        result = CHECK(CARD)
        self.assertEqual((result["links"], result["errors"], result["warnings"]), (0, 0, 0))
        self.assertTrue(any(i["rule"] == "无连接" and i["level"] == "INFO" for i in result["issues"]))

    def test_date_does_not_become_a_link(self):
        result = CHECK(CARD + "\n记录时间为 2024/12，样本比例为 3/4。")
        self.assertEqual(result["links"], 0)

    def test_ai_cannot_be_marked_reviewed_without_human_review(self):
        result = CHECK(CARD.replace("status: draft", "status: reviewed"))
        self.assertTrue(any(i["rule"] == "AI/外部卡未经人审就升级" and i["level"] == "ERROR" for i in result["issues"]))

    def test_missing_source_remains_visible(self):
        result = CHECK(CARD.replace('["用户提供的课堂记录"]', "[]"))
        self.assertTrue(any(i["rule"] == "缺少 sources" for i in result["issues"]))

    def test_resolvable_reference_is_only_a_review_hint(self):
        result = CHECK(CARD + "\n先定义间隔复习为隔开练习时点。这个方法的适用间隔仍需核对材料。")
        self.assertEqual(result["errors"], 0)
        self.assertTrue(any("指示代词" in i["rule"] for i in result["issues"]))

    def test_attribution_does_not_force_removing_the_source(self):
        result = CHECK('# A disputed claim\n\nThe author argues that immediate feedback always improves transfer. This claim needs evidence about the task and timing before it can support a general recommendation.\n', lang="en")
        self.assertEqual(result["errors"], 0)
        hints = [i for i in result["issues"] if i["rule"] == "Source dependence"]
        self.assertEqual(len(hints), 1)
        self.assertEqual(hints[0]["level"], "WARN")

    def test_short_precise_card_is_not_an_error(self):
        result = CHECK('# 有界不蕴含收敛\n\n序列 (-1)^n 有界但不收敛。')
        self.assertEqual(result["errors"], 0)
        self.assertTrue(any(i["rule"] == "内容过短" and i["level"] == "INFO" for i in result["issues"]))

    def test_length_alone_does_not_require_splitting(self):
        # 构造超长正文，只检查长度阈值不再成为拆卡指令。
        result = CHECK('# 推导说明\n\n' + '在给定条件下展开推导。' * 60)
        hints = [i for i in result["issues"] if i["rule"] == "篇幅过长"]
        self.assertEqual(len(hints), 1)
        self.assertEqual(hints[0]["level"], "INFO")
        self.assertEqual(result["errors"], 0)

    def test_nine_link_words_count_as_relation(self):
        result = CHECK(CARD + "\n连接：\n- **前提**：[[间隔复习的定义]]——不先懂定义，本卡悬空；放在本卡之前交代。")
        self.assertEqual(result["links"], 1)
        self.assertFalse(any(i["rule"] == "关系未标注" for i in result["issues"]))

    def test_unlabeled_link_is_hinted(self):
        result = CHECK(CARD + "\n相关卡片：[[间隔复习的定义]]")
        self.assertTrue(any(i["rule"] == "关系未标注" and i["level"] == "INFO" for i in result["issues"]))

    def test_multi_role_title_is_warned(self):
        card = CARD.replace("# 延迟反馈可能增加纠错成本", "# 概念+观点卡：延迟反馈")
        result = CHECK(card)
        self.assertTrue(any(i["rule"] == "标题含多个角色" and i["level"] == "WARN" for i in result["issues"]))

    def test_obsidian_minimal_five_block_card_has_no_warnings(self):
        obs_card = """---
tags:
  - 时间管理/番茄工作法
date: 2026-11-15
---
# 概念卡：番茄工作法

番茄工作法将工作时间划分为 25 分钟的专注时段，每段之后休息 5 分钟，四段后长休息一次，通过固定节奏降低开始任务的心理阻力并维持注意力。

---

**相关笔记**

- **前提**：[[案例卡：教孩子使用番茄工作法]]——教学步骤建立在对概念的理解之上；不先交代概念则案例悬空。

---

**参考资料**

1. 弗朗西斯科·西里洛《番茄工作法图解》，关于 25 分钟专注与休息节奏的章节。
"""
        result = CHECK(obs_card)
        self.assertEqual((result["errors"], result["warnings"], result["links"]), (0, 0, 1))
        self.assertTrue(any(i["rule"] == "极简属性头（tags/date）" and i["level"] == "INFO" for i in result["issues"]))
        self.assertFalse(any(i["rule"] == "未见参考资料或来源" for i in result["issues"]))

    def test_six_verb_relation_words_are_hinted_as_legacy(self):
        card = CARD + "\n支持：[[即时反馈缩短纠错周期]]\n"
        result = CHECK(card)
        self.assertEqual(result["links"], 1)
        self.assertTrue(any(i["rule"] == "旧版关系词（待重判）" and i["level"] == "INFO" for i in result["issues"]))
        self.assertTrue(any(i["rule"] == "关系未标注" for i in result["issues"]))

    def test_nine_word_four_segment_link_stays_clean(self):
        card = CARD + "\n- **前提**：[[即时反馈缩短纠错周期]]——机制建立在纠错周期缩短上；写技能习得主题时先用它铺底。\n"
        result = CHECK(card)
        self.assertEqual(result["links"], 1)
        self.assertFalse(any(i["rule"] in ("旧版关系词（待重判）", "关系未标注", "链接理由偏向必要性") for i in result["issues"]))

    def test_correction_protocol_word_is_not_legacy(self):
        card = CARD + "\n- **修正**：[[反馈越快越好]]——新证据限定了旧主张的适用范围；回顾旧主题时沿此链读最新口径。\n"
        result = CHECK(card)
        self.assertEqual(result["links"], 1)
        self.assertFalse(any(i["rule"] in ("旧版关系词（待重判）", "关系未标注") for i in result["issues"]))

    def test_pending_source_and_legacy_link_are_hinted(self):
        card = CARD + "\n横向看：[[概念卡：生成效应]]\n\n参考资料：来源待补\n"
        result = CHECK(card)
        self.assertTrue(any(i["rule"] == "旧版分类链接（待重判）" and i["level"] == "INFO" for i in result["issues"]))
        self.assertTrue(any(i["rule"] == "来源待补" and i["level"] == "INFO" for i in result["issues"]))

    def test_source_in_title_is_warned(self):
        card = CARD.replace("# 延迟反馈可能增加纠错成本", "# （阿伦斯《卡片笔记写作法》第45页）延迟反馈成本更高")
        result = CHECK(card)
        self.assertTrue(any(i["rule"] == "标题混入来源信息" and i["level"] == "WARN" for i in result["issues"]))

    def test_necessity_only_link_reason_is_hinted_while_usage_scene_is_clean(self):
        necessity_card = CARD + "\n- **前提**：[[概念卡：反馈循环]]——不先懂它，本卡悬空。\n"
        res_nec = CHECK(necessity_card)
        self.assertTrue(any(i["rule"] == "链接理由偏向必要性" and i["level"] == "INFO" for i in res_nec["issues"]))

        scene_card = CARD + "\n- **前提**：[[概念卡：反馈循环]]——机制建立在反馈闭环上；给新人培训讲沟通时先用它铺底。\n"
        res_scene = CHECK(scene_card)
        self.assertFalse(any(i["rule"] == "链接理由偏向必要性" for i in res_scene["issues"]))

    def test_trust_and_dual_date_and_valid_until_hints(self):
        bad_trust = CARD.replace("status: draft", "status: draft\ntrust: L9")
        res_bad = CHECK(bad_trust)
        self.assertTrue(any(i["rule"] == "trust 取值不规范" and i["level"] == "WARN" for i in res_bad["issues"]))

        l4_card = CARD.replace("status: draft", "status: draft\ntrust: L4\nexternal_untrusted: true\nvalid_until: 2020-01-01")
        res_l4 = CHECK(l4_card)
        rules = {i["rule"] for i in res_l4["issues"]}
        self.assertIn("低信任信源（L4）", rules)
        self.assertIn("外部剪藏建议标双日期", rules)
        self.assertIn("卡片已过 valid_until", rules)
        self.assertEqual(res_l4["errors"], 0)

        clean_l1 = CARD.replace("status: draft", "status: draft\ntrust: L1\nexternal_untrusted: true\npublished_at: 2026-12-01\ncaptured_at: 2026-12-22\nvalid_until: 2099-01-01")
        res_clean = CHECK(clean_l1)
        rules_clean = {i["rule"] for i in res_clean["issues"]}
        self.assertNotIn("外部剪藏建议标双日期", rules_clean)
        self.assertNotIn("卡片已过 valid_until", rules_clean)
        self.assertEqual((res_clean["errors"], res_clean["warnings"]), (0, 0))


class VaultLintTests(unittest.TestCase):
    def test_lint_detects_roles_minimal_frontmatter_date_and_legacy_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "概念卡：生成效应.md").write_text(
                "---\ntags:\n  - 认知心理学/记忆\ndate: 2026-11-01\n---\n"
                "# 概念卡：生成效应\n\n自己生成的信息比被动阅读记得更牢。\n\n---\n\n**参考资料**\n\n1. Slamecka & Graf (1978)。\n",
                encoding="utf-8",
            )
            (p / "概念卡：费曼学习法.md").write_text(
                "---\nstatus: draft\nauthor: human\ndate: 2026-10-01\nsources: [\"原创整理\"]\n---\n"
                "# 概念卡：费曼学习法\n\n通过用简单语言向他人讲清楚来检验理解。\n\n横向看：[[概念卡：生成效应]]\n",
                encoding="utf-8",
            )
            res = LINT(tmp, stale_days=30, today=dt.date(2026, 11, 15))
            self.assertEqual(res["metrics"]["cards"], 2)
            self.assertEqual(res["metrics"]["role_distribution"].get("概念卡"), 2)
            self.assertEqual(res["metrics"]["status"].get("(极简属性头)"), 1)
            self.assertEqual(len(res["findings"]["missing_sources"]), 0)
            self.assertEqual(len(res["findings"]["stale_drafts"]), 1)
            self.assertEqual(len(res["findings"]["legacy_links"]), 1)
            self.assertEqual(res["findings"]["legacy_links"][0]["card"], "概念卡：费曼学习法.md")

    def test_lint_reports_link_dimensions_dashboard_and_single_use_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "概念卡：生成效应.md").write_text(
                "---\ntags:\n  - 认知心理学\n  - 仅用一次标签\ndate: 2026-11-01\n---\n"
                "# 概念卡：生成效应\n\n自己生成的信息记得更牢。\n\n---\n\n**参考资料**\n\n1. Slamecka & Graf (1978)。\n",
                encoding="utf-8",
            )
            (p / "方法卡：费曼学习法.md").write_text(
                "---\ntags:\n  - 认知心理学\ndate: 2026-11-02\n---\n"
                "# 方法卡：费曼学习法\n\n用自己的话讲给外行听。\n\n---\n\n**相关卡片**\n\n"
                "- **前提**：[[概念卡：生成效应]]——主动重构机制；培训时先用它铺底。\n"
                "- **下位**：[[方法卡：费曼四步流程]]——操作细化；答疑时下钻步骤。\n\n---\n\n**参考资料**\n\n1. 原创。\n",
                encoding="utf-8",
            )
            res = LINT(tmp, stale_days=30, today=dt.date(2026, 11, 15))
            self.assertEqual(res["metrics"]["link_dimensions"].get("逻辑"), 1)
            self.assertEqual(res["metrics"]["link_dimensions"].get("层级"), 1)
            self.assertIn("仅用一次标签", res["metrics"]["single_use_tags"])
            self.assertNotIn("认知心理学", res["metrics"]["single_use_tags"])

    def test_lint_reports_trust_distribution_and_expired_valid_until(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "文献｜价格表.md").write_text(
                "---\nstatus: draft\nauthor: ai\nsources: [\"https://example.com\"]\ntrust: L1\nvalid_until: 2026-10-01\n---\n"
                "# 文献｜价格表\n\n官方定价记录。\n",
                encoding="utf-8",
            )
            (p / "文献｜转述帖.md").write_text(
                "---\nstatus: draft\nauthor: ai\nsources: [\"raw/post.md\"]\ntrust: L3\nvalid_until: 2026-12-31\n---\n"
                "# 文献｜转述帖\n\n二手摘要。\n",
                encoding="utf-8",
            )
            res = LINT(tmp, stale_days=30, today=dt.date(2026, 11, 15))
            self.assertEqual(res["metrics"]["trust_distribution"], {"L1": 1, "L3": 1})
            self.assertEqual(len(res["findings"]["expired_valid_until"]), 1)
            self.assertEqual(res["findings"]["expired_valid_until"][0]["card"], "文献｜价格表.md")

    def test_length_counts_only_the_main_text(self):
        links = "".join(f"\n- **同主题**：[[卡片{i}]]——" + "两张卡讨论同一件事，讲课时放在一起。" * 5 for i in range(6))
        result = CHECK(CARD + "\n连接：\n" + links + "\n\n来源：[[文献｜课堂记录]]\n\n#教学")
        self.assertFalse(any(i["rule"] == "篇幅过长" for i in result["issues"]))
        self.assertEqual(result["length"], CHECK(CARD)["length"])
        self.assertEqual(result["links"], 7)

    def test_lint_resolves_source_files_outside_the_card_folder(self):
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td)
            (vault / "raw" / "课程").mkdir(parents=True)
            (vault / "raw" / "课程" / "第一讲.md").write_text("原件", encoding="utf-8")
            lit = vault / "wiki" / "cards" / "lit" / "1 文献｜构建"
            lit.mkdir(parents=True)
            head = "---\ntype: {}\nstatus: draft\nauthor: ai\nupdated: 2026-12-01\nsources: [\"[[{}]]\"]\n---\n"
            (lit / "验收分离.md").write_text(head.format("literature", "raw/课程/第一讲") + "# 文献｜构建/验收分离\n", encoding="utf-8")
            zk = vault / "wiki" / "cards" / "zk"
            zk.mkdir()
            (zk / "甲.md").write_text(head.format("permanent", "1 文献｜构建/验收分离") + "# 甲\n\n- **前提**：[[乙]]——说明\n", encoding="utf-8")
            (zk / "乙.md").write_text(head.format("permanent", "raw/课程/不存在") + "# 乙\n", encoding="utf-8")
            res = LINT(str(vault / "wiki" / "cards"), today=dt.date(2026, 12, 2), review=1)
        self.assertEqual([b["target"] for b in res["findings"]["broken_links"]], ["raw/课程/不存在"])
        self.assertEqual(res["review_queue"], [{"card": "zk/乙.md", "cited": 1}])


if __name__ == "__main__":
    unittest.main()
