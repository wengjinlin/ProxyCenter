# 订阅管理模块 - 实现任务清单

## 1. 项目初始化

- [x] 1.1 创建 Python 模块目录结构（subscription_manager/）
- [x] 1.2 创建 requirements.txt 依赖清单（PyMySQL, requests, PyYAML, APScheduler, DBUtils）
- [x] 1.3 创建配置文件模板 config.yaml.example
- [x] 1.4 创建配置加载器（支持环境变量覆盖）

## 2. 数据库层

- [x] 2.1 创建数据库初始化 SQL 脚本（6 张表）
- [x] 2.2 实现数据库连接池管理器（DBUtils + PyMySQL）
- [x] 2.3 实现 SubscriptionRepository（订阅数据访问）
- [x] 2.4 实现 NodeRepository（节点数据访问）
- [x] 2.5 实现 HistoryRepository（历史数据访问）

## 3. 数据模型

- [x] 3.1 定义 Subscription 数据类
- [x] 3.2 定义 Node 数据类
- [x] 3.3 定义 UpdateResult 数据类
- [x] 3.4 定义 UpdateEvent/ErrorEvent 事件类
- [x] 3.5 定义配置数据类（Config, RetryConfig, UpdaterConfig 等）

## 4. 订阅配置管理（subscription-config)

- [x] 4.1 实现 SubscriptionService.add_subscription()（添加订阅）
- [x] 4.2 实现 SubscriptionService.update_subscription()（更新订阅）
- [x] 4.3 实现 SubscriptionService.delete_subscription()（删除订阅）
- [x] 4.4 实现 SubscriptionService.list_subscriptions()（查询订阅列表）
- [x] 4.5 实现 SubscriptionService.get_subscription()（获取单个订阅）
- [x] 4.6 实现 URL 验证和 SHA256 哈希生成
- [x] 4.7 实现订阅状态管理（active/updating/error/inactive 转换)

## 5. 订阅内容获取 (subscription-fetcher)

- [x] 5.1 实现 FetcherService.fetch()（HTTP GET 请求）
- [x] 5.2 实现请求超时控制
- [x] 5.3 实现响应大小限制（max_response_size）
- [x] 5.4 实现自定义请求头支持（User-Agent）
- [x] 5.5 实现 HTTP 重定向处理（最多 5 次）
- [x] 5.6 实现指数退避重试策略
- [x] 5.7 实现获取统计更新（fetch_count, last_fetch_time 等)

## 6. 订阅解析器 (subscription-parser)

- [x] 6.1 定义 ParserStrategy 协议接口
- [x] 6.2 实现格式自动检测器
- [x] 6.3 实现 Base64Parser（Base64 编码的多行链接）
- [x] 6.4 实现 ClashParser（Clash YAML 格式）
- [x] 6.5 实现 SSUriParser（ss:// 协议）
- [x] 6.6 实现 SSRUriParser（ssr:// 协议）
- [x] 6.7 实现 VMessUriParser（vmess:// 协议）
- [x] 6.8 实现 VLESSUriParser（vless:// 协议）
- [x] 6.9 实现 TrojanUriParser（trojan:// 协议）
- [x] 6.10 实现 SOCKS5UriParser（socks5:// 协议）
- [x] 6.11 实现 HTTPUriParser（http:// 代理协议）
- [x] 6.12 实现节点去重（基于 server:port)
- [x] 6.13 实现节点 ID 生成（SHA256 哈希)

## 7. 节点存储 (node-storage)

- [x] 7.1 实现 NodeService.sync_nodes()（增量更新）
- [x] 7.2 实现新旧节点对比逻辑（新增/移除/变更检测）
- [x] 7.3 实现数据库事务包装器
- [x] 7.4 实现软删除机制（deleted_at 字段）
- [x] 7.5 实现乐观锁（version 字段）
- [x] 7.6 实现 NodeService.enable_node() / disable_node()
- [x] 7.7 实现 NodeService.update_node_config()
- [x] 7.8 实现订阅统计更新（total_nodes）
- [x] 7.9 实现更新历史记录（update_history 表）

## 8. 定时更新调度 (update-scheduler)

- [x] 8.1 实现 SchedulerService 初始化（APScheduler BackgroundScheduler）
- [x] 8.2 实现定时扫描任务（scan_subscriptions)
- [x] 8.3 实现待更新订阅查询（status=active, next_update_time <= NOW）
- [x] 8.4 实现订阅更新流程编排（fetch → parse → store）
- [x] 8.5 实现并发控制（max_concurrent=1)
- [x] 8.6 实现失败重试调度
- [x] 8.7 实现手动触发更新（UpdateNow, UpdateAll）
- [x] 8.8 实现启动时更新检查
- [x] 8.9 实现 SchedulerService.start() / stop()

## 9. 对外接口 (subscription-api)

- [x] 9.1 实现 SubscriptionManager 主接口类
- [x] 9.2 实现 Init(config) 初始化方法
- [x] 9.3 实现 Start() / Stop() 生命周期方法
- [x] 9.4 实现订阅 CRUD 接口方法
- [x] 9.5 实现手动更新接口方法
- [x] 9.6 实现节点查询接口（GetNodes, GetNode, GetAllNodes, GetNodesByType）
- [x] 9.7 实现节点管理接口（EnableNode, DisableNode, UpdateNodeConfig）
- [x] 9.8 实现统计查询接口（GetSubscriptionStats, GetUpdateHistory）
- [x] 9.9 实现事件回调注册（OnUpdate, OnError）
- [x] 9.10 实现 Status() 模块状态查询

## 10. 错误处理与日志

- [x] 10.1 定义错误码枚举（E1001-E9999）
- [x] 10.2 实现统一异常类 SubscriptionError
- [x] 10.3 配置日志系统（级别、格式、输出目标）
- [x] 10.4 实现关键操作日志记录

## 11. 单元测试

- [ ] 11.1 编写配置加载器测试
- [ ] 11.2 编写数据库连接池测试
- [ ] 11.3 编写 URL 验证和哈希生成测试
- [ ] 11.4 编写各解析器单元测试（每种格式）
- [ ] 11.5 编写节点去重测试
- [ ] 11.6 编写增量更新逻辑测试
- [ ] 11.7 编写重试策略测试
- [ ] 11.8 编写调度器测试

## 12. 集成测试

- [ ] 12.1 编写订阅完整生命周期测试（添加→更新→删除）
- [ ] 12.2 编写失败重试流程测试
- [ ] 12.3 编写并发安全性测试
- [ ] 12.4 编写服务重启恢复测试

## 13. 文档与部署

- [x] 13.1 编写 README.md（模块说明、安装、使用）
- [x] 13.2 编写 API 文档
- [x] 13.3 创建 Dockerfile（可选）
- [x] 13.4 创建 docker-compose.yml（可选）
