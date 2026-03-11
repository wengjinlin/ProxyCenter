# update-scheduler

定时更新调度能力，负责按配置的间隔自动扫描和更新订阅。

## ADDED Requirements

### Requirement: 定时扫描待更新订阅

系统 SHALL 按配置的间隔扫描需要更新的订阅。

#### Scenario: 扫描到期待更新订阅
- **WHEN** 系统执行定时扫描
- **THEN** 系统查询 status='active' AND auto_update=1 AND next_update_time <= NOW() 的订阅
- **AND** 系统按 next_update_time 升序排列
- **AND** 系统限制每次最多处理 batch_size 个订阅

#### Scenario: 无待更新订阅
- **WHEN** 扫描未找到到期的订阅
- **THEN** 系统等待下一个扫描周期

### Requirement: 订阅更新执行

系统 SHALL 按顺序执行订阅的完整更新流程。

#### Scenario: 执行单个订阅更新
- **WHEN** 发现待更新订阅
- **THEN** 系统更新订阅状态为 'updating'
- **AND** 系统执行订阅获取（subscription-fetcher）
- **AND** 系统执行内容解析（subscription-parser）
- **AND** 系统执行节点存储（node-storage）
- **AND** 系统更新订阅状态和下次更新时间

### Requirement: 并发控制

系统 SHALL 限制同时更新的订阅数量。

#### Scenario: 单订阅串行更新
- **WHEN** max_concurrent=1（默认）
- **THEN** 系统一次只更新一个订阅
- **AND** 系统避免对订阅服务器造成压力

### Requirement: 更新间隔控制

系统 SHALL 支持配置订阅的最小更新间隔。

#### Scenario: 尊重订阅配置的更新间隔
- **WHEN** 订阅配置了 update_interval
- **THEN** 系统按该间隔计算 next_update_time

#### Scenario: 限制最小更新间隔
- **WHEN** 订阅配置的 update_interval < min_interval
- **THEN** 系统使用 min_interval 作为实际间隔

### Requirement: 失败重试调度

系统 SHALL 为失败的订阅安排重试。

#### Scenario: 调度重试任务
- **WHEN** 订阅更新失败
- **THEN** 系统计算下次重试时间（指数退避）
- **AND** 系统更新 next_update_time 为重试时间

#### Scenario: 连续失败降级
- **WHEN** 订阅连续失败 3 次
- **THEN** 系统将状态设置为 'error'
- **AND** 系统增加更新间隔（降低重试频率）

### Requirement: 手动触发更新

系统 SHALL 支持手动触发单个或全部订阅的立即更新。

#### Scenario: 手动更新单个订阅
- **WHEN** 用户调用 UpdateNow(subscription_id)
- **THEN** 系统立即执行该订阅的更新流程
- **AND** 系统忽略 next_update_time 限制

#### Scenario: 手动更新全部订阅
- **WHEN** 用户调用 UpdateAll()
- **THEN** 系统对所有 active 状态的订阅执行更新

### Requirement: 启动时更新检查

系统 SHALL 在模块启动时检查是否需要更新。

#### Scenario: 启动时检查过期订阅
- **WHEN** 模块启动
- **THEN** 系统扫描 next_update_time <= NOW() 的订阅
- **AND** 系统安排这些订阅的更新

### Requirement: 调度器生命周期管理

系统 SHALL 提供调度器的启动和停止控制。

#### Scenario: 启动调度器
- **WHEN** 用户调用 Start()
- **THEN** 系统初始化 APScheduler
- **AND** 系统注册定时扫描任务
- **AND** 系统开始调度

#### Scenario: 停止调度器
- **WHEN** 用户调用 Stop()
- **THEN** 系统停止接受新任务
- **AND** 系统等待当前任务完成
- **AND** 系统关闭调度器

### Requirement: 调度统计

系统 SHALL 提供调度运行的统计信息。

#### Scenario: 获取调度器状态
- **WHEN** 用户调用 Status()
- **THEN** 系统返回当前扫描周期、待更新订阅数、上次扫描时间等信息
