# Subscription Manager - 订阅管理模块

ProxyCenter 的代理订阅管理模块，用于自动获取、解析和存储来自多个订阅源的代理节点信息。

## 功能特性

- **订阅源管理**: 支持添加、修改、删除、查询订阅
- **自动获取**: HTTP/HTTPS 协议获取订阅内容，支持重试机制
- **多格式解析**: 支持 Base64、Clash YAML、SS、SSR、VMess、VLESS、Trojan、SOCKS5、HTTP 等协议格式
- **节点存储**: 增量更新、去重、软删除
- **定时更新**: 自动定时拉取订阅
- **事件回调**: 支持更新完成和错误通知

## 安装

### 依赖要求

- Python 3.8+
- MySQL 8.0+

### 安装依赖

```bash
pip install -r requirements.txt
```

### 数据库初始化

```bash
mysql -u root -p proxy_center < subscription_manager/scripts/init_db.sql
```

## 配置

### 配置文件

复制配置模板并修改：

```bash
cp config.yaml.example config.yaml
```

### 配置项说明

```yaml
subscription_manager:
  database:
    host: localhost           # 数据库主机
    port: 3306               # 数据库端口
    user: root               # 数据库用户
    password: ""             # 数据库密码
    database: proxy_center   # 数据库名
    charset: utf8mb4
    max_connections: 100     # 最大连接数
    min_cached: 10           # 最小缓存连接数

  updater:
    scan_interval: 300       # 扫描间隔（秒）
    max_concurrent: 1        # 最大并发更新数
    auto_update_on_start: true  # 启动时自动检查更新

  parser:
    max_nodes: 1000          # 单订阅最大节点数
    dedup_enabled: true      # 启用节点去重

  retry:
    max_attempts: 3          # 最大重试次数
    initial_interval: 60     # 初始重试间隔（秒）
    multiplier: 2            # 间隔乘数
    max_interval: 3600       # 最大重试间隔（秒）
    jitter: 0.1              # 随机抖动比例

  logging:
    level: INFO              # 日志级别
    format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### 环境变量覆盖

支持通过环境变量覆盖配置项：

```bash
export DB_HOST=192.168.1.100
export DB_PORT=3306
export DB_USER=proxy
export DB_PASSWORD=secret
export LOG_LEVEL=DEBUG
```

## 使用方法

### 基本使用

```python
from subscription_manager import SubscriptionManager, AddSubscriptionRequest

# 创建管理器实例
manager = SubscriptionManager()

# 初始化（使用默认配置文件 config.yaml）
manager.init()

# 或使用自定义配置
from subscription_manager import Config, DatabaseConfig
config = Config(
    database=DatabaseConfig(
        host="localhost",
        port=3306,
        user="root",
        password="secret",
        database="proxy_center"
    )
)
manager.init(config=config)

# 启动服务
manager.start()

# 添加订阅
request = AddSubscriptionRequest(
    name="我的订阅",
    url="https://example.com/subscribe",
    update_interval=3600  # 每小时更新
)
subscription = manager.add_subscription(request)
print(f"订阅 ID: {subscription.id}")

# 获取所有节点
nodes = manager.get_all_nodes()
for node in nodes:
    print(f"{node.name}: {node.server}:{node.port}")

# 手动触发更新
result = manager.update_now(subscription.id)
print(f"更新结果: 新增 {result.added_count}, 移除 {result.removed_count}")

# 停止服务
manager.stop()
```

### 上下文管理器

```python
from subscription_manager import SubscriptionManager

with SubscriptionManager() as manager:
    # 自动初始化和启动
    nodes = manager.get_all_nodes()
    # 自动停止和清理
```

### 事件回调

```python
def on_update(event):
    print(f"订阅 {event.subscription_id} 更新完成")
    print(f"新增: {event.added_count}, 移除: {event.removed_count}")

def on_error(event):
    print(f"订阅 {event.subscription_id} 更新失败: {event.error_message}")

