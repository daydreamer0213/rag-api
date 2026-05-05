"""
/api/v1/upload 接口：文档上传与 Dify 知识库入库
"""

from datetime import datetime

from fastapi import APIRouter, File, HTTPException, UploadFile

from config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR
from models.schemas import DifyResult, UploadSuccessResponse, VersionInfo
from services.dify_service import upload_to_dify
from services.document_service import process_document
from utils.audit_logger import log_audit
from utils.file_utils import (
    get_file_md5,
    is_allowed_extension,
    parse_filename_version,
    validate_filename,
)

router = APIRouter()


@router.post("/api/v1/upload", response_model=UploadSuccessResponse)
async def upload_file(file: UploadFile = File(...)):
    """
    文档上传接口

    - 支持格式: PDF、Word(docx)、Excel(xlsx, xls)
    - 文件大小限制: 50MB
    """
    user_id = "unknown"
    try:
        # 1. 文件扩展名校验
        ext = is_allowed_extension(file.filename)
        if ext is None:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式。仅允许: {', '.join(ALLOWED_EXTENSIONS)}"
            )

        # 2. 文件名规范校验
        if not validate_filename(file.filename):
            raise HTTPException(
                status_code=400,
                detail="文件名不符合规范。正确格式: {文件名称}_{文件编号}_V{版本号}_{生效日期}.{扩展名}"
                       "\n示例: 员工手册_ADM-001_V3.2_20260101.pdf"
            )

        # 3. 提取版本元数据
        version_info = parse_filename_version(file.filename)
        user_id = version_info.get("document_id", "unknown")

        # 4. 读取文件内容
        file_content = await file.read()
        file_size = len(file_content)

        # 5. 文件大小校验
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"文件大小超过限制(50MB)，当前: {file_size / (1024*1024):.2f}MB"
            )

        # 6. 计算 MD5，保存文件
        file_md5 = get_file_md5(file_content)
        today = datetime.now().strftime("%Y%m%d")
        save_dir = UPLOAD_DIR / today
        save_path = save_dir / f"{file_md5}{ext}"
        save_dir.mkdir(parents=True, exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(file_content)

        # 7. 文档预处理管线（解析 → 标记 → 校验）
        proc_result = process_document(str(save_path))
        if not proc_result["success"]:
            print(f"[警告] 文档预处理失败: {proc_result.get('error')}")
            # 记录审计日志：预处理失败
            await log_audit(
                user_id=user_id,
                action="upload_document",
                detail=file.filename,
                result=f"预处理失败: {proc_result.get('error')}",
                version_info=version_info,
            )
            return UploadSuccessResponse(
                filename=file.filename, file_size=file_size,
                save_path=str(save_path), upload_time=datetime.now().isoformat(),
                version_info=VersionInfo(**version_info)
            )

        marked_text = proc_result["text"]
        force_check = proc_result["force_check"]
        if not force_check["passed"]:
            print(f"[强制词校验警告] {force_check['summary']}")

        print(f"[DEBUG] marked_text 长度: {len(marked_text)} 字")
        print(f"[DEBUG] marked_text 前200字: {marked_text[:200]}")

        # 8. 上传到 Dify
        dify_result = await upload_to_dify(marked_text, version_info)

        # 9. 记录审计日志
        await log_audit(
            user_id=user_id,
            action="upload_document",
            detail=file.filename,
            result="success" if dify_result.get("success") else str(dify_result.get("error")),
            version_info=version_info,
        )

        return UploadSuccessResponse(
            filename=file.filename, file_size=file_size,
            save_path=str(save_path), upload_time=datetime.now().isoformat(),
            version_info=VersionInfo(**version_info),
            dify_result=DifyResult(**dify_result)
        )

    except HTTPException:
        raise
    except Exception as e:
        # 记录审计日志：上传异常
        await log_audit(
            user_id=user_id,
            action="upload_document",
            detail=file.filename if 'file' in dir() and file else "unknown",
            result=f"异常: {str(e)}",
        )
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {str(e)}")
