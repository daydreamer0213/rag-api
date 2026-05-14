"""
Tests for document_service.py — mocked sub-services.
Uses unittest.mock.patch (mocker fixture unavailable in asyncio_mode=auto).
"""

from unittest.mock import patch

from services.document_service import process_document


class TestProcessDocument:
    def test_happy_path(self):
        with (
            patch("services.document_service.parse_document") as mock_parse,
            patch("services.document_service.inject_parent_child_markers") as mock_mark,
            patch("services.document_service.merge_within_blocks") as mock_merge,
            patch("services.document_service.check_force_words") as mock_force,
        ):
            mock_parse.return_value = {"text": "原始文本内容", "metadata": {}}
            mock_mark.return_value = "<parent>标记文本"
            mock_merge.return_value = "合并后的文本"
            mock_force.return_value = {
                "passed": True, "details": [], "summary": "强制词校验通过"
            }

            result = process_document("/fake/doc.pdf")

        assert result["success"] is True
        assert result["text"] == "合并后的文本"
        assert result["original_text"] == "原始文本内容"
        assert result["force_check"]["passed"] is True

    def test_parse_failure(self):
        with patch("services.document_service.parse_document") as mock_parse:
            mock_parse.return_value = {"error": "解析失败: 不支持的文件格式"}

            result = process_document("/fake/bad.doc")

        assert result["success"] is False
        assert "解析失败" in result["error"]

    def test_empty_text(self):
        with patch("services.document_service.parse_document") as mock_parse:
            mock_parse.return_value = {"text": "  ", "metadata": {}}

            result = process_document("/fake/empty.pdf")

        assert result["success"] is False
        assert "内容为空" in result["error"]

    def test_force_check_failure_allowed(self):
        """强制词校验不通过不应阻塞流程，仅返回警告信息"""
        with (
            patch("services.document_service.parse_document") as mock_parse,
            patch("services.document_service.inject_parent_child_markers"),
            patch("services.document_service.merge_within_blocks"),
            patch("services.document_service.check_force_words") as mock_force,
        ):
            mock_parse.return_value = {"text": "原始文本", "metadata": {}}
            mock_force.return_value = {
                "passed": False,
                "details": [
                    {"word": "必须", "original_count": 1, "parsed_count": 0, "match": False}
                ],
                "summary": "校验未通过: '必须': 原始 1 个，解析后 0 个"
            }

            result = process_document("/fake/doc.pdf")

        assert result["success"] is True
        assert result["force_check"]["passed"] is False
