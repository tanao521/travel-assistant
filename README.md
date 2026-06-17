# 🤖 WanderAI — 智能旅行规划 Agent

基于 **LangGraph + DeepSeek** 的多智能体旅行规划助手，三面板可视化交互，支持实时搜索、动态行程渲染和对话记忆管理。

## ✨ 功能

| 模块 | 说明 |
|------|------|
| 🗺️ 高德地图集成 | POI 搜索、路径规划（驾车/公交/步行）、天气预报、地理编码 |
| 🌐 网页搜索 | Tavily 实时搜索景区信息、汇率、热点 |
| 🧠 记忆管理 | SQLite checkpoint 持久化 + SummarizationMiddleware 自动摘要压缩 |
| 📋 动态行程 | Agent 输出结构化 JSON → 前端渲染 Day Card 时间线 + 预算分布饼图 |
| 🗺️ 交互地图 | Leaflet + 高德瓦片，行程地点自动标点连线，折叠图例 |
| 💱 智能汇率 | 仅跨境行程显示实时汇率，国内显示"现在还不需要换钱哦~" |
| 💡 当地贴士 | Agent 根据目的地自动生成 |
| ⚡ 快捷操作 | 点击后自动替换新操作，备选池兜底 |

## 🏗️ 技术栈

```
FastAPI + LangChain/LangGraph + DeepSeek + Leaflet + Chart.js + Tailwind CSS
```

## 📁 项目结构

```
├── app/
│   ├── agent/          # Agent 定义（工具 + 提示词）
│   │   └── travel_assistant.py
│   ├── api/v1/         # FastAPI 路由
│   │   └── chat.py
│   ├── services/       # Agent 单例服务
│   │   └── agent_service.py
│   ├── models/         # Pydantic 数据模型
│   │   └── schemas.py
│   ├── common/         # 日志等公共模块
│   │   └── logger.py
│   ├── static/         # 前端三面板页面
│   │   └── travel-planner-agent-design.html
│   ├── templates/      # Jinja2 模板（组件化）
│   └── main.py         # 应用入口
├── .env                # 环境变量（不入库）
├── .gitignore
├── pyproject.toml
└── README.md
```

## 🚀 快速启动

### 1. 环境准备

```bash
# Python 3.11+
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS/Linux

pip install fastapi uvicorn langchain langchain-deepseek langchain-tavily langgraph python-dotenv
```

### 2. 配置环境变量

在项目根目录创建 `.env`：

```env
DEEPSEEK_API_KEY=sk-your-deepseek-key
TAVILY_API_KEY=tvly-your-tavily-key
MAP_API_KEY=你的高德地图API Key
```

> 🔑 API Key 获取：
> - DeepSeek: https://platform.deepseek.com/api_keys
> - Tavily: https://tavily.com
> - 高德地图: https://lbs.amap.com

### 3. 启动

```bash
python -m app.main
```

访问 **http://127.0.0.1:8001**

## 🔧 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/chat` | 对话（返回完整回复 + 行程 JSON） |
| GET | `/api/v1/chat/{thread_id}/history` | 获取历史消息 |
| DELETE | `/api/v1/chat/{thread_id}` | 清空对话 |

## 🎯 前端三面板

- **左侧** — AI 对话区 + 快捷操作
- **中间** — 行程时间线 Day Card + 预算概览
- **右侧** — 交互地图 + 预算饼图 + 天气 + 汇率 + 当地贴士

## 📄 License

MIT
