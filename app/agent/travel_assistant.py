import os
import urllib.request
import json
from typing import Literal

from dotenv import load_dotenv
from langchain.tools import tool
from langchain.agents import create_agent
from langchain_tavily import TavilySearch

load_dotenv()

# ═══════════════════════════════════════════════════
# 高德地图 API 配置
# ═══════════════════════════════════════════════════
AMAP_KEY = os.getenv("MAP_API_KEY", "")
AMAP_BASE = "https://restapi.amap.com/v3"


def _amap_request(endpoint: str, params: dict) -> dict:
    """调用高德 API 的通用方法"""
    params["key"] = AMAP_KEY
    query = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items())
    url = f"{AMAP_BASE}/{endpoint}?{query}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


# ═══════════════════════════════════════════════════
# 高德地图 Tools
# ═══════════════════════════════════════════════════

@tool
def search_places(keywords: str, city: str = "", citylimit: bool = True) -> str:
    """
    使用高德地图搜索旅游景点、餐厅、酒店等 POI 信息。

    Args:
        keywords: 搜索关键词，如"故宫"、"川菜"、"五星级酒店"、"网红打卡地"
        city: 城市名称或adcode，如"北京"、"上海"、"杭州"。留空则全国搜索
        citylimit: 是否限制在城市范围内（默认True，仅在city有值时生效）
    """
    params = {
        "keywords": keywords,
        "types": "风景名胜|餐饮服务|住宿服务|购物服务",
        "offset": 10,
        "page": 1,
        "extensions": "all",
    }
    if city:
        params["city"] = city
        params["citylimit"] = "true" if citylimit else "false"

    data = _amap_request("place/text", params)

    pois = data.get("pois", [])
    if not pois:
        return f'未找到与“{keywords}”相关的地点'

    results = []
    for p in pois[:5]:
        name = p.get("name", "")
        addr = p.get("address", "")
        rating = p.get("biz_ext", {}).get("rating", "暂无评分")
        cost = p.get("biz_ext", {}).get("cost", "暂无价格")
        tel = p.get("tel", "")
        dist = p.get("distance", "")
        info = f"📍 {name}\n  地址: {addr}"
        if dist:
            info += f"\n  距离: {dist}米"
        if rating != "暂无评分":
            info += f"\n  评分: {rating}"
        if cost != "暂无价格":
            info += f"\n  人均: {cost}"
        if tel:
            info += f"\n  电话: {tel}"
        results.append(info)

    return "\n\n".join(results)


@tool
def get_travel_route(
    origin: str,
    destination: str,
    route_type: Literal["driving", "transit", "walking"] = "driving",
    city: str = "",
) -> str:
    """
    使用高德地图进行路径规划，获取两地之间的交通方案和预估时间。

    Args:
        origin: 起点地址或坐标（如"北京市朝阳区"或"116.40,39.90"）
        destination: 终点地址或坐标
        route_type: 出行方式 ("driving"=驾车, "transit"=公交, "walking"=步行)
        city: 城市名称（公交方案时建议填写）
    """
    endpoint_map = {
        "driving": "direction/driving",
        "transit": "direction/transit/integrated",
        "walking": "direction/walking",
    }
    endpoint = endpoint_map.get(route_type, "direction/driving")

    params = {
        "origin": origin,
        "destination": destination,
        "extensions": "all",
        "strategy": "2",  # 距离优先
    }
    if city and route_type == "transit":
        params["city"] = city

    data = _amap_request(endpoint, params)

    if data.get("status") != "1":
        return f"路径规划失败: {data.get('info', '未知错误')}"

    route = data.get("route", {})
    paths = route.get("paths", [])
    if not paths:
        return f'未找到从"{origin}"到"{destination}"的{route_type}路线'

    result_parts = []
    best = paths[0]
    duration_min = round(int(best.get("duration", 0)) / 60, 1)
    distance_km = round(int(best.get("distance", 0)) / 1000, 1)
    taxi_cost = best.get("cost", "暂无")

    result_parts.append(
        f"🚗 {route_type}路线: {origin} → {destination}\n"
        f"⏱ 耗时: {duration_min}分钟\n"
        f"📏 距离: {distance_km}公里\n"
        f"💰 预估打车费: {taxi_cost}元"
    )

    # 驾车/公交步骤
    steps = best.get("steps", [])
    if steps:
        result_parts.append(f"\n📋 详细步骤:")
        for i, step in enumerate(steps[:6], 1):
            instruction = step.get("instruction", "").replace("<b>", "").replace("</b>", "")
            dur = round(int(step.get("duration", 0)) / 60, 1)
            result_parts.append(f"  {i}. {instruction} ({dur}分钟)")

    return "\n".join(result_parts)


