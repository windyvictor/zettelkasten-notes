# CHANGELOG

## 3.2.0 — 2026-12-22

依据：AI 个人知识库工程实践与防污染架构体系（六模块：整体架构、采集去噪与防污染、原子卡拆解、双轨沉淀与错题本、索引与按需检索、输出飞轮与体检指标），在 3.1.0 操作层之上增量补齐 AI 协作防污染与工程底座；保持完全向后兼容，不强制人类极简卡填写新字段。

### 新增
- `references/10-ai-collaboration.md`：新增 §10「防污染、信源信任分级与双日期」（防间接提示注入 `external_untrusted: true`、`L1–L4` 信源分级、`published_at ≠ captured_at` 双日期、`valid_until` 到期复核、原文/事实/判断三不混存、`【实证】/【推断】/【传闻】` 区分）、§11「双轨沉淀、错题本闭环与 4 级冲突裁决」（`log.md` 过程轨 × `decisions.md` 结论轨、`errors.md` 同类满 2 次升硬规则、`P1–P4` 裁决表、记忆四层分工）、§12「按需检索（INDEX + 精确搜）、3 条挂载规则与多 Agent 署名」；§9 新增原子化自检 3 问与 4 项有用性飞轮指标；§4 补充 Obsidian 等双链库优先使用库内原件内链的提示。
- `scripts/check_card.py`：新增可选元数据轻检（`trust` 取值校验与 L3/L4 提示、`external_untrusted: true` 双日期建议提示、`valid_until` 到期/格式检查）；原有门控与规则不变。
- `scripts/lint_vault.py`：新增 `trust_distribution` 指标（仅在卡片标注 `trust` 时统计）与 `expired_valid_until` 只读线索（仅检出已填 `valid_until` 且早于当天的卡）。
- `tests/test_check_card.py`：新增 2 条回归测试（共 22 条），覆盖 `trust`/双日期/`valid_until` 单卡提示与库级 `trust_distribution`/`expired_valid_until`。

### 修改
- `SKILL.md`：升级至 `3.2.0`，在「AI 参与时的规则」与「完成前自检」中纳入防污染与工程底座速查，并更新 References 表。
- `assets/card-templates.md`：§0.5 与 §2 补充可选字段 `published_at`、`captured_at`、`trust`、`external_untrusted`、`valid_until` 及 Obsidian 内链优先说明。
- `assets/vault-rules-template.md`：补充可选 `INDEX.md` / `decisions.md` / `errors.md` 目录位、4 级冲突优先级、防污染与检索流水线、周检 4 项飞轮指标及多 Agent 署名示例。
- `assets/review-log-template.md`：补充 `lint` 模板的有用性飞轮指标行及 `error` 日志类型。
- `README.md`、`README.cn.md`：同步 v3.2.0 防污染与工程底座特性说明。

## 3.1.0 — 2026-12-09

依据：对《卡片盒笔记法：从入门到精通》全课程（序讲/结语 + 第一部 48 篇 + 第二部 24 讲 + 进阶 10 篇）的逐讲对照审核，落实两层体系的分工边界。

