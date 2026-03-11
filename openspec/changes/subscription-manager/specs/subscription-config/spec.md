# subscription-config

订阅源配置管理能力，负责订阅地址的添加、修改、删除、查询及状态管理。

## ADDED Requirements

### Requirement: 添加订阅配置

系统 SHALL 允许用户添加新的订阅源配置，包括 URL、名称、类型、更新间隔等参数。

#### Scenario: 添加有效的订阅配置
- **WHEN** 用户提供有效的订阅 URL 和配置参数
- **THEN** 系统生成 URL 的 SHA256 哈希作为唯一索引
- **AND** 系统将配置持久化到 subscriptions 表
- **AND** 系统触发首次订阅获取（异步）
- **AND** 系统计算并写入下次更新时间

#### Scenario: 添加重复 URL 的订阅
- **WHEN** 用户提供的 URL 已存在于数据库中
- **THEN** 系统返回错误码 E1004
- **AND** 系统不创建新记录

#### Scenario: 添加无效 URL 的订阅
- **WHEN** 用户提供的 URL 格式无效（非 HTTP/HTTPS）
- **THEN** 系统返回错误码 E1001
- **AND** 系统不创建记录

### Requirement: 更新订阅配置

系统 SHALL 允许用户修改现有订阅的配置参数。

#### Scenario: 更新订阅名称
- **WHEN** 用户修改订阅的名称
- **THEN** 系统更新 subscriptions 表的 name 字段
- **AND** 系统更新 updated_at 时间戳

#### Scenario: 更新订阅间隔
- **WHEN** 用户修改订阅的更新间隔
- **THEN** 系统更新 update_interval 字段
- **AND** 系统重新计算 next_update_time

### Requirement: 删除订阅配置

系统 SHALL 允许用户删除订阅配置，并级联删除关联数据。

#### Scenario: 删除订阅
- **WHEN** 用户删除一个订阅
- **THEN** 系统删除 subscriptions 表中的记录
- **AND** 系统级联删除 nodes 表中该订阅的所有节点
- **AND** 系统级联删除 update_history 表中该订阅的历史记录

### Requirement: 查询订阅列表

系统 SHALL 支持按条件筛选和分页查询订阅列表。

#### Scenario: 查询所有订阅
- **WHEN** 用户请求订阅列表不带筛选条件
- **THEN** 系统返回所有订阅记录
- **AND** 返回结果包含分页信息

#### Scenario: 按状态筛选订阅
- **WHEN** 用户指定 status=active 筛选条件
- **THEN** 系统只返回状态为 active 的订阅

### Requirement: 订阅状态管理

系统 SHALL 维护订阅的状态流转：active → updating → active/error/inactive。

#### Scenario: 正常更新完成
- **WHEN** 订阅更新成功完成
- **THEN** 系统将状态设置为 active
- **AND** 系统清零 consecutive_fails 计数器

#### Scenario: 更新失败
- **WHEN** 订阅更新失败
- **THEN** 系统递增 consecutive_fails 计数器
- **AND** 系统记录 last_fail_time 和 last_fail_reason

#### Scenario: 连续失败达到阈值
- **WHEN** consecutive_fails 达到 3 次
- **THEN** 系统将状态设置为 error
- **AND** 系统降低自动更新频率
