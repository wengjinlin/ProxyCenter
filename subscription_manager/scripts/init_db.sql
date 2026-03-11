-- ============================================
-- Subscription Manager - 数据库初始化脚本
-- 数据库: MySQL 8.0+
-- 字符集: utf8mb4
-- ============================================

-- 设置字符集
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ============================================
-- 1. 订阅表 (subscriptions)
-- ============================================
DROP TABLE IF EXISTS `subscriptions`;
CREATE TABLE `subscriptions` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `url` VARCHAR(2048) NOT NULL COMMENT '订阅URL',
    `url_hash` BINARY(32) GENERATED ALWAYS AS (UNHEX(SHA2(`url`, 256))) STORED COMMENT 'URL哈希（用于快速查找）',
    `name` VARCHAR(255) NOT NULL COMMENT '订阅名称',
    `type` VARCHAR(50) DEFAULT 'auto' COMMENT '订阅类型: auto/base64/clash/sip002',
    `status` VARCHAR(20) DEFAULT 'active' COMMENT '状态: active/updating/error/inactive',
    `update_interval` INT UNSIGNED DEFAULT 3600 COMMENT '更新间隔（秒）',
    `auto_update` TINYINT(1) DEFAULT 1 COMMENT '是否自动更新',
    `retry_times` TINYINT UNSIGNED DEFAULT 3 COMMENT '失败重试次数',
    `timeout` INT UNSIGNED DEFAULT 30 COMMENT '请求超时（秒）',
    `user_agent` VARCHAR(512) DEFAULT '' COMMENT '自定义User-Agent',
    `total_nodes` INT UNSIGNED DEFAULT 0 COMMENT '节点总数',
    `fetch_count` INT UNSIGNED DEFAULT 0 COMMENT '获取次数',
    `fail_count` INT UNSIGNED DEFAULT 0 COMMENT '失败次数',
    `consecutive_fails` TINYINT UNSIGNED DEFAULT 0 COMMENT '连续失败次数',
    `last_fetch_time` DATETIME(3) DEFAULT NULL COMMENT '最后获取时间',
    `last_success_time` DATETIME(3) DEFAULT NULL COMMENT '最后成功时间',
    `last_fail_time` DATETIME(3) DEFAULT NULL COMMENT '最后失败时间',
    `last_fail_reason` VARCHAR(512) DEFAULT NULL COMMENT '最后失败原因',
    `next_update_time` DATETIME(3) DEFAULT NULL COMMENT '下次更新时间',
    `extra_config` JSON DEFAULT NULL COMMENT '扩展配置（JSON）',
    `remark` VARCHAR(500) DEFAULT NULL COMMENT '备注',
    `created_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    `updated_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
    `version` INT UNSIGNED DEFAULT 1 COMMENT '版本号（乐观锁）',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_url_hash` (`url_hash`),
    KEY `idx_status` (`status`),
    KEY `idx_auto_update` (`auto_update`),
    KEY `idx_next_update_time` (`next_update_time`),
    KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订阅表';

-- ============================================
-- 2. 节点表 (nodes)
-- ============================================
DROP TABLE IF EXISTS `nodes`;
CREATE TABLE `nodes` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `node_id` VARCHAR(32) NOT NULL COMMENT '节点唯一标识（SHA256前16位）',
    `subscription_id` BIGINT UNSIGNED NOT NULL COMMENT '所属订阅ID',
    `group_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '所属分组ID',
    `type` VARCHAR(20) NOT NULL COMMENT '节点类型: ss/ssr/vmess/vless/trojan/socks5/http',
    `name` VARCHAR(255) NOT NULL COMMENT '节点名称',
    `server` VARCHAR(255) NOT NULL COMMENT '服务器地址',
    `port` SMALLINT UNSIGNED NOT NULL COMMENT '端口',
    `config` JSON NOT NULL COMMENT '节点配置（JSON）',
    `enabled` TINYINT(1) DEFAULT 1 COMMENT '是否启用',
    `status` VARCHAR(20) DEFAULT 'unknown' COMMENT '状态: unknown/alive/dead',
    `weight` INT DEFAULT 1 COMMENT '权重',
    `latency` INT UNSIGNED DEFAULT NULL COMMENT '延迟（ms）',
    `speed` BIGINT UNSIGNED DEFAULT NULL COMMENT '速度（bytes/s）',
    `loss_rate` DECIMAL(5,2) DEFAULT NULL COMMENT '丢包率（%）',
    `last_check_time` DATETIME(3) DEFAULT NULL COMMENT '最后检测时间',
    `upload_total` BIGINT UNSIGNED DEFAULT 0 COMMENT '总上传量（bytes）',
    `download_total` BIGINT UNSIGNED DEFAULT 0 COMMENT '总下载量（bytes）',
    `last_used_time` DATETIME(3) DEFAULT NULL COMMENT '最后使用时间',
    `country` VARCHAR(10) DEFAULT NULL COMMENT '国家代码',
    `region` VARCHAR(50) DEFAULT NULL COMMENT '地区',
    `city` VARCHAR(50) DEFAULT NULL COMMENT '城市',
    `isp` VARCHAR(100) DEFAULT NULL COMMENT 'ISP信息',
    `extra` JSON DEFAULT NULL COMMENT '扩展信息（JSON）',
    `remark` VARCHAR(500) DEFAULT NULL COMMENT '备注',
    `created_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    `updated_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
    `deleted_at` DATETIME(3) DEFAULT NULL COMMENT '软删除时间',
    `version` INT UNSIGNED DEFAULT 1 COMMENT '版本号（乐观锁）',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_node_id` (`node_id`),
    KEY `idx_subscription_id` (`subscription_id`),
    KEY `idx_type` (`type`),
    KEY `idx_server_port` (`server`, `port`),
    KEY `idx_enabled` (`enabled`),
    KEY `idx_status` (`status`),
    KEY `idx_deleted_at` (`deleted_at`),
    KEY `idx_created_at` (`created_at`),
    KEY `idx_weight_latency` (`weight` DESC, `latency` ASC),
    CONSTRAINT `fk_nodes_subscription` FOREIGN KEY (`subscription_id`)
        REFERENCES `subscriptions` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='节点表';

-- ============================================
-- 3. 更新历史表 (update_history)
-- ============================================
DROP TABLE IF EXISTS `update_history`;
CREATE TABLE `update_history` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `subscription_id` BIGINT UNSIGNED NOT NULL COMMENT '订阅ID',
    `update_id` VARCHAR(36) NOT NULL COMMENT '更新唯一标识（UUID）',
    `update_type` VARCHAR(20) DEFAULT 'auto' COMMENT '更新类型: auto/manual',
    `status` VARCHAR(20) NOT NULL COMMENT '状态: success/failed/partial',
    `previous_count` INT UNSIGNED DEFAULT 0 COMMENT '更新前节点数',
    `current_count` INT UNSIGNED DEFAULT 0 COMMENT '更新后节点数',
    `added_count` INT UNSIGNED DEFAULT 0 COMMENT '新增节点数',
    `removed_count` INT UNSIGNED DEFAULT 0 COMMENT '移除节点数',
    `changed_count` INT UNSIGNED DEFAULT 0 COMMENT '变更节点数',
    `added_nodes` JSON DEFAULT NULL COMMENT '新增节点ID列表',
    `removed_nodes` JSON DEFAULT NULL COMMENT '移除节点ID列表',
    `changed_nodes` JSON DEFAULT NULL COMMENT '变更节点ID列表',
    `fetch_duration_ms` INT UNSIGNED DEFAULT NULL COMMENT '获取耗时（ms）',
    `parse_duration_ms` INT UNSIGNED DEFAULT NULL COMMENT '解析耗时（ms）',
    `total_duration_ms` INT UNSIGNED DEFAULT NULL COMMENT '总耗时（ms）',
    `data_size_bytes` BIGINT UNSIGNED DEFAULT NULL COMMENT '数据大小（bytes）',
    `http_status` SMALLINT UNSIGNED DEFAULT NULL COMMENT 'HTTP状态码',
    `retry_count` TINYINT UNSIGNED DEFAULT 0 COMMENT '重试次数',
    `error_code` VARCHAR(20) DEFAULT NULL COMMENT '错误码',
    `error_message` VARCHAR(1000) DEFAULT NULL COMMENT '错误信息',
    `start_time` DATETIME(3) DEFAULT NULL COMMENT '开始时间',
    `end_time` DATETIME(3) DEFAULT NULL COMMENT '结束时间',
    `created_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_subscription_id` (`subscription_id`),
    KEY `idx_update_id` (`update_id`),
    KEY `idx_status` (`status`),
    KEY `idx_start_time` (`start_time`),
    KEY `idx_created_at` (`created_at`),
    CONSTRAINT `fk_history_subscription` FOREIGN KEY (`subscription_id`)
        REFERENCES `subscriptions` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='更新历史表';

-- ============================================
-- 4. 节点延迟历史表 (node_latency_history)
-- ============================================
DROP TABLE IF EXISTS `node_latency_history`;
CREATE TABLE `node_latency_history` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `node_id` VARCHAR(32) NOT NULL COMMENT '节点ID',
    `check_time` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '检测时间',
    `latency` INT UNSIGNED DEFAULT NULL COMMENT '延迟（ms）',
    `speed` BIGINT UNSIGNED DEFAULT NULL COMMENT '速度（bytes/s）',
    `loss_rate` DECIMAL(5,2) DEFAULT NULL COMMENT '丢包率（%）',
    `status` VARCHAR(20) DEFAULT 'unknown' COMMENT '状态: alive/dead/unknown',
    `error_message` VARCHAR(500) DEFAULT NULL COMMENT '错误信息',
    PRIMARY KEY (`id`),
    KEY `idx_node_id` (`node_id`),
    KEY `idx_check_time` (`check_time`),
    CONSTRAINT `fk_latency_node` FOREIGN KEY (`node_id`)
        REFERENCES `nodes` (`node_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='节点延迟历史表';

