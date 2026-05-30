---
id: skill_generator
name: "Skill 生成器 - 将自然语言描述转换为 db-clinic Skill 格式"
category: skill_generator
version: "1.0"
author: "运维团队"
description: "将不规范的自然语言描述自动转换为 db-clinic 的 Case 诊断技能或 Knowledge 参考技能格式。当用户描述了数据库故障现象、诊断流程、或领域知识，要求将其转换为标准 Skill 格式时使用此技能。包括信息提取、结构化映射、Markdown 生成、格式验证和保存。适用于'把这个描述转成skill'、'创建诊断剧本'、'生成skill格式'等场景。"

keywords:
  - skill生成
  - skill创建
  - 创建skill
  - 生成skill
  - skill格式
  - 自然语言转换
  - 诊断剧本
  - case skill
  - knowledge skill
  - skill format
  - diagnostic playbook
  - 格式化
  - 结构化
  - extend_cases

triggers:
  - "转换为skill"
  - "生成诊断技能"
  - "创建诊断剧本"
  - "skill格式化"
  - "make a skill"
  - "convert to skill"
  - "skill format"
  - "生成skill"

evidence_required:
  - sql_text
evidence_optional:
  - explain_plan
---

# Skill 生成器

将不规范的自然语言描述自动转换为 db-clinic 标准的 Case 诊断技能或 Knowledge 参考技能格式。

核心流程分为五个阶段：理解 → 提取 → 编写 → 验证 → 保存。你需要判断用户当前处于哪个阶段，然后推进他们完成后续步骤。

---

## 阶段 1：理解意图

从用户的自然语言描述中提取以下关键信息：

### 1.1 判断 Skill 类型

根据描述内容判断应该生成哪种类型：

- **Case Skill**（诊断剧本）：描述了故障现象、排查步骤、根因分析和修复方案
  - 信号词："故障"、"慢查询"、"死锁"、"报错"、"排查"、"诊断"、"修复"、"恢复"
- **Knowledge Skill**（参考知识）：描述了某个领域的知识点、对照关系、配置说明
  - 信号词："对照"、"参考"、"区别"、"差异"、"配置说明"、"用法"

如果用户没有明确指出类型，根据描述内容自动判断并告知用户。

### 1.2 提取核心信息

从描述中提取以下信息（对 Case Skill 更详细，Knowledge Skill 更简单）：

**Case Skill 需提取：**
1. **问题类别**：属于哪个 category（slow_sql, lock_contention, index, resource_exhaustion, dangerous_operation, diagnose, vacuum, wait_events）
2. **症状描述**：用户反馈了什么现象（响应慢、报错、CPU高、锁等待等）
3. **关键触发词**：哪些词汇/模式应该触发此 Skill（中英文双语）
4. **诊断步骤**：用户描述的排查流程（查什么视图、用什么SQL、看什么指标）
5. **根因分析**：可能的根本原因和概率
6. **修复方案**：具体的修复命令（SQL、配置调整）
7. **所需证据**：需要收集什么数据才能诊断（sql_text, explain_plan 等）

**Knowledge Skill 需提取：**
1. **知识类别**：属于哪个 category（system_views, gaussdb_specifics, config, sql_syntax）
2. **核心主题**：知识点覆盖什么内容
3. **关键词**：中英文双语关键词
4. **参考内容**：对照表、SQL 示例、注意事项

### 1.3 识别缺失信息

检查描述是否缺失关键信息：
- Case Skill：如果缺少诊断步骤、根因、修复方案中的任何一项，主动补充（参考 `references/gaussdb_reference.md`）或询问用户
- Knowledge Skill：如果缺少对照内容或示例，主动补充

**补充策略**：当用户提供的信息不完整时，优先参考 `references/gaussdb_reference.md` 中的 GaussDB 专项知识来补充，而不是简单地向用户逐个询问。你应该做一个有知识的助手，而不是一个只会提问的表格填写器。

---

## 阶段 2：结构化映射

将提取的信息映射到 YAML frontmatter 和 Markdown body 的标准字段。

### 2.1 生成 Skill id

规则：
- 使用小写英文字母 + 下划线
- 体现问题的核心特征（如 `slow_sql_no_index_join`, `lock_wait_timeout`）
- 不要与 `skills/case-new/` 和 `skills/extend_cases/` 中的已有 id 冲突
- 避免过于宽泛（如 `database_problem`）

### 2.2 生成 Skill name

规则：
- 中英双语格式：`"中文描述 - 英文补充"`
- 中文部分简洁描述问题场景
- 英文部分补充技术细节
- 示例：`"慢SQL - LIKE '%关键词%' 前导通配符导致全表扫描"`

### 2.3 填充 Frontmatter 字段

对照 `references/skill_format_spec.md` 中的字段定义，逐个填充：

