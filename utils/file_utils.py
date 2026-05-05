"""
文件工具函数：扩展名校验、文件名解析、MD5 计算等
"""

import hashlib
import os
import re

from config import ALLOWED_EXTENSIONS


def get_file_md5(file_content: bytes) -> str:
    """计算文件的 MD5 值"""
    return hashlib.md5(file_content).hexdigest()


def is_allowed_extension(filename: str) -> str | None:
    """检查文件扩展名是否合法，返回扩展名或 None"""
    ext = os.path.splitext(filename)[1].lower()
    return ext if ext in ALLOWED_EXTENSIONS else None


def validate_filename(filename: str) -> bool:
    """
    校验文件名是否符合命名规范

    格式: {文件名称}_{文件编号}_V{版本号}_{生效日期}.{扩展名}
    """
    pattern = r"^[\u4e00-\u9fa5a-zA-Z0-9-]+_[A-Z0-9-]+_V\d+(?:\.\d+)?_\d{8}\.[a-z]+$"
    return bool(re.match(pattern, filename))


def parse_filename_version(filename: str) -> dict:
    """
    从合规文件名中提取版本元数据
    """
    name_without_ext = os.path.splitext(filename)[0]
    ext = os.path.splitext(filename)[1].lstrip(".")

    parts = name_without_ext.split("_")
    document_name = parts[0]
    document_id = parts[1]
    version = parts[2].lstrip("V")
    effective_date = parts[3]

    return {
        "document_name": document_name,
        "document_id": document_id,
        "version": version,
        "effective_date": f"{effective_date[:4]}-{effective_date[4:6]}-{effective_date[6:]}",
        "file_type": ext,
        "status": "current"
    }
