
"""
审计日志模块：异步记录用户操作日志到 PostgreSQL。

包含自动建表功能，日志写入失败不阻塞主流程。
"""

import json
import logging
import os

import asyncpg

logger = logging.getLogger(__name__)

# 数据库连接配置（从环境变量读取，带默认值）
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "difyai123456"),
    "database": os.getenv("DB_NAME", "dify"),
}

# 建表 SQL（如果表不存在则自动创建）
_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS audit_logs (
    id          BIGSERIAL PRIMARY KEY,
    user_id     VARCHAR(255) NOT NULL,
    action      VARCHAR(50) NOT NULL,
    detail      TEXT,
    result      TEXT,
    version_info JSONB,
    ip_address  VARCHAR(45),
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
"""

# 插入 SQL
_INSERT_SQL = """
INSERT INTO audit_logs (user_id, action, detail, result, version_info, ip_address)
VALUES ($1, $2, $3, $4, $5::jsonb, $6)
"""


async def _ensure_table(pool: asyncpg.Pool) -> None:
    """确保 audit_logs 表已创建（幂等操作）"""
    try:
        async with pool.acquire() as conn:
            await conn.execute(_CREATE_TABLE_SQL)
    except Exception as e:
        logger.warning("创建审计日志表失败: %s", e)


async def log_audit(
    user_id: str,
    action: str,
    detail: str,
    result: str,
    version_info: dict | None = None,
    ip_address: str | None = None,
) -> None:
    """
    异步记录审计日志到 PostgreSQL。

    参数：
        user_id:     操作人 ID
        action:      操作类型（upload_document / ask_question）
        detail:      操作详情（文件名称或清洗后的问题）
        result:      操作结果（success / 错误信息 / 答案摘要）
        version_info: 版本元数据字典（可选，仅上传时使用）
        ip_address:   来访 IP 地址（可选）
    """
    try:
        # 创建连接池（每个请求创建一次，用完后自动关闭）
        pool = await asyncpg.create_pool(**DB_CONFIG, min_size=1, max_size=2)
        if pool is None:
            logger.error("无法创建数据库连接池，审计日志写入中止")
            return

        try:
            # 确保表存在
            await _ensure_table(pool)

            # 执行插入
            version_json = json.dumps(version_info) if version_info else None
            async with pool.acquire() as conn:
                await conn.execute(
                    _INSERT_SQL,
                    user_id,
                    action,
                    detail,
                    result,
                    version_json,
                    ip_address,
                )
            logger.info("审计日志写入成功: user=%s action=%s", user_id, action)
        finally:
            await pool.close()

    except Exception as e:
        # 日志写入失败不阻塞主流程，仅打印错误
        logger.error("审计日志写入失败: %s", e)
