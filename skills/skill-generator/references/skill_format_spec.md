# db-clinic Skill 格式规范

本文档定义了 db-clinic 中两种 Skill 类型的完整格式规范：Case 诊断技能和 Knowledge 参考技能。所有 Skill 均以 `SKILL.md` 文件形式存储，采用 YAML frontmatter + Markdown body 的混合格式。

---

## 一、通用结构

每个 Skill 由一个目录组成，目录名与 Skill 的 `id` 字段一致：

```
skills/<category>/<skill_id>/
└── SKILL.md          # 必须存在，YAML frontmatter + Markdown body
```

`SKILL.md` 的通用结构：

```markdown
---
<YAML frontmatter>
---

<Markdown body>
```

frontmatter 以 `---` 开始和结束，内部为标准 YAML 语法。body 为自由格式的 Markdown 内容。

---

## 二、Case 诊断技能格式

Case Skill 是结构化的诊断剧本，用于引导 Agent 逐步排查数据库故障。

### 2.1 YAML Frontmatter 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | string | **是** | Skill 唯一标识，小写+下划线（如 `slow_query_diagnosis`），必须与目录名一致 |
| `name` | string | **是** | 显示名称，中英双语（如 `"慢查询诊断 - 基于 GaussDB 慢 SQL 视图与执行计划的慢查询根因分析"`） |
| `category` | string | **是** | 分类标识，取值见下方枚举 |
| `version` | string | 否 | 版本号，默认 `"1.0"` |
| `author` | string | 否 | 作者，默认 `"运维团队"` |
| `description` | string | **是** | 一行概述，描述 Skill 的诊断场景和核心能力 |
| `symptoms` | list[string] | **是** | 自然语言症状描述列表，用于语义匹配 |
| `keywords` | list[string] | **是** | 触发关键词列表（双语），用于关键词匹配评分 |
| `triggers` | list[string] | **是** | 正则表达式列表，匹配输入文本中的特定模式 |
| `evidence_required` | list[string] | **是** | 必须收集的证据类型列表，取值见下方枚举 |
| `evidence_optional` | list[string] | 否 | 可选收集的证据类型列表 |
| `diagnosis_steps` | list[dict] | 否 | 结构化诊断步骤（可选，如果未提供则从 Markdown body 解析） |
| `root_causes` | list[dict] | 否 | 结构化根因列表（可选，如果未提供则从 Markdown body 解析） |
| `case_examples` | list[dict] | 否 | 历史案例模式 |
| `references` | list[string] | 否 | 外部参考链接 |

### 2.2 Category 枚举

| 值 | 说明 | 典型场景 |
|----|------|---------|
| `slow_sql` | 慢 SQL 查询 | 缺索引、子查询、排序、NestLoop |
| `lock_contention` | 锁竞争 | 死锁、大事务锁、并发锁 |
| `index` | 索引问题 | 索引膨胀、索引设计、复合索引顺序 |
| `resource_exhaustion` | 资源耗尽 | 连接池溢出、临时空间耗尽、work_mem 不足 |
| `dangerous_operation` | 危险操作 | 大批量 UPDATE 无 WHERE |
| `diagnose` | 通用诊断 | 慢查询综合诊断 |
| `vacuum` | VACUUM 问题 | 索引膨胀与清理 |
| `wait_events` | 等待事件 | IO 等待、lwlock 等待 |

### 2.3 Evidence Type 枚举

| 值 | 说明 |
|----|------|
| `sql_text` | SQL 语句文本 |
| `explain_plan` | 执行计划输出 |
| `table_schema` | 表结构定义 |
| `index_info` | 索引信息 |
| `table_stats` | 表统计信息 |
| `lock_info` | 锁信息 |
| `wait_events` | 等待事件数据 |
| `statement_history_output` | 慢 SQL 历史查询输出 |
| `session_info` | 会话信息 |
| `config_params` | 配置参数值 |
| `os_metrics` | 操作系统指标 |

### 2.4 diagnosis_steps 结构（YAML 中可选）

