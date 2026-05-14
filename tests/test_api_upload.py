"""
Tests for /api/v1/upload endpoint — mocked services.
"""

from unittest.mock import patch


class TestUploadEndpoint:
    def test_upload_success(self, client):
        """有效文件应返回200 + UploadSuccessResponse"""
        with (
            patch("api.upload.process_document") as mock_proc,
            patch("api.upload.upload_to_dify") as mock_dify,
            patch("api.upload.log_audit"),
        ):
            mock_proc.return_value = {
                "success": True,
                "text": "<parent>测试内容",
                "original_text": "测试内容",
                "force_check": {"passed": True, "details": [], "summary": "强制词校验通过"},
            }
            mock_dify.return_value = {
                "success": True,
                "dify_file_id": "file-123",
                "dify_document_id": "doc-456",
                "error": None,
            }

            response = client.post(
                "/api/v1/upload",
                files={
                    "file": (
                        "员工手册_ADM-001_V3.2_20260101.pdf",
                        b"dummy pdf content",
                        "application/pdf",
                    )
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["filename"] == "员工手册_ADM-001_V3.2_20260101.pdf"
        assert data["version_info"]["document_name"] == "员工手册"
        assert data["dify_result"]["success"] is True

    def test_upload_invalid_extension(self, client):
        """不支持的扩展名返回400"""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("notes.txt", b"content", "text/plain")},
        )
        assert response.status_code == 400
        assert "不支持的文件格式" in response.json()["detail"]

    def test_upload_invalid_filename(self, client):
        """不合规的文件名返回400"""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("random.pdf", b"content", "application/pdf")},
        )
        assert response.status_code == 400
        assert "文件名不符合规范" in response.json()["detail"]

    def test_upload_oversized_file(self, client):
        """超过50MB的文件返回400"""
        big_content = b"x" * (51 * 1024 * 1024)
        response = client.post(
            "/api/v1/upload",
            files={
                "file": (
                    "员工手册_ADM-001_V3.2_20260101.pdf",
                    big_content,
                    "application/pdf",
                )
            },
        )
        assert response.status_code == 400
        assert "超过限制" in response.json()["detail"]

    def test_upload_dify_failure_still_returns_200(self, client):
        """Dify 失败时仍应返回成功响应（文件已保存，只是知识库索引失败）"""
        with (
            patch("api.upload.process_document") as mock_proc,
            patch("api.upload.upload_to_dify") as mock_dify,
            patch("api.upload.log_audit"),
        ):
            mock_proc.return_value = {
                "success": True,
                "text": "<parent>测试内容",
                "original_text": "测试内容",
                "force_check": {"passed": True, "details": [], "summary": "强制词校验通过"},
            }
            mock_dify.return_value = {
                "success": False,
                "dify_file_id": None,
                "dify_document_id": None,
                "error": "Dify API不可达",
            }

            response = client.post(
                "/api/v1/upload",
                files={
                    "file": (
                        "员工手册_ADM-001_V3.2_20260101.pdf",
                        b"content",
                        "application/pdf",
                    )
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["dify_result"]["success"] is False
