# GaussDB 专项知识参考

本文件为 Skill 生成器提供 GaussDB 专项知识速查，确保生成的 SQL 查询和诊断步骤准确符合 GaussDB 特性。

---

## 一、GaussDB vs PostgreSQL 关键差异

| 维度 | PostgreSQL | GaussDB / openGauss | Skill 生成注意事项 |
|------|------------|---------------------|-------------------|
| 慢 SQL 入口 | `pg_stat_statements`（需安装扩展） | `statement_history` + `dbe_perf.statement`（内置） | **不要使用 pg_stat_statements** |
| 等待事件字段 | `wait_event_type` + `wait_event` | `wait_status` + `wait_event` | **字段名不同，使用 wait_status** |
| EXPLAIN 语法 | `EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)` | `EXPLAIN ANALYZE` 或 `EXPLAIN PERFORMANCE` | **不支持 BUFFERS 选项** |
| 配置修改生效 | `ALTER SYSTEM SET` + `pg_reload_conf()` | `ALTER SYSTEM SET` 对 SIGHUP 参数立即生效 | **无需 pg_reload_conf()** |
| 分布式执行计划 | 无 | `EXPLAIN PERFORMANCE` 显示各 DN 详情 | 分布式场景优先使用 `EXPLAIN PERFORMANCE` |
| 集群配置工具 | 无 | `gs_guc reload -N all -I all -c "param=value"` | 多节点场景推荐 gs_guc |
| 连接池 | pgbouncer（外部） | 内置连接池 | 参数：`max_connections`, `pool_conn_max` |
| WLM | 无 | `gs_wlm_session_info`, `pg_resource_pool` | GaussDB 独有 |

---

## 二、常用诊断视图与 SQL

### 2.1 活跃会话查询

```sql
-- 方式一：标准视图
SELECT pid, state, query_start, now() - query_start AS duration, query
FROM pg_stat_activity
WHERE state != 'idle'
ORDER BY duration DESC;

-- 方式二：GaussDB 增强视图
SELECT pid, state, wait_status, wait_event,
       query_start, query, application_name
FROM dbe_perf.active_session
WHERE state != 'idle';
```

### 2.2 慢 SQL 查询

```sql
-- 方式一：历史慢 SQL（推荐）
SELECT unique_query_id, query, start_time, finish_time,
       (extract(epoch from (finish_time - start_time)) * 1000)::numeric(12,2) AS elapsed_ms,
       query_plan
FROM statement_history
WHERE finish_time > now() - interval '1 hour'
ORDER BY elapsed_ms DESC
LIMIT 20;

-- 方式二：累计统计
SELECT unique_sql_id, n_calls,
       round((total_elapse_time / n_calls)::numeric, 2) AS avg_elapsed_ms,
       total_elapse_time, query
FROM dbe_perf.statement
WHERE n_calls > 0
ORDER BY avg_elapsed_ms DESC
LIMIT 20;

-- 分布式：集群级慢 SQL
SELECT * FROM DBE_PERF.get_global_slow_sql_by_timestamp(
    now() - interval '1 hour', now()
)
ORDER BY finish_time - start_time DESC
LIMIT 20;
```

### 2.3 锁信息查询

```sql
-- 方式一：标准锁视图
SELECT locktype, relation, mode, pid, granted
FROM pg_locks
WHERE NOT granted;

-- 方式二：GaussDB 增强锁视图
SELECT * FROM dbe_perf.locks
WHERE NOT granted;

-- 等锁会话
SELECT blocked.pid AS blocked_pid,
       blocking.pid AS blocking_pid,
       blocked.query AS blocked_query,
       blocking.query AS blocking_query
FROM pg_locks blocked
JOIN pg_locks blocking ON blocked.locktype = blocking.locktype
  AND blocked.relation = blocking.relation
  AND blocked.pid != blocking.pid
WHERE blocked.granted = false AND blocking.granted = true;
```

### 2.4 等待事件查询

```sql
-- GaussDB 使用 wait_status（不是 wait_event_type）
SELECT wait_status, wait_event, COUNT(*) AS session_count
FROM pg_stat_activity
WHERE wait_status IS NOT NULL AND pid <> pg_backend_pid()
GROUP BY wait_status, wait_event
ORDER BY session_count DESC;
```

### 2.5 表结构与索引查询

```sql
-- 表结构
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = '<schema_name>'
  AND table_name = '<table_name>'
ORDER BY ordinal_position;

-- 索引信息
SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname = '<schema_name>'
  AND tablename = '<table_name>';

-- 索引使用统计
SELECT schemaname, relname, indexrelname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY idx_scan ASC;
```

