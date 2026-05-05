# RAG API - 文档智能问答服务

基于 **Dify** 知识库的 RAG 问答后端服务，支持制度文档的上传、解析、入库与智能问答。

## 功能概览

### 1. 文档上传 (`POST /api/v1/upload`)

支持 PDF、Word、Excel 格式的制度文档上传，经过完整预处理管线后自动导入 Dify 知识库：

| 步骤 | 模块 | 说明 |
|------|------|------|
| 格式/大小校验 | `utils/file_utils.py` | 校验扩展名和文件大小（默认 ≤ 50MB） |
| 文件名解析 | `utils/file_utils.py` | 按规范提取文档名称、编号、版本号、生效日期 |
| 文档解析 | `services/parsing/parser.py` | PDF → PyMuPDF，Word → python-docx，Excel → openpyxl/xlrd |
| 分块标记 | `services/parsing/segment_marker.py` | 注入 `<parent>` / `<child>` 层级标记 |
| 强制词校验 | `services/parsing/force_word_checker.py` | 检测 "必须/不得/禁止/严禁/应当/不准" 是否丢失 |
| Dify 入库 | `services/dify_service.py` | 通过 Dify API 创建文档并配置分段策略 |

### 2. 智能问答 (`POST /api/v1/chat`)

对接 Dify 对话 API 进行 RAG 问答，包含两级安全防护：

- **硬拦截**：检测 SQL 注入、XSS 攻击、Prompt 注入，直接拒绝
- **软清洗**：去除多余空白、截断超长输入（2000 字符）

### 3. 审计日志

所有操作（上传文档、问答）异步写入 PostgreSQL，日志写入失败不阻塞主流程。

## 项目结构

```
rag-api/
├── main.py                          # FastAPI 应用入口，挂载路由
├── config.py                        # 全局配置（环境变量加载）
├── requirements.txt                 # Python 依赖
├── .env                             # 环境变量配置（需自行创建）
├── uploads/                         # 文件上传存储目录
│
├── api/
│   ├── chat.py                      # /api/v1/chat 问答接口
│   └── upload.py                    # /api/v1/upload 文档上传接口
│
├── models/
│   └── schemas.py                   # Pydantic 请求/响应模型
│
├── services/
│   ├── dify_service.py              # Dify API 封装（文档上传 + 对话问答）
│   ├── document_service.py          # 文档预处理管线编排
│   └── parsing/
│       ├── parser.py                # 多格式文档解析器（PDF/Word/Excel）
│       ├── segment_marker.py        # 父子层级分块标记注入
│       └── force_word_checker.py    # 强制词（法律约束力词汇）校验
│
└── utils/
    ├── audit_logger.py              # PostgreSQL 审计日志
    ├── file_utils.py                # 文件工具函数（MD5、扩展名校验、文件名解析）
    └── query_cleaner.py             # 用户输入安全清洗（硬拦截 + 软清洗）
```

## 快速开始

### 前置条件

- Python 3.10+
- PostgreSQL（审计日志）
- Dify 服务（知识库 + 对话应用已创建）

### 安装

```bash
# 1. 克隆项目
cd rag-api

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate    # Linux/Mac
venv\Scripts\activate       # Windows

# 3. 安装依赖
pip install -r requirements.txt
```

### 配置

创建 `.env` 文件（参考 `config.py` 中的配置项）：

```env
# ===== Dify 配置 =====
DIFY_DATASET_API_KEY=dataset-xxx       # 知识库 API Key
DIFY_DATASET_ID=xxx                    # 知识库 ID
DIFY_APP_API_KEY=app-xxx               # 对话应用 API Key
DIFY_APP_ID=xxx                        # 对话应用 ID
DIFY_API_BASE=http://localhost/v1      # Dify API 地址

# ===== 权限配置 =====
AUTHORIZED_USERS=user001,user002,admin

# ===== 审计日志 PostgreSQL =====
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=your_password
DB_NAME=dify

# ===== 服务配置 =====
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

### 启动

```bash
python main.py
```

服务默认监听 `http://0.0.0.0:8000`，自动挂载 `../frontend/` 目录下的前端静态文件（如存在）。

## API 接口

### 上传文档

```http
POST /api/v1/upload
Content-Type: multipart/form-data

file: @员工手册_ADM-001_V3.2_20260101.pdf
```

**文件名规范：** `{文件名称}_{文件编号}_V{版本号}_{生效日期}.{扩展名}`

示例：`员工手册_ADM-001_V3.2_20260101.pdf`

**响应示例：**

