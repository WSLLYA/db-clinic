# skills — 诊断知识库

结构化的 DBA 诊断知识体系，包含 36 个诊断案例剧本（case-new skills）、用户可扩展的诊断剧本（extend_cases）、4 类领域参考知识（knowledge skills），以及一个 Skill 生成器（skill-generator）。通过语义匹配动态注入 system prompt。

## 目录结构

```
skills/
├── base.py              # Skill、DiagnosticStep、RootCause 数据类
├── registry.py          # SkillRegistry：加载并管理所有 Skill（支持多目录）
├── matcher.py           # SkillMatcher：语义匹配，选出 top-K 相关 Skill
├── simple_matcher.py    # SimpleSkillMatcher：轻量匹配（支持 extend_cases）
├── case/                # 35 个诊断案例 Skill（原始版本）
├── case-new/            # 36 个诊断案例 Skill（GaussDB 增强版本）
├── extend_cases/        # 用户生成的扩展 Skill（通过 skill-generator 创建）
├── knowledge/           # 4 个领域参考知识（每个为独立目录）
└── skill-generator/     # Skill 生成器（将自然语言描述转换为标准 Skill 格式）
    ├── SKILL.md         # 主技能定义
    ├── references/      # 格式规范、示例、GaussDB 参考
    ├── scripts/         # 验证和格式化脚本
    └── assets/          # 模板文件
```

## case-new/ — 诊断案例 Skill（36 个）

每个 case 目录包含一个 `SKILL.md` 文件，使用带 frontmatter 的 Markdown 格式。

### 完整 Skill 列表

| Skill | 诊断场景 |
|-------|---------|
| `slow_query_diagnosis` | GaussDB 慢查询综合诊断 |
| `missing_index_order_query` | 订单/范围查询缺少索引 |
| `missing_index_login` | 登录场景缺少索引 |
| `stale_statistics_wrong_plan` | 统计信息过期导致错误执行计划 |
| `lock_analysis` | 锁竞争分析 |
| `deadlock_lock_order` | 死锁（加锁顺序不一致） |
| `large_transaction_lock` | 大事务导致锁等待 |
| `concurrent_lock_contention` | 并发写入锁争用 |
| `wait_event_analysis` | 等待事件分析 |
| `index_advisor` | 索引设计建议 |
| `index_bloat_vacuum` | 索引膨胀与 VACUUM |
| `complex_join_missing_index` | 复杂 JOIN 缺少索引 |
| `improper_join_order` | JOIN 顺序不当 |
| `correlated_subquery` | 相关子查询性能问题 |
| `nested_views_perf` | 嵌套视图性能 |
| `function_disables_index` | 函数调用导致索引失效 |
| `type_mismatch_index_fail` | 类型不匹配导致索引失效 |
| `like_leading_wildcard` | LIKE 前缀通配符索引失效 |
| `composite_index_order` | 复合索引列顺序问题 |
| `data_skew_plan_deviation` | 数据倾斜导致计划偏差 |
| `slow_sql_nestloop` | NestLoop 导致的慢 SQL |
| `excessive_sorting` | 过多排序操作 |
| `slow_groupby_report` | 慢 GROUP BY / 报表查询 |
| `order_by_random` | ORDER BY RANDOM() 性能 |
| `select_star_wide_table` | SELECT * 宽表问题 |
| `multiple_seq_scans` | 多次全表扫描 |
| `connection_pool_overflow` | 连接池溢出 |
| `small_work_mem` | work_mem 过小 |
| `temp_space_exhausted` | 临时空间耗尽 |
| `default_config_params` | 默认配置参数未调优 |
| `no_partitioning_history` | 历史数据未分区 |
| `bulk_update_no_where` | 大批量 UPDATE 无 WHERE |
| `fk_cascade_slow_delete` | 外键级联慢删除 |
| `frequent_commit_batch` | 频繁小事务提交 |
| `recursive_query_perf` | 递归查询性能 |

### Skill 文件格式（Markdown + Frontmatter）

```markdown
---
id: slow_query_diagnosis
name: "慢查询诊断 - 基于 GaussDB 慢 SQL 视图与执行计划的慢查询根因分析"
category: diagnose
keywords:
  - 慢查询
  - slow query
  - statement_history
triggers:
  - "Seq Scan on"
  - "duration:\\s*\\d+ ms"
symptoms:
  - "用户反馈查询响应时间明显变长"
evidence_required:
  - sql_text
  - explain_plan
---

## 根因

慢查询通常由缺少索引、统计信息陈旧、JOIN 缺少连接键索引等原因引起。

## 诊断步骤

### 步骤 1
**操作**：获取慢查询列表
- 工具：`execute_sql`
- 执行语句：
```sql
SELECT query, elapsed_ms FROM statement_history ORDER BY elapsed_ms DESC LIMIT 20;
```
**现象**：出现执行时间长的查询。
**现象分析**：需进一步获取执行计划。

---
## 恢复手段

### 根因1：缺失索引（概率 75%）
**描述**：WHERE 条件列缺少索引。
**具体命令**：
```sql
CREATE INDEX CONCURRENTLY idx_name ON table(col);
```
```