### 修改
- `SKILL.md`：新增「两层体系与默认路径」——默认只执行操作层（`references/11`–`13`）；`01`–`08` 降为理解层，仅在解释为什么、问原版做法、或用户库已沿用三分法/编号/文献卡/索引时按本地规则加载，其数字定额（每日张数、≥10–20 张开写、标签/索引阈值、48 天节奏、周/月/季审视）不作为现行标准。任务路由：「坚持不下来」改走 `13` §2.5（结语四条），48 天计划降为用户点名的备选；「收藏整理」类请求先问输出目标；「编号/索引」标明为第一部原版做法。写卡原则 1 增补序讲判据「出现自己的变化（原来…现在…）才算思考发生」；KISME 补第 06 讲「观点卡只承载一件可检验的事」；description「不用于」增补无输出目标的纯收藏整理。
- `references/02-growth-logic.md`、`04-connection-org.md`、`06-system-habits.md`：文首改为理解层定位声明，删除「可直接作为执行规范/照做」表述；04 增补数字定额均为第一部口径的总注。
- `references/05-writing-pipeline.md`：降格为「理解层成稿技术」，「三信号全绿、≥10–20 张才开写」标明为第一部原版门槛，选题与取件以 `13` §5–§6 为唯一现行标准。
- `references/11-advanced-workflow.md`、`13-rhythm-and-output.md`：互相注明两套「15 分钟」的区别（第 02 讲第一次跑通 1/10/4 vs 第 22 讲每天运转 7/5/3）；`13` 新增 §2.5 想放弃时的四条（降标准不投降、整理绑输出、想放弃当迭代信号只改一处、碎片时间只收集）与不承诺边界；§6 回溯表示例注明「同主题链」不承担论证顺序。
- `scripts/check_card.py`：旧六动词关系词（支持/反驳/补充/延伸/应用/类比/矛盾）从「合格关系标注」降级为 INFO「旧版关系词（待重判）」（逐链接行检测，同行已有九链词则不报）；现行关系词收敛为九链 + 更替协议「修正」；中文/英文好例 demo 改写为九链四段格式；「关系未标注」英文提示改为九词表。
- `scripts/lint_vault.py`：`legacy_links` 线索同步扩展至六动词（仅当链接行无九链词/「修正」时计入，避免误伤正文），报告标签改为「旧版链接（待重判：上/横/下或六动词）」。
- 更替协议用词统一：「反驳/修正」「补充/修正」「矛盾」统一为「修正」（推翻/限定）与「反例（划界型，注明未决）」（并存），同步 `04` 协议表、`SKILL.md` 判据速查、`assets/card-templates.md` §6/§8、`evals/evals.json` 断言、`assets/48-day-launch-plan.md` 红线。
- `tests/test_check_card.py`：新增 3 条回归测试（旧六动词报待重判且计为关系未标注、九链四段干净、「修正」不报旧版），共 20 条全部通过；`--demo` 两个好例无机械问题。

## 3.0.0 — 2026-12-09

依据：雷墨「卡片盒笔记法：从入门到精通」第二部·雷墨框架篇全部 24 讲（操作层完整体系），与第一部 48 讲（理解层）形成双层闭环。

### 新增
- `references/13-rhythm-and-output.md`：AI 只能当陪练（对话式 AI / Agent 平台 / skill 同一条边界：形成理解人来做，加工已有理解请陪练，第 21 讲）、每天 15 分钟最小闭环（写 1 卡 7m → 判 1 链 5m → 归 1 档 3m，第 22 讲）、日常四场景 5 分钟回顾（进阶 10，从 `12` 迁移至此统一归拢）、每周 20 分钟轻维护三检查点与“本周只改最卡的一处”底线（第 23 讲）、从连接到选题的三信号与四维九链维度仪表盘（第 18 讲）、三步产出线（KISME 取零件 → 四维九链查关系 → 五块结构验完整）与产出回溯表（第 24 讲）。
- `assets/card-templates.md` 新增 §6.5「产出回溯表」模板；§4 扩充 KISME 五类角色卡完整正文参考板块（概念 3 块、观点 3 块、方法 4 块含主子卡、案例 3 块、金句 3 块）与身份层（硬）/成熟层（软）口径。
- `evals/round5-cases.json`：覆盖两分法与最小三张卡、KISME 角色板块与主子卡、第四段「未来怎么用」与选题维度仪表盘、Flomo/Obsidian 三道判断线与 AI 陪练边界、每天 15 分钟/每周 20 分钟与三步产出线共 5 个案例（未实测）；`evals/trigger_queries.json` 增补 5 条触发查询。

