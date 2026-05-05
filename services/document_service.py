"""
文档处理服务：解析 + 分段标记 + 强制词校验的调用封装
"""

from services.parsing.parser import parse_document
from services.parsing.force_word_checker import check_force_words
from services.parsing.segment_marker import inject_parent_child_markers


def process_document(file_path: str) -> dict:
    """
    对文档执行完整预处理管线，返回处理结果。

    Returns:
        success: True → {"success": True, "text": str, "original_text": str, "force_check": dict}
        success: False → {"success": False, "error": str}
    """
    parse_result = parse_document(file_path)
    if "error" in parse_result:
        return {"success": False, "error": parse_result["error"]}

    extracted_text = parse_result["text"]

    if not extracted_text.strip():
        return {"success": False, "error": "文档解析后内容为空"}

    marked_text = inject_parent_child_markers(extracted_text)

    force_check = check_force_words(original_text=extracted_text, parsed_text=marked_text)

    return {
        "success": True,
        "text": marked_text,
        "original_text": extracted_text,
        "force_check": force_check
    }
