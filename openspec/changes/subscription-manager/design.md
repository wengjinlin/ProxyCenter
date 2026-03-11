# 订阅管理模块 - 技术设计

## Context

ProxyCenter 是一个代理中心服务，需要管理多个代理订阅源。本模块作为独立子模块，负责：
- 从多个订阅 URL 获取代理节点配置
- 解析多种格式的订阅内容（Base64、Clash YAML、各协议 URI）
- 持久化存储节点信息到 MySQL 8.0
- 提供定时自动更新机制
- 对外提供统一的节点查询接口

**约束条件**：
- 开发语言：Python
- 数据库：MySQL 8.0（使用 JSON、生成列、分区表等特性）
- 必须支持软删除以保留历史数据
- 单订阅并发更新限制为 1（避免对订阅服务器造成压力）

## Goals / Non-Goals

**Goals:**
- 实现 6 个核心能力的完整功能
- 支持至少 8 种代理协议格式解析（SS、SSR、VMess、VLESS、Trojan、SOCKS5、HTTP、Base64 订阅）
- 提供事件回调机制，支持更新完成和错误通知
- 实现指数退避重试策略
- 数据库操作使用事务保证一致性
- 支持节点去重（基于 server:port）

**Non-Goals:**
- 不实现节点连通性测试（由其他模块负责）
- 不实现流量统计功能（由代理核心模块负责）
- 不实现 Web UI 管理界面
- 不支持分布式部署（单实例运行）
- v1 不实现 GeoIP 地理位置解析（字段保留，后续版本实现）
- v1 不实现节点分组功能（node_groups 表暂不创建）
- v1 不实现 Prometheus 监控（使用日志记录关键指标）
- v1 不实现 API 认证（仅内网使用，网络隔离提供保护）

## Decisions

### D1: 模块架构 - 分层设计

**决策**: 采用三层架构设计

```
┌─────────────────────────────────────────┐
│           API Layer (subscription-api)   │  ← 对外接口层
├─────────────────────────────────────────┤
│  Service Layer                          │
│  ├── SubscriptionService                │  ← 订阅管理
│  ├── FetcherService                     │  ← 内容获取
│  ├── ParserService                      │  ← 格式解析
│  ├── NodeService                        │  ← 节点存储
│  └── SchedulerService                   │  ← 定时调度
├─────────────────────────────────────────┤
│  Data Access Layer                      │
│  ├── SubscriptionRepository             │
│  ├── NodeRepository                     │
│  └── HistoryRepository                  │
└─────────────────────────────────────────┘
```

**理由**: 分层架构便于测试和维护，各层职责清晰。Service 层处理业务逻辑，Repository 层处理数据库操作。

**替代方案**: 考虑过使用事件驱动架构，但对于当前规模过于复杂，分层架构更合适。

### D2: 解析器 - 策略模式

**决策**: 使用策略模式实现多格式解析

```python
class ParserStrategy(Protocol):
    def can_parse(self, content: str) -> bool: ...
    def parse(self, content: str) -> List[Node]: ...

# 实现类
- Base64Parser      # Base64 编码的多行链接
- ClashParser       # Clash YAML 格式
- SSUriParser       # ss:// 单链接
- VMessUriParser    # vmess:// 单链接
- ...
```

**理由**: 策略模式支持轻松扩展新格式，每种格式独立实现，互不影响。

**格式检测顺序**: Base64 → Clash YAML → 单链接协议

### D3: 调度器 - APScheduler

**决策**: 使用 APScheduler 的 BackgroundScheduler

```python
scheduler = BackgroundScheduler()
scheduler.add_job(
    scan_subscriptions,
    'interval',
    seconds=config.scan_interval,
    max_instances=1  # 防止并发执行
)
```

**理由**:
- APScheduler 成熟稳定，社区活跃
- 支持持久化（可选）
- 支持多种触发器（interval、cron）

**替代方案**: 考虑过使用 Celery + Beat，但引入消息队列过于重量级。

### D4: 重试策略 - 指数退避

**决策**: 实现指数退避 + 随机抖动

```python
def calculate_retry_interval(attempt: int, config: RetryConfig) -> int:
    interval = config.initial_interval * (config.multiplier ** attempt)
    interval = min(interval, config.max_interval)
    jitter = interval * config.jitter * random.random()
    return int(interval + jitter)
```