-- ============================================
-- 5. 系统配置表 (system_config)
-- ============================================
DROP TABLE IF EXISTS `system_config`;
CREATE TABLE `system_config` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `config_key` VARCHAR(100) NOT NULL COMMENT '配置键',
    `config_value` TEXT COMMENT '配置值',
    `config_type` VARCHAR(20) DEFAULT 'string' COMMENT '值类型: string/int/float/bool/json',
    `description` VARCHAR(500) DEFAULT NULL COMMENT '配置描述',
    `created_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    `updated_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_config_key` (`config_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='系统配置表';

-- 插入默认配置
INSERT INTO `system_config` (`config_key`, `config_value`, `config_type`, `description`) VALUES
('update.scan_interval', '300', 'int', '订阅扫描间隔（秒）'),
('update.max_concurrent', '1', 'int', '最大并发更新数'),
('update.auto_update_on_start', 'true', 'bool', '启动时自动检查更新'),
('parser.max_nodes', '1000', 'int', '单订阅最大节点数'),
('parser.dedup_enabled', 'true', 'bool', '启用节点去重'),
('retry.max_attempts', '3', 'int', '最大重试次数'),
('retry.initial_interval', '60', 'int', '初始重试间隔（秒）'),
('retry.multiplier', '2', 'int', '重试间隔乘数'),
('retry.max_interval', '3600', 'int', '最大重试间隔（秒）'),
('retry.jitter', '0.1', 'float', '随机抖动比例'),
('fetcher.timeout', '30', 'int', '请求超时（秒）'),
('fetcher.max_response_size', '10485760', 'int', '最大响应大小（bytes）'),
('fetcher.max_redirects', '5', 'int', '最大重定向次数');