### 修改
- `references/11-advanced-workflow.md`：重构为“操作层总纲与两道前置判断”——新增两类笔记总纲与待办三路分流（第 01 讲）、15 分钟最小可运行三张卡（第 02 讲）、迭代三触发条件与两种伪迭代（第 03 讲）、原子化宽度 vs 板块厚度与“换角色须换内容概括”（第 04 讲）；四维九链（第 14–17 讲）第四段统一升级为具体使用场景「未来怎么用」（写作/培训/沟通/分享/答疑皆可，不再只写必要性）。
- `references/12-advanced-practice.md`：重构为“操作层单卡与工具实操”——新增 KISME 五类角色卡逐类正文板块与避坑（第 05–09 讲）、五块结构三必填两按需（空着不是缺陷，硬填才是，第 10 讲）、角色词前置与来源后置（来源不进标题和普通属性块，第 11 讲）、正文四要点与「和」字拆卡判据（第 12 讲）、参考资料底线细化（第 13 讲）、Flomo 管捕捉 / Obsidian 管沉淀与三道判断线（第 19 讲）及 Obsidian 零插件建卡（第 20 讲）。
- `SKILL.md`：升级至 `3.0.0`（273 行，渐进披露保持精炼），同步两分法、15 分钟最小三张卡、迭代三条件、KISME 五类板块、四维九链第四段「未来怎么用」、三必填两按需与来源后置、Flomo/Obsidian 三道判断线、AI 陪练一条边界、每天 15 分钟 / 每周 20 分钟、选题三信号与维度仪表盘、三步产出线与回溯表。
- `references/03-card-writing.md`、`04-connection-org.md`、`05-writing-pipeline.md`、`10-ai-collaboration.md`：补全指向 `11`/`12`/`13` 的交叉索引。
- `assets/vault-rules-template.md`：同步来源后置、三必填两按需、第四段「未来怎么用」、迭代三条件、Flomo/Obsidian 分流三线与每天 15 分钟 / 每周 20 分钟只改一处节奏。
- `scripts/check_card.py`：新增「标题混入来源信息」WARN（第 11 讲角色词前置/来源后置）与「链接理由偏向必要性」INFO 提示（第 14 讲第四段具体使用场景）。
- `scripts/lint_vault.py`：新增四维九链维度仪表盘统计（`link_dimensions`，第 18 讲）与单次出现标签统计（`single_use_tags`，第 23 讲每周维护参考），只读输出不膨胀 `issue_count`。
- `tests/test_check_card.py`：新增 3 条回归测试（共 17 条）。
- `README.md`、`README.cn.md`：同步双层架构、KISME 五类板块、第四段「未来怎么用」、Flomo/Obsidian 分工、AI 陪练边界、每天 15 分钟 / 每周 20 分钟节奏与三步产出线。

## 2.3.0 — 2026-12-07

依据：雷墨「卡片盒笔记法：入门到精通48讲」进阶 01–10 全部十篇。

### 新增
- `references/12-advanced-practice.md`：五类参考资料写法（进阶 05：传统文献含转引、数据与外部材料、AI 查询与定位原文边界、人际口头、原创含启发来源；够用就好与「来源待补」）、雷墨版卡片五块结构（进阶 06：标题→卡片属性→正文→相关卡片→参考资料及职责边界）、Obsidian 零插件建卡实战演练（进阶 07：新建/打字/`[[` 三基础功能、五块映射、写完正文再补属性与 `/` 层级标签）、日常场景化回顾（进阶 10：卡片盒回顾 ≠ Anki、日常生长 + 定期维护双轨、四触发场景、七微观操作与四误区）。
- `references/11-advanced-workflow.md` §3 补齐进阶 08–09：四维九链“一次判定、长期零回忆成本”时间账与三条加固规则（规则六：旧版「向上看/横向看/向下看」默认未判定；规则七：重判即重建不留中间层；规则八：不许「先留着以后再说」）；新增「概念卡：费曼学习法」单卡九链完整对照示例、因果（机制内部）vs 前提（外部依赖）及划界型反例辨析、以及“词表是选项池不是 checklist / 学判定路径不是抄字数”两类误读警示。
- `assets/card-templates.md` 新增 §3.5 五块结构模板（雷墨版 / Obsidian 实操格式）与五类参考资料速查表；§0.5 区分人类手写极简属性集（`tags`/`date`）与 AI/治理必填字段（`status`/`author`/`sources`）。
- `evals/round4-cases.json`：五类参考资料与转引/AI 边界、五块结构与 Obsidian 零插件建卡、旧版链接遇到时重判即重建、卡片盒日常回顾 vs Anki、四维九链选项池与因果/前提辨析共 5 个案例（未实测）；`evals/trigger_queries.json` 增补 4 条触发查询。

