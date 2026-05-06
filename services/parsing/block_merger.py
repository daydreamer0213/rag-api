"""
块内行合并模块：在父子标记边界内合并错误换行，自动注入标题到子块。

流程：
1. 以 <parent>/<child> 为硬边界合并各行（标题行独立，内容合并）
2. 提取每个父块的有效标题（剥离编号前缀取首词）
3. 标题注入到该父块下的每个子块中
4. 无子项的超长父块按句号切分为子块
"""

import re

# 标题截断：剥离编号前缀
_PREFIX_PATTERNS = [
    r"^第[一二三四五六七八九十百零\d]+[章节条]\s*",
    r"^\d+[、.．]\s*",
    r"^[一二三四五六七八九十]+[、]\s*",
    r"^（[一二三四五六七八九十\d]+）\s*",
]


def _is_cjk(ch: str) -> bool:
    return '\u4e00' <= ch <= '\u9fff'


def _extract_title(text: str) -> str:
    """
    从父块标题行中提取有效主题词。
    剥离编号前缀，取第一个空格前的文本。
    无效（纯编号）时返回空字符串。
    """
    for pat in _PREFIX_PATTERNS:
        m = re.match(pat, text)
        if m:
            text = text[m.end():]
            break
    text = text.split(None, 1)[0] if text else ''
    return text.strip()


def _get_number_prefix(text: str) -> str:
    """提取行首编号前缀（如 第三十二条、一、等）。"""
    for pat in _PREFIX_PATTERNS:
        m = re.match(pat, text)
        if m:
            return m.group().rstrip()
    return text.split(None, 1)[0] if text else text


def _merge_lines(lines: list[str]) -> list[str]:
    """合并同一段落内的多行文本。CJK+CJK 直接拼接，其他加空格。"""
    if len(lines) <= 1:
        return lines
    result = [lines[0]]
    for line in lines[1:]:
        tail = result[-1][-1] if result[-1] else ''
        head = line[0] if line else ''
        if tail and head and _is_cjk(tail) and _is_cjk(head):
            result[-1] += line
        else:
            result[-1] += ' ' + line
    return result


def _has_original_child(block_lines: list[str]) -> bool:
    """判断父块内是否包含原始编号子项（1、2、3、...）。"""
    for line in block_lines:
        s = line.strip()
        if re.match(r"^\d+[、.]", s) or re.match(r"^（\d+）", s):
            return True
    return False


def merge_within_blocks(marked_text: str) -> str:
    """
    在父子标记边界内合并错误换行，注入标题到子块。

    规则：
    - <parent> 后第一行：标题，保留为独立行
    - <child> 标记保留；空行作为段落分隔
    - 同一段落内连续的多行文本合并为一行
    - CJK+CJK 直接拼接，其他加空格
    - 合并后提取父块标题，注入到每个子块内容开头
    - 无子项的超长父块按句号切分为子块

    Args:
        marked_text: 已注入 <parent>/<child> 标记的文本

    Returns:
        str: 处理后的文本
    """
    if not marked_text:
        return marked_text

    # ── 第一步：基本合并（标题行独立，内容合并） ──
    lines = marked_text.split("\n")
    result = []
    buffer = []
    title_pending = False

    def flush_buffer():
        if buffer:
            result.extend(_merge_lines(buffer))
            buffer.clear()

    for line in lines:
        s = line.strip()
        if s == "<parent>":
            flush_buffer()
            result.append(line)
            title_pending = True
        elif s == "<child>":
            flush_buffer()
            result.append(line)
        elif not s:
            flush_buffer()
            result.append(line)
        elif title_pending:
            flush_buffer()
            result.append(s)
            title_pending = False
        else:
            buffer.append(s)

    flush_buffer()
    merged = "\n".join(result)

    # ── 第二步：按父块处理（提取标题、注入子块、切分长块） ──
    return _process_parent_blocks(merged)


