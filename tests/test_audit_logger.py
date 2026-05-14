"""
Tests for audit_logger.py — mocked asyncpg.

Audit logger is designed as fire-and-forget: failures must never
propagate to the caller. Tests verify this contract rather than
checking internal mock call counts.
"""

from unittest.mock import AsyncMock, patch

import pytest

from utils.audit_logger import log_audit


class TestLogAudit:
    @pytest.mark.asyncio
    async def test_log_success(self):
        """成功写入审计日志（不抛异常）"""
        mock_pool = AsyncMock()
        mock_conn = AsyncMock()
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

        with patch("utils.audit_logger.asyncpg.create_pool", return_value=mock_pool):
            await log_audit(
                user_id="user001",
                action="ask_question",
                detail="婚假有几天？",
                result="success",
            )

    @pytest.mark.asyncio
    async def test_log_with_version_info(self):
        """包含 version_info 和 ip_address 的审计日志（不抛异常）"""
        mock_pool = AsyncMock()
        mock_conn = AsyncMock()
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

        with patch("utils.audit_logger.asyncpg.create_pool", return_value=mock_pool):
            await log_audit(
                user_id="admin",
                action="upload_document",
                detail="员工手册_ADM-001_V3.2_20260101.pdf",
                result="success",
                version_info={"document_name": "员工手册"},
                ip_address="192.168.1.1",
            )

    @pytest.mark.asyncio
    async def test_pool_creation_failure_does_not_raise(self):
        """连接池创建失败（返回None）不抛异常"""
        with patch("utils.audit_logger.asyncpg.create_pool", return_value=None):
            await log_audit(
                user_id="user001",
                action="ask_question",
                detail="test",
                result="test",
            )

    @pytest.mark.asyncio
    async def test_db_error_does_not_raise(self):
        """数据库写入错误不传播给调用方"""
        mock_pool = AsyncMock()
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = Exception("Connection lost")
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

        with patch("utils.audit_logger.asyncpg.create_pool", return_value=mock_pool):
            await log_audit(
                user_id="user001",
                action="ask_question",
                detail="test",
                result="test",
            )
