"""
父子分块标记模块 - 为制度文档注入层级化父子块标记
"""

import re


def inject_parent_child_markers(text: str) -> str:
    """
    为制度文档注入父子分块标记

    标记规则：
    - <parent>: 中文数字编号开头（第一章、第一条、一、、（一）等）
    - <child>: 阿拉伯数字编号开头（1、1.、（1）等）

    Args:
        text: 纯文本内容

    Returns:
        str: 注入了父子标记的文本
    """
    if not text or not text.strip():
        return text

    lines = text.split("\n")
    result_lines = []

    for line in lines:
        stripped = line.strip()

        # 检测中文数字编号 → <parent>
        # 第X章、第X节、第X条、一、、（一）等
        is_parent = bool(re.search(
            r"^(?:第[一二三四五六七八九十百零\d]+[章节条]|"
            r"[一二三四五六七八九十]+[、]|"
            r"（[一二三四五六七八九十]+）)",
            stripped
        ))

        # 检测阿拉伯数字编号 → <child>
        # 1、2、1.、2.、（1）、（2）等
        is_child = bool(re.search(
            r"^(?:\d+[、.]|"
            r"（\d+）)",
            stripped
        ))

        if is_parent:
            result_lines.append("<parent>")
            result_lines.append(line)
        elif is_child:
            result_lines.append("<child>")
            result_lines.append(line)
        else:
            result_lines.append(line)

    return "\n".join(result_lines)


if __name__ == "__main__":
    # 测试代码
    test_text = """第一章 总则
第一条 为了规范公司管理制度，制定本制度。
第二条 本制度适用于全体员工。
一、公司全体员工应遵守本制度。
1. 员工需按时出勤。
（1）迟到者将受到警告。
（2）旷工者将受到处罚。
第二条 财务管理制度。
（2）财务人员应严格遵守财务制度。"""

    result = inject_parent_child_markers(test_text)
    print("=== 原文 ===")
    print(test_text)
    print("\n=== 标记后 ===")
    print(result)
