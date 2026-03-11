# 订阅管理模块 (subscription-manager)

## Why

ProxyCenter 需要一个统一的代理订阅管理模块，用于自动获取、解析和存储来自多个订阅源的代理节点信息。当前系统缺乏对代理订阅的集中管理能力，用户需要手动维护节点配置，无法自动更新和同步订阅内容。该模块将作为代理核心模块的上游依赖，提供标准化的节点配置接口。

## What Changes

- 新增订阅源配置管理功能，支持添加、修改、删除、查询订阅
- 新增订阅内容自动获取器，支持 HTTP/HTTPS 协议，带重试机制
- 新增多格式订阅解析器，支持 Base64、Clash、SS、SSR、VMess、VLESS、Trojan、SOCKS5、HTTP 等协议格式
- 新增节点持久化存储，支持增量更新、去重、软删除
- 新增定时更新调度器，支持自动定时拉取订阅
- 新增模块对外接口，供代理核心模块调用
- 新增 MySQL 8.0 数据库表结构（subscriptions、nodes、update_history、node_latency_history、system_config、audit_log、node_groups）

## Capabilities

### New Capabilities

- `subscription-config`: 订阅源配置管理，包括 URL 验证、配置持久化、状态管理
- `subscription-fetcher`: 订阅内容获取器，支持 HTTP 请求、重试机制、超时控制、响应大小限制
- `subscription-parser`: 多格式订阅解析器，支持自动格式检测和多种代理协议解析
- `node-storage`: 节点持久化存储，支持增量更新、去重、软删除、事务保证
- `update-scheduler`: 定时更新调度器，支持自动扫描待更新订阅、并发控制、失败重试
- `subscription-api`: 模块对外接口，提供订阅管理、节点查询、手动更新、事件回调等 API

### Modified Capabilities

无（这是新模块，不涉及修改现有能力）

## Impact

### 数据库
- 新增 7 张数据表（subscriptions、nodes、update_history、node_latency_history、system_config、audit_log、node_groups）
- 使用 MySQL 8.0 特性：JSON 字段、生成列、函数索引、空间索引、CHECK 约束、分区表、窗口函数、CTE

### 依赖
- Python 运行时
- PyMySQL（MySQL 驱动）
- requests（HTTP 客户端）
- PyYAML（YAML 解析）
- APScheduler（定时任务）
- pytest（单元测试）

### 对外接口
- 提供 `SubscriptionManager` 接口供代理核心模块调用
- 支持事件回调机制（更新完成、错误通知）
- 提供节点查询接口（按订阅、按类型、全部节点）

### 性能要求
- 订阅解析速度 <100ms/100节点
- 节点存储速度 <500ms/100节点
- 单订阅更新总耗时 <2秒/100节点
- 内存占用 <50MB（空闲状态）
- API 响应时间 <100ms（95分位）