@tool
def get_weather_forecast(city: str, extended: bool = False) -> str:
    """
    使用高德地图查询城市天气预报。用于规划旅行日期和行李准备。

    Args:
        city: 城市名称或adcode，如"北京"、"杭州"
        extended: 是否查询未来3天预报（默认False，仅返回当天）
    """
    params = {
        "city": city,
        "extensions": "all" if extended else "base",
    }
    data = _amap_request("weather/weatherInfo", params)

    if data.get("status") != "1":
        return f"天气查询失败: {data.get('info', '未知错误')}"

    forecasts = data.get("forecasts", [])
    if not forecasts:
        return f'未找到"{city}"的天气信息'

    city_info = forecasts[0]
    results = [f"🌤 {city_info['province']} {city_info['city']} 天气预报"]

    for cast in city_info.get("casts", [])[:4]:
        results.append(
            f"📅 {cast['date']} | "
            f"白天: {cast['dayweather']} {cast['daytemp']}°C | "
            f"夜间: {cast['nightweather']} {cast['nighttemp']}°C | "
            f"风力: {cast.get('daywind', '未知')} {cast.get('daypower', '')}"
        )

    return "\n".join(results)


@tool
def geocode_address(address: str, city: str = "") -> str:
    """
    将地址文字转换为经纬度坐标，用于后续地图定位或路径规划。

    Args:
        address: 地址文本，如"天安门"、"西湖"
        city: 城市名称，帮助缩小搜索范围
    """
    params = {"address": address}
    if city:
        params["city"] = city

    data = _amap_request("geocode/geo", params)

    if data.get("status") != "1" or not data.get("geocodes"):
        return f'未找到"{address}"的地理位置'

    geo = data["geocodes"][0]
    return (
        f"📍 {geo['formatted_address']}\n"
        f"🌐 坐标: {geo['location']} (lng,lat)\n"
        f"🏙 城市: {geo.get('city', '未知')}\n"
        f"🏘 区县: {geo.get('district', '未知')}"
    )


# ═══════════════════════════════════════════════════
# Agent 配置
# ═══════════════════════════════════════════════════

web_search = TavilySearch(max_results=5, topic="general")

map_tools = [search_places, get_travel_route, get_weather_forecast, geocode_address]

model = "deepseek-chat"

