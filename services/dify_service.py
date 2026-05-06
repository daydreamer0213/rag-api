"""
Dify 服务封装：文档上传 + 智能问答
"""

import json

import httpx

from config import DIFY_API_BASE, DIFY_APP_API_KEY, DIFY_DATASET_API_KEY, DIFY_DATASET_ID


async def upload_to_dify(marked_text: str, version_info: dict) -> dict:
    """将预处理后的文档文本上传到 Dify 知识库"""
    if not DIFY_DATASET_API_KEY or not DIFY_DATASET_ID:
        return {
            "success": False,
            "dify_file_id": None,
            "dify_document_id": None,
            "error": "Dify 配置不完整，请检查 DIFY_DATASET_API_KEY 和 DIFY_DATASET_ID"
        }

    file_content = marked_text.encode("utf-8")

    try:
        dataset_headers = {"Authorization": f"Bearer {DIFY_DATASET_API_KEY}"}
        data = {
            "data": json.dumps({
                "indexing_technique": "high_quality",
                "doc_form": "hierarchical_model",
                "process_rule": {
                    "mode": "hierarchical",
                    "rules": {
                        "pre_processing_rules": [
                            {"id": "remove_extra_spaces", "enabled": True},
                            {"id": "remove_urls_emails", "enabled": False}
                        ],
                        "parent_mode": "paragraph",
                        "segmentation": {
                            "separator": "<parent>",
                            "max_tokens": 1024,
                            "chunk_overlap": 0
                        },
                        "subchunk_segmentation": {
                            "separator": "<child>",
                            "max_tokens": 150,
                            "chunk_overlap": 0
                        }
                    }
                }
            })
        }
        doc_filename = (
            f"{version_info.get('document_name', 'document')}_"
            f"{version_info.get('document_id', 'unknown')}_V"
            f"{version_info.get('version', '0')}_"
            f"{version_info.get('effective_date', '').replace('-', '')}.txt"
        )
        files = {"file": (doc_filename, file_content, "text/plain")}

        async with httpx.AsyncClient(timeout=300.0) as client:
            doc_response = await client.post(
                f"{DIFY_API_BASE}/datasets/{DIFY_DATASET_ID}/document/create-by-file",
                files=files, data=data, headers=dataset_headers
            )

        print(f"[DEBUG] 创建文档 - 状态码: {doc_response.status_code}, 响应: {doc_response.text}")

        if doc_response.status_code not in (200, 201):
            return {"success": False, "dify_file_id": None, "dify_document_id": None,
                    "error": f"创建文档失败: {doc_response.status_code} - {doc_response.text}"}

        doc_result = doc_response.json()
        document = doc_result.get("document", {})
        dify_document_id = document.get("id")
        dify_file_id = document.get("data_source_info", {}).get("upload_file_id")

        return {"success": True, "dify_file_id": dify_file_id, "dify_document_id": dify_document_id, "error": None}

    except httpx.RequestError as e:
        return {"success": False, "dify_file_id": None, "dify_document_id": None,
                "error": f"创建文档请求失败: {str(e)}"}
    except Exception as e:
        return {"success": False, "dify_file_id": None, "dify_document_id": None,
                "error": f"创建文档异常: {str(e)}"}


async def query_from_dify(query: str, user_id: str) -> dict:
    """调用 Dify 知识库的对话 API 进行 RAG 问答"""
    if not DIFY_APP_API_KEY:
        return {"success": False, "answer": None,
                "error": "Dify App API Key 未配置，请在 .env 中设置 DIFY_APP_API_KEY"}

    payload = {
        "inputs": {},
        "query": query,
        "response_mode": "blocking",
        "conversation_id": "",
        "user": user_id,
        "files": []
    }
    headers = {
        "Authorization": f"Bearer {DIFY_APP_API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{DIFY_API_BASE}/chat-messages", json=payload, headers=headers
            )

        print(f"[DEBUG] Dify 对话 API - 状态码: {response.status_code}")
        print(f"[DEBUG] Dify 对话 API - 响应体前500字符: {response.text[:500]}")

        if response.status_code not in (200, 201):
            return {"success": False, "answer": None,
                    "error": f"Dify API 返回异常状态码: {response.status_code}"}

        result = response.json()
        answer = result.get("answer", "")
        if not answer or not answer.strip():
            answer = "抱歉，未找到相关制度信息"

        return {"success": True, "answer": answer, "error": None}

    except httpx.RequestError as e:
        return {"success": False, "answer": None, "error": f"请求 Dify API 失败: {str(e)}"}
    except Exception as e:
        return {"success": False, "answer": None, "error": f"调用 Dify API 异常: {str(e)}"}
