import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain.messages import HumanMessage

from app.models.schemas import ChatRequest
from app.services.agent_service import get_agent

router = APIRouter()


@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    """阻塞式对话接口 - 等待完整回复后返回，减轻前端渲染压力"""
    agent = get_agent()
    config = {"configurable": {"thread_id": request.thread_id}}

    response = agent.invoke(
        {"messages": [HumanMessage(content=request.message)]},
        config=config,
    )

    # 提取最后一条 AI 消息
    ai_messages = [
        msg for msg in response["messages"]
        if msg.type == "ai" and msg.content
    ]
    reply = ai_messages[-1].content if ai_messages else "抱歉，我暂时无法回复。"

    return {"reply": reply, "thread_id": request.thread_id}


@router.get("/chat/{thread_id}/history")
async def get_chat_history(thread_id: str):
    """获取历史消息"""
    agent = get_agent()
    config = {"configurable": {"thread_id": thread_id}}

    try:
        state = agent.get_state(config)
        messages = state.values.get("messages", []) if state.values else []
        return {
            "thread_id": thread_id,
            "messages": [
                {"role": m.type, "content": m.content} for m in messages if m.content
            ],
        }
    except Exception:
        return {"thread_id": thread_id, "messages": []}


@router.delete("/chat/{thread_id}")
async def clear_chat(thread_id: str):
    """清空对话历史"""
    return {
        "message": f"对话 {thread_id} 已标记。开启新对话请使用新的 thread_id。",
    }
