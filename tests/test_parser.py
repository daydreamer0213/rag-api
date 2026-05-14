"""
Tests for parser.py — mocked external libraries.
"""

from unittest.mock import MagicMock, patch

from services.parsing.parser import parse_document


class TestParsePdf:
    @patch("services.parsing.parser.fitz.open")
    def test_pdf_parsed_successfully(self, mock_fitz_open):
        mock_doc = MagicMock()
        mock_page1 = MagicMock()
        mock_page1.get_text.return_value = "第一页内容"
        mock_page2 = MagicMock()
        mock_page2.get_text.return_value = "第二页内容"
        mock_doc.__len__.return_value = 2
        mock_doc.__getitem__.side_effect = lambda i: [mock_page1, mock_page2][i]
        mock_fitz_open.return_value = mock_doc

        result = parse_document("/fake/doc.pdf")

        assert "error" not in result
        assert result["text"] == "第一页内容\n第二页内容"
        assert result["metadata"]["page_count"] == 2
        assert result["metadata"]["file_type"] == "pdf"
        mock_doc.close.assert_called_once()

    @patch("services.parsing.parser.fitz.open")
    def test_pdf_parse_error(self, mock_fitz_open):
        """模拟 PDF 解析异常"""
        mock_fitz_open.side_effect = Exception("fitz internal error")
        result = parse_document("/fake/bad.pdf")
        assert "error" in result
        assert "PDF 解析失败" in result["error"]


class TestParseDocx:
    @patch("services.parsing.parser.docx.Document")
    def test_docx_parsed_successfully(self, mock_docx):
        mock_doc = MagicMock()
        para1 = MagicMock()
        para1.text = "第一段"
        para2 = MagicMock()
        para2.text = "第二段"
        mock_doc.paragraphs = [para1, para2]
        mock_docx.return_value = mock_doc

        result = parse_document("/fake/doc.docx")

        assert "error" not in result
        assert result["text"] == "第一段\n第二段"
        assert result["metadata"]["paragraph_count"] == 2
        assert result["metadata"]["file_type"] == "docx"

    @patch("services.parsing.parser.docx.Document")
    def test_docx_not_found(self, mock_docx):
        mock_docx.side_effect = FileNotFoundError("文件不存在")
        result = parse_document("/fake/missing.docx")
        assert "error" in result
        assert "Word" in result["error"] or "解析失败" in result["error"]


class TestParseExcel:
    @patch("services.parsing.parser.openpyxl.load_workbook")
    def test_xlsx_parsed_successfully(self, mock_load):
        mock_wb = MagicMock()
        mock_wb.sheetnames = ["Sheet1"]
        mock_sheet = MagicMock()
        mock_sheet.iter_rows.return_value = [
            ("姓名", "年龄"),
            ("张三", "30"),
        ]
        mock_wb.__getitem__.return_value = mock_sheet
        mock_load.return_value = mock_wb

        result = parse_document("/fake/data.xlsx")

        assert "error" not in result
        assert "Sheet1" in result["text"]
        assert "姓名" in result["text"]
        assert result["metadata"]["file_type"] == "xlsx"
        assert result["metadata"]["sheet_count"] == 1
        mock_wb.close.assert_called_once()


class TestUnsupported:
    def test_doc_returns_error(self):
        result = parse_document("/fake/old.doc")
        assert "error" in result
        assert ".doc" in result["error"]

    def test_unknown_extension(self):
        result = parse_document("/fake/file.txt")
        assert "error" in result
        assert "不支持的文件格式" in result["error"]

    def test_file_not_found(self):
        """外层 FileNotFoundError 捕获"""
        result = parse_document("/fake/nonexistent.pdf")
        assert "error" in result
