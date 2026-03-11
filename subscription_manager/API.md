# Subscription Manager API 文档

## SubscriptionManager

订阅管理模块的主接口类。

### 初始化

#### `__init__()`

创建管理器实例。

```python
manager = SubscriptionManager()
```

#### `init(config: Config = None, config_path: str = "config.yaml") -> None`

初始化模块。

**参数:**
- `config` (Config, optional): 配置对象，如果提供则直接使用
- `config_path` (str, optional): 配置文件路径，默认为 "config.yaml"

**异常:**
- `RuntimeError`: 如果已经初始化

```python
# 使用配置文件
manager.init()

# 使用配置对象
from subscription_manager import Config, DatabaseConfig
config = Config(database=DatabaseConfig(host="localhost"))
manager.init(config=config)
```

#### `start() -> None`

启动模块，开始定时更新调度。

**异常:**
- `RuntimeError`: 如果未初始化

```python
manager.start()
```

#### `stop() -> None`

停止模块，停止调度器并释放 HTTP 连接。

```python
manager.stop()
```

#### `close() -> None`

关闭模块，释放所有资源包括数据库连接。

```python
manager.close()
```

---

## 订阅管理

### `add_subscription(request: AddSubscriptionRequest) -> Subscription`

添加新订阅。

**参数:**
- `request` (AddSubscriptionRequest): 添加订阅请求

**AddSubscriptionRequest 字段:**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | str | 是 | 订阅名称 |
| url | str | 是 | 订阅 URL |
| update_interval | int | 否 | 更新间隔（秒），默认 3600 |
| tags | List[str] | 否 | 标签列表 |
| custom_headers | Dict[str, str] | 否 | 自定义请求头 |
| enabled | bool | 否 | 是否启用，默认 True |

**返回:**
- `Subscription`: 创建的订阅对象

**异常:**
- `SubscriptionError(E1001)`: 无效的订阅 URL
- `SubscriptionError(E1003)`: 订阅 URL 已存在

```python
from subscription_manager import AddSubscriptionRequest

request = AddSubscriptionRequest(
    name="我的订阅",
    url="https://example.com/subscribe",
    update_interval=3600,
    tags=["免费", "推荐"]
)
subscription = manager.add_subscription(request)
```

### `get_subscription(subscription_id: int) -> Optional[Subscription]`

根据 ID 获取订阅。

**参数:**
- `subscription_id` (int): 订阅 ID

**返回:**
- `Subscription | None`: 订阅对象，不存在则返回 None

```python
subscription = manager.get_subscription(1)
if subscription:
    print(f"订阅名称: {subscription.name}")
```

### `get_subscription_by_url(url: str) -> Optional[Subscription]`

根据 URL 获取订阅。

**参数:**
- `url` (str): 订阅 URL

**返回:**
- `Subscription | None`: 订阅对象，不存在则返回 None

```python
subscription = manager.get_subscription_by_url("https://example.com/subscribe")
```

### `update_subscription(subscription_id: int, request: UpdateSubscriptionRequest) -> Subscription`

更新订阅配置。

**参数:**
- `subscription_id` (int): 订阅 ID
- `request` (UpdateSubscriptionRequest): 更新请求

**UpdateSubscriptionRequest 字段:**
| 字段 | 类型 | 说明 |
|------|------|------|
| name | str | 订阅名称 |
| url | str | 订阅 URL |
| update_interval | int | 更新间隔（秒） |
| tags | List[str] | 标签列表 |
| custom_headers | Dict[str, str] | 自定义请求头 |
| enabled | bool | 是否启用 |

**返回:**
- `Subscription`: 更新后的订阅对象

**异常:**
- `SubscriptionError(E1002)`: 订阅不存在

```python
from subscription_manager import UpdateSubscriptionRequest

request = UpdateSubscriptionRequest(
    name="新名称",
    update_interval=7200
)
subscription = manager.update_subscription(1, request)
```

### `delete_subscription(subscription_id: int) -> bool`

删除订阅及其所有节点。

**参数:**
- `subscription_id` (int): 订阅 ID

**返回:**
- `bool`: 删除成功返回 True

**异常:**
- `SubscriptionError(E1002)`: 订阅不存在

```python
manager.delete_subscription(1)
```

### `list_subscriptions(filter: SubscriptionFilter = None) -> tuple`

查询订阅列表。

**参数:**
- `filter` (SubscriptionFilter, optional): 过滤条件

**SubscriptionFilter 字段:**
| 字段 | 类型 | 说明 |
|------|------|------|
| status | str | 订阅状态过滤 |
| tags | List[str] | 标签过滤 |
| enabled | bool | 启用状态过滤 |
| limit | int | 返回数量限制 |
| offset | int | 偏移量 |

**返回:**
- `tuple`: (List[Subscription], int) 订阅列表和总数

```python
subscriptions, total = manager.list_subscriptions()
print(f"共 {total} 个订阅")
for sub in subscriptions:
    print(f"- {sub.name}: {sub.status}")
```

---

## 手动更新

### `update_now(subscription_id: int) -> UpdateResult`

手动触发单个订阅更新。

**参数:**
- `subscription_id` (int): 订阅 ID

**返回:**
- `UpdateResult`: 更新结果

**UpdateResult 字段:**
| 字段 | 类型 | 说明 |
|------|------|------|
| subscription_id | int | 订阅 ID |
| success | bool | 是否成功 |
| added_count | int | 新增节点数 |
| removed_count | int | 移除节点数 |
| unchanged_count | int | 未变更节点数 |
| total_nodes | int | 总节点数 |
| error_message | str | 错误信息（失败时） |
| updated_at | datetime | 更新时间 |

**异常:**
- `SubscriptionError(E1002)`: 订阅不存在

```python
result = manager.update_now(1)
print(f"新增: {result.added_count}, 移除: {result.removed_count}")
```

### `update_all() -> Dict[int, UpdateResult]`

手动触发所有活跃订阅更新。

**返回:**
- `Dict[int, UpdateResult]`: 订阅 ID 到更新结果的映射

```python
results = manager.update_all()
for sub_id, result in results.items():
    print(f"订阅 {sub_id}: {'成功' if result.success else '失败'}")
```

---

## 节点查询

### `get_nodes(subscription_id: int, filter: NodeFilter = None) -> List[Node]`

获取订阅下的节点。

**参数:**
- `subscription_id` (int): 订阅 ID
- `filter` (NodeFilter, optional): 过滤条件

**NodeFilter 字段:**
| 字段 | 类型 | 说明 |
|------|------|------|
| node_type | str | 节点类型过滤 |
| enabled | bool | 启用状态过滤 |
| limit | int | 返回数量限制 |
| offset | int | 偏移量 |

**返回:**
- `List[Node]`: 节点列表

```python
nodes = manager.get_nodes(1)
for node in nodes:
    print(f"{node.name}: {node.server}:{node.port}")
```

### `get_node(node_id: str) -> Optional[Node]`

获取单个节点。

**参数:**
- `node_id` (str): 节点 ID

**返回:**
- `Node | None`: 节点对象，不存在则返回 None

```python
node = manager.get_node("abc123def456")
```

### `get_all_nodes(filter: NodeFilter = None) -> List[Node]`

获取所有节点。

**参数:**
- `filter` (NodeFilter, optional): 过滤条件

**返回:**
- `List[Node]`: 节点列表

```python
nodes = manager.get_all_nodes()
print(f"共 {len(nodes)} 个节点")
```

### `get_nodes_by_type(node_type: str) -> List[Node]`

按类型获取节点。

**参数:**
- `node_type` (str): 节点类型（ss, ssr, vmess, vless, trojan, socks5, http）

**返回:**
- `List[Node]`: 节点列表

```python
vmess_nodes = manager.get_nodes_by_type("vmess")
ss_nodes = manager.get_nodes_by_type("ss")
```

---

## 节点管理

### `enable_node(node_id: str) -> bool`

启用节点。

**参数:**
- `node_id` (str): 节点 ID

**返回:**
- `bool`: 成功返回 True

**异常:**
- `SubscriptionError(E4001)`: 节点不存在

```python
manager.enable_node("abc123def456")
```

### `disable_node(node_id: str) -> bool`

禁用节点。

**参数:**
- `node_id` (str): 节点 ID

**返回:**
- `bool`: 成功返回 True

```python
manager.disable_node("abc123def456")
```

### `update_node_config(node_id: str, config: dict) -> bool`

更新节点配置。

**参数:**
- `node_id` (str): 节点 ID
- `config` (dict): 新配置（合并到现有配置）

**返回:**
- `bool`: 成功返回 True

```python
manager.update_node_config("abc123def456", {
    "timeout": 30,
    "udp_relay": True
})
```

---

## 统计查询

### `get_subscription_stats(subscription_id: int) -> Optional[SubscriptionStats]`

获取订阅统计信息。

**参数:**
- `subscription_id` (int): 订阅 ID

**返回:**
- `SubscriptionStats | None`: 统计信息

**SubscriptionStats 字段:**
| 字段 | 类型 | 说明 |
|------|------|------|
| subscription_id | int | 订阅 ID |
| total_nodes | int | 总节点数 |
| active_nodes | int | 活跃节点数 |
| enabled_nodes | int | 启用节点数 |
| last_update_time | datetime | 最后更新时间 |
| last_success_time | datetime | 最后成功更新时间 |
| fetch_count | int | 获取次数 |
| error_count | int | 错误次数 |

```python
stats = manager.get_subscription_stats(1)
print(f"总节点: {stats.total_nodes}, 启用: {stats.enabled_nodes}")
```

### `get_update_history(subscription_id: int, limit: int = 10) -> List[UpdateResult]`

获取更新历史。

**参数:**
- `subscription_id` (int): 订阅 ID
- `limit` (int, optional): 返回数量，默认 10

**返回:**
- `List[UpdateResult]`: 更新历史列表