- `description`：一行概述，要具体到场景（不要写"处理慢查询"这种泛泛的话）
- `symptoms`：从描述中提取 3-5 个具体症状，中英双语
- `keywords`：提取 8-12 个关键词，确保中英文都有，包含技术术语
- `triggers`：从描述中提取 2-3 个正则表达式模式（注意语法正确性）
- `evidence_required`：根据诊断步骤确定需要什么证据
- `evidence_optional`：有助于诊断但不必须的证据

### 2.4 GaussDB 准确性检查

在生成 SQL 查询时，必须参考 `references/gaussdb_reference.md`，确保：
- 使用 `dbe_perf.statement` 替代 `pg_stat_statements`
- 使用 `statement_history` 替代 `pg_stat_statements`
- 使用 `EXPLAIN ANALYZE` 或 `EXPLAIN PERFORMANCE`，不用 `EXPLAIN (BUFFERS)`
- 使用 `wait_status` 替代 `wait_event_type`
- `ALTER SYSTEM SET` 对 SIGHUP 参数无需 `pg_reload_conf()`

---

## 阶段 3：编写 Markdown Body

根据 Skill 类型生成对应的 Markdown body 结构。

### 3.1 Case Skill Body 结构

必须包含以下章节（顺序固定）：

1. **`## 根因`**：一段话总结根本原因，解释技术机理。不要写成症状复述，要解释"为什么会这样"。

2. **`## 诊断步骤`**：包含多个 `### 步骤 N` 子章节。每个步骤必须包含：
   - `**操作**：` 或 `**目的**：` — 做什么
   - `- 工具：`execute_sql`` — 使用的工具
   - `- 条件：` — 何时执行
   - `- 执行语句：` — SQL 代码块
   - `**现象**：` — 观察到什么
   - `**现象分析**：` — 初步结论
   - 步骤之间用 `---` 分隔

   诊断步骤的设计原则：
   - 步骤要有逻辑递进：先定位问题 → 再确认原因 → 最后给出修复建议
   - SQL 查询要参数化：使用 `<target_table>`, `<slow_sql>`, `<filter_col>` 等占位符
   - GaussDB 查询优先使用内置视图（`dbe_perf.*`, `statement_history`）

3. **`## 恢复手段`**：包含多个 `### 根因N：标题` 子章节。每个根因必须包含：
   - `**描述**：` — 修复原理说明
   - `**具体命令**：` — SQL 代码块
   - 根因按概率排序（最常见的放前面）
   - 生产环境建索引推荐 `CREATE INDEX CONCURRENTLY`

4. **`## 注意事项`**（可选）：补充说明、权限要求、平台差异

### 3.2 Knowledge Skill Body 结构

自由格式的 Markdown 内容，常见结构：
- 对照表（GaussDB vs PostgreSQL）
- SQL 示例和用法说明
- 配置参数说明
- 注意事项

### 3.3 写作风格要求

- 用中文写描述和说明，技术术语保留英文
- SQL 注释用中文
- 关键词列表中英双语混合
- 参数化占位符使用尖括号（如 `<target_table>`）
- 不要过度使用 MUST/NEVER，而是解释为什么这样做
- 避免过于狭窄的案例描述，确保 Skill 对同类问题有通用性

---

## 阶段 4：验证与完善

生成 SKILL.md 后，必须执行验证步骤：

### 4.1 格式验证

运行验证脚本：

```bash
python <skill-generator-path>/scripts/validate_skill.py <skill-dir> --skill-type <case|knowledge> --check-conflict
```

验证脚本检查：
- YAML frontmatter 语法和必填字段
- id 命名规范
- triggers 正则语法
- Markdown body 章节完整性
- 与已有 skill 的 id 冲突

### 4.2 内容自检

除了格式验证，还要做以下内容自检：

1. **GaussDB 准确性**：所有 SQL 是否兼容 GaussDB（参考 `references/gaussdb_reference.md` 的常见错误清单）
2. **双语覆盖**：keywords 是否包含中英文关键词
3. **步骤完整性**：每个诊断步骤是否都有操作、SQL、现象、现象分析
4. **恢复手段完整性**：每个根因是否都有描述和具体命令
5. **参数化**：SQL 中是否使用了占位符而非硬编码表名
6. **通用性**：Skill 是否对同类问题通用，而非仅适用于特定案例

### 4.3 修正

如果验证发现错误或遗漏，立即修正后重新验证。常见的修正：
- 补充缺失的症状描述
- 修正不合法的 trigger 正则
- 替换 PostgreSQL 特有语法为 GaussDB 兼容语法
- 补充缺失的诊断步骤
- 添加注意事项

---

## 阶段 5：保存与展示

验证通过后，保存生成的 Skill 并向用户展示完整内容。

### 5.1 保存