-- ============================================
-- 6. 审计日志表 (audit_log)
-- ============================================
DROP TABLE IF EXISTS `audit_log`;
CREATE TABLE `audit_log` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `action` VARCHAR(50) NOT NULL COMMENT '操作类型',
    `resource_type` VARCHAR(50) NOT NULL COMMENT '资源类型: subscription/node/config',
    `resource_id` VARCHAR(100) DEFAULT NULL COMMENT '资源ID',
    `old_value` JSON DEFAULT NULL COMMENT '旧值',
    `new_value` JSON DEFAULT NULL COMMENT '新值',
    `operator` VARCHAR(100) DEFAULT 'system' COMMENT '操作者',
    `ip_address` VARCHAR(45) DEFAULT NULL COMMENT 'IP地址',
    `user_agent` VARCHAR(512) DEFAULT NULL COMMENT 'User-Agent',
    `created_at` DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_action` (`action`),
    KEY `idx_resource` (`resource_type`, `resource_id`),
    KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='审计日志表';

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================
-- 完成
-- ============================================
-- 创建的表:
--   1. subscriptions     - 订阅表
--   2. nodes             - 节点表
--   3. update_history    - 更新历史表
--   4. node_latency_history - 节点延迟历史表
--   5. system_config     - 系统配置表
--   6. audit_log         - 审计日志表
-- ============================================