### 2.6 执行计划

```sql
-- 集中式：EXPLAIN ANALYZE
EXPLAIN ANALYZE <完整 SQL>;

-- 分布式：EXPLAIN PERFORMANCE（推荐，获取各 DN 详情）
EXPLAIN PERFORMANCE <完整 SQL>;
```

### 2.7 统计信息与膨胀检查

```sql
-- 统计信息更新时间
SELECT schemaname, tablename, last_analyze, last_autoanalyze,
       n_live_tup, n_dead_tup
FROM pg_stat_user_tables
WHERE tablename = '<table_name>';

-- 表膨胀检查
SELECT schemaname, tablename,
       n_dead_tup, n_live_tup,
       round(n_dead_tup::numeric / NULLIF(n_live_tup + n_dead_tup, 0) * 100, 2) AS dead_ratio
FROM dbe_perf.stat_user_tables
WHERE n_dead_tup > 1000
ORDER BY dead_ratio DESC;
```

---

## 三、常见修复命令模板

### 3.1 创建索引

```sql
-- 单列索引（生产环境推荐 CONCURRENTLY）
-- ⚠️ CONCURRENTLY 不支持列存表、分区表、临时表
CREATE INDEX CONCURRENTLY idx_<table>_<col>
    ON <schema>.<table>(<col>);

-- 复合索引
CREATE INDEX CONCURRENTLY idx_<table>_<col1>_<col2>
    ON <schema>.<table>(<col1>, <col2>);

-- 覆盖索引
CREATE INDEX CONCURRENTLY idx_<table>_covering
    ON <schema>.<table>(<filter_col>) INCLUDE (<select_col1>, <select_col2>);

-- GIN 全文索引
CREATE INDEX CONCURRENTLY <index_name>
    ON <target_table> USING GIN(to_tsvector('simple', <text_col>));
```

### 3.2 更新统计信息

```sql
-- 单表
ANALYZE <schema>.<table>;

-- 全库
ANALYZE;
```

### 3.3 配置参数调整

```sql
-- 会话级临时调整
SET work_mem = '64MB';

-- SIGHUP 级全局调整（立即生效，无需重启）
ALTER SYSTEM SET work_mem = '32MB';

-- 集群多节点（推荐 gs_guc）
-- gs_guc reload -N all -I all -c "work_mem = 32MB"
```

---

## 四、权限要求速查

| 视图/操作 | 所需权限 |
|-----------|---------|
| `statement_history` | monadmin 或初始用户 |
| `dbe_perf.statement` | monadmin 或初始用户 |
| `dbe_perf.active_session` | pg_monitor 角色 |
| `dbe_perf.locks` | pg_monitor 角色 |
| `EXPLAIN ANALYZE` | SQL 所属表的 SELECT 权限 |
| `CREATE INDEX CONCURRENTLY` | 表 owner 或 superuser |
| `ALTER SYSTEM SET` | superuser |
| `ANALYZE` | 表 owner 或 superuser |

---

## 五、诊断步骤中的工具映射

在诊断步骤中，`- 工具：` 字段应使用以下标准工具名：

| 工具名 | 用途 |
|--------|------|
| `execute_sql` | 执行 SQL 查询获取诊断数据 |
| `analyze_sql` | 分析 SQL 结构（语法、表引用） |
| `get_explain_plan` | 获取并分析执行计划 |
| `check_index` | 检查索引使用情况 |
| `check_locks` | 检查锁等待 |
| `check_config` | 检查配置参数 |
| `check_wait_events` | 检查等待事件 |

---

## 六、Skill 生成时的常见错误清单

生成 Skill 时应避免以下常见错误：

1. ❌ 使用 `pg_stat_statements` — 应使用 `dbe_perf.statement`
2. ❌ 使用 `EXPLAIN (BUFFERS)` — 应使用 `EXPLAIN ANALYZE` 或 `EXPLAIN PERFORMANCE`
3. ❌ 使用 `wait_event_type` — 应使用 `wait_status`
4. ❌ 在 `ALTER SYSTEM SET` 后调用 `pg_reload_conf()` — SIGHUP 级参数立即生效
5. ❌ 在列存表、分区表上使用 `CREATE INDEX CONCURRENTLY` — 不支持
6. ❌ 使用 `pg_stat_statements_reset` — GaussDB 无此函数
7. ❌ 对系统内省查询做优化分析（`pg_catalog`, `information_schema`）
8. ❌ EXPLAIN 参数替换类型不匹配 — 参数类型必须与列定义一致