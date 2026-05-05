"""
强制词校验模块 - 检测文档解析结果中的强制词丢失或变形
"""

# 强制词清单（医疗制药行业法律约束力词汇）
FORCE_WORDS = ["禁止", "不得", "必须", "严禁", "应当", "不准"]


def count_force_words(text: str) -> dict:
    """
    统计文本中每个强制词的出现次数

    Args:
        text: 待检测的文本

    Returns:
        dict: {强制词: 出现次数}
    """
    if not text:
        return {word: 0 for word in FORCE_WORDS}

    counts = {}
    for word in FORCE_WORDS:
        counts[word] = text.count(word)
    return counts


def check_force_words(original_text: str | None, parsed_text: str) -> dict:
    """
    对文档解析结果做强制词校验

    Args:
        original_text: 原始纯文本（电子文档可传入，扫描件传入 None）
        parsed_text: 解析后的纯文本

    Returns:
        dict: {
            passed: bool,      # 校验是否通过
            details: list,     # 每个强制词的比对详情
            summary: str       # 结果摘要
        }
    """
    # 统计解析后文本的强制词
    parsed_counts = count_force_words(parsed_text)

    # 初始化结果
    details = []
    passed = True
    warnings = []

    if original_text is not None:
        # 电子文档：比对原始文本和解析后文本
        original_counts = count_force_words(original_text)

        for word in FORCE_WORDS:
            orig_count = original_counts[word]
            parse_count = parsed_counts[word]
            match = (orig_count == parse_count)

            details.append({
                "word": word,
                "original_count": orig_count,
                "parsed_count": parse_count,
                "match": match
            })

            if not match:
                passed = False
                warnings.append(
                    f"'{word}': 原始 {orig_count} 个，解析后 {parse_count} 个"
                )
    else:
        # 扫描件（OCR）：检查是否大规模丢失强制词
        for word in FORCE_WORDS:
            details.append({
                "word": word,
                "original_count": None,
                "parsed_count": parsed_counts[word],
                "match": None
            })

        # 检查是否完全不存在任何强制词
        total_force_words = sum(parsed_counts.values())
        if total_force_words == 0:
            passed = False
            warnings.append("未检测到任何强制词，可能存在 OCR 大规模丢失")

    # 生成摘要
    if passed:
        summary = "强制词校验通过"
    else:
        summary = f"校验未通过: {'; '.join(warnings)}"

    return {
        "passed": passed,
        "details": details,
        "summary": summary
    }


if __name__ == "__main__":
    # 测试代码
    # 场景1: 电子文档比对
    print("=== 场景1: 电子文档比对 ===")
    original = "第一章 总则\n第一条 员工必须遵守公司制度。\n第二条 员工不得泄露商业秘密。"
    parsed = "第一章 总则\n第一条 员工必须遵守公司制度。\n第二条 员工不得泄露商业秘密。"
    result = check_force_words(original, parsed)
    print(f"passed: {result['passed']}")
    print(f"summary: {result['summary']}")
    print()

    # 场景2: OCR 扫描件检测
    print("=== 场景2: OCR 扫描件检测 ===")
    ocr_parsed = "第一章 总则\n第一条 员工遵守公司制度。\n第二条 员工泄露商业秘密。"
    result = check_force_words(None, ocr_parsed)
    print(f"passed: {result['passed']}")
    print(f"summary: {result['summary']}")
    print()

    # 场景3: 强制词全部丢失
    print("=== 场景3: 强制词全部丢失 ===")
    no_force = "第一章 总则\n员工应遵守公司制度。"
    result = check_force_words(None, no_force)
    print(f"passed: {result['passed']}")
    print(f"summary: {result['summary']}")
