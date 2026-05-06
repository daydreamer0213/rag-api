"""
文档处理服务：解析 → 分段标记 → 块内合并 → 强制词校验
"""

from services.parsing.parser import parse_document
from services.parsing.force_word_checker import check_force_words
from services.parsing.segment_marker import inject_parent_child_markers
from services.parsing.block_merger import merge_within_blocks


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

    # 1. 注入父子分块标记
    marked_text = inject_parent_child_markers(extracted_text)

    # 2. 在标记边界内合并错误换行
    merged_text = merge_within_blocks(marked_text)

    force_check = check_force_words(original_text=extracted_text, parsed_text=merged_text)

    return {
        "success": True,
        "text": merged_text,
        "original_text": extracted_text,
        "force_check": force_check
    }
