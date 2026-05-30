# Skill 示例参考

本文件包含完整的 Case Skill 和 Knowledge Skill 示例，供生成新 Skill 时参考格式和内容风格。

---

## 示例 1：简单 Case Skill — `like_leading_wildcard`

```markdown
---
id: like_leading_wildcard
name: "慢SQL - LIKE '%关键词%' 前导通配符导致全表扫描"
category: slow_sql
version: "1.0"
author: "运维团队"
description: "商品搜索使用 LIKE '%keyword%' 前导通配符，B-tree 索引完全失效，大表全表扫描导致搜索超时"

symptoms:
  - "商品搜索响应时间超过5秒"
  - "执行计划显示 Seq Scan，查询中含 LIKE '%...%'"
  - "搜索高峰期 CPU 使用率 90% 以上"
  - "商品数量增加后搜索性能持续劣化"

keywords:
  - like
  - 前导通配符
  - leading wildcard
  - 全文搜索
  - full text search
  - tsvector
  - gin index
  - 模糊匹配
  - 全表扫描

triggers:
  - "Seq Scan on products"
  - "Filter:.*LIKE"
  - "duration:\\s*\\d{4,} ms"

evidence_required:
  - sql_text
  - explain_plan
evidence_optional:
  - index_info
  - table_stats

---

## 根因

`LIKE '%关键词%'` 以通配符 `%` 开头，PostgreSQL 的 B-tree 索引是有序前缀索引，无法在前缀未知的情况下定位入口点，因此完全跳过索引进行全表行级字符串匹配。

## 诊断步骤

### 步骤 1

**操作**：查看包含 LIKE 的慢查询
- 工具：`execute_sql`
- 条件：搜索功能响应慢
- 执行语句：

```sql
SELECT pid, state, query_start, now() - query_start AS duration, query
FROM pg_stat_activity
WHERE state = 'active'
  AND query LIKE '%LIKE%'
ORDER BY duration DESC
LIMIT 10;
```

**现象**：`pg_stat_activity` 中出现含 `LIKE '%...%'` 的查询持续活跃，duration 超过 5s。

**现象分析**：前导通配符 LIKE 查询是全表扫描的常见原因，需通过执行计划确认并评估全文搜索方案。

---
### 步骤 2

**操作**：获取 LIKE 查询执行计划
- 工具：`execute_sql`
- 条件：已收集 sql_text
- 执行语句：

```sql
EXPLAIN ANALYZE
<slow_sql>
```

**现象**：执行计划显示 `Seq Scan on products`，Filter 行包含 `like` 操作，无任何 Index Scan。

**现象分析**：前导 `%` 使 B-tree 索引完全失效，必须全表扫描后逐行做字符串匹配。

---
### 步骤 3

**操作**：检查目标表是否有全文搜索索引
- 工具：`execute_sql`
- 条件：已确认全表扫描
- 执行语句：

```sql
SELECT * FROM pg_indexes WHERE tablename = '<target_table>';
SELECT * FROM pg_stat_user_indexes WHERE relname = '<target_table>';
```

**现象**：`pg_indexes` 中目标表只有 B-tree 索引，无 GIN 全文索引。

**现象分析**：缺少 GIN 全文索引是根本原因，需根据文本搜索需求建立对应索引类型。

---
## 恢复手段

### 根因1：使用 GIN 全文索引替代 LIKE（主要修复）

**描述**：为目标字段建立 GIN 全文索引，使用 `@@` 操作符替代 `LIKE`，搜索效率从全表扫描提升至索引扫描。

**具体命令**：

```sql
CREATE INDEX CONCURRENTLY <index_name>
    ON <target_table> USING GIN(to_tsvector('simple', product_name || ' ' || description));
