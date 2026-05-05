"""
文档解析模块 - 支持 PDF、Word、Excel 格式
"""

import os
from pathlib import Path

import fitz  # PyMuPDF
import docx  # python-docx
import openpyxl

try:
    import xlrd  # 仅用于 .xls 文件
except ImportError:
    xlrd = None


def parse_document(file_path: str) -> dict:
    """
    主解析函数：根据文件扩展名自动选择解析器

    Args:
        file_path: 文件路径

    Returns:
        dict: 包含 text 和 metadata 的字典，解析失败时返回 error 字段
    """
    # 获取文件扩展名(小写)
    ext = os.path.splitext(file_path)[1].lower()

    # 获取文件名
    filename = os.path.basename(file_path)

    # 元信息
    metadata = {
        "filename": filename,
        "file_path": file_path,
        "file_type": ext.lstrip("."),
        "file_size": os.path.getsize(file_path) if os.path.exists(file_path) else 0
    }

    try:
        # 根据扩展名选择解析器
        if ext == ".pdf":
            return _parse_pdf(file_path, metadata)
        elif ext in [".docx"]:
            return _parse_docx(file_path, metadata)
        elif ext == ".doc":
            return _parse_doc(file_path, metadata)
        elif ext in [".xlsx", ".xls"]:
            return _parse_excel(file_path, metadata)
        else:
            return {"error": f"不支持的文件格式: {ext}"}

    except FileNotFoundError:
        return {"error": f"文件不存在: {file_path}"}
    except Exception as e:
        return {"error": f"解析失败: {str(e)}"}


def _parse_pdf(file_path: str, metadata: dict) -> dict:
    """
    PDF 解析器 - 使用 PyMuPDF (fitz)

    Args:
        file_path: PDF 文件路径
        metadata: 文件元信息

    Returns:
        dict: 包含 text 和 metadata
    """
    try:
        # 打开 PDF 文档
        doc = fitz.open(file_path)

        # 提取所有页面的文本
        text_parts = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text_parts.append(page.get_text())

        # 关闭文档
        doc.close()

        # 更新元信息
        metadata["page_count"] = len(text_parts)

        return {
            "text": "\n".join(text_parts),
            "metadata": metadata
        }

    except Exception as e:
        return {"error": f"PDF 解析失败: {str(e)}"}


def _parse_docx(file_path: str, metadata: dict) -> dict:
    """
    Word 解析器 (.docx) - 使用 python-docx

    Args:
        file_path: Word 文件路径
        metadata: 文件元信息

    Returns:
        dict: 包含 text 和 metadata
    """
    try:
        # 打开 Word 文档
        doc = docx.Document(file_path)

        # 提取所有段落的文本
        paragraphs = [para.text for para in doc.paragraphs]

        # 更新元信息
        metadata["paragraph_count"] = len(paragraphs)

        return {
            "text": "\n".join(paragraphs),
            "metadata": metadata
        }

    except Exception as e:
        return {"error": f"Word (.docx) 解析失败: {str(e)}"}


def _parse_doc(file_path: str, metadata: dict) -> dict:
    """
    Word 解析器 (.doc) - .doc 是旧版二进制格式，python-docx 不支持

    Args:
        file_path: Word 文件路径
        metadata: 文件元信息

    Returns:
        dict: 返回错误信息，引导用户转换格式
    """
    # .doc 是旧版二进制格式，建议用户转换为 .docx
    return {"error": "不支持 .doc 格式，请将文件转换为 .docx 格式后上传"}


def _parse_excel(file_path: str, metadata: dict) -> dict:
    """
    Excel 解析器 - 使用 openpyxl (.xlsx) 或 xlrd (.xls)

    Args:
        file_path: Excel 文件路径
        metadata: 文件元信息

    Returns:
        dict: 包含 text 和 metadata
    """
    ext = os.path.splitext(file_path)[1].lower()
    text_parts = []
    sheet_count = 0

    try:
        if ext == ".xlsx":
            # 使用 openpyxl 处理 .xlsx
            workbook = openpyxl.load_workbook(file_path, data_only=True)
            sheet_count = len(workbook.sheetnames)

            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                text_parts.append(f"[{sheet_name}]")

                # 遍历所有行
                for row in sheet.iter_rows(values_only=True):
                    # 将单元格用制表符连接
                    row_text = "\t".join(str(cell) if cell is not None else "" for cell in row)
                    # 过滤空行：去掉 \t 后为空则跳过
                    if row_text.replace("\t", "").strip():
                        text_parts.append(row_text)

                text_parts.append("")  # 工作表之间空行分隔

            workbook.close()

        elif ext == ".xls":
            # 使用 xlrd 处理 .xls
            if xlrd is None:
                return {"error": "解析 .xls 文件需要安装 xlrd 库: pip install xlrd"}

            workbook = xlrd.open_workbook(file_path)
            sheet_count = workbook.nsheets

            for sheet_index in range(workbook.nsheets):
                sheet = workbook.sheet_by_index(sheet_index)
                text_parts.append(f"[{sheet.name}]")

                # 遍历所有行
                for row_index in range(sheet.nrows):
                    row = sheet.row_values(row_index)
                    row_text = "\t".join(str(cell) for cell in row)
                    # 过滤空行：去掉 \t 后为空则跳过
                    if row_text.replace("\t", "").strip():
                        text_parts.append(row_text)

                text_parts.append("")  # 工作表之间空行分隔

        # 更新元信息
        metadata["sheet_count"] = sheet_count

        return {
            "text": "\n".join(text_parts),
            "metadata": metadata
        }

    except Exception as e:
        return {"error": f"Excel 解析失败: {str(e)}"}


if __name__ == "__main__":
    # 测试代码
    import sys

    if len(sys.argv) > 1:
        result = parse_document(sys.argv[1])
        print("=== 解析结果 ===")
        if "error" in result:
            print(f"错误: {result['error']}")
        else:
            print(f"元信息: {result['metadata']}")
            print(f"\n文本内容预览 (前500字符):\n{result['text'][:500]}...")
    else:
        print("用法: python document_parser.py <文件路径>")
