"""
全局配置模块：从 .env 加载所有环境变量。
所有模块从此处引入配置常量，保持统一。
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 加载 .env 环境变量
load_dotenv()
load_dotenv(dotenv_path=Path(__file__).parent / ".env")

# ========== Dify 配置 ==========
DIFY_DATASET_API_KEY = os.getenv("DIFY_DATASET_API_KEY", "")
DIFY_DATASET_ID = os.getenv("DIFY_DATASET_ID", "")
DIFY_APP_API_KEY = os.getenv("DIFY_APP_API_KEY", "")
DIFY_APP_ID = os.getenv("DIFY_APP_ID", "")
DIFY_API_BASE = os.getenv("DIFY_API_BASE", "http://localhost/v1")

# ========== 文档上传配置 ==========
ALLOWED_EXTENSIONS = set(
    ext.strip() for ext in os.getenv("ALLOWED_EXTENSIONS", ".pdf,.docx,.xlsx,.xls").split(",") if ext.strip()
)
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", str(50 * 1024 * 1024)))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))

# ========== 权限配置 ==========
AUTHORIZED_USERS = [
    u.strip() for u in os.getenv("AUTHORIZED_USERS", "user001,user002,admin").split(",") if u.strip()
]

# ========== 服务配置 ==========
SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))
