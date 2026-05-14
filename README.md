# RAG API — 面向合规敏感型企业的知识库智能问答系统

独立设计并开发的 RAG 智能问答后端系统，覆盖文档上传解析、知识库入库、问答接口、操作追溯全链路。本地自研文档处理管线，接入 Dify 平台承载知识库检索与 Agent 编排。

## 功能概览

### 1. 文档上传 (`POST /api/v1/upload`)

支持 PDF、Word、Excel 格式文件上传，经过完整预处理管线后导入 Dify 知识库：

| 步骤 | 模块 | 说明 |
|------|------|------|
| 格式/大小校验 | `utils/file_utils.py` | 校验扩展名和文件大小（默认 ≤ 50MB） |
| 文件名解析 | `utils/file_utils.py` | 按 `{名称}_{编号}_V{版本}_{日期}` 规范提取元数据 |
| 文档解析 | `services/parsing/parser.py` | PDF → PyMuPDF，Word → python-docx，Excel → openpyxl/xlrd |
| 分块标记 | `services/parsing/segment_marker.py` | 注入 `<parent>` / `<child>` 层级标记 |
| 块合并 & 标题注入 | `services/parsing/block_merger.py` | 标记边界内合并错误换行，父块标题注入子块 |
| 强制词校验 | `services/parsing/force_word_checker.py` | 解析前后约束词数量比对，防止语义丢失/反转 |
| Dify 入库 | `services/dify_service.py` | hierarchical 模式上传，与本地分块逻辑一一对应 |

其中强制词校验的设计意图：文档解析过程中（如 PDF 文本提取、格式转换），关键约束词（「不得」「必须」「禁止」等）可能意外丢失，导致「员工不得泄露」变成「员工泄露」，语义完全反转。通过解析前后逐词比对，在入库前拦截这类问题。

### 2. 智能问答 (`POST /api/v1/chat`)

对接 Dify 对话 API 进行 RAG 问答，包含两级安全防护：

- **硬拦截**：SQL 注入（`\bDROP\b` 等精确匹配）、XSS（`<script` 等）、Prompt 注入（`ignore previous instructions` 等），命中直接返回 400
- **软清洗**：trim、多空格合并、超 2000 字符截断

### 3. 审计日志

所有操作异步写入 PostgreSQL（asyncpg + JSONB），`version_info` 字段存储完整版本元数据。日志写入失败不阻塞主流程（fire-and-forget）。

## 项目结构

```
rag-api/
├── main.py                          # FastAPI 应用入口
├── config.py                        # 环境变量统一加载
├── requirements.txt
├── Dockerfile                       # 多阶段构建
├── docker-compose.yml               # API + PostgreSQL 编排
├── pytest.ini
├── .github/workflows/ci.yml         # CI 矩阵测试
│
├── api/
│   ├── chat.py                      # /api/v1/chat 问答接口
│   └── upload.py                    # /api/v1/upload 文档上传接口
│
├── models/
│   └── schemas.py                   # Pydantic 请求/响应/元数据模型
│
├── services/
│   ├── dify_service.py              # Dify API 封装（上传 + 对话）
│   ├── document_service.py          # 预处理管线编排
│   └── parsing/
│       ├── parser.py                # 多格式文档解析
│       ├── segment_marker.py        # 父子层级分块标记注入
│       ├── block_merger.py          # 块内行合并 & 标题注入子块
│       └── force_word_checker.py    # 强制词校验（解析前后比对）
│
├── utils/
│   ├── audit_logger.py              # PostgreSQL 异步审计日志
│   ├── file_utils.py                # 文件工具（MD5、扩展名校验、文件名解析）
│   └── query_cleaner.py             # 用户输入安全清洗
│
└── tests/                           # pytest 测试套件（131 用例）
    ├── conftest.py                  # TestClient & 公共 fixture
    ├── test_query_cleaner.py        # 27 tests
    ├── test_file_utils.py           # 17 tests
    ├── test_segment_marker.py       # 22 tests
    ├── test_force_word_checker.py   # 13 tests
    ├── test_block_merger.py         # 7 tests
    ├── test_parser.py               # 6 tests
    ├── test_dify_service.py         # 10 tests
    ├── test_audit_logger.py         # 4 tests
    ├── test_document_service.py     # 4 tests
    ├── test_api_upload.py           # 5 tests
    └── test_api_chat.py             # 8 tests
```

## 快速开始

### 方式一：Docker Compose（推荐，一键启动）

```bash
docker-compose up -d
```

同时启动 API 服务（端口 8000）和 PostgreSQL（端口 5433）。

### 方式二：本地开发

#### 前置条件

- Python 3.10+
- PostgreSQL（审计日志）

#### 安装

```bash
cd rag-api

python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

#### 配置

创建 `.env` 文件：

```env
# Dify 配置
DIFY_DATASET_API_KEY=dataset-xxx
DIFY_DATASET_ID=xxx
DIFY_APP_API_KEY=app-xxx
DIFY_APP_ID=xxx
DIFY_API_BASE=http://localhost/v1

