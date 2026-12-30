# zettelkasten-notes

[English](README.md) | 中文 · [Research Skillbox](https://github.com/windyvictor/research-skillbox)

把读到、听到和想到的内容写成能单独读懂的卡片，审过以后用进文章、讲义和论文。

## 能做什么

- **写卡**：概念、观点、案例、方法、金句五种角色，另有定理卡和问题卡
- **连卡**：用九个判断词说明两张卡的关系，并写明以后怎么用
- **体检**：只读检查断链、重复、超期草稿和未经人审就升级的卡
- **产出**：从卡片选题、排提纲、起草，并记下每段用了哪张卡

AI 写的卡一律是草稿。审卡用另一个技能 `zettelkasten-review`，是否认同由你决定。

## 怎么用

```text
把这段摘录写成一张卡，先给我看，不要保存。
给我的笔记库做一次只读体检。
用这几张卡排一个提纲，标出缺证据的地方。
```

## 安装

```bash
git clone https://github.com/windyvictor/zettelkasten-notes.git
ln -s "$PWD/zettelkasten-notes" ~/.agents/skills/zettelkasten-notes
```

其他工具请放进各自的技能目录。库里有自己的规则文件时，以库内规则为准。

## 脚本

需要 Python 3，不需要安装其他包。两个脚本都不修改文件。

```bash
python3 scripts/check_card.py card.md
python3 scripts/lint_vault.py /path/to/cards --review 5
```

脚本检查格式和链接。内容是否正确、连接是否成立，需要读卡判断。

## 文件

- `SKILL.md`：主要流程和权限
- `references/`：写卡、连卡、体检、产出的细则和例子；`01`–`08` 是教程和书的背景资料
- `assets/`：卡片模板和笔记库规则模板
- `scripts/`、`tests/`：检查脚本和测试
- `evals/`：测试案例

## 许可

MIT。第三方观点、引文和原始材料的权利归原作者。
