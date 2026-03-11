# subscription-fetcher

订阅内容获取能力，负责从订阅源 URL 获取原始内容，支持重试机制和超时控制。

## ADDED Requirements

### Requirement: HTTP 请求获取订阅内容

系统 SHALL 通过 HTTP GET 请求获取订阅源的原始内容。

#### Scenario: 成功获取订阅内容
- **WHEN** 订阅源返回 HTTP 200 状态码
- **THEN** 系统记录响应内容和元数据（content_type, content_length, fetch_duration_ms）
- **AND** 系统递增 fetch_count 计数器
- **AND** 系统更新 last_fetch_time

#### Scenario: 处理 HTTP 重定向
- **WHEN** 订阅源返回 3xx 重定向状态码
- **THEN** 系统跟随重定向（最多 5 次）
- **AND** 系统记录最终响应内容

#### Scenario: HTTP 状态码非 200
- **WHEN** 订阅源返回非 200 状态码（如 403、404、500）
- **THEN** 系统记录错误
- **AND** 系统递增 fail_count 和 consecutive_fails
- **AND** 系统触发重试机制

### Requirement: 请求超时控制

系统 SHALL 支持配置请求超时时间，防止长时间等待。

#### Scenario: 连接超时
- **WHEN** HTTP 请求在 timeout 秒内未建立连接
- **THEN** 系统中断请求
- **AND** 系统触发重试机制

#### Scenario: 读取超时
- **WHEN** HTTP 响应在 timeout 秒内未完成读取
- **THEN** 系统中断请求
- **AND** 系统触发重试机制

### Requirement: 响应大小限制

系统 SHALL 限制订阅响应的最大大小，防止内存溢出。

#### Scenario: 响应超过大小限制
- **WHEN** 订阅响应超过 max_response_size（默认 10MB）
- **THEN** 系统截断响应内容
- **AND** 系统记录告警日志

### Requirement: 自定义请求头

系统 SHALL 支持配置自定义 HTTP 请求头。

#### Scenario: 使用自定义 User-Agent
- **WHEN** 订阅配置了 user_agent 参数
- **THEN** 系统在请求中设置 User-Agent 头为配置值

#### Scenario: 使用默认 User-Agent
- **WHEN** 订阅未配置 user_agent 参数
- **THEN** 系统使用默认 User-Agent: "Mozilla/5.0 (compatible; ProxyCenter/1.0)"

### Requirement: 重试机制

系统 SHALL 在请求失败时按配置的重试策略进行重试。

#### Scenario: 首次失败触发重试
- **WHEN** 订阅获取失败且重试次数未达到上限
- **THEN** 系统按指数退避策略计算重试间隔
- **AND** 系统调度重试任务

#### Scenario: 达到最大重试次数
- **WHEN** 重试次数达到 retry_times 配置值
- **THEN** 系统标记本次获取失败
- **AND** 系统保留原有节点数据不变

#### Scenario: 指数退避重试间隔
- **WHEN** 计算第 N 次重试的间隔时间
- **THEN** 间隔 = min(initial_interval * (multiplier ^ N), max_interval)
- **AND** 添加随机抖动（jitter * interval * random）

### Requirement: 请求统计记录

系统 SHALL 记录每次获取请求的统计信息。

#### Scenario: 记录获取成功统计
- **WHEN** 订阅获取成功
- **THEN** 系统更新 fetch_count、last_fetch_time、last_success_time

#### Scenario: 记录获取失败统计
- **WHEN** 订阅获取失败
- **THEN** 系统更新 fail_count、consecutive_fails、last_fail_time、last_fail_reason