# 权限配置
AUTHORIZED_USERS=user001,user002,admin

# PostgreSQL（审计日志）
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=your_password
DB_NAME=dify

# 服务配置
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

#### 启动

```bash
python main.py
```

服务监听 `http://0.0.0.0:8000`。

## 运行测试

```bash
# 运行全部测试
pytest tests/ -v

# 运行全部测试 + 覆盖率报告
pytest tests/ -v --cov=. --cov-report=term-missing

# 只运行特定模块的测试
pytest tests/test_query_cleaner.py -v
```

**测试分层：**

| 层级 | 测试文件 | 测什么 | 外部依赖 |
|------|---------|--------|---------|
| 纯函数 | test_query_cleaner / test_file_utils / test_segment_marker / test_force_word_checker / test_block_merger | 核心逻辑边界条件 | 无 |
| Mock | test_parser / test_dify_service / test_audit_logger / test_document_service | 外部服务交互和异常处理 | Mock httpx / asyncpg / fitz |
| API 端点 | test_api_upload / test_api_chat | 完整 HTTP 请求-响应流程 | TestClient + 子模块 Mock |

## API 文档

### 上传文档

```http
POST /api/v1/upload
Content-Type: multipart/form-data

file: @员工手册_ADM-001_V3.2_20260101.pdf
```

**文件名规范：** `{文件名称}_{文件编号}_V{版本号}_{生效日期}.{扩展名}`

响应示例：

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

响应示例：

```json
{
  "answer": "根据《员工手册》第三章第五条，婚假为3天。",
  "source": "dify_knowledge_base"
}
```

## 文档处理管线

```
上传文件
  │
  ├─ 1. 格式校验 ──→ PDF / DOCX / XLSX / XLS
  ├─ 2. 文件名解析 ──→ 提取文档名称、编号、版本、生效日期
  ├─ 3. 大小校验 ──→ ≤ 50MB
  ├─ 4. 文件保存 ──→ uploads/{日期}/{MD5}.{ext}
  │
  ├─ 5. 文档解析 ──→ parser.py
  │     ├─ PDF: PyMuPDF 逐页文本提取
  │     ├─ DOCX: python-docx 段落提取
  │     └─ XLSX/XLS: openpyxl/xlrd 单元格遍历
  │
  ├─ 6. 分块标记 ──→ segment_marker.py
  │     ├─ <parent>: 第X章/条、一、、（一）等中文编号 + 假期关键词
  │     └─ <child> : 1/1./（1）等阿拉伯编号
  │
  ├─ 7. 块合并 ──→ block_merger.py
  │     ├─ 标记边界内合并错误换行（CJK 直接拼接，非 CJK 加空格）
  │     ├─ 提取父块标题，独立为子块注入（语义锚点）
  │     └─ 无子项超长父块按句号切分
  │
  ├─ 8. 强制词校验 ──→ force_word_checker.py
  │     ├─ 电子文档：原始文本 vs 解析后文本逐词比对数目
  │     └─ OCR 场景：检查是否大规模丢失（总数 = 0 则告警）
  │
  └─ 9. Dify 入库 ──→ dify_service.py
        ├─ hierarchical 模式
        ├─ 父块 ≤ 1024 tokens，按 <parent> 分割
        └─ 子块 ≤ 60 tokens，按 <child> 分割
```

## 配置参考

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `DIFY_DATASET_API_KEY` | `""` | Dify 知识库 API Key |
| `DIFY_DATASET_ID` | `""` | Dify 知识库 ID |
| `DIFY_APP_API_KEY` | `""` | Dify 对话应用 API Key |
| `DIFY_API_BASE` | `http://localhost/v1` | Dify API 地址 |
| `ALLOWED_EXTENSIONS` | `.pdf,.docx,.xlsx,.xls` | 允许上传的文档格式 |
| `MAX_FILE_SIZE` | `52428800` (50MB) | 文件大小上限（字节） |
| `AUTHORIZED_USERS` | `user001,user002,admin` | 授权用户 ID 列表 |
| `DB_HOST` | `localhost` | PostgreSQL 地址 |
| `DB_PORT` | `5432` | PostgreSQL 端口 |
| `DB_USER` | `postgres` | PostgreSQL 用户 |
| `DB_PASSWORD` | `""` | PostgreSQL 密码 |
| `DB_NAME` | `dify` | PostgreSQL 数据库名 |

## 安全防御

| 层级 | 检测项 | 规则 |
|------|--------|------|
| 硬拦截 | SQL 注入 | `\b(DROP\|DELETE\|INSERT\|...)\b` 独立单词精确匹配 |
| 硬拦截 | XSS 攻击 | `<script`、`javascript:`、`onerror=`、`onload=` |
| 硬拦截 | Prompt 注入 | `ignore previous instructions`、`forget all rules` 等 |
| 软清洗 | 空白处理 | 去除首尾空白、合并连续空白符 |
| 软清洗 | 超长截断 | 超过 2000 字符截断 |
