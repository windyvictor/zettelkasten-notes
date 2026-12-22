# zettelkasten-notes

English | [中文](README.cn.md) · [Research Skillbox](https://github.com/windyvictor/research-skillbox)

A Zettelkasten skill for turning reading, lectures, conversations, and research into reusable notes, connecting them with evidence, and using them to support writing and thinking.

## Why this skill

A note archive can grow for years without producing a single argument. Zettelkasten works when notes are understandable on their own, faithful to their sources, linked for a stated reason, and repeatedly reused in new thinking and writing. This skill treats the vault as a production system rather than a storage collection.

### What you get

- Two-category (fleeting/temporary vs. permanent) or three-category drafts, starting from a 15-minute minimum viable loop (1 temporary note + 1 permanent card + 1 link). **The operational layer (KISME, five-block, Four-Dimension Nine-Link) is the default path**; the comprehension layer (original Luhmann/Ahrens lectures) is loaded only to explain the why, answer "how did the original work", or serve vaults already using it—its numeric quotas are not enforced
- KISME five-role permanent cards (Concept, Insight, Scenario, Method with hub/sub-card split, Essence Quote) with role-specific body blocks and five-block anatomy (3 required + 2 on-demand; role-first titles, source-last references)
- Four-Dimension Nine-Link connections whose 4th field specifies concrete future usage scenarios (writing, training, sharing, communication), plus legacy-link re-judgment rules and a 4-dimension topic-emergence dashboard
- Pragmatic five-type reference citation rules, Flomo-to-Obsidian three-gate triage, and a zero-plugin Obsidian starter workflow
- Clear AI-as-sparring-partner boundary (across chat AI, agent platforms, and skills) with human-review gates
- Sustainable 15-min daily loop, 5-min scenario-driven daily reviews, 20-min weekly light maintenance (fix only 1 bottleneck), and a 3-step production pipeline (`KISME → Four-Dimension Nine-Link → Five-Block check`) with output traceability tables
- Read-only vault audits for broken links, duplicate titles, stale drafts, expired `valid_until` facts, legacy links, role & trust (`L1–L4`) distributions, link-dimension dashboard, and single-use tags, paired with 4 usefulness flywheel metrics (weekly reuse, citation hit rate, stale ratio, hallucination blocks)
- Anti-pollution & AI-engineering guardrails (v3.2.0): prompt-injection boundary (`external_untrusted: true`), `L1–L4` source trust grading, dual-date tracking (`published_at` vs. `captured_at`), separation of excerpt/fact/judgment, 4-level rule-conflict precedence (`P1`–`P4`), dual-track `decisions.md` + `log.md`, `errors.md` mistake-to-rule loop (upgrade after 2 occurrences), `INDEX.md` + `ripgrep` on-demand retrieval, and multi-agent attribution tags

**Workflow:** capture low-friction → judge role & restate with boundary → cite source cleanly → judge link & future use scenario → run 15-min daily / 20-min weekly cadence → read topic signals & assemble outputs with traceability.

## Use it for

- Drafting fleeting/temporary, literature, permanent (KISME + five-block structure), or project notes
- Reviewing whether a card is single-role, self-contained with boundaries, and source-faithful
- Connecting cards with Four-Dimension Nine-Link judgments and concrete future usage scenarios, re-judging legacy links, or resolving conflicts with older claims
- Splitting Flomo capture vs. Obsidian synthesis, starting zero-plugin Obsidian cards, or setting 15-min daily / 20-min weekly maintenance rhythms
- Reading topic signals from link clusters and assembling articles, talks, or papers via the 3-step pipeline + traceability table
- Auditing a vault (read-only) for broken links, duplicates, legacy links, expired `valid_until` facts, trust/role distributions, single-use tags, and draft states
- Hardening AI-assisted vaults against prompt injection, unverified secondary claims, stale dates, rule drift, and context bloat (`INDEX.md` + `ripgrep`, `decisions.md`, `errors.md`)
- Defining AI/agent/skill sparring-partner boundaries and managing AI-generated candidates with human-review gates

Deep reading of a paper belongs to a paper-reading workflow; use this skill when the result needs to become a note.

## Contents

- `SKILL.md`: task routing, write boundaries, and completion rules
- `references/`: note writing, linking, reuse, and AI collaboration
- `assets/`: card, vault-rule, launch-plan, and review-log templates
- `scripts/check_card.py`: single-card review hints
- `scripts/lint_vault.py`: read-only vault audit
- `evals/`: trigger, task, and vault fixtures
- `tests/`: checker regression tests

## Core rule

A note must first remain faithful to its source. AI output stays in draft state until a person checks the claim, source, conditions, and links. An unlinked draft is valid when no real connection exists.

## Quick checks

```bash
python3 scripts/check_card.py card.md
python3 scripts/lint_vault.py /path/to/vault
python3 -m unittest discover -s tests -v
```

The scripts provide mechanical hints. Attribution, context, length, and semantic link quality still require judgment.

## Install

```bash
git clone https://github.com/windyvictor/zettelkasten-notes.git
ln -s "$PWD/zettelkasten-notes" ~/.agents/skills/zettelkasten-notes
```

## License

MIT. Third-party ideas, quotations, and source materials retain their original rights.

