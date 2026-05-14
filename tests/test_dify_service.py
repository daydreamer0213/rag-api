"""
Tests for dify_service.py — mocked httpx.AsyncClient.
"""

from unittest.mock import AsyncMock, patch

import httpx
import pytest

from services.dify_service import upload_to_dify, query_from_dify


class TestUploadToDify:
    @pytest.mark.asyncio
    async def test_missing_config_returns_early(self):
        from services import dify_service
        dify_service.DIFY_DATASET_API_KEY = ""
        dify_service.DIFY_DATASET_ID = ""

        result = await upload_to_dify("some text", {"document_name": "test"})

        assert result["success"] is False
        assert "配置不完整" in result["error"]

    @pytest.mark.asyncio
    async def test_upload_success(self):
        mock_response = AsyncMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "document": {
                "id": "doc-456",
                "data_source_info": {"upload_file_id": "file-123"},
            }
        }

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        # async with client: returns client itself
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response

        with patch("services.dify_service.httpx.AsyncClient", return_value=mock_client):
            from services import dify_service
            dify_service.DIFY_DATASET_API_KEY = "test-key"
            dify_service.DIFY_DATASET_ID = "test-dataset"

            result = await upload_to_dify("some text", {
                "document_name": "员工手册",
                "document_id": "ADM-001",
                "version": "3.2",
                "effective_date": "2026-01-01",
            })

        assert result["success"] is True
        assert result["dify_document_id"] == "doc-456"
        assert result["dify_file_id"] == "file-123"

    @pytest.mark.asyncio
    async def test_upload_http_error(self):
        mock_response = AsyncMock(spec=httpx.Response)
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response

        with patch("services.dify_service.httpx.AsyncClient", return_value=mock_client):
            from services import dify_service
            dify_service.DIFY_DATASET_API_KEY = "bad-key"
            dify_service.DIFY_DATASET_ID = "test-dataset"

            result = await upload_to_dify("some text", {})

        assert result["success"] is False
        assert "创建文档失败" in result["error"]

    @pytest.mark.asyncio
    async def test_upload_network_error(self):
        with patch("services.dify_service.httpx.AsyncClient",
                   side_effect=httpx.RequestError("Network error")):
            from services import dify_service
            dify_service.DIFY_DATASET_API_KEY = "test-key"
            dify_service.DIFY_DATASET_ID = "test-dataset"

            result = await upload_to_dify("text", {})

        assert result["success"] is False
        assert result["dify_file_id"] is None


class TestQueryFromDify:
    @pytest.mark.asyncio
    async def test_missing_config_returns_early(self):
        from services import dify_service
        dify_service.DIFY_APP_API_KEY = ""

        result = await query_from_dify("婚假有几天？", "user001")

        assert result["success"] is False
        assert "未配置" in result["error"]

    @pytest.mark.asyncio
    async def test_query_success(self):
        mock_response = AsyncMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"answer": "婚假为3天"}

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response

        with patch("services.dify_service.httpx.AsyncClient", return_value=mock_client):
            from services import dify_service
            dify_service.DIFY_APP_API_KEY = "test-app-key"

            result = await query_from_dify("婚假有几天？", "user001")

        assert result["success"] is True
        assert result["answer"] == "婚假为3天"

    @pytest.mark.asyncio
    async def test_empty_answer_fallback(self):
        mock_response = AsyncMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"answer": ""}

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response

        with patch("services.dify_service.httpx.AsyncClient", return_value=mock_client):
            from services import dify_service
            dify_service.DIFY_APP_API_KEY = "test-app-key"

            result = await query_from_dify("未知问题", "user001")

        assert result["success"] is True
        assert "抱歉" in result["answer"]

    @pytest.mark.asyncio
    async def test_whitespace_only_answer_fallback(self):
        mock_response = AsyncMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"answer": "   "}

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response

        with patch("services.dify_service.httpx.AsyncClient", return_value=mock_client):
            from services import dify_service
            dify_service.DIFY_APP_API_KEY = "test-app-key"

            result = await query_from_dify("未知问题", "user001")

        assert result["success"] is True
        assert "抱歉" in result["answer"]

    @pytest.mark.asyncio
    async def test_http_error(self):
        mock_response = AsyncMock(spec=httpx.Response)
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response

        with patch("services.dify_service.httpx.AsyncClient", return_value=mock_client):
            from services import dify_service
            dify_service.DIFY_APP_API_KEY = "test-app-key"

            result = await query_from_dify("query", "user001")

        assert result["success"] is False
        assert "异常状态码" in result["error"]