---

## extend_cases/ — 用户扩展 Skill

用户通过 `skill-generator` 生成的诊断剧本保存于此目录。这些 Skill 与 `case-new/` 使用相同的格式，被 SkillRegistry 和 SkillMatcher 自动加载和匹配。

创建方式：
1. 使用 `skill-generator` Skill 将自然语言描述转换为标准格式
2. 手动在 `skills/extend_cases/` 下创建新目录并编写 `SKILL.md`

验证方式：
```bash
python skills/skill-generator/scripts/validate_skill.py skills/extend_cases/<skill_id> --skill-type case --check-conflict
```

---

## knowledge/ — 领域参考知识（4 个）

| 目录 | 内容 |
|------|------|
| `gaussdb_system_views` | GaussDB 系统视图使用指南（gs_stat_activity 等） |
| `gaussdb_wait_events` | 等待事件类型说明与诊断映射 |
| `gaussdb_slow_sql_inspection` | GaussDB 慢 SQL 诊断工具和视图 |
| `gaussdb_explain_settings` | EXPLAIN 参数和输出解读 |

---

## skill-generator/ — Skill 生成器

将不规范的自然语言描述自动转换为 db-clinic 的 Case 诊断技能或 Knowledge 参考技能格式。

核心流程：
1. **理解意图** — 从描述中提取问题类别、症状、诊断步骤
2. **结构化映射** — 将信息映射到 YAML frontmatter 和 Markdown body 字段
3. **编写 Skill** — 生成完整的 SKILL.md 内容，确保 GaussDB 准确性
4. **验证完善** — 运行 `scripts/validate_skill.py` 验证格式合规性
5. **保存展示** — 保存到 `skills/extend_cases/` 并向用户展示

参考文件：
- `references/skill_format_spec.md` — 格式规范
- `references/skill_examples.md` — 完整示例
- `references/gaussdb_reference.md` — GaussDB 专项知识速查

---

## registry.py — SkillRegistry

启动时自动扫描并加载所有 Skill。支持多目录加载：

```python
# 单目录（向后兼容）
registry = SkillRegistry("skills/case-new")

# 多目录（合并加载）
registry = SkillRegistry(["skills/case-new", "skills/extend_cases"])

skills = registry.all()                  # 获取所有 Skill
skill = registry.get("slow_sql_diagnosis")  # 按 ID 获取
```

---

## matcher.py — SkillMatcher

基于关键词、症状、正则触发器和已有证据类型的综合评分算法：

```
score = 0
+ 2.0 × keyword 命中次数（精确匹配）
+ 1.5 × symptom 词汇重叠（≥2 个词匹配）
+ 3.0 × trigger 正则匹配次数（最高权重）
+ 1.5 × evidence_required 中已收集的证据类型数量
+ 1.0 × category 关键词命中
```

```python
# 包含 extend_cases 的完整匹配
case_reg = SkillRegistry(["skills/case-new", "skills/extend_cases"])
knowledge_reg = KnowledgeSkillRegistry()
extend_reg = SkillRegistry("skills/extend_cases")
matcher = SimpleSkillMatcher(case_reg, knowledge_reg, extend_reg)

matched = matcher.match("我的 SELECT 查询跑了 30 秒", top_k=3)
context = matcher.build_context(matched)
```

---

## 添加新 Skill

### 方式一：使用 Skill 生成器（推荐）

向 Agent 描述你的诊断场景，skill-generator 会自动将描述转换为标准 SKILL.md 格式并保存到 `skills/extend_cases/`。

### 方式二：手动创建

1. 在 `skills/extend_cases/` 下创建新目录：`mkdir skills/extend_cases/<skill_name>`
2. 创建 `SKILL.md`，参考 `skills/case-new/` 中的现有文件填写 frontmatter 和内容
3. 运行验证：`python skills/skill-generator/scripts/validate_skill.py skills/extend_cases/<skill_name> --check-conflict`
4. 重启服务，`SkillRegistry` 自动加载（无需修改代码）
5. 验证：`GET /api/skills` 确认新 Skill 出现

**命名建议**：目录名使用小写加下划线，与 `id` 字段保持一致。