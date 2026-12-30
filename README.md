# zettelkasten-notes

English | [中文](README.cn.md) · [Research Skillbox](https://github.com/windyvictor/research-skillbox)

Turn what you read, hear, and think into cards that stand on their own. Review them, then use them in articles, lectures, and papers.

## What it does

- **Write**: concept, claim, case, method, and quote cards, plus theorem and question cards
- **Link**: name the relation between two cards and say how you will use it
- **Check**: find broken links, duplicates, stale drafts, and unreviewed AI cards marked as reviewed, without changing files
- **Produce**: find a topic, order the cards, draft the text, and record which card supports each paragraph

Every card written by AI starts as a draft. To review drafts, use the separate `zettelkasten-review` skill. You decide whether to accept a card.

The skill instructions are written in Chinese. The card checker supports Chinese and English cards.

## Try it

```text
Turn this excerpt into a card. Show it to me first and do not save it.
Run a read-only check on my notes.
Build an outline from these cards and mark missing evidence.
```

## Install

```bash
git clone https://github.com/windyvictor/zettelkasten-notes.git
ln -s "$PWD/zettelkasten-notes" ~/.agents/skills/zettelkasten-notes
```

For other tools, place the folder in their skills directory. If your vault has its own rules, those rules come first.

## Scripts

Both scripts need only Python 3 and never modify files.

```bash
python3 scripts/check_card.py card.md
python3 scripts/lint_vault.py /path/to/cards --review 5
```

They check format and links. You still need to read the cards to judge whether the content and relations are right.

## Files

- `SKILL.md`: main workflow and permissions
- `references/`: details and examples for writing, linking, checking, and producing; `01`–`08` are background notes from a course and four books
- `assets/`: card and vault-rule templates
- `scripts/`, `tests/`: checkers and tests
- `evals/`: test cases

## License

MIT. Third-party ideas, quotations, and source materials remain with their authors.
