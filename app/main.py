import os

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.chat import router as chat_router
from app.common.logger import setup_logging

# 初始化日志配置
setup_logging()

app = FastAPI(
    title="Travel Assistant API",
    version="1.0",
    description="旅游助手",
)

# 1. 配置跨域资源共享（CORS）
#    插件开发中，由于请求来自浏览器的拓展环境，必须正确配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境建议指定插件的ID或者具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载路由
app.include_router(chat_router, prefix="/api/v1", tags=["对话"])

# 静态文件服务
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir, html=True), name="static")


# 前端 fallback 路由 - 只处理非 API 请求
@app.get("/{path:path}", include_in_schema=False)
async def serve_frontend(path: str):
    # 排除 API 路径
    if path.startswith("api/"):
        return JSONResponse(content={"error": "Not Found"}, status_code=404)

    # 如果请求的是静态文件，直接返回
    file_path = os.path.join(static_dir, path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)

    # 否则返回前端页面（SPA fallback）
    index_path = os.path.join(static_dir, "travel-planner-agent-design.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)

    return {"message": "你的独家旅游助手上线啦~", "status": "ok"}


if __name__ == "__main__":
    import uvicorn

    # 启动命令：python -m app.main
    uvicorn.run("app.main:app", host="127.0.0.1", port=8001, reload=True)