```

### 根因2：改为前缀匹配 LIKE 'keyword%'（有限场景）

**描述**：如果搜索词总是在字段起始位置，改为后缀通配符的 `LIKE 'keyword%'`，B-tree 索引可以正常使用。

**具体命令**：

```sql
CREATE INDEX CONCURRENTLY idx_products_name ON <target_table>(product_name);
```

### 根因3：使用 pg_trgm 扩展（完整修复）

**描述**：安装 `pg_trgm` 扩展并建立 GIN Trigram 索引，支持 `LIKE '%keyword%'` 走索引扫描。

**具体命令**：

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX CONCURRENTLY idx_<target_table>_name_trgm
    ON <target_table> USING GIN(product_name gin_trgm_ops);
```
```

---

## 示例 2：复杂 Case Skill — `slow_query_diagnosis`

```markdown
---
id: slow_query_diagnosis
name: "慢查询诊断 - 基于 GaussDB 慢 SQL 视图与执行计划的慢查询根因分析"
category: diagnose
version: "1.1"
author: "运维团队"
description: "通过 GaussDB 慢查询视图、表结构信息和执行计划，逐步定位慢查询根因，重点识别缺失索引并给出 DDL 建议"
symptoms:
  - "用户反馈某类查询响应时间明显变长"
  - "监控显示数据库整体查询延迟上升"
  - "dbe_perf.statement 中出现 avg_elapsed_time 异常高的 SQL"
  - "应用层超时报错频率增加"
keywords:
  - 慢查询
  - slow query
  - statement_history
  - dbe_perf.statement
  - EXPLAIN PERFORMANCE
  - EXPLAIN ANALYZE
  - 缺失索引
  - missing index
  - seq scan
  - 执行计划
  - query plan
  - index suggestion
triggers:
  - "Seq Scan on"
  - "avg_elapsed_time 超过阈值"
  - "查询执行时间突增"
  - "A-rows 与 E-rows 偏差大"
evidence_required:
  - sql_text
  - explain_plan
evidence_optional:
  - table_schema
  - statement_history_output
---

## 根因
慢查询通常由以下原因引起：表上缺少合适的索引导致全表扫描、统计信息陈旧导致优化器选择次优计划、JOIN 涉及的大表缺少连接键索引、或查询参数类型与列类型不匹配导致索引失效。

## 诊断步骤

### 步骤 1
**目的**：获取当前数据库中执行最慢的历史查询列表
- **所需信息**：慢 SQL 列表，包含 SQL 文本、平均执行时间
- **信息来源**：请用户执行以下 SQL 并提供结果，或由 Agent 直接查询
**关注点**：重点关注执行时间长且调用次数较多的查询。

GaussDB 提供三个互补的慢 SQL 入口：

**方式一：查询历史慢 SQL（推荐）**

```sql
SELECT
    unique_query_id, query, start_time, finish_time,
    (extract(epoch from (finish_time - start_time)) * 1000)::numeric(12,2) AS elapsed_ms,
    query_plan
FROM statement_history
WHERE finish_time > now() - interval '1 hour'
ORDER BY elapsed_ms DESC
LIMIT 20;
```

**方式二：查询当前实时活跃慢查询**

```sql
SELECT
    current_timestamp - query_start AS runtime,
    datname, usename, state, query
FROM pg_stat_activity
WHERE state != 'idle'
  AND query_start < now() - interval '5 seconds'
ORDER BY runtime DESC;
```

**方式三：查询 unique SQL 累计统计**

```sql
SELECT
    unique_sql_id, n_calls,
    round((total_elapse_time / n_calls)::numeric, 2) AS avg_elapsed_ms,
    total_elapse_time, query
FROM dbe_perf.statement
WHERE n_calls > 0
ORDER BY avg_elapsed_ms DESC
LIMIT 20;
```

---
### 步骤 2
**目的**：选定目标慢查询，确认其涉及的表及所属 Schema

```sql
SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_name = '<target_table_name>';
```

---
### 步骤 3
**目的**：获取目标表的完整结构定义

```sql
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = '<schema_name>'
  AND table_name = '<table_name>'
ORDER BY ordinal_position;

SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname = '<schema_name>'
  AND tablename = '<table_name>';
```

---
### 步骤 4
**目的**：对目标慢查询执行执行计划分析

