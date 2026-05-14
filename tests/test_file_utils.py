"""
Tests for file_utils.py — pure function, no mocking needed.
"""

from utils.file_utils import (
    get_file_md5,
    is_allowed_extension,
    parse_filename_version,
    validate_filename,
)


class TestGetFileMd5:
    def test_known_md5(self):
        """已知内容的 MD5 验证"""
        md5 = get_file_md5(b"hello")
        assert md5 == "5d41402abc4b2a76b9719d911017c592"

    def test_empty_bytes(self):
        md5 = get_file_md5(b"")
        assert md5 == "d41d8cd98f00b204e9800998ecf8427e"

    def test_utf8_content(self):
        md5 = get_file_md5("员工手册".encode("utf-8"))
        assert isinstance(md5, str)
        assert len(md5) == 32


class TestIsAllowedExtension:
    def test_pdf_allowed(self):
        assert is_allowed_extension("doc.pdf") == ".pdf"

    def test_docx_allowed(self):
        assert is_allowed_extension("doc.docx") == ".docx"

    def test_xlsx_allowed(self):
        assert is_allowed_extension("data.xlsx") == ".xlsx"

    def test_xls_allowed(self):
        assert is_allowed_extension("data.xls") == ".xls"

    def test_uppercase_ext(self):
        """大小写不敏感"""
        assert is_allowed_extension("doc.PDF") == ".pdf"

    def test_disallowed_txt(self):
        assert is_allowed_extension("notes.txt") is None

    def test_disallowed_png(self):
        assert is_allowed_extension("image.png") is None

    def test_no_extension(self):
        assert is_allowed_extension("Makefile") is None

    def test_double_extension(self):
        assert is_allowed_extension("file.pdf.exe") is None


class TestValidateFilename:
    def test_valid_filename(self):
        assert validate_filename("员工手册_ADM-001_V3.2_20260101.pdf") is True

    def test_valid_no_minor_version(self):
        assert validate_filename("员工手册_ADM-001_V3_20260101.pdf") is True

    def test_valid_english_name(self):
        assert validate_filename("Handbook_HR-001_V1.0_20260101.pdf") is True

    def test_valid_mixed_name_with_dash(self):
        assert validate_filename("员工手册-2025_HR-POL-001_V2.0_20260101.pdf") is True

    def test_invalid_no_version(self):
        assert validate_filename("员工手册_ADM-001_20260101.pdf") is False

    def test_invalid_no_date(self):
        assert validate_filename("员工手册_ADM-001_V3.2.pdf") is False

    def test_invalid_wrong_separator(self):
        assert validate_filename("员工手册-ADM-001-V3.2-20260101.pdf") is False

    def test_invalid_just_filename(self):
        assert validate_filename("employee_handbook.pdf") is False


class TestParseFilenameVersion:
    def test_parse_full_filename(self):
        result = parse_filename_version("员工手册_ADM-001_V3.2_20260101.pdf")
        assert result["document_name"] == "员工手册"
        assert result["document_id"] == "ADM-001"
        assert result["version"] == "3.2"
        assert result["effective_date"] == "2026-01-01"
        assert result["file_type"] == "pdf"
        assert result["status"] == "current"

    def test_parse_english_filename(self):
        result = parse_filename_version("Handbook_HR-001_V1.0_20260101.pdf")
        assert result["document_name"] == "Handbook"
        assert result["document_id"] == "HR-001"
        assert result["version"] == "1.0"
        assert result["effective_date"] == "2026-01-01"
        assert result["file_type"] == "pdf"

    def test_parse_integer_version(self):
        result = parse_filename_version("Policy_FIN-002_V2_20260315.docx")
        assert result["version"] == "2"
        assert result["effective_date"] == "2026-03-15"
        assert result["file_type"] == "docx"

    def test_parse_mixed_chars_in_name(self):
        result = parse_filename_version("员工手册-2025_HR-POL-001_V2.0_20260101.pdf")
        assert result["document_name"] == "员工手册-2025"
        assert result["document_id"] == "HR-POL-001"
        assert result["version"] == "2.0"