manager.on_update(on_update)
manager.on_error(on_error)
```

### 节点管理

```python
# 按订阅获取节点
nodes = manager.get_nodes(subscription_id=1)

# 按类型获取节点
ss_nodes = manager.get_nodes_by_type("ss")

# 禁用节点
manager.disable_node(node_id="abc123")

# 启用节点
manager.enable_node(node_id="abc123")

# 更新节点配置
manager.update_node_config(node_id="abc123", config={"timeout": 30})
```

### 查询统计

```python
# 获取订阅统计
stats = manager.get_subscription_stats(subscription_id=1)
print(f"总节点数: {stats.total_nodes}")
print(f"活跃节点数: {stats.active_nodes}")

# 获取更新历史
history = manager.get_update_history(subscription_id=1, limit=10)
for record in history:
    print(f"{record.updated_at}: 新增 {record.added_count}, 移除 {record.removed_count}")
```

## 支持的协议格式

| 协议 | 格式 | 说明 |
|------|------|------|
| Base64 | Base64 编码 | 多行代理链接的 Base64 编码 |
| Clash | YAML | Clash 配置文件格式 |
| Shadowsocks | ss:// | Shadowsocks 协议 |
| ShadowsocksR | ssr:// | ShadowsocksR 协议 |
| VMess | vmess:// | V2Ray VMess 协议 |
| VLESS | vless:// | V2Ray VLESS 协议 |
| Trojan | trojan:// | Trojan 协议 |
| SOCKS5 | socks5:// | SOCKS5 代理协议 |
| HTTP | http:// | HTTP 代理协议 |

## 模块状态查询

```python
status = manager.status()
print(status)
# {
#     "initialized": true,
#     "running": true,
#     "scheduler_running": true,
#     "last_scan_time": "2024-01-15T10:30:00"
# }
```

## 错误处理

```python
from subscription_manager import SubscriptionError, ErrorCode

try:
    manager.add_subscription(request)
except SubscriptionError as e:
    print(f"错误码: {e.code}")
    print(f"错误信息: {e.message}")
```

### 错误码说明

| 错误码 | 说明 |
|--------|------|
| E1001 | 无效的订阅 URL |
| E1002 | 订阅不存在 |
| E1003 | 订阅已存在 |
| E2001 | 订阅获取失败 |
| E2002 | 订阅内容为空 |
| E2003 | 响应超过大小限制 |
| E3001 | 无法识别的订阅格式 |
| E3002 | 节点解析失败 |
| E4001 | 节点不存在 |
| E5001 | 数据库操作失败 |
| E9999 | 未知错误 |

## 目录结构

```
subscription_manager/
├── __init__.py          # 模块入口
├── manager.py           # SubscriptionManager 主接口
├── database.py          # 数据库连接池管理
├── exceptions.py        # 错误码和异常定义
├── utils.py             # 工具函数
├── config_loader.py     # 配置加载器
├── database/
│   ├── __init__.py
│   └── connection.py    # DBUtils 连接池封装
├── models/
│   ├── subscription.py  # Subscription 数据模型
│   ├── node.py          # Node 数据模型
│   ├── update_result.py # UpdateResult 数据模型
│   ├── events.py        # UpdateEvent/ErrorEvent 事件
│   └── config.py        # 配置数据类
├── repositories/
│   ├── subscription_repository.py
│   ├── node_repository.py
│   └── history_repository.py
├── services/
│   ├── subscription_service.py
│   ├── fetcher_service.py
│   ├── parser_service.py
│   ├── node_service.py
│   └── scheduler_service.py
├── parsers/
│   ├── base.py          # BaseParser 基类
│   ├── detector.py      # 格式自动检测
│   ├── base64_parser.py
│   ├── clash_parser.py
│   ├── ss_parser.py
│   ├── ssr_parser.py
│   ├── vmess_parser.py
│   ├── vless_parser.py
│   ├── trojan_parser.py
│   ├── socks5_parser.py
│   └── http_parser.py
└── scripts/
    └── init_db.sql      # 数据库初始化脚本
```

## 许可证

MIT License