### 修改
- `SKILL.md`：升级至 `2.3.0`；补齐四维九链规则六–八、卡片五块结构与五类参考资料、日常场景化回顾三块核心规则；更新方法地图、任务路由、判据速查、常见坑、References 表、完成前自检与本轮维护验收。
- `references/03-card-writing.md`、`04-connection-org.md`、`09-community-practices.md`：补全指向 `11-advanced-workflow.md`（进阶 08）与 `12-advanced-practice.md`（进阶 05–07、10）的交叉说明。
- `assets/vault-rules-template.md`：增补极简属性集、五块结构、五类参考资料、旧链接遇到时重判即重建、日常四场景回顾 + 定期审视双轨条目。
- `scripts/check_card.py`：新增多角色混写标题检查（`概念+观点卡`等报 WARN）、兼容人类极简属性头（`tags`/`date` + 正文「参考资料/来源」块不再误报缺 sources，AI/外部卡与显式 `sources: []` 仍严格检查）、新增 `来源待补` 与旧版「向上看/横向看/向下看」链接的 INFO 提示。
- `scripts/lint_vault.py`：扩展角色前缀识别（增 `人物卡/结构卡/索引卡`）、新增 `role_distribution` 指标与 `legacy_links`（旧版分类链接待重判）线索、支持 frontmatter `date` 字段与极简属性头识别。
- `tests/test_check_card.py`：新增 4 条回归测试（覆盖多角色标题、Obsidian 五块结构极简卡、`来源待补` 与旧版链接提示、`lint_vault.py` 角色分布/`date`/旧版链接检测）。
- `README.md`、`README.cn.md`：同步五块结构、五类参考资料、四维九链、KISME 角色、Obsidian 零插件起步与日常场景化回顾说明。

## 2.2.0 — 2026-11-10（草案，待人审）

依据：雷墨「卡片盒笔记法：入门到精通48讲」进阶 01–04；Brucky《The Second Brain Guide》（X，2026-10-22）；Jackywine《Grok Bot + Obsidian 打造你的全自动可进化第二大脑》（X，2026-11-06）。

### 新增
- `references/11-advanced-workflow.md`：五环节工作流（进阶 01）、迭代思维（进阶 02）、四维九链关系判断法（进阶 03）、KISME 卡片角色分类法（进阶 04）。
- SKILL.md 新增「五环节工作流程」「写卡先判角色（KISME）」「链接先判关系（四维九链）」「改格式从下一张开始」四节；核心思想加“两道前置判断”。
- AI 规则：自检不等于核验（脚本管机械项，人或新上下文管判断项）；收件箱跳过私人情绪内容；增量处理与来源改动后的过期提示；不为指标造空壳卡。
- `references/10-ai-collaboration.md` §9 编译与增量处理；§5 补“谁来核”。
- `evals/round3-cases.json`：链接理由、角色拆卡、新格式与旧卡、收件箱隐私与断链 4 个案例（未实测）。

### 修改
- `assets/card-templates.md`：默认排版改为加粗小标签、列表项间空行、末尾 `#` 标签行（无「标签：」前缀）；永久卡连接改用九链写法；§4 六型改为 KISME 角色表（行动卡降为扩展）。
- `references/04-connection-org.md`、`09-community-practices.md`：文件头加“现行标准见 11”的说明，旧写法保留作历史对照。
- `assets/vault-rules-template.md`：加卡片角色、链接写法、格式变更、隐私、编译清单条目。
- `scripts/check_card.py`：关系词识别加入九链判断词，旧关系词继续兼容；提示文字更新。`tests/` 增 2 条测试。

## 2026-11-02

- 删除 `references/02-growth-logic.md` 中个人绝对路径行（`来源目录：/Volumes/Mac mini/...`）；用户确认直接删除，不改写成通用说明。

## 2.1.0 — 2026-11-01