如果 frontmatter 包含 `diagnosis_steps`，优先使用结构化数据；否则从 Markdown body 的 `## 诊断步骤` 部分解析。

每个 step 的字段：

```yaml
diagnosis_steps:
  - step: 1
    action: "查看包含 LIKE 的慢查询"
    tool: "execute_sql"
    condition: "搜索功能响应慢"
    expected_evidence: "sql_text"
    phenomenon: "pg_stat_activity 中出现含 LIKE 的查询持续活跃"
    phenomenon_analysis: "前导通配符 LIKE 查询是全表扫描的常见原因"
```

### 2.5 root_causes 结构（YAML 中可选）

如果 frontmatter 包含 `root_causes`，优先使用结构化数据；否则从 Markdown body 的 `## 恢复手段` 部分解析。

每个 root_cause 的字段：

```yaml
root_causes:
  - id: "root_cause_1"
    description: "缺少合适的索引导致全表扫描"
    probability: 0.75
    indicators:
      - "大表上出现 Seq Scan"
      - "WHERE 条件列无索引"
    recommendations:
      - "创建 B-tree 索引"
    sql_fixes:
      - "CREATE INDEX CONCURRENTLY idx_name ON table(col)"
    config_fixes: []
    recovery_description: "为 WHERE 条件列创建索引"
    recovery_commands:
      - "CREATE INDEX CONCURRENTLY idx_table_col ON schema.table(col)"
```

### 2.6 Markdown Body 结构

Case Skill 的 Markdown body 必须包含以下三个顶级章节（按顺序）：

#### `## 根因`

一段话总结根本原因，解释故障的技术机理。

示例：
```markdown
## 根因

慢查询通常由以下原因引起：表上缺少合适的索引导致全表扫描、统计信息陈旧导致优化器选择次优计划、JOIN 涉及的大表缺少连接键索引、或查询参数类型与列类型不匹配导致索引失效。
```

#### `## 诊断步骤`

包含多个 `### 步骤 N` 子章节，每个步骤包含：

- **目的/操作**：描述要做什么（用 `**目的**：` 或 `**操作**：` 标记）
- - **所需信息**：需要收集什么
- - **信息来源**：从哪里获取
- - **关注点**：需要注意什么
- - 工具：`- 工具：`execute_sql`` 标记使用的工具
- - 条件：`- 条件：`何时执行
- - 执行语句：SQL 代码块（放在 `- 执行语句：` 后的 ```sql 块中）
- **现象**：`**现象**：` 标记执行后观察到的结果
- **现象分析**：`**现象分析**：` 标记对现象的初步结论

步骤之间用 `---` 分隔。

示例：
```markdown
### 步骤 1

**操作**：查看当前活跃慢查询
- 工具：`execute_sql`
- 条件：用户反馈查询响应慢
- 执行语句：

```sql
SELECT pid, state, query_start, now() - query_start AS duration, query
FROM pg_stat_activity
WHERE state = 'active'
ORDER BY duration DESC
LIMIT 10;
```

**现象**：pg_stat_activity 中出现长时间活跃查询。

**现象分析**：需要进一步获取执行计划确认根因。

---
```

#### `## 恢复手段`

包含多个 `### 根因N：标题` 子章节，每个根因包含：

- **描述**：`**描述**：` 标记恢复操作说明
- **具体命令**：`**具体命令**：` 后跟 SQL 代码块

示例：
```markdown
## 恢复手段

### 根因1：缺失索引（最常见）

**描述**：WHERE 条件列上缺少索引，导致全表扫描。

**具体命令**：

```sql
CREATE INDEX CONCURRENTLY idx_table_col ON schema.table(col);
```
```

#### `## 注意事项`（可选）

补充说明、权限要求、平台差异等。

### 2.7 YAML Frontmatter 中的代码块

**重要**：YAML frontmatter 中**不要**包含多行代码块（SQL 等）。所有 SQL 代码应放在 Markdown body 的 fenced code block 中。frontmatter 中的 `sql_fixes`、`recovery_commands` 等字段只放简短的单行命令。

---

## 三、Knowledge 参考技能格式

