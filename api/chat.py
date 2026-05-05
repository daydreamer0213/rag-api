"""
/api/v1/chat 接口：基于 Dify 知识库的智能问答
"""

from fastapi import APIRouter, HTTPException

from config import AUTHORIZED_USERS
from models.schemas import ChatRequest, ChatResponse
from services.dify_service import query_from_dify
from utils.audit_logger import log_audit
from utils.query_cleaner import clean_user_query

router = APIRouter()


@router.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    智能问答接口：对接 Dify 知识库进行 RAG 问答
    """
    try:
        # 1. 权限校验
        if request.user_id not in AUTHORIZED_USERS:
            raise HTTPException(
                status_code=403,
                detail=f"无权限访问。用户 '{request.user_id}' 不在授权列表中"
            )

        # 2. 清洗用户输入（两级防护：硬拦截 + 软清洗）
        cleaned_query = clean_user_query(request.query)
        if cleaned_query is None:
            raise HTTPException(
                status_code=400,
                detail="输入包含无效内容，请重新输入"
            )
        if not cleaned_query:
            raise HTTPException(
                status_code=400,
                detail="输入内容为空，请提供有效的问题"
            )

        # 3. 调用 Dify 知识库
        dify_result = await query_from_dify(cleaned_query, request.user_id)
        if not dify_result["success"]:
            # 记录审计日志：问答失败
            await log_audit(
                user_id=request.user_id,
                action="ask_question",
                detail=cleaned_query,
                result=f"失败: {dify_result['error']}",
            )
            raise HTTPException(status_code=500, detail=f"Dify 问答服务异常: {dify_result['error']}")

        # 4. 生成答案摘要（截取前 200 字符）
        answer_summary = dify_result["answer"][:200]

        # 5. 记录审计日志：问答成功
        await log_audit(
            user_id=request.user_id,
            action="ask_question",
            detail=cleaned_query,
            result=answer_summary,
        )

        return ChatResponse(answer=dify_result["answer"], source="dify_knowledge_base")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {str(e)}")
