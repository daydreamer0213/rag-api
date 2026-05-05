"""
用户输入清洗模块：对问答接口的输入进行预处理（两级安全防护）
"""

import re

# ============================================================
# 一级防护：硬拦截规则（硬匹配，命中直接拒绝）
# ============================================================

# SQL 危险关键词（不区分大小写），作为独立单词精确匹配
_SQL_DANGEROUS_KEYWORDS = [
    "DROP", "DELETE", "INSERT", "UPDATE",
    "SELECT", "EXEC", "UNION", "ALTER",
    "TRUNCATE", "CREATE",
]

# XSS 攻击特征
_XSS_PATTERNS = [
    r"<script",
    r"javascript:",
    r"onerror=",
    r"onload=",
]

# Prompt 注入特征
_PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"forget\s+all\s+rules",
    r"system\s+prompt",
    r"you\s+are\s+now",
]

# 用户输入最大长度
_MAX_QUERY_LENGTH = 2000


def _compile_hard_block_patterns() -> list[re.Pattern]:
    """编译所有硬拦截规则的正则表达式列表。"""
    patterns = []

    # SQL 关键词：\b(word)\b 精确匹配
    for kw in _SQL_DANGEROUS_KEYWORDS:
        patterns.append(re.compile(rf"\b{re.escape(kw)}\b", re.IGNORECASE))

    # XSS 特征：不区分大小写
    for pat in _XSS_PATTERNS:
        patterns.append(re.compile(pat, re.IGNORECASE))

    # Prompt 注入特征：不区分大小写，允许中间空白符变化
    for pat in _PROMPT_INJECTION_PATTERNS:
        patterns.append(re.compile(pat, re.IGNORECASE))

    return patterns


# 模块加载时一次性编译所有规则
_HARD_BLOCK_PATTERNS = _compile_hard_block_patterns()


def _is_malicious(query: str) -> bool:
    """硬拦截检测：检查输入是否包含恶意特征。"""
    for pattern in _HARD_BLOCK_PATTERNS:
        if pattern.search(query):
            return True
    return False


def clean_user_query(query: str) -> str | None:
    """
    对用户输入进行安全检测与语义清洗（两级防护）。

    一级防护（硬拦截）：
        - SQL 注入关键词（DROP、DELETE、INSERT、UPDATE、SELECT、EXEC、
          UNION、ALTER、TRUNCATE、CREATE），作为独立单词精确匹配
        - XSS 攻击特征（<script、javascript:、onerror=、onload=）
        - Prompt 注入特征（ignore previous instructions 等）
        命中任意规则，立即返回 None，上层调用方应直接拒绝该请求。

    二级防护（软清洗）：
        - 去除首尾空白字符
        - 合并多个连续空白符为一个空格
        - 超过 2000 字符则截断
        返回清洗后的安全字符串。

    Args:
        query: 用户原始输入

    Returns:
        str: 清洗后的安全输入
        None: 检测到恶意输入，应直接拒绝
    """
    # 一级防护：硬拦截
    if _is_malicious(query):
        return None

    # 二级防护：软清洗
    # 1. 去除首尾空白
    cleaned = query.strip()

    # 2. 合并多个连续空白符为一个空格
    cleaned = re.sub(r"\s+", " ", cleaned)

    # 3. 超过 2000 字符则截断
    if len(cleaned) > _MAX_QUERY_LENGTH:
        cleaned = cleaned[:_MAX_QUERY_LENGTH]
        print(f"[警告] 用户输入超长，已截断至 {_MAX_QUERY_LENGTH} 字符")

    return cleaned
