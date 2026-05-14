"""
Tests for force_word_checker.py — pure function, no mocking needed.
"""

from services.parsing.force_word_checker import check_force_words, count_force_words, FORCE_WORDS


class TestCountForceWords:
    def test_all_words_found(self):
        text = "员工必须遵守制度，不得泄露信息，禁止吸烟，严禁违章操作，应当准时上班，不准迟到。"
        counts = count_force_words(text)
        assert counts["必须"] == 1
        assert counts["不得"] == 1
        assert counts["禁止"] == 1
        assert counts["严禁"] == 1
        assert counts["应当"] == 1
        assert counts["不准"] == 1

    def test_some_words_not_found(self):
        text = "员工必须遵守制度。"
        counts = count_force_words(text)
        assert counts["必须"] == 1
        assert counts["不得"] == 0
        assert counts["禁止"] == 0

    def test_empty_text(self):
        counts = count_force_words("")
        assert all(counts[w] == 0 for w in FORCE_WORDS)

    def test_multiple_occurrences(self):
        text = "不得做A，不得做B，不得做C"
        counts = count_force_words(text)
        assert counts["不得"] == 3


class TestCheckForceWordsElectronic:
    """电子文档（有 original_text）校验"""

    def test_all_match_passes(self):
        original = "员工必须遵守制度。不得泄露信息。"
        parsed = "员工必须遵守制度。不得泄露信息。"
        result = check_force_words(original, parsed)
        assert result["passed"] is True
        assert result["summary"] == "强制词校验通过"

    def test_mismatch_fails(self):
        original = "员工必须遵守制度，不得泄露信息。"
        parsed = "员工遵守制度，不泄露信息。"
        result = check_force_words(original, parsed)
        assert result["passed"] is False
        assert "必须" in result["summary"]
        assert "不得" in result["summary"]

    def test_details_include_counts(self):
        original = "必须遵守。"
        parsed = "必须遵守。"
        result = check_force_words(original, parsed)
        must_detail = [d for d in result["details"] if d["word"] == "必须"][0]
        assert must_detail["original_count"] == 1
        assert must_detail["parsed_count"] == 1
        assert must_detail["match"] is True

    def test_partial_mismatch(self):
        original = "必须做A，不得做B。"
        parsed = "必须做A。"
        result = check_force_words(original, parsed)
        assert result["passed"] is False

        must_detail = [d for d in result["details"] if d["word"] == "必须"][0]
        assert must_detail["match"] is True

        nobu_detail = [d for d in result["details"] if d["word"] == "不得"][0]
        assert nobu_detail["match"] is False


class TestCheckForceWordsOCR:
    """扫描件（original_text=None）校验"""

    def test_has_force_words_passes(self):
        parsed = "员工必须遵守制度。"
        result = check_force_words(None, parsed)
        assert result["passed"] is True
        assert result["summary"] == "强制词校验通过"

    def test_no_force_words_fails(self):
        parsed = "员工遵守公司制度。"
        result = check_force_words(None, parsed)
        assert result["passed"] is False
        assert "OCR" in result["summary"]

    def test_details_have_none_original_counts(self):
        parsed = "员工遵守公司制度。"
        result = check_force_words(None, parsed)
        for detail in result["details"]:
            assert detail["original_count"] is None
            assert detail["match"] is None

    def test_empty_parsed_text_fails(self):
        result = check_force_words(None, "")
        assert result["passed"] is False