def _process_parent_blocks(text: str) -> str:
    """
    扫描文本，按 <parent> 分块处理：
    - 提取有效标题
    - 标题注入到每个子块的内容开头
    - 无子项的超长父块按句号切分为子块
    """
    lines = text.split("\n")
    out = []
    i = 0
    n = len(lines)

    # 收集 <parent> 前的文本（前言部分），按句号切分为子块
    preface_lines = []
    while i < n and "<parent>" not in lines[i]:
        preface_lines.append(lines[i])
        i += 1

    if preface_lines:
        body = ' '.join(l for l in preface_lines if l.strip())
        if body.strip():
            out.append("<parent>")
            out.append("前言")
            for sentence in re.split(r'。', body):
                s = sentence.strip()
                if s:
                    out.append("<child>")
                    if not re.search(r'[。！？；：]\s*$', s):
                        s += '。'
                    out.append(s)

    # 处理后续父块
    while i < n:
        line = lines[i]
        if line.strip() != "<parent>":
            out.append(line)
            i += 1
            continue

        parent_lines = [line]
        i += 1
        while i < n and lines[i].strip() != "<parent>":
            parent_lines.append(lines[i])
            i += 1

        _process_one_parent(parent_lines, out)

    return "\n".join(out)


def _process_one_parent(parent_lines: list[str], out: list[str]):
    """
    处理单个父块：
    - 将标题提取为独立子块（便于短查询检索）
    - 标题注入到所有子块内容中
    - 无子项的超长内容按句号切分
    """
    if len(parent_lines) < 2:
        out.extend(parent_lines)
        return

    parent_marker = parent_lines[0]
    title_line = parent_lines[1]
    body_lines = parent_lines[2:]

    # 提取有效标题
    title = _extract_title(title_line)
    title_from_body = False  # 标题是否来自正文（而非标题行自身）
    if not title and body_lines:
        # 标题行本身就是纯编号（如"第一条"），从首行内容提取标题
        title_from_body = True
        title = _extract_title(body_lines[0])
        if title:
            # 从首行内容中剥离已提取的标题，避免注入时重复
            first = body_lines[0]
            body_lines[0] = first[len(title):].lstrip()

    # 输出父块标记 + 原标题行
    number_prefix = _get_number_prefix(title_line)
    out.append(parent_marker)
    out.append(title_line)

    # 输出标题作为独立子块
    # 两种情况需要创建：
    # 1. 标题来自正文（"第一条" → 正文中提取"适用范围"）
    # 2. 标题行包含编号前缀（"第五章 薪酬组成"→ 编号"第五章"，标题"薪酬组成"需独立）
    # 跳过：标题行本身就是标题（"病假"→ 编号即标题，无需重复）
    needs_title_child = title_from_body or (
        title and number_prefix != title_line.strip()
    )
    if title and needs_title_child:
        out.append("<child>")
        out.append(title)

    has_numbered = _has_original_child(body_lines)

    if has_numbered:
        # ── 有编号子项：正文按句号切分 + 编号子项标题注入 ──
        pre_lines = []
        child_lines = []
        seen_child = False
        for line in body_lines:
            s = line.strip()
            if s == "<child>":
                seen_child = True
            if seen_child:
                child_lines.append(line)
            else:
                pre_lines.append(line)

        # 编号前正文 → 按句号切分为子块（不含标题）
        if pre_lines:
            body_text = ' '.join(p for p in pre_lines if p.strip())
            if body_text.strip():
                for sentence in re.split(r'。', body_text):
                    s = sentence.strip()
                    if s:
                        out.append("<child>")
                        # 仅当末尾无句末标点时补句号
                        if not re.search(r'[。！？；：]\s*$', s):
                            s += '。'
                        out.append(s)

        # 编号子项 → 原样输出（标题已独立为子块，无需重复注入）
        for line in child_lines:
            s = line.strip()
            if s == "<child>":
                out.append(line)
            elif s:
                out.append(s)
    else:
        # ── 无编号子项：正文按句号切分为子块 ──
        body_text = ' '.join(
            l for l in body_lines if l.strip() and l.strip() != '<child>'
        )
        if not body_text.strip():
            return

        for sentence in re.split(r'。', body_text):
            s = sentence.strip()
            if s:
                out.append("<child>")
                if not re.search(r'[。！？；：]\s*$', s):
                    s += '。'
                out.append(s)
