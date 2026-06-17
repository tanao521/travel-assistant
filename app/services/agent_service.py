"""Agent 服务 - 管理旅行规划 Agent 的单例生命周期"""

import os
import sqlite3

from dotenv import load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv()

# 复用 agent 模块的配置和工具
from app.agent.travel_assistant import (
    model,
    system_prompt,
    web_search,
    map_tools,
)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "resources", "travel_assistant.db")
DB_PATH = os.path.abspath(DB_PATH)

_agent = None
_checkpointer = None


def get_agent():
    """获取或初始化旅行规划 Agent（懒加载单例）"""
    global _agent, _checkpointer

    if _agent is None:
        from langchain.agents import create_agent
        from langchain.agents.middleware import SummarizationMiddleware

        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

        connection = sqlite3.connect(DB_PATH, check_same_thread=False)
        _checkpointer = SqliteSaver(connection)
        _checkpointer.setup()

        # 摘要中间件：token 超过 40000 时自动压缩为摘要，保留最近 8000 token
        # 避免搜索工具产生大量消息后，Agent "失忆"
        summarization = SummarizationMiddleware(
            model=model,
            trigger=("tokens", 40000),
            keep=("tokens", 8000),
        )

        _agent = create_agent(
            model,
            tools=[web_search] + map_tools,
            system_prompt=system_prompt,
            middleware=[summarization],
            checkpointer=_checkpointer,
        )

    return _agent