Knowledge Skill 是轻量级的领域参考知识，用于防止 Agent 在 GaussDB 特定场景下产生幻觉。

### 3.1 YAML Frontmatter 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | string | **是** | Skill 唯一标识，小写+下划线 |
| `name` | string | **是** | 显示名称（中文） |
| `category` | string | **是** | 分类（如 `system_views`, `gaussdb_specifics`, `config`, `sql_syntax`） |
| `description` | string | **是** | 一行概述 |
| `keywords` | list[string] | **是** | 关键词列表（双语） |
| `tags` | list[string] | 否 | 主题标签，用于更宽泛的匹配 |
| `version` | string | 否 | 版本号 |
| `author` | string | 否 | 作者 |

### 3.2 Markdown Body 结构

Knowledge Skill 的 body 是自由格式的 Markdown 内容，无固定的章节结构要求。常见内容包括：

- 对照表（GaussDB vs PostgreSQL）
- SQL 示例和用法说明
- 注意事项和警告
- 配置参数说明

---

## 四、与 registry.py 解析器的兼容性要求

所有生成的 SKILL.md 必须能被 `skills/registry.py` 中的 `_load_skill_from_markdown()` 函数正确解析。关键兼容性要求：

1. **frontmatter 格式**：文件必须以 `---` 开头，frontmatter 结束也用 `---`（后跟换行）
2. **YAML 语法**：frontmatter 必须是合法的 YAML，可被 `yaml.safe_load()` 解析
3. **id 字段**：frontmatter 中必须包含 `id` 字段，否则解析器会跳过该文件
4. **章节标题**：Markdown body 的顶级标题使用 `##`（两个井号），子标题使用 `###`（三个井号）
5. **步骤标题格式**：必须是 `### 步骤 N`（N 为数字），解析器用正则 `###\s+步骤\s+(\d+)` 匹配
6. **恢复手段标题格式**：必须是 `### 根因` 开头，解析器用 `###\s+` 分割
7. **字段提取**：解析器使用 `**标签**：` 格式提取操作、现象、现象分析、描述等字段

---

## 五、命名规范

| 规则 | 说明 | 示例 |
|------|------|------|
| id 格式 | 小写字母+下划线，无连字符 | `slow_query_diagnosis` |
| 目录名 | 与 id 一致 | `skills/extend_cases/slow_query_diagnosis/` |
| name 格式 | 中英双语，`"中文描述 - 英文补充"` | `"慢SQL - LIKE 前导通配符全表扫描"` |
| triggers | 合法正则表达式 | `"Seq Scan on", "duration:\\s*\\d{4,} ms"` |
| keywords | 双语关键词 | `["慢查询", "slow query", "seq scan"]` |

---

## 六、生成质量要求

生成的 Skill 应满足以下质量标准：

1. **GaussDB 准确性**：SQL 查询必须兼容 GaussDB，注意以下差异：
   - 使用 `EXPLAIN ANALYZE` 或 `EXPLAIN PERFORMANCE`，不要用 `EXPLAIN (BUFFERS)`
   - 使用 `statement_history` / `dbe_perf.statement` 替代 `pg_stat_statements`
   - 使用 `wait_status` 替代 `wait_event_type`
   - `ALTER SYSTEM SET` 对 SIGHUP 参数立即生效，无需 `pg_reload_conf()`

2. **双语覆盖**：keywords 和 symptoms 应包含中英文关键词

3. **参数化占位符**：SQL 中使用 `<target_table>`, `<filter_col>`, `<slow_sql>` 等参数化占位符

4. **CONCURRENTLY 注意事项**：生产环境建索引推荐 `CREATE INDEX CONCURRENTLY`，并注明不支持列存表、分区表、临时表

5. **步骤完整性**：每个诊断步骤都应包含操作、工具、SQL、现象、现象分析

6. **恢复手段完整性**：每个根因都应包含描述和具体命令（SQL 代码块）

7. **无重复**：新生成的 Skill id 不应与 `skills/case-new/` 和 `skills/extend_cases/` 中已有 Skill 重复