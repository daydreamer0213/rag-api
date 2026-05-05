"""
Pydantic 模型定义
"""

from pydantic import BaseModel


class DifyResult(BaseModel):
    """Dify 上传结果模型"""
    success: bool
    dify_file_id: str | None = None
    dify_document_id: str | None = None
    error: str | None = None


class VersionInfo(BaseModel):
    """文档版本信息模型"""
    document_name: str
    document_id: str
    version: str
    effective_date: str
    file_type: str
    status: str = "current"


class UploadSuccessResponse(BaseModel):
    """上传成功响应模型"""
    success: bool = True
    filename: str
    file_size: int
    save_path: str
    upload_time: str
    version_info: VersionInfo
    dify_result: DifyResult = DifyResult(success=False)


class UploadErrorResponse(BaseModel):
    """上传失败响应模型"""
    success: bool = False
    error: str


class ChatRequest(BaseModel):
    """智能问答请求模型"""
    user_id: str
    query: str


class ChatResponse(BaseModel):
    """智能问答响应模型"""
    answer: str
    source: str