```json
{
  "success": true,
  "filename": "员工手册_ADM-001_V3.2_20260101.pdf",
  "file_size": 123456,
  "save_path": "uploads/20260101/a1b2c3d4.pdf",
  "upload_time": "2026-01-01T12:00:00",
  "version_info": {
    "document_name": "员工手册",
    "document_id": "ADM-001",
    "version": "3.2",
    "effective_date": "2026-01-01",
    "file_type": "pdf",
    "status": "current"
  },
  "dify_result": {
    "success": true,
    "dify_file_id": "xxx",
    "dify_document_id": "xxx",
    "error": null
  }
}
```

### 智能问答

```http
POST /api/v1/chat
Content-Type: application/json

{
  "user_id": "user001",
  "query": "婚假有几天？"
}
```

**响应示例：**

```json
{
  "answer": "根据《员工手册》第三章第五条，婚假为3天。",
  "source": "dify_knowledge_base"
}
```

## 安全防护

| 层级 | 检测项 | 规则 |
|------|--------|------|
| 硬拦截 | SQL 注入 | `\b(DROP\|DELETE\|INSERT\|...)\b` 精确匹配 |
| 硬拦截 | XSS 攻击 | `<script`、`javascript:`、`onerror=`、`onload=` |
| 硬拦截 | Prompt 注入 | `ignore previous instructions`、`forget all rules` 等 |
| 软清洗 | 空白处理 | 去除首尾空白、合并连续空白符 |
| 软清洗 | 超长截断 | 超过 2000 字符截断 |

命中硬拦截规则时，接口返回 `400` 并拒绝请求，不调用 Dify API，避免浪费配额。

## 文档预处理管线

上传文件经过以下流程处理后进入 Dify 知识库：

```
上传文件
  │
  ├─ 1. 格式校验 ──→ PDF / DOCX / XLSX / XLS
  ├─ 2. 文件名解析 ──→ 提取文档名称、编号、版本、生效日期
  ├─ 3. 大小校验 ──→ ≤ 50MB
  ├─ 4. 文件保存 ──→ uploads/{日期}/{MD5}.{ext}
  │
  ├─ 5. 文档解析 ──→ parser.py
  │     ├─ PDF: PyMuPDF 按页提取
  │     ├─ DOCX: python-docx 提取段落
  │     └─ XLSX/XLS: openpyxl/xlrd 遍历工作表单元格
  │
  ├─ 6. 分块标记 ──→ segment_marker.py
  │     ├─ <parent>: 第一章、第一条、一、等中文编号
  │     └─ <child> : 1、1.、（1）等阿拉伯编号
  │
  ├─ 7. 强制词校验 ──→ force_word_checker.py
  │     检测 "必须/不得/禁止/严禁/应当/不准" 是否丢失
  │
  └─ 8. Dify 入库 ──→ dify_service.py
         ├─ 分段模式: hierarchical
         ├─ 父块: ≤ 1024 tokens，按 <parent> 分割
         └─ 子块: ≤ 50 tokens，按 <child> 分割
```

## 配置参考

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `DIFY_DATASET_API_KEY` | `""` | Dify 知识库 API Key |
| `DIFY_DATASET_ID` | `""` | Dify 知识库 ID |
| `DIFY_APP_API_KEY` | `""` | Dify 对话应用 API Key |
| `DIFY_APP_ID` | `""` | Dify 对话应用 ID |
| `DIFY_API_BASE` | `http://localhost/v1` | Dify API 基础地址 |
| `ALLOWED_EXTENSIONS` | `.pdf,.docx,.xlsx,.xls` | 允许上传的文档格式 |
| `MAX_FILE_SIZE` | `52428800` (50MB) | 文件大小上限（字节） |
| `UPLOAD_DIR` | `./uploads` | 文件存储目录 |
| `AUTHORIZED_USERS` | `user001,user002,admin` | 授权用户列表 |
| `SERVER_HOST` | `0.0.0.0` | 服务监听地址 |
| `SERVER_PORT` | `8000` | 服务监听端口 |
| `DB_HOST` | `localhost` | PostgreSQL 地址 |
| `DB_PORT` | `5432` | PostgreSQL 端口 |
| `DB_USER` | `postgres` | PostgreSQL 用户 |
| `DB_PASSWORD` | `""` | PostgreSQL 密码（需自行设置） |
| `DB_NAME` | `dify` | PostgreSQL 数据库名 |

## 依赖说明

```txt
# Web 框架
fastapi>=0.100.0
uvicorn>=0.23.0
pydantic>=2.0.0

# 文档解析
PyMuPDF>=1.23.0          # PDF
python-docx>=1.0.0       # Word
openpyxl>=3.1.0          # Excel (.xlsx)
xlrd>=2.0.0              # Excel (.xls)

# Dify 集成
httpx>=0.25.0

# 审计日志
asyncpg>=0.29.0          # PostgreSQL 异步驱动

# 其他
python-dotenv>=1.0.0     # 环境变量加载
python-multipart>=0.0.6  # 文件上传
```