依据：karpathy/autoresearch、agentskills.io 规范与最佳实践、Karpathy「LLM Wiki」、Matuschak 常青笔记、zettelkasten.de（Sascha Fast）、Bob Doto《A System for Writing》、Maggie Appleton 成长阶段，以及得到大脑与 IMA 中的知识管理笔记。

### 新增
- **AI 协作协议**（P1-1）：SKILL.md 新增「AI 参与时的规则」；新增 `references/10-ai-collaboration.md`（人机分工、草稿门控、来源锚定、非对称核查、日志、维护会话固定预算、反模式）。
- **卡片状态与来源元数据**（P1-2）：`assets/card-templates.md` 新增 §0.5 YAML 头（status / author / sources / updated / superseded_by）；文献卡、永久卡模板加 YAML 头；SKILL.md 判据表加「卡片成熟度」。
- **本地规则优先 + 默认自治边界**（P1-3）：SKILL.md 新增「先读本地规则」；新增 `assets/vault-rules-template.md`（通用规则文件模板，不绑定路径）。
- **矛盾与更替协议**（P2-1）：`references/04-connection-org.md` 末尾新增「当新证据推翻旧卡」；模板新增 §8 修正卡；SKILL.md 路由与判据各加一行。
- **输出回填**（P2-2）：`references/05-writing-pipeline.md` 末尾新增「输出回填」，把结项回填推广到问答、AI 对话与调研；SKILL.md 路由加一行。
- **体检循环**（P2-3）：`references/09-community-practices.md` 的体检清单改为「系统体检循环」（固定预算 + 5 项指标 + 规则改动按实验留/撤 + 古德哈特提醒）；新增 `assets/review-log-template.md`。
- **库级只读体检脚本**（P2-4）：新增 `scripts/lint_vault.py`（孤岛、断链、近似重名、超期草稿、缺来源、AI 卡未审升级、更替缺指向；`--json`、`--stale-days`、`--exclude`、`--fail-on-issues`）。
- **评测**（P2-5）：新增 `evals/`（20 条触发查询、5 个任务评测、10 张样例卡）。
- **外部导入契约**（P3-2）：`references/10-ai-collaboration.md` §4 与模板 §9：外部导入只进收件箱、一律 draft、必须带 sources；文献卡可选 citekey / doi。

### 修改
- **check_card.py**（P1-4）：新增英文规则组与 `--lang zh|en|auto`；卢曼编号识别改为"数字/数字+字母"（如 21/3d5a），`2024/12`、`3/4` 等日期和分数不再误判为连接；支持 `[[双链|别名]]` 与 `.md` 相对链接；新增 YAML 头检查（缺 status/author/sources 报 WARN；author 为 ai/external 但非 draft 报 ERROR；superseded 缺 superseded_by 报 WARN）；新增 `--json`、`-h/--help`；删除未生效的规则。
  - **行为变化**：有 ERROR 时默认退出码为 1（旧版需 `--strict`）；`--strict` 现在表示 WARN 也算不通过；参数错误或文件不可读退出码 2。
  - YAML 头不再被误判为"缺少标题"。
- **SKILL.md**（P1-5、P2-5、P2-6）：
  - frontmatter 合规：`version`、`summary`、`agent_created` 移入 `metadata`；通过 `agentskills validate`。
  - description 改写：覆盖 AI 协助与知识库体检场景，写明"适用于任何学科"与"不用于"边界。
  - 「系统全图（五阶段）」更正为「六阶段」。
  - 立题门槛统一为"≥10–20 张且彼此有论证关系（经验值）"（同步 04 与模板 §5）。
  - 卢曼数据注明口径（58 本为阿伦斯书中数字，其他来源统计不一）；01 引用注意同步。
  - 新增「常见坑（Gotchas）」；References 表改为「何时读」。
- **大型 reference 渐进披露**（P2-6）：02、04、05、06 文件头新增「本文件目录（按需跳读）」与"何时读哪节"。

### 未采纳
- P3-1 可选主动回忆模块：按用户决定暂不实现。

## 2.0.0
- 48 篇教程主轴 + 阿伦斯原著 + 伴生方法 + 社区实践（09）；check_card.py 初版。
