"""
Tests for segment_marker.py — pure function, no mocking needed.
"""

from services.parsing.segment_marker import inject_parent_child_markers


class TestParentMarkers:
    """中文数字编号 → <parent>"""

    def test_chapter_marker(self):
        result = inject_parent_child_markers("第一章 总则")
        assert "<parent>" in result.split("\n")[0]

    def test_article_marker(self):
        result = inject_parent_child_markers("第一条 目的")
        assert "<parent>" in result.split("\n")[0]

    def test_section_marker(self):
        result = inject_parent_child_markers("第一节 考勤管理")
        assert "<parent>" in result.split("\n")[0]

    def test_chinese_numbered_list_parent(self):
        result = inject_parent_child_markers("一、考勤制度")
        assert "<parent>" in result.split("\n")[0]

    def test_chinese_numbered_parens_parent(self):
        result = inject_parent_child_markers("（一）基本要求")
        assert "<parent>" in result.split("\n")[0]

    def test_leave_keyword_病假(self):
        result = inject_parent_child_markers("病假")
        assert "<parent>" in result.split("\n")[0]

    def test_leave_keyword_婚假_with_period(self):
        """行尾带句号也应识别"""
        result = inject_parent_child_markers("婚假。")
        assert "<parent>" in result.split("\n")[0]

    def test_leave_keyword_年休假(self):
        result = inject_parent_child_markers("年休假")
        assert "<parent>" in result.split("\n")[0]

    def test_leave_keyword_产假及相关生育假期(self):
        result = inject_parent_child_markers("产假及相关生育假期")
        assert "<parent>" in result.split("\n")[0]

    def test_leave_keyword_丧假(self):
        result = inject_parent_child_markers("丧假")
        assert "<parent>" in result.split("\n")[0]

    def test_leave_keyword_事假(self):
        result = inject_parent_child_markers("事假")
        assert "<parent>" in result.split("\n")[0]


class TestChildMarkers:
    """阿拉伯数字编号 → <child>"""

    def test_digit_with_period(self):
        result = inject_parent_child_markers("1. 员工需按时出勤")
        assert "<child>" in result.split("\n")[0]

    def test_digit_with_chinese_period(self):
        result = inject_parent_child_markers("1．内容")
        assert "<child>" in result.split("\n")[0]

    def test_digit_with_dun(self):
        result = inject_parent_child_markers("1、员工需按时出勤")
        assert "<child>" in result.split("\n")[0]

    def test_digit_in_parens(self):
        result = inject_parent_child_markers("（1）迟到者将受到警告")
        assert "<child>" in result.split("\n")[0]

    def test_multi_digit_number(self):
        result = inject_parent_child_markers("12. 第十二项")
        assert "<child>" in result.split("\n")[0]


class TestNoMarker:
    """不应被标记的情况"""

    def test_plain_text_no_marker(self):
        result = inject_parent_child_markers("这是一段普通文本。")
        assert "<parent>" not in result
        assert "<child>" not in result

    def test_arabic_number_not_at_start(self):
        """数字不在行首不应被误标"""
        result = inject_parent_child_markers("员工编号为 12345。")
        assert "<parent>" not in result
        assert "<child>" not in result

    def test_chinese_number_not_at_start(self):
        result = inject_parent_child_markers("共三条规定如下")
        assert "<parent>" not in result
        assert "<child>" not in result

    def test_empty_string(self):
        result = inject_parent_child_markers("")
        assert result == ""

    def test_whitespace_only(self):
        result = inject_parent_child_markers("   \n  \n  ")
        assert result == "   \n  \n  "


class TestMixedContent:
    """混合内容的层级正确性"""

    def test_hierarchical_structure(self):
        text = """第一章 总则
第一条 为了规范公司管理制度，制定本制度。
一、适用范围
1. 全体员工需遵守。
（1）管理层应起表率作用。"""
        result = inject_parent_child_markers(text)
        lines = result.split("\n")

        parent_count = lines.count("<parent>")
        child_count = lines.count("<child>")
        assert parent_count == 3  # 第一章, 第一条, 一、
        assert child_count == 2  # 1., （1）

    def test_leave_keyword_in_mixed_text(self):
        text = """第五章 薪酬福利
病假
1. 病假工资按基本工资60%计算。
事假
2. 事假无薪。"""
        result = inject_parent_child_markers(text)
        lines = result.split("\n")
        assert lines.count("<parent>") == 3  # 第五章, 病假, 事假
        assert lines.count("<child>") == 2