**参数**:
- initial_interval: 60s
- multiplier: 2
- max_interval: 3600s
- jitter: 0.1 (10% 随机抖动)

**理由**: 指数退避避免对失败订阅服务器的频繁请求，抖动防止多个订阅同时重试（惊群效应）。

### D5: 数据库连接 - 连接池

**决策**: 使用 PyMySQL + DBUtils 连接池

```python
from dbutils.pooled_db import PooledDB

pool = PooledDB(
    creator=pymysql,
    maxconnections=100,
    mincached=10,
    host=config.host,
    ...
)
```

**理由**: 连接池复用连接，避免频繁创建/销毁连接的开销。

### D6: 节点 ID 生成 - SHA256 哈希

**决策**: 使用 `sha256(subscription_id:server:port)` 生成节点唯一 ID

```python
def generate_node_id(subscription_id: int, server: str, port: int) -> str:
    data = f"{subscription_id}:{server}:{port}"
    return hashlib.sha256(data.encode()).hexdigest()[:16]
```

**理由**: 同一订阅下的相同 server:port 生成相同 ID，便于去重和增量更新识别。

### D7: 配置管理 - YAML + 环境变量覆盖

**决策**: 使用 YAML 配置文件，支持环境变量覆盖

```yaml
# config.yaml
database:
  host: ${DB_HOST:192.168.124.68}
  port: ${DB_PORT:3306}
```

**理由**: YAML 可读性好，环境变量支持敏感信息注入和部署时覆盖。

## Risks / Trade-offs

### R1: 订阅服务器不可用
- **风险**: 订阅源可能临时或永久不可用
- **缓解**: 重试机制 + 保留旧节点 + 记录失败状态供运维排查

### R2: 订阅内容格式变化
- **风险**: 订阅服务商可能修改格式导致解析失败
- **缓解**: 部分节点失败时继续处理成功节点 + 详细错误日志

### R3: 数据库连接耗尽
- **风险**: 高并发时连接池可能耗尽
- **缓解**: 设置合理连接数上限 + 连接超时 + 监控告警

### R4: 内存溢出
- **风险**: 超大订阅（>1000 节点）可能导致内存问题
- **缓解**: 设置 max_nodes 限制 + 流式处理 + 告警

### R5: 定时任务堆积
- **风险**: 订阅更新耗时过长导致任务堆积
- **缓解**: max_instances=1 防止并发 + 超时控制 + 更新耗时监控

## Migration Plan

### 阶段 1: 数据库初始化
1. 执行建表 SQL 脚本
2. 插入初始系统配置
3. 验证表结构和索引

### 阶段 2: 模块部署
1. 部署 Python 模块
2. 配置数据库连接
3. 启动服务验证健康检查

### 阶段 3: 数据迁移（如有）
1. 如有现有订阅数据，编写迁移脚本
2. 验证数据完整性

### 回滚策略
- 模块回滚：停止服务，回退代码版本
- 数据回滚：保留旧数据，新表可删除（独立命名空间）

## Resolved Questions

以下问题已根据"主体功能优先"原则做出决策：

| 问题 | 决策 | 理由 |
|------|------|------|
| **GeoIP 数据库** | ❌ v1 延后 | 地理位置（country/region/city）是"锦上添花"，不影响核心功能。字段保留为空，后续版本实现。 |
| **节点分组功能** | ❌ v1 延后 | node_groups 表在原始设计中标记为"可选"，分组管理属于高级功能。nodes.group_id 字段保留为 NULL。 |
| **Prometheus 监控** | ❌ v1 延后 | 当前已有 update_history 表记录更新历史，可通过日志排查问题。后续版本再加 Prometheus。 |
| **API 认证** | ❌ v1 不做 | 仅内网使用，网络隔离已提供足够保护。 |

## v1 版本范围（MVP）

```
✅ subscription-config   订阅配置管理
✅ subscription-fetcher  内容获取 + 重试
✅ subscription-parser   多格式解析
✅ node-storage          节点存储 + 去重
✅ update-scheduler      定时更新
✅ subscription-api      对外接口（无认证）
```