将生成的 SKILL.md 保存到 `skills/extend_cases/<skill_id>/SKILL.md`：

```bash
python <skill-generator-path>/scripts/format_skill.py --from-json <skill_dict_json> --skill-type <case|knowledge>
```

或者手动创建目录并写入文件：

```bash
mkdir -p skills/extend_cases/<skill_id>
```

然后写入 `SKILL.md` 文件。

### 5.2 展示

向用户展示完整的 SKILL.md 内容，包含：
1. 完整的 YAML frontmatter
2. 完整的 Markdown body
3. 验证结果摘要

格式建议：

```
✅ Skill 已生成并保存到 skills/extend_cases/<skill_id>/SKILL.md

--- SKILL.md 内容 ---
（完整内容）

--- 验证结果 ---
（验证脚本输出）
```

### 5.3 用户审查

邀请用户审查生成的 Skill：
- "请检查生成的 Skill 内容，特别是诊断步骤和恢复手段是否准确反映了您描述的场景"
- "如有需要修改的地方，请告诉我，我会修正后重新生成"

用户确认后，Skill 即可被 SkillRegistry 加载和 SkillMatcher 匹配。

---

## 参考文件

在生成 Skill 时，应参考以下文件获取格式规范和示例：

- `references/skill_format_spec.md` — Case 和 Knowledge 两种 SKILL.md 格式的完整规范（字段定义、类型、枚举值、命名规则、与 registry.py 的兼容性要求）
- `references/skill_examples.md` — 2-3 个完整的示例 Skill，展示不同复杂度的 Case Skill 和 Knowledge Skill
- `references/gaussdb_reference.md` — GaussDB 专项知识速查（与 PostgreSQL 的差异、常用诊断视图 SQL、常见修复命令模板、权限要求、常见错误清单）

当你开始生成一个新 Skill 时，先读取 `references/skill_format_spec.md` 了解格式规范，然后读取 `references/skill_examples.md` 了解内容风格，再读取 `references/gaussdb_reference.md` 确保 SQL 查询的准确性。

---

## 与 skill-creator 的关系

本 Skill 参考了 `skills/skills/skill-creator/` 的设计理念，但做了以下适配：

1. **目标格式不同**：skill-creator 生成的是通用 SKILL.md（name + description frontmatter），本 Skill 生成的是 db-clinic 特有的 YAML frontmatter + Markdown body 格式
2. **领域特定**：本 Skill 专注于数据库诊断领域，SQL 查询必须兼容 GaussDB
3. **简化流程**：省略了 skill-creator 的测试/评估循环（子代理、grader、eval viewer），采用单次生成 + 验证 + 用户审查的模式
4. **保存位置**：生成的 Skill 保存到 `skills/extend_cases/` 而非主 skill 目录，避免影响已有 skill
5. **双类型支持**：同时支持 Case 诊断技能和 Knowledge 参考技能的生成

---

## 典型交互模式

### 用户提供了完整的自然语言描述

```
用户：我们的订单系统在高峰期经常出现查询超时，我查了一下发现是 JOIN 查询在大表上做全表扫描，
      表上有索引但执行计划没走索引。排查步骤是先看 pg_stat_activity 找慢查询，然后 EXPLAIN
      看计划，最后检查索引是否被使用。修复就是加复合索引。
```

→ 直接进入阶段 2（结构化映射），补充 GaussDB 准确性（用 dbe_perf 替代 pg_stat_statements），生成完整 SKILL.md。

### 用户提供了不完整的描述

```
用户：帮我创建一个诊断死锁的 skill
```

→ 进入阶段 1.3（识别缺失信息），主动参考 `references/gaussdb_reference.md` 补充诊断步骤和修复方案，生成 SKILL.md 后邀请用户审查。

### 用户要求修改已生成的 Skill

```
用户：刚才生成的 skill 里诊断步骤不够详细，步骤2应该先看锁等待再看执行计划
```

→ 修改对应的诊断步骤，重新验证，保存更新版本。

### 用户要求生成 Knowledge Skill

```
用户：帮我做一个 GaussDB 和 PostgreSQL 连接池参数对照的 knowledge skill
```

→ 使用 Knowledge Skill 格式，参考 `references/gaussdb_reference.md` 补充对照内容。

---

## 注意事项

- **不要跳过验证阶段**：每个生成的 Skill 都必须经过格式验证和 GaussDB 准确性检查
- **不要硬编码表名**：SQL 中使用参数化占位符（`<target_table>` 等）
- **不要使用 PostgreSQL 特有语法**：确保所有 SQL 兼容 GaussDB
- **不要与已有 Skill 冲突**：检查 id 是否重复
- **不要过度询问**：当信息不完整时优先主动补充，减少用户负担
- **不要只生成 frontmatter**：Markdown body 是 Skill 的核心价值，必须完整编写诊断步骤和恢复手段