# subscription-parser

多格式订阅解析能力，负责将订阅源原始内容解析为标准化的节点列表。

## ADDED Requirements

### Requirement: 自动格式检测

系统 SHALL 自动检测订阅内容的格式类型。

#### Scenario: 检测 Base64 编码格式
- **WHEN** 订阅内容为有效的 Base64 编码字符串
- **THEN** 系统识别格式为 base64
- **AND** 系统解码后继续解析

#### Scenario: 检测 Clash YAML 格式
- **WHEN** 订阅内容为有效的 YAML 格式且包含 proxies 字段
- **THEN** 系统识别格式为 clash

#### Scenario: 检测单链接协议格式
- **WHEN** 订阅内容以协议前缀开头（ss://, vmess://, vless://, trojan://, socks5://, http://）
- **THEN** 系统识别对应的协议格式

#### Scenario: 格式检测失败
- **WHEN** 订阅内容无法匹配任何已知格式
- **THEN** 系统返回错误码 E3001
- **AND** 系统记录解析失败的详细信息

### Requirement: Base64 订阅解析

系统 SHALL 解析 Base64 编码的多行代理链接。

#### Scenario: 解析 Base64 编码的 SS 链接列表
- **WHEN** 订阅内容为 Base64 编码的多行 ss:// 链接
- **THEN** 系统解码 Base64
- **AND** 系统逐行解析每个链接
- **AND** 系统返回所有成功解析的节点

#### Scenario: Base64 解码失败
- **WHEN** 订阅内容不是有效的 Base64 编码
- **THEN** 系统尝试其他格式检测

### Requirement: Clash YAML 解析

系统 SHALL 解析 Clash 格式的 YAML 配置文件。

#### Scenario: 解析 Clash proxies 字段
- **WHEN** 订阅内容为 Clash YAML 格式
- **THEN** 系统解析 proxies 字段中的所有代理配置
- **AND** 系统转换为标准化节点格式

#### Scenario: Clash 节点类型映射
- **WHEN** 解析 Clash 节点
- **THEN** 系统正确映射 type 字段（ss, ssr, vmess, socks5, http）

### Requirement: SS 协议解析

系统 SHALL 解析 Shadowsocks 协议链接（ss://）。

#### Scenario: 解析带插件的标准 SS 链接
- **WHEN** 用户提供 ss:// 链接包含 method:password@server:port 和插件参数
- **THEN** 系统解析出 server、port、method、password、plugin、plugin_opts

#### Scenario: 解析 Base64 编码的 SS 链接
- **WHEN** SS 链接的 userinfo 部分为 Base64 编码
- **THEN** 系统解码并解析各字段

### Requirement: VMess 协议解析

系统 SHALL 解析 VMess 协议链接（vmess://）。

#### Scenario: 解析标准 VMess 链接
- **WHEN** 用户提供 vmess:// 链接
- **THEN** 系统解析出 uuid、alterId、security、network、tls、ws_path、ws_headers 等字段

#### Scenario: VMess WebSocket 传输
- **WHEN** VMess 配置使用 WebSocket 传输
- **THEN** 系统正确解析 network=ws 和相关 headers

### Requirement: VLESS 协议解析

系统 SHALL 解析 VLESS 协议链接（vless://）。

#### Scenario: 解析 VLESS 链接
- **WHEN** 用户提供 vless:// 链接
- **THEN** 系统解析出 uuid、flow、security、type 等字段

### Requirement: Trojan 协议解析

系统 SHALL 解析 Trojan 协议链接（trojan://）。

#### Scenario: 解析 Trojan 链接
- **WHEN** 用户提供 trojan:// 链接
- **THEN** 系统解析出 password、server、port、sni、allowInsecure 等字段

### Requirement: SOCKS5/HTTP 代理解析

系统 SHALL 解析 SOCKS5 和 HTTP 代理链接。

#### Scenario: 解析 SOCKS5 链接
- **WHEN** 用户提供 socks5:// 链接
- **THEN** 系统解析出 server、port、username、password（如有）

#### Scenario: 解析 HTTP 代理链接
- **WHEN** 用户提供 http:// 代理链接
- **THEN** 系统解析出 server、port、username、password（如有）

### Requirement: 节点去重

系统 SHALL 对解析出的节点进行去重处理。

#### Scenario: 基于 server:port 去重
- **WHEN** 多个节点具有相同的 server 和 port
- **THEN** 系统只保留第一个出现的节点
- **AND** 系统记录去重日志

### Requirement: 节点 ID 生成

系统 SHALL 为每个节点生成唯一标识符。

#### Scenario: 生成节点 ID
- **WHEN** 解析出一个新节点
- **THEN** 系统生成 node_id = sha256(subscription_id:server:port)[:16]

### Requirement: 部分失败处理

系统 SHALL 在部分节点解析失败时继续处理其他节点。

#### Scenario: 部分节点解析失败
- **WHEN** 解析过程中某些节点格式无效
- **THEN** 系统记录失败节点的错误信息
- **AND** 系统继续处理并返回成功解析的节点
- **AND** 系统标记解析状态为 partial（如有部分失败）