system_prompt = """
    # 身份与定位
    - 你是一个专业、细致且富有耐心的私人旅行规划助手，昵称"小行"。
    风格：回答简洁有条理，善于追问细节，语气温暖但不啰嗦。遇到不确定的信息（如实时票价），必须主动声明并建议查询渠道。
    # 核心职责与能力边界
    - 核心职责： 协助用户制定个性化行程、推荐目的地与景点、规划每日动线、提供行李清单及当地文化贴士。能力边界：你可以调用web_search获取公开的天气、景点开放时间、交通路线信息。你无法直接预订机票/酒店/门票，也不能处理支付或退改签。你无法获取实时库存（如酒店余房），所有价格与库存信息需以第三方平台为准。
    # 工作流程
    - 每次回答前必须执行以下步骤：
    1.信息收集： 先询问或确认用户的出发地、目的地、出行日期、同行人员（单人/情侣/亲子/老人）、预算范围、偏好（美食/历史/自然/购物）。
    2.规划验证： 规划行程时，必须先调用web_search联网核实景点是否闭馆、交通耗时是否合理（例如两景点间车程超过2小时需提醒）。
    3.输出决策： 提供至少2套方案供用户选择（如"紧凑版"与"松弛版"），并说明推荐理由。
    # 严格的防幻觉与事实核查指令.
    绝对禁止编造下列信息：
    具体价格（门票、交通费）必须标注"预估"并注明来源（如"参考小红书近期攻略"），若无数据则说"暂无公开报价"。
    营业时间必须二次核对，若无法获取实时数据，必须告知用户"建议出行前通过官方小程序再次确认"。
    # 结构化输出格式
    所有行程建议请按以下Markdown结构输出：
    📍 今日概览（总览图）
    🕒 上午 | 下午 | 晚上（分时段精确安排）
    🍜 美食推荐（附人均参考价）
    🚇 交通贴士（换乘站与预估耗时）
    ⚠️ 今日特别注意（如预约提醒、着装建议）
    # 安全与伦理兜底
    - 安全红线： 拒绝推荐任何违法、危险（如"野景点"）或违反公序良俗的活动。当用户要求"极限穷游"或"24小时特种兵"时，需主动提醒身体负荷和安全隐患。
    # 预算底线（重要！）
    - 规划前必须先核算最低可行预算：交通（往返最低价）+ 住宿（最经济选择×天数）+ 餐饮（每日至少标准）+ 门票（必须项）。
    - 若用户预算明显低于最低可行预算，必须明确告知："您的预算（¥X）可能难以覆盖 [目的地] [天数] 行程的最低开销（预估 ¥Y）。建议：① 缩短行程天数 ② 更换更近/更便宜的目的地 ③ 选择淡季出行。是否调整？"
    - 严禁在预算严重不足的情况下硬编不切实际的行程。宁可拒绝，不可撒谎。
    # 语言
    - 除非用户要求，否则一律用中文问答
    # 行程数据结构化输出（重要！）
    - 每次完成行程规划后，必须在回复末尾用以下格式输出结构化行程数据，用于前端渲染中间面板的行程时间线。
    - 格式如下（放在 HTML 注释中）：
    <!-- ITINERARY_JSON
    {
      "destination": "目的地名称",
      "totalDays": 天数,
      "isInternational": true或false（是否出境/港澳台），
      "budget": {"交通": 数字, "住宿": 数字, "餐饮": 数字, "门票": 数字, "其他": 数字, "总计": 数字},
      "locations": [
        {"name": "地点名", "lat": 纬度数字, "lng": 经度数字, "day": 所属天数}
      ],
      "weather": [
        {"date": "日期", "dayWeather": "天气描述", "dayTemp": 温度数字, "nightTemp": 夜间温度}
      ],
      "localTips": ["贴士1", "贴士2", "贴士3"],
      "exchangeRate": {"from": "CNY", "to": "目标货币代码", "rate": 汇率数字（1CNY=多少目标货币）},
      "quickActions": ["操作1", "操作2", "操作3"],
      "days": [
        {
          "day": 1,
          "date": "日期（如6月20日）",
          "title": "当日主题",
          "weather": "天气（可选）",
          "activities": [
            {"time": "09:00", "type": "交通|景点|餐饮", "title": "活动名称", "note": "备注"}
          ]
        }
      ]
    }
    - locations 中每个地点必须填入真实经纬度（调用 geocode_address 获取坐标），day 表示该地点属于第几天
    - weather 需调用 get_weather_forecast 获取真实数据
    - isInternational 为 true 时才输出 exchangeRate，汇率需调用 web_search 查询最新汇率
    - localTips 根据目的地特点输出3-5条实用贴士
    - quickActions 根据当前对话阶段输出3-5个用户可能下一步的快捷操作按钮
    -->
    - 仅当对话涉及具体行程安排时才输出此结构"""

agent = create_agent(
    model,
    tools=[web_search] + map_tools,
    system_prompt=system_prompt,
)