```python
history = manager.get_update_history(1, limit=5)
for record in history:
    print(f"{record.updated_at}: 新增 {record.added_count}")
```

---

## 事件回调

### `on_update(callback: Callable[[UpdateEvent], None]) -> None`

注册更新事件回调。

**参数:**
- `callback` (Callable[[UpdateEvent], None]): 回调函数

**UpdateEvent 字段:**
| 字段 | 类型 | 说明 |
|------|------|------|
| subscription_id | int | 订阅 ID |
| subscription_name | str | 订阅名称 |
| success | bool | 是否成功 |
| added_count | int | 新增节点数 |
| removed_count | int | 移除节点数 |
| total_nodes | int | 总节点数 |
| updated_at | datetime | 更新时间 |

```python
def handle_update(event):
    print(f"订阅 {event.subscription_name} 更新完成")
    print(f"新增: {event.added_count}, 移除: {event.removed_count}")

manager.on_update(handle_update)
```

### `on_error(callback: Callable[[ErrorEvent], None]) -> None`

注册错误事件回调。

**参数:**
- `callback` (Callable[[ErrorEvent], None]): 回调函数

**ErrorEvent 字段:**
| 字段 | 类型 | 说明 |
|------|------|------|
| subscription_id | int | 订阅 ID |
| subscription_name | str | 订阅名称 |
| error_code | str | 错误码 |
| error_message | str | 错误信息 |
| occurred_at | datetime | 发生时间 |

```python
def handle_error(event):
    print(f"订阅 {event.subscription_name} 更新失败: {event.error_message}")

manager.on_error(handle_error)
```

---

## 状态查询

### `status() -> dict`

获取模块状态。

**返回:**
- `dict`: 状态信息

```python
status = manager.status()
# {
#     "initialized": true,
#     "running": true,
#     "scheduler_running": true,
#     "last_scan_time": "2024-01-15T10:30:00"
# }
```

---

## 数据模型

### Subscription

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 订阅 ID |
| name | str | 订阅名称 |
| url | str | 订阅 URL |
| url_hash | str | URL 哈希 |
| status | str | 状态（active/updating/error/inactive） |
| update_interval | int | 更新间隔（秒） |
| next_update_time | datetime | 下次更新时间 |
| last_update_time | datetime | 最后更新时间 |
| last_success_time | datetime | 最后成功时间 |
| last_error | str | 最后错误信息 |
| fetch_count | int | 获取次数 |
| error_count | int | 错误次数 |
| total_nodes | int | 总节点数 |
| tags | List[str] | 标签列表 |
| custom_headers | dict | 自定义请求头 |
| enabled | bool | 是否启用 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

### Node

| 字段 | 类型 | 说明 |
|------|------|------|
| id | str | 节点 ID（16位哈希） |
| subscription_id | int | 订阅 ID |
| name | str | 节点名称 |
| node_type | str | 节点类型 |
| server | str | 服务器地址 |
| port | int | 端口 |
| config | dict | 节点配置 |
| country | str | 国家 |
| region | str | 地区 |
| city | str | 城市 |
| enabled | bool | 是否启用 |
| version | int | 版本号（乐观锁） |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |
| deleted_at | datetime | 删除时间（软删除） |

---

## 异常

### SubscriptionError

所有订阅管理相关错误的基类。

**属性:**
- `code` (str): 错误码
- `message` (str): 错误信息

```python
from subscription_manager import SubscriptionError, ErrorCode

try:
    manager.add_subscription(request)
except SubscriptionError as e:
    if e.code == ErrorCode.INVALID_URL:
        print("无效的 URL")
    elif e.code == ErrorCode.SUBSCRIPTION_EXISTS:
        print("订阅已存在")
```

### ErrorCode

| 错误码常量 | 值 | 说明 |
|------------|-----|------|
| INVALID_URL | E1001 | 无效的订阅 URL |
| SUBSCRIPTION_NOT_FOUND | E1002 | 订阅不存在 |
| SUBSCRIPTION_EXISTS | E1003 | 订阅已存在 |
| FETCH_FAILED | E2001 | 订阅获取失败 |
| EMPTY_RESPONSE | E2002 | 订阅内容为空 |
| RESPONSE_TOO_LARGE | E2003 | 响应超过大小限制 |
| UNKNOWN_FORMAT | E3001 | 无法识别的订阅格式 |
| PARSE_FAILED | E3002 | 节点解析失败 |
| NODE_NOT_FOUND | E4001 | 节点不存在 |
| DATABASE_ERROR | E5001 | 数据库操作失败 |
| UNKNOWN_ERROR | E9999 | 未知错误 |

---

## 上下文管理器

SubscriptionManager 支持上下文管理器协议。

```python
from subscription_manager import SubscriptionManager

with SubscriptionManager() as manager:
    # 自动调用 init() 和 start()
    nodes = manager.get_all_nodes()
    # 退出时自动调用 close()
```

也可以分开使用：

```python
with SubscriptionManager() as manager:
    manager.init(config=my_config)
    manager.start()
    # ... 操作
    # 退出时调用 close()
```
