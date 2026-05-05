"""
FastAPI 应用入口：创建 app、挂载路由、启动 uvicorn。
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from api.chat import router as chat_router
from api.upload import router as upload_router
from config import SERVER_HOST, SERVER_PORT

app = FastAPI(title="文档上传服务")

app.include_router(upload_router)
app.include_router(chat_router)

# 挂载前端静态文件（通过 /frontend 或 / 访问）
_frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if _frontend_dir.is_dir():
    app.mount("/frontend", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
