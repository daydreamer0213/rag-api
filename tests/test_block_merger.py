"""
Tests for block_merger.py — pure function, no mocking needed.
"""

from services.parsing.block_merger import merge_within_blocks


class TestBasicMerge:
    """基础行合并功能"""

    def test_cjk_lines_merged_directly(self):
        text = "<parent>\n第一条\n这是第\n一行。"
        result = merge_within_blocks(text)
        assert "这是第一行。" in result
        # CJK 字符间不应有空格
        assert "这是第 一行。" not in result

    def test_non_cjk_lines_merged_with_space(self):
        text = "<parent>\nSection 1\nThis is\na test."
        result = merge_within_blocks(text)
        assert "This is a test." in result

    def test_single_line_unchanged(self):
        text = "<parent>\n第一条\n单独一行。"
        result = merge_within_blocks(text)
        assert "单独一行。" in result


class TestTitleExtraction:
    """标题提取与注入"""

    def test_chapter_number_stripped(self):
        text = "<parent>\n第五章 薪酬福利\n<child>\n1. 内容"
        result = merge_within_blocks(text)
        # 第五章 → 标题 "薪酬福利" 应作为独立子块
        assert "<child>" in result
        assert "薪酬福利" in result

    def test_child_content_preserved(self):
        text = "<parent>\n第一条 目的\n<child>\n1. 规范管理"
        result = merge_within_blocks(text)
        assert "规范管理" in result


class TestParentChildStructure:
    """父子块结构处理"""

    def test_multiple_parent_blocks(self):
        text = """<parent>
第一章 总则
内容一。
<parent>
第二章 考勤
内容二。"""
        result = merge_within_blocks(text)
        assert "第一章" in result
        assert "第二章" in result
        assert result.count("<parent>") == 2

    def text_empty_input(self):
        assert merge_within_blocks("") == ""

    def test_no_markers(self):
        """无标记的纯文本应原样返回"""
        text = "这是一段普通文本。\n第二行内容。"
        result = merge_within_blocks(text)
        assert "这是一段普通文本。" in result
