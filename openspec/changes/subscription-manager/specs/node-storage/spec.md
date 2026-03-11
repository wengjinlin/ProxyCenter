# node-storage

节点持久化存储能力，负责将解析后的节点存储到数据库，支持增量更新和软删除。

## ADDED Requirements

### Requirement: 节点增量更新

系统 SHALL 对比新旧节点列表，只保存实际变更的节点。

#### Scenario: 检测新增节点
- **WHEN** 新节点列表中存在 node_id 不在当前数据库中的节点
- **THEN** 系统标记为新增节点
- **AND** 系统写入 nodes 表

#### Scenario: 检测移除节点
- **WHEN** 当前数据库中存在 node_id 不在新节点列表中的节点
- **THEN** 系统标记为移除节点
- **AND** 系统执行软删除（设置 deleted_at）

#### Scenario: 检测变更节点
- **WHEN** 节点的 config 字段发生变化
- **THEN** 系统标记为变更节点
- **AND** 系统更新 nodes 表的 config 字段

#### Scenario: 检测不变节点
- **WHEN** 节点配置与新列表完全一致
- **THEN** 系统标记为不变节点
- **AND** 系统不执行数据库更新

### Requirement: 数据库事务保证

系统 SHALL 使用数据库事务保证节点更新的原子性。

#### Scenario: 事务成功提交
- **WHEN** 所有节点更新操作成功完成
- **THEN** 系统提交事务
- **AND** 所有变更同时生效

#### Scenario: 事务回滚
- **WHEN** 节点更新过程中发生错误
- **THEN** 系统回滚事务
- **AND** 数据库状态保持不变

### Requirement: 软删除机制

系统 SHALL 使用软删除方式移除节点，保留历史数据。

#### Scenario: 软删除节点
- **WHEN** 节点从订阅中移除
- **THEN** 系统设置 deleted_at 为当前时间
- **AND** 系统不物理删除记录

#### Scenario: 查询排除已删除节点
- **WHEN** 查询节点列表
- **THEN** 系统默认排除 deleted_at 不为 NULL 的记录

### Requirement: 节点状态初始化

系统 SHALL 为新节点设置初始状态。

#### Scenario: 新节点初始状态
- **WHEN** 写入新节点
- **THEN** 系统设置 enabled=true
- **AND** 系统设置 status='unknown'
- **AND** 系统设置 weight=1

### Requirement: 订阅统计更新

系统 SHALL 在节点更新后同步更新订阅表的统计信息。

#### Scenario: 更新订阅节点总数
- **WHEN** 节点存储完成
- **THEN** 系统更新 subscriptions.total_nodes 为当前活跃节点数

### Requirement: 更新历史记录

系统 SHALL 记录每次更新的详细变更信息。

#### Scenario: 记录更新历史
- **WHEN** 节点更新完成
- **THEN** 系统写入 update_history 表
- **AND** 记录 added_count、removed_count、changed_count
- **AND** 记录 added_nodes、removed_nodes、changed_nodes ID 列表
- **AND** 记录 fetch_duration_ms、parse_duration_ms、total_duration_ms

### Requirement: 节点启用/禁用

系统 SHALL 支持手动启用或禁用单个节点。

#### Scenario: 禁用节点
- **WHEN** 用户调用 DisableNode(node_id)
- **THEN** 系统设置 nodes.enabled=false

#### Scenario: 启用节点
- **WHEN** 用户调用 EnableNode(node_id)
- **THEN** 系统设置 nodes.enabled=true

### Requirement: 节点配置更新

系统 SHALL 支持手动更新单个节点的配置。

#### Scenario: 更新节点配置
- **WHEN** 用户调用 UpdateNodeConfig(node_id, config)
- **THEN** 系统更新 nodes.config 字段
- **AND** 系统更新 updated_at 时间戳

### Requirement: 乐观锁控制

系统 SHALL 使用版本号实现乐观锁，防止并发更新冲突。

#### Scenario: 并发更新冲突
- **WHEN** 两个请求同时更新同一节点
- **THEN** 后提交的请求检测到 version 不匹配
- **AND** 系统返回更新失败错误