```sql
EXPLAIN ANALYZE
<替换参数后的完整 SQL>;
```

> ⚠️ GaussDB 不支持 `EXPLAIN (BUFFERS)` 语法。

---
### 步骤 5
**目的**：根据执行计划分析结果，给出索引建议

| 执行计划信号 | 根因 | 建议操作 |
|---|---|---|
| 大表上出现 `Seq Scan` | WHERE/JOIN 列缺少索引 | 创建 B-tree 索引 |
| `E-rows` 与 `A-rows` 严重偏差 | 统计信息陈旧 | `ANALYZE <table>` |
| `Sort: external merge Disk` | work_mem 不足 | 增大 work_mem 或添加索引消除排序 |

```sql
CREATE INDEX CONCURRENTLY idx_<table>_<col>
    ON <schema>.<table>(<col>);
```

---
## 恢复手段

### 根因1：缺失索引（最常见）

**描述**：WHERE 条件列缺少索引，导致全表扫描。

**具体命令**：

```sql
CREATE INDEX CONCURRENTLY idx_<table>_<column> ON <schema>.<table>(<column>);
```

### 根因2：统计信息陈旧

**描述**：大批量数据写入后未及时更新统计信息。

**具体命令**：

```sql
ANALYZE <schema>.<table>;
```

### 根因3：work_mem 不足导致落盘排序

**描述**：排序节点超出内存限制，落盘为临时文件。

**具体命令**：

```sql
SET work_mem = '64MB';
```

## 注意事项
- GaussDB 不支持 `EXPLAIN (BUFFERS)`
- `CREATE INDEX CONCURRENTLY` 不支持列存表、分区表和临时表
- `ALTER SYSTEM SET` 对 SIGHUP 级参数立即生效
```

---

## 示例 3：Knowledge Skill — `gaussdb_system_views`

```markdown
---
id: gaussdb_system_views
name: "GaussDB 系统视图对照表"
category: system_views
description: "GaussDB 系统视图与 PostgreSQL 的对应关系，以及 dbe_perf schema 的使用"
keywords:
  - gs_stat_activity
  - dbe_perf
  - pg_stat_activity
  - active_session
  - system view
  - 系统视图
  - statement_history
  - pg_locks
tags:
  - gaussdb
  - system_views
  - dbe_perf
version: "1.0"
author: "运维团队"
---

## 核心系统视图对照

| 用途 | PostgreSQL | GaussDB | 说明 |
|------|------------|---------|------|
| 当前活跃会话 | `pg_stat_activity` | `pg_stat_activity` 或 `dbe_perf.active_session` | GaussDB 两者均可用 |
| 慢 SQL 历史 | `pg_stat_statements` | `dbe_perf.statement_history` | GaussDB 内置 |
| 表统计信息 | `pg_stat_user_tables` | `pg_stat_user_tables` 或 `dbe_perf.stat_user_tables` | 两者均可 |
| 锁信息 | `pg_locks` | `pg_locks` + `dbe_perf.locks` | `dbe_perf.locks` 更丰富 |
| 等待事件 | `wait_event_type` | `wait_status` | **字段名不同** |

## dbe_perf Schema

```sql
SELECT viewname FROM pg_views WHERE schemaname = 'dbe_perf' ORDER BY viewname;
```
```

---

## 示例对比总结

| 维度 | Case Skill | Knowledge Skill |
|------|-----------|----------------|
| frontmatter 必填字段 | id, name, category, description, symptoms, keywords, triggers, evidence_required | id, name, category, description, keywords |
| frontmatter 可选字段 | version, author, evidence_optional, diagnosis_steps, root_causes, case_examples, references | tags, version, author |
| body 结构 | 固定：根因 → 诊断步骤 → 恢复手段 → 注意事项 | 自由格式 |
| SQL 代码块 | 必须有（诊断+修复） | 可选（示例） |
| 目的 | 引导 Agent 逐步诊断 | 防止 Agent 针对特定平台产生幻觉 |