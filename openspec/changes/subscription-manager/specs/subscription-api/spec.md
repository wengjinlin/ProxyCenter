# subscription-api

模块对外接口能力，提供订阅管理、节点查询、事件回调等 API。

## ADDED Requirements

### Requirement: 模块生命周期接口

系统 SHALL 提供模块的初始化、启动和停止接口。

#### Scenario: 初始化模块
- **WHEN** 调用 Init(config)
- **THEN** 系统加载配置文件
- **AND** 系统初始化数据库连接池
- **AND** 系统验证配置有效性

#### Scenario: 启动模块
- **WHEN** 调用 Start()
- **THEN** 系统启动更新调度器
- **AND** 系统执行启动时更新检查

#### Scenario: 停止模块
- **WHEN** 调用 Stop()
- **THEN** 系统停止更新调度器
- **AND** 系统关闭数据库连接池

### Requirement: 订阅管理接口

系统 SHALL 提供完整的订阅 CRUD 接口。

#### Scenario: 添加订阅
- **WHEN** 调用 AddSubscription(request)
- **THEN** 系统创建新订阅配置
- **AND** 系统返回 Subscription 对象

#### Scenario: 获取单个订阅
- **WHEN** 调用 GetSubscription(id)
- **THEN** 系统返回指定 ID 的 Subscription 对象

#### Scenario: 按 URL 获取订阅
- **WHEN** 调用 GetSubscriptionByURL(url)
- **THEN** 系统返回匹配 URL 的 Subscription 对象

#### Scenario: 更新订阅
- **WHEN** 调用 UpdateSubscription(id, request)
- **THEN** 系统更新订阅配置
- **AND** 系统返回更新后的 Subscription 对象

#### Scenario: 删除订阅
- **WHEN** 调用 DeleteSubscription(id)
- **THEN** 系统删除订阅及关联数据

#### Scenario: 查询订阅列表
- **WHEN** 调用 ListSubscriptions(filter)
- **THEN** 系统返回匹配条件的订阅列表
- **AND** 系统返回总数

### Requirement: 手动更新接口

系统 SHALL 提供手动触发更新的接口。

#### Scenario: 手动更新单个订阅
- **WHEN** 调用 UpdateNow(id)
- **THEN** 系统立即执行订阅更新
- **AND** 系统返回 UpdateResult

#### Scenario: 手动更新所有订阅
- **WHEN** 调用 UpdateAll()
- **THEN** 系统更新所有 active 订阅
- **AND** 系统返回各订阅的 UpdateResult 映射

### Requirement: 节点查询接口

系统 SHALL 提供多种维度的节点查询接口。

#### Scenario: 获取订阅下的节点
- **WHEN** 调用 GetNodes(subscription_id, filter)
- **THEN** 系统返回该订阅下的所有节点

#### Scenario: 获取单个节点
- **WHEN** 调用 GetNode(node_id)
- **THEN** 系统返回指定 node_id 的 Node 对象

#### Scenario: 获取所有节点
- **WHEN** 调用 GetAllNodes(filter)
- **THEN** 系统返回所有订阅的节点

#### Scenario: 按类型获取节点
- **WHEN** 调用 GetNodesByType(node_type)
- **THEN** 系统返回指定类型的所有节点

### Requirement: 节点管理接口

系统 SHALL 提供节点的启用、禁用和配置更新接口。

#### Scenario: 启用节点
- **WHEN** 调用 EnableNode(node_id)
- **THEN** 系统设置节点 enabled=true

#### Scenario: 禁用节点
- **WHEN** 调用 DisableNode(node_id)
- **THEN** 系统设置节点 enabled=false

#### Scenario: 更新节点配置
- **WHEN** 调用 UpdateNodeConfig(node_id, config)
- **THEN** 系统更新节点的 config 字段

### Requirement: 统计查询接口

系统 SHALL 提供订阅和更新历史的统计查询。

#### Scenario: 获取订阅统计
- **WHEN** 调用 GetSubscriptionStats(id)
- **THEN** 系统返回 SubscriptionStats（包含成功率、平均耗时等）

#### Scenario: 获取更新历史
- **WHEN** 调用 GetUpdateHistory(subscription_id, limit)
- **THEN** 系统返回最近的更新历史记录列表

### Requirement: 事件回调接口

系统 SHALL 支持注册事件回调函数。

#### Scenario: 注册更新事件回调
- **WHEN** 调用 OnUpdate(callback)
- **THEN** 系统在订阅更新完成时调用 callback(UpdateEvent)

#### Scenario: 注册错误事件回调
- **WHEN** 调用 OnError(callback)
- **THEN** 系统在订阅更新失败时调用 callback(ErrorEvent)

### Requirement: 模块状态接口

系统 SHALL 提供模块运行状态查询。

#### Scenario: 获取模块状态
- **WHEN** 调用 Status()
- **THEN** 系统返回 ModuleStatus（包含运行状态、统计信息等）

### Requirement: 数据结构定义

系统 SHALL 定义标准的数据结构用于接口交互。

#### Scenario: Subscription 数据结构
- **WHEN** 返回 Subscription 对象
- **THEN** 包含字段：id, url, name, type, status, update_interval, auto_update, total_nodes, fetch_count, fail_count, last_fetch_time, last_success_time, next_update_time 等

#### Scenario: Node 数据结构
- **WHEN** 返回 Node 对象
- **THEN** 包含字段：id, node_id, subscription_id, type, name, server, port, config, enabled, status, latency 等

#### Scenario: UpdateResult 数据结构
- **WHEN** 返回 UpdateResult 对象
- **THEN** 包含字段：id, subscription_id, status, previous_count, current_count, added_count, removed_count, changed_count, fetch_duration_ms, parse_duration_ms 等
