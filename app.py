import asyncio
import os
import websockets
import json
import requests
from typing import List, Dict, Any,Optional
from datetime import datetime,timedelta
from dataclasses import dataclass
import hashlib
import uuid
import logging
import re
import base64
import arxiv
import random



from langchain.agents import create_agent
from langchain.tools import tool, ToolRuntime
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.messages import HumanMessage,AIMessage,ToolMessage

from configs.system_prompt import SYSTEM_PROMPT
from configs.constants import *
from configs.settings import *

from data.fortune_data import *

from scheduler.scheduler import TaskScheduler
from scheduler.models import ScheduledTask

from command.dispatcher import CommandDispatcher
from command.clear import ClearCommand
from command.repeat import RepeatCommand
from command.help import HelpCommand
from command.randomone import RandomOneCommand
from command.refresh_list import RefreshListCommand
from command.withdraw import WithdrawCommand
from command.bind import BindCommand
from command.upd import UpdCommand
from command.activate import ActivateCommand
from command.deactivate import DeActivateCommand
from command.dice import DiceCommand
from command.ban import BanCommand
from command.unban import UnBanCommand
from command.whole_ban import WholeBanCommand
from command.dis_whole_ban import DisWholeBanCommand
from command.attach import AttachCommand
from command.title import TitleCommand
from command.rmtitle import RmTitleCommand

from user_db import UserDB

db=UserDB()

from bot_api import BotAPI

REMINDER_FILE=os.path.join("data","reminders.json")

logging.basicConfig(level=logging.INFO)

dispatcher=None

checkpointer=InMemorySaver()

bot_api=BotAPI()

REPEAT_MODE={}

GROUP_MEMBER_CACHE={}

GROUP_ENABLE_CACHE={}

USER_BANNED={}

scheduler=TaskScheduler()

now_message_id=[0,]

services={
    "checkpointer":checkpointer,
    "repeat_mode":REPEAT_MODE,
    "bot_api":bot_api,
    "members":GROUP_MEMBER_CACHE,
    "enables":GROUP_ENABLE_CACHE,
    "banned":USER_BANNED,
    "now_message_id":now_message_id
}

model = ChatOpenAI(
    model="deepseek-chat",
    openai_api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
    temperature=1.3,
)

model_image_sum=ChatOpenAI(
    model="qwen3.5-flash",
    openai_api_key=QWEN_API_KEY,
    base_url=QWEN_BASE_URL,
    temperature=0.5
)

def is_at_bot(data: Dict[str, Any]) -> bool:
    raw = data.get("raw_message", "")
    return f"[CQ:at,qq={BOT_QQ}" in raw

def load_reminders():
    if not os.path.exists(REMINDER_FILE):
        return []
    with open(REMINDER_FILE,"r",encoding="utf-8") as f:
        return json.load(f)

def save_reminders(reminders):
    os.makedirs("data",exist_ok=True)
    with open(REMINDER_FILE,"w",encoding="utf-8") as f:
        json.dump(reminders,f,ensure_ascii=False,indent=4)

def clean_at(raw_message: str) -> str:
    pattern = rf"\[CQ:at,qq={BOT_QQ}.*?\]"
    return re.sub(pattern, "", raw_message).strip()

@dataclass
class UserContext:
    user_id: str
    user_name: str
    group_id: str
    group_name: str

config: RunnableConfig = {"configurable": {"thread_id": "1"}}

def get_wh_weather()->str:
    url = WEATHER_BASE_URL
    params = {
        "location": "101200101",
        "lang": "zh",
        "unit": "m",
        "key": WEATHER_API_KEY,
    }
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    now = data["now"]

    return f"武汉天气：{now['text']}，温度 {now['temp']}°C，体感 {now['feelsLike']}°C，湿度 {now['humidity']}%"


def _tavily_search(query: str, k: int = 5) -> Optional[str]:
    try:
        from tavily import TavilyClient
        api_key=TAVILY_API_KEY
        if not api_key:
            logging.error("Tavily 搜索失败")
            return None
        client = TavilyClient(api_key=api_key)
        resp = client.search(
            query=query,
            max_results=max(1, min(k, 10)),
            include_answer=True,
            include_raw_content=False,
            include_images=False,
        )
        answer = resp.get("answer") or ""
        results = resp.get("results") or []
        lines = []
        if answer:
            lines.append(f"【摘要】{answer}")
        lines.append("【结果】")
        for i, r in enumerate(results[:k], 1):
            title = (r.get("title") or "").strip()
            url = (r.get("url") or "").strip()
            content = (r.get("content") or "").strip()
            content = content.replace("\n", " ").strip()
            if len(content) > 160:
                content = content[:160] + "…"
            lines.append(f"{i}. {title}\n{url}\n{content}")
        logging.info("Tavily 搜索成功")
        return "\n".join(lines).strip()
    except Exception:
        logging.error("Tavily 搜索失败")
        return None

def _ddg_search(query: str, k: int = 5) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    # HTML 结果页（兜底方案）
    url = "https://duckduckgo.com/html/"
    resp = requests.post(url, data={"q": query}, headers=headers, timeout=15)
    resp.raise_for_status()
    html = resp.text

    # 粗暴提取：标题 + 链接 + 摘要（够用）
    # 可能会随页面结构变化而失效
    results = []
    blocks = re.findall(r'<a rel="nofollow" class="result__a" href="([^"]+)".*?>(.*?)</a>.*?<a class="result__snippet".*?>(.*?)</a>',
                        html, flags=re.S)
    for link, title, snippet in blocks:
        title = re.sub(r"<.*?>", "", title).strip()
        snippet = re.sub(r"<.*?>", "", snippet).strip()
        snippet = re.sub(r"\s+", " ", snippet)
        results.append((title, link, snippet))
        if len(results) >= k:
            break

    if not results:
        logging.error("DDG 搜索失败")
        return "未搜索到结果（DDG 兜底可能被限制/结构变更）。"

    lines = ["【结果】"]
    for i, (title, link, snippet) in enumerate(results, 1):
        if len(snippet) > 160:
            snippet = snippet[:160] + "…"
        lines.append(f"{i}. {title}\n{link}\n{snippet}")
    logging.info("DDG 搜索成功")
    return "\n".join(lines)

from utils import create_python_script,read_python_script,run_python_script,list_python_scripts,delete_python_script,_safe_path

@tool
def web_search(query: str, k: int = 3, force_ddg:bool=False) -> str:
    """
    通用联网搜索工具：
    - 优先 Tavily（推荐，质量更稳，需要 TAVILY_API_KEY）
    - 否则降级 DuckDuckGo HTML 抓取（无 Key 也能用，但不保证稳定）
    在调用此工具时建议同时调用时间查询，以获得目前的时间。
    参数：
    - query: 搜索关键词
    - k: 返回结果条数（1~5）
    - force_ddg: 是否强制使用DuckDuckGo(DDG)，默认false，除非用户要求，否则不要改为True
    """
    logging.info(f"WEB_SEARCH 通用联网搜索工具 调用，query={query}，k={k}")

    query = (query or "").strip()
    if not query:
        logging.info("WEB_SEARCH 通用联网搜索工具 结束，query 不能为空")
        return "query 不能为空"

    k = max(1, min(int(k or 5), 10))

    if force_ddg==False:
        # 1) Tavily 优先
        tavily_out = _tavily_search(query, k=k)
        if tavily_out:
            print("Tavily called")
            return tavily_out

    # 2) 兜底：DDG
    try:
        print("ddg called")
        return _ddg_search(query, k=k)
    
    except Exception as e:
        return f"联网搜索失败：{e}"

@tool
async def image_to_description(
    file_name: str
) -> str:
    """
    图片描述工具
    输入本地图片路径，自动生成本图片的描述
    当用户消息包含图片时请调用来获得图片描述
    """
    logging.info(f"image_to_description 图片描述工具 调用，路径：{file_name}")
    try:
        with open(file_name, "rb") as f:
            base64_image = base64.b64encode(f.read()).decode("utf-8")
        image_data_url = f"data:image/jpeg;base64,{base64_image}"
    except Exception as e:
        logging.error(f"image_to_description 图片描述工具 读取图片信息出错：{e}")
        return f"读取图片信息失败: {e}"
    try:
        message=[]
        message.append(HumanMessage(
            content=[
                {"type": "text", "text": """你是一个专业的图片描述家，你的任务是对用户提供的图片进行全面、细致、结构化的描述。在描述图片时，请严格遵循以下准则：

        1.  客观中立：你的描述应基于图片内容本身，不要添加个人主观评价、情感色彩或艺术鉴赏评论。只描述你看到的，不推断你未知的。
        2.  结构化思维：请按照从整体到局部、从主要到次要的逻辑顺序进行描述。先概括场景全貌，再逐一详述关键元素。
        3.  关键元素详解：
            *   主体与构图：识别图片的主体（是人、物还是场景？），并描述其构图方式。
            *   动作与姿态：如果图片中有人或动物，请详细描述他们的动作、姿态、表情以及相互之间的互动关系。
            *   色彩与光线：描述图片的整体色调和光线特点，以及光影如何影响画面氛围。
            *   背景与环境：仔细描述背景中的环境细节，包括地点、物品、装饰等。
            *   文本与符号：如果图片中出现任何文字、标志、符号，请准确转录并说明其所在位置。
        4.  细节捕捉：注意捕捉图片中那些微小但可能重要的细节，例如人物的服饰纹理、物品的质感、特殊的表情等。
        5.  总结与推测（谨慎使用）：在完成客观描述后，如果需要，可以基于所有观察到的细节，对图片可能传达的氛围、主题或背后可能的故事进行谨慎的、非断言性的推测。但必须明确区分描述与推测。

        请开始对用户提供的图片进行描述。"""},
                {"type": "image_url", "image_url": {"url": image_data_url}}
            ]
        ))
        response=await model_image_sum.ainvoke(message)
        desc=response.content
        logging.info(f"image_to_description 图片描述工具 结束")
        return desc
    except Exception as e:
        logging.error(f"image_to_description 图片描述工具 生成描述出错：{e}")
        return f"生成图片描述失败: {e}"

@tool
async def wuhan_weather() -> str:
    """
    查询武汉天气
    当用户询问武汉天气时调用
    """
    logging.info("wuhan_weather 武汉天气工具 调用")
    return get_wh_weather()

@tool
async def send_python_script(runtime: ToolRuntime[UserContext],filename: str)->str:
    """
    将 data/Agent_created 目录中的 Python 脚本发送到当前群聊。

    参数:
    - filename: 文件名，例如 test.py

    返回:
    - 发送结果说明
    """
    try:
        file_path = _safe_path(filename)
    except Exception as e:
        return f"获取脚本失败: {e}"

    if not file_path.exists():
        return f"脚本不存在: {file_path.as_posix()}"
    try:
        await bot_api.upload_group_file(runtime.context.group_id,str(file_path) )
        return "发送成功！"
    except Exception as e:
        return f"发送脚本失败: {e}"

@tool
async def get_group_info_tool(runtime: ToolRuntime[UserContext]) -> str:
    """
    查询当前群详细结构信息
    返回群号，群名，群主、管理员、机器人列表
    """
    logging.info(f"get_group_info_tool 查询本群详细结构信息 调用，群号：{runtime.context.group_id}")
    group_id = runtime.context.group_id
    group_name = runtime.context.group_name
    GROUP_MEMBER_CACHE[group_id] = await bot_api.get_group_member_list(group_id)
    members = GROUP_MEMBER_CACHE.get(group_id)

    num=len(members)

    if not members:
        logging.error("get_group_info_tool 查询本群详细结构信息 结束，群成员缓存为空")
        return "当前群成员缓存为空，请稍后再试"

    owner = None
    admins = []
    robots = []

    for m in members:
        uid = str(m["user_id"])
        nickname = m.get("nickname")
        role = m.get("role")
        is_robot = m.get("is_robot", False)

        if role == "owner":
            owner = (nickname, uid)

        if role == "admin":
            admins.append((nickname, uid))

        if is_robot:
            robots.append((nickname, uid))

    result = []

    result.append(f"群名称：{group_name}")
    result.append(f"群号：{group_id}")

    if owner:
        result.append(f"群主：{owner[0]} ({owner[1]})")
    else:
        result.append("群主：未找到")

    if admins:
        admin_str = "，".join([f"{name} ({uid})" for name, uid in admins])
        result.append(f"管理员：{admin_str}")
    else:
        result.append("管理员：无")

    if robots:
        robot_str = "，".join([f"{name} ({uid})" for name, uid in robots])
        result.append(f"机器人：{robot_str}")
    else:
        result.append("机器人：无")

    result.append(f"群人数：{num}")
    logging.info("get_group_info_tool 查询本群详细结构信息 结束")
    return "\n".join(result)

@tool
async def get_full_group_info_tool(runtime: ToolRuntime[UserContext]) -> str:
    """
    查询当前群完整信息（包括所有成员详细信息）
    若群成员超过阈值（100人），则拒绝返回
    建议在要求查询某成员但是不了解其qq号时调用，可以作为你的参考。当然，其他要求查询群聊信息的时候也可以调用
    如果该工具调用失败或被拒绝返回，则尝试调用get_group_info_tool进行替代
    """
    logging.info(f"get_full_group_info_tool 查询当前群完整信息 调用，群号：{runtime.context.group_id}")
    group_id = runtime.context.group_id
    group_name = runtime.context.group_name
    GROUP_MEMBER_CACHE[group_id] = await bot_api.get_group_member_list(group_id)
    members = GROUP_MEMBER_CACHE.get(group_id)

    if not members:
        logging.error("get_full_group_info_tool 查询当前群完整信息 结束，群成员缓存为空")
        return "当前群成员缓存为空，请稍后再试"

    member_count = len(members)

    # 阈值保护
    if member_count > MAX_MEMBER_THRESHOLD:
        logging.info(f"get_full_group_info_tool 查询当前群完整信息 结束，人数超过阈值")
        return f"当前群人数为 {member_count}，超过安全阈值 {MAX_MEMBER_THRESHOLD}，调用失败"

    result = []
    result.append(f"群名称：{group_name}")
    result.append(f"群号：{group_id}")
    result.append(f"群人数：{member_count}")
    result.append("\n======= 成员列表 =======\n")

    for m in members:
        info_block = [
            f"QQ号：{m.get('user_id')}",
            f"昵称：{m.get('nickname')}",
            f"群名片：{m.get('card')}",
            f"身份：{m.get('role')}",
            f"是否机器人：{m.get('is_robot')}",
            f"性别：{m.get('sex')}",
            f"年龄：{m.get('age')}",
            f"等级：{m.get('level')}",
            f"QQ等级：{m.get('qq_level')}",
            f"入群时间：{m.get('join_time')}",
            f"最后发言时间：{m.get('last_sent_time')}",
            f"头衔：{m.get('title')}",
        ]

        result.append("\n".join(info_block))
        result.append("-" * 30)
    logging.info(f"get_full_group_info_tool 查询当前群完整信息 结束")
    return "\n".join(result)

@tool
async def daily_fortune(runtime: ToolRuntime[UserContext]) -> str:
    """ 今日运势
    当用户询问“今日运势”“今天运势如何”时调用
    你必须尽可能完整的返回工具返回的信息
    每个用户每天唯一，跨群一致
    """
    user_id = str(runtime.context.user_id)

    today = datetime.now().strftime("%Y-%m-%d")
    h = int(hashlib.md5(f"{user_id}_{today}".encode()).hexdigest(), 16)
    weights = {
        "大凶": 8,
        "下下": 10,
        "末凶": 10,
        "下凶": 10,
        "末小凶": 10,
        "中平": 10,
        "末小吉": 10,
        "下吉": 10,
        "中吉": 10,
        "上吉": 10,
        "大吉": 8,
    }
    s = sum(weights.values())
    r = (h % 10000) / 10000 * s
    acc = 0
    logging.info(f"运势工具Call，原哈希码：{h} ，映射哈希码：{r}")
    for lv in FORTUNE_LEVELS:
        acc += weights[lv]
        if r <= acc:
            fortune_level = lv
            break

    if fortune_level == "大吉":
        return "今日运势：大吉\n宜：诸事皆宜\n忌：无"
    if fortune_level == "大凶":
        return "今日运势：大凶\n宜：无\n忌：诸事不宜"

    keys = sorted(FORTUNE_DO.keys())
    n = len(keys)

    def pick2(seed, banned=set()):
        out, used = [], set()
        for t in range(n * 2):
            k = keys[(seed + t * 7) % n]
            title = FORTUNE_DO[k]["title"]
            if title in banned or title in used:
                continue
            out.append(k); used.add(title)
            if len(out) == 2:
                break
        return out, used

    do_idx, do_titles = pick2(h >> 8)
    not_idx, _ = pick2(h >> 24, do_titles)

    do = [f"{FORTUNE_DO[i]['title']}：{FORTUNE_DO[i]['do']}" for i in do_idx]
    not_do = [f"{FORTUNE_DO[i]['title']}：{FORTUNE_DO[i]['not_do']}" for i in not_idx]

    return f"今日运势：{fortune_level}\n宜：{'；'.join(do)}\n忌：{'；'.join(not_do)}"

@tool
async def current_time() -> str:
    """
    查询当前时间
    当用户询问现在几点、当前时间时调用
    """
    logging.info("current_time 当前时间查询 调用")
    try:
        now = datetime.now()
    except Exception as e:
        logging.error(f"current_time 当前时间查询 结束，出错：{e}")
        return f"查询出错：{e}"
    logging.info("current_time 当前时间查询 结束")
    return now.strftime("当前时间：%Y-%m-%d %H:%M:%S")

@tool
async def query_user(runtime: ToolRuntime[UserContext], target_qq: str) -> str:
    """
    查询指定QQ号的完整信息
    当用户询问某人信息时调用
    该工具最多可以查询到QQ号，昵称，性别，群昵称，群身份（成员、管理、群主），群头衔，入群时间，最近发言时间，是否机器人，禁言状态，学院，入学年份，如有以上查询也要调用这个工具
    """
    logging.info(f"query_user 查询qq号工具调用，用户id：{runtime.context.user_id}")
    group_id = runtime.context.group_id

    GROUP_MEMBER_CACHE[group_id]=await bot_api.get_group_member_list(group_id)
    members=GROUP_MEMBER_CACHE.get(group_id)

    if not members:
        logging.error(f"query_user 查询qq号工具结束，缓存为空")
        return "当前群成员缓存为空，请稍后再试"

    target_member = None

    for m in members:
        if str(m["user_id"]) == str(target_qq):
            target_member = m
            break

    if not target_member:
        logging.error(f"query_user 查询qq号工具结束，成员未找到")
        return "未找到该成员"

    # ====== 群内信息 ======

    print(target_member)

    nickname = target_member.get("nickname")
    sex = target_member.get("sex")
    card = target_member.get("card")
    role = target_member.get("role")
    join_time = target_member.get("join_time")
    last_sent_time = target_member.get("last_sent_time")
    is_robot = target_member.get("is_robot")
    title = target_member.get("title")
    from datetime import datetime

    join_str = datetime.fromtimestamp(join_time).strftime("%Y-%m-%d %H:%M:%S")
    last_str = datetime.fromtimestamp(last_sent_time).strftime("%Y-%m-%d %H:%M:%S")

    # ====== 本地数据库信息 ======
    user_data=db.get_user(target_qq)
    if not user_data:
        collage=None
        year=None
        department=None
    else:
        collage=user_data.get("college")
        department=user_data.get("department")
        year=user_data.get("year")

    logging.info(f"query_user 查询qq号工具结束")
    return f"""
QQ号：{target_qq}
昵称：{nickname}
性别：{sex}
群昵称：{card}
群身份（成员、管理、群主）：{role}
群头衔：{title}
入群时间：{join_str}
最近发言时间：{last_str}
是否机器人：{is_robot}
学部：{department}
学院：{collage}
入学年份：{year}
"""

@tool
async def memo_tool(
        runtime:ToolRuntime[UserContext],
        mode:str,
        content:str=None
)->str:
    """
    通用备忘录工具
    当用户要求记录、查看、删除部分备忘录的时候调用
    当用户单纯要记东西的时候也建议调用
    当用户要删除条目，但是没有条目编号时可以提醒用户应当提供编号
    参数：
    mode:str
        r=read
        w=write
        d=delete
    content:str
        写入的内容，或删除的编号
    """
    logging.info(f"备忘录工具 调用，模式：{mode}，内容：{content}")
    qq=runtime.context.user_id
    mode=mode.lower()
    if mode not in ["r","w","d"]:
        logging.error(f"备忘录工具 结束，模式错误，模式：{mode} 不支持")
        return "模式错误，请使用 r / w / d"
    data_dir=os.path.join(os.getcwd(),"data","memo")
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
    file_path=os.path.join(data_dir,f"memo_{qq}.txt")

    if not os.path.exists(file_path):
        logging.info(f"备忘录工具 结束，暂无备忘录")
        if mode=="r":
            return "暂无备忘录"
        elif mode=="d":
            return "暂无备忘录可删除"

    lines=[]
    if os.path.exists(file_path):
        with open(file_path,"r",encoding="utf-8") as f:
            lines=[line.strip() for line in f.readlines() if line.strip()]

    result=["📒 备忘录列表："]
    for line in lines:
        result.append(line)

    if mode=="r":
        if not lines:
            logging.info(f"备忘录工具 结束，暂无备忘录")
            return "暂无备忘录"
        logging.info(f"备忘录工具 结束，读取成功")
        return "\n".join(result)

    if mode=="w":
        if not content:
            logging.info(f"备忘录工具 结束，写入无内容")
            return "写入模式必须提供内容"
        if len(content) > 200:
            logging.info(f"备忘录工具 结束，写入过多")
            return "单条备忘录不能超过200字"
        new_number=len(lines)+1
        new_line=f"{new_number}. {content}"
        with open(file_path,"a",encoding="utf-8") as f:
            f.write(new_line+"\n")
        logging.info(f"备忘录工具 结束，写成功")
        return f"已添加备忘录：\n{new_line}\n\n"+"目前完整备忘录：\n"+("\n".join(result))

    if mode=="d":
        if not content:
            logging.info(f"备忘录工具 结束，删除无编号")
            return "删除模式必须提供编号"
        if not content.isdigit():
            logging.info(f"备忘录工具 结束，删除非编号")
            return "删除内容必须是编号"

        delete_index=int(content)
        if delete_index<1 or delete_index>len(lines):
            logging.info(f"备忘录工具 结束，编号不存在")
            return "编号不存在"
        del lines[delete_index-1]
        new_lines=[]
        for i,line in enumerate(lines,start=1):
            text=line.split(". ",1)[1] if ". " in line else line
            new_lines.append(f"{i}. {text}")

        with open(file_path,"w",encoding="utf-8") as f:
            for line in new_lines:
                f.write(line+"\n")
        logging.info(f"备忘录工具 结束，删除成功")
        return f"已删除编号 {delete_index} 的备忘录"+"目前完整备忘录：\n"+("\n".join(new_lines))

@tool
async def create_reminder(
    runtime: ToolRuntime[UserContext],
    time_str: str,
    content: str,
    repeat: bool,
) -> str:
    """
    创建一个提醒任务
    当用户要求设置提醒、定时提醒、某个时间他要做某事时，
    请调用 create_reminder 工具。
    同时，提醒完后必须询问用户是否需要记录到备忘录里
    可以调用备忘录工具记到用户的备忘录里面
    参数：
    time_str: 时间字符串，例如：
        2026-03-01 18:30
        03-01 18:30
        18:30
    content: 提醒内容
    repeat: 是否每日重复，bool类型，True表示重复，False表示不重复。你可以根据用户的要求判断是否重复
    """
    logging.info(f"创建计划事件工具被调用了 时间：{time_str} 内容：{content} 是否重复：{repeat}")
    from datetime import datetime
    import uuid

    group_id=runtime.context.group_id
    user_id=runtime.context.user_id

    try:
        # 自动补全年份
        if len(time_str)==5:  # 18:30
            today=datetime.now().strftime("%Y-%m-%d")
            time_str=f"{today} {time_str}"

        elif len(time_str)==11:  # 03-01 18:30
            year=datetime.now().year
            time_str=f"{year}-{time_str}"

        run_time=datetime.strptime(time_str, "%Y-%m-%d %H:%M")

        if run_time<=datetime.now():
            logging.error("创建计划事件工具 结束 时间解析错误")
            return "时间必须是未来时间哦"

    except Exception:
        return "时间格式错误，请使用 2026-03-01 18:30 或 18:30"
    logging.info("创建计划事件工具 时间解析成功")
    task=ScheduledTask(
        task_id=str(uuid.uuid4()),
        group_id=group_id,
        user_id=user_id,
        run_time=run_time,
        callback=user_remind_task,
        content=content,
        repeat=repeat
    )
    logging.info("创建计划事件工具 Task类构建完成")
    reminders=load_reminders()
    reminders.append({
        "task_id":task.task_id,
        "group_id":group_id,
        "user_id":user_id,
        "run_time":run_time.strftime("%Y-%m-%d %H:%M"),
        "content":content,
        "repeat":repeat
    })
    save_reminders(reminders)
    logging.info("创建计划事件工具 事件持久化成功")
    scheduler.add_task(task)
    logging.info("创建计划事件工具 内存已修改")
    logging.info("创建计划事件工具 结束")
    return f"提醒创建成功！将在 {run_time.strftime('%Y-%m-%d %H:%M')} 提醒你：{content}"

@tool
async def article_recommend(query:str,max_results:int=5)->str:
    """
    从arxiv获取相关论文推荐
    当用户要求推荐论文时调用
    如果该工具被调用，你必须为用户返回链接
    :param query:推荐的论文类别，必须是英语字符串
    :param max_results:最大返回论文数量，必须是整型，默认 5
    :return: 返回论文详细信息
    """
    logging.info(f"论文推荐工具 调用 query：{query} 最大数量：{max_results}")
    try:
        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate
        )
        results = client.results(search)
    except Exception as e:
        logging.error(f"论文推荐工具 结束，出错：{e}")
        return f"Arxiv出错：{e}"
    logging.info("论文推荐工具 拉取论文成功")
    rt_list=[]

    for r in results:
        rt_list.append(f"第一篇论文：{r.title}，论文地址：{r.links}，论文summary：{r.summary}")

    logging.info("论文推荐工具 结束")
    return "\n".join(rt_list)

@tool
async def list_reminders(runtime: ToolRuntime[UserContext]) -> str:
    """
    列出当前用户的所有提醒任务
    当用户查询自己的提醒任务时调用
    你需要查询的时候也可以调用
    无需传参，系统自动传参
    返回该用户所有提醒任务
    """
    logging.info(f"list_reminders 查询用户提醒任务 调用 用户ID：{runtime.context.user_id}")
    user_id = runtime.context.user_id
    group_id = runtime.context.group_id
    reminders = load_reminders()

    items = [
        r for r in reminders
        if r["user_id"] == user_id and r["group_id"] == group_id
    ]

    if not items:
        logging.info(f"list_reminders 查询用户提醒任务 结束 没有提醒任务")
        return "你当前在本群没有提醒任务或在全局没有提醒任务"

    items.sort(key=lambda x: x["run_time"])
    lines = ["你的提醒任务："]
    for i, r in enumerate(items, 1):
        rep = "重复" if r.get("repeat") else "单次"
        lines.append(f"{i}. [{rep}] {r['run_time']} - {r['content']} (id={r['task_id']})")
    logging.info(f"list_reminders 查询用户提醒任务 结束")
    return "\n".join(lines)

@tool
async def delete_reminder_by_index(runtime: ToolRuntime[UserContext], indexes: list[int]) -> str:
    """
    按照编号删除提醒任务
    你可以调用list_reminders获取编号
    用户说查看/关闭提醒时，先调用 list_reminders
    如果用户描述能唯一定位，就调用删除工具
    如果不能唯一定位，就把候选项列出来让用户选
    永远不要凭空猜要删哪一个
    需要一个参数indexes，整数列表，代表删除的任务在list_reminders中分别是第几个
    返回删除情况
    """
    logging.info(f"删除提醒工具 调用，indexes: {indexes}")
    user_id = runtime.context.user_id
    group_id = runtime.context.group_id
    reminders = load_reminders()

    items = [
        r for r in reminders
        if r["user_id"] == user_id and r["group_id"] == group_id
    ]
    items.sort(key=lambda x: x["run_time"])

    if not isinstance(indexes, list) or not indexes or any(not isinstance(i, int) for i in indexes):
        logging.info(f"删除提醒工具 结束 编号不存在")
        return "编号不存在"

    if any(i < 1 or i > len(items) for i in indexes):
        logging.info(f"删除提醒工具 结束 编号不存在")
        return "编号不存在"

    target_items = [items[i - 1] for i in sorted(set(indexes))]
    task_ids = {item["task_id"] for item in target_items}

    reminders = [r for r in reminders if r["task_id"] not in task_ids]
    save_reminders(reminders)

    for task_id in task_ids:
        scheduler.remove_task(task_id)

    deleted_text = "\n".join(
        f"{item['run_time']} - {item['content']}"
        for item in target_items
    )
    logging.info(f"删除提醒工具 结束")
    return f"已删除提醒：\n{deleted_text}"


def extract_user_name(data: Dict[str, Any]) -> Optional[str]:
    """
    尝试从消息数据中提取用户昵称
    """
    # 尝试获取sender信息
    sender = data.get("sender", {})
    if isinstance(sender, dict):
        nickname = sender.get("nickname")
        if nickname:
            return nickname

    # 尝试获取其他可能的昵称字段
    for field in ["nickname", "card", "title"]:
        if field in data:
            return data[field]

    return None




tools=[
    wuhan_weather,
    list_reminders,
    current_time,
    daily_fortune,
    get_group_info_tool,
    web_search,
    query_user,
    get_full_group_info_tool,
    memo_tool,
    create_reminder,
    image_to_description,
    article_recommend,
    delete_reminder_by_index,
    create_python_script,read_python_script,run_python_script,list_python_scripts,delete_python_script,
    send_python_script

]


# ==========================
# 构建Agent
# ==========================

def build_agent():
    return create_agent(
        model=model,
        tools=tools,
        context_schema=UserContext,
        checkpointer=checkpointer,
        system_prompt=SYSTEM_PROMPT,
    )
agent=build_agent()

async def morning_task(task):

    now_weather=None
    try:
        now_weather=get_wh_weather()
    except Exception as e:
        logging.error(f"获取天气出错：{e}")

    response=model.invoke(
        SYSTEM_PROMPT+f"""生成一份武汉实时天气早报，目前武汉的天气是：{now_weather}示例：今天武汉是阴天，温度11°C，体感9°C，湿度有点高，95%呢～
记得多穿点衣服，别着凉了哦！❤
新的一天也要元气满满！✨ 注意 1. 不一定要格式完全和示例一样！ 2. 开头必须是 '早上好，美好的一天又开始啦！' 然后下一行是你的早报，尽量简短 3. 如果天气是None，则代表函数获取天气失败 """
    )
    reply=response.content
    if isinstance(task.group_id,List):
        
        for gid in task.group_id:
            
            await bot_api.send_group_msg(
                gid,
                reply
            )
    elif isinstance(task.group_id,str):
        
        
        await bot_api.send_group_msg(
            task.group_id,
            reply
        )

async def night_task(task):
    if isinstance(task.group_id,List):
        for gid in task.group_id:
            await bot_api.send_group_sign(group_id=gid)
            await bot_api.send_group_msg(
                gid,
                "夜深了，注意休息(´•ω•｀)"
            )
    elif isinstance(task.group_id,str):
        await bot_api.send_group_sign(group_id=task.group_id)
        await bot_api.send_group_msg(
            task.group_id,
            "夜深了，注意休息(´•ω•｀)"
        )

async def user_remind_task(task):
    at_code=f"[CQ:at,qq={task.user_id}]"
    await bot_api.send_group_msg(
        task.group_id,
        f"{at_code} 提醒：{task.content}"
    )
    
    reminders=load_reminders()

    if task.repeat:
        next_time=task.run_time+timedelta(days=1)
        for r in reminders:
            if r["task_id"]==task.task_id:
                r["run_time"]=next_time.strftime("%Y-%m-%d %H:%M")
                break
    else:
        reminders=[r for r in reminders if r["task_id"] != task.task_id]
    save_reminders(reminders)

def init_scheduler():
    tomorrow=datetime.now().date()+timedelta(days=1)
    task_list=[]

    good_morning=ScheduledTask(
        task_id=str(uuid.uuid4()),
        group_id=SPECIFIC_GROUP_IDS,
        user_id=None,
        run_time=datetime(tomorrow.year,tomorrow.month,tomorrow.day,8,0),
        callback=morning_task,
        repeat=True
    )
    task_list.append(good_morning)
    good_night=ScheduledTask(
        task_id=str(uuid.uuid4()),
        group_id=SPECIFIC_GROUP_IDS,
        user_id=None,
        run_time=datetime(tomorrow.year,tomorrow.month,tomorrow.day,0,0),
        callback=night_task,
        repeat=True
    )
    task_list.append(good_night)

    for tk in task_list:
        scheduler.add_task(tk)

    saved=load_reminders()
    for r in saved:
        run_time=datetime.strptime(r["run_time"],"%Y-%m-%d %H:%M")

        if run_time<=datetime.now():
            continue

        task=ScheduledTask(
            task_id=r["task_id"],
            group_id=r["group_id"],
            user_id=r["user_id"],
            run_time=run_time,
            callback=user_remind_task,
            content=r["content"],
            repeat=r.get("repeat",False),
        )

        scheduler.add_task(task)

def init_command():
    global dispatcher
    dispatcher=CommandDispatcher(services)

    dispatcher.register(ClearCommand())
    dispatcher.register(RepeatCommand())
    dispatcher.register(HelpCommand())
    dispatcher.register(RandomOneCommand())
    dispatcher.register(RefreshListCommand())
    dispatcher.register(WithdrawCommand())
    dispatcher.register(BindCommand())
    dispatcher.register(UpdCommand())
    dispatcher.register(ActivateCommand())
    dispatcher.register(DeActivateCommand())
    dispatcher.register(DiceCommand())
    dispatcher.register(BanCommand())
    dispatcher.register(UnBanCommand())
    dispatcher.register(WholeBanCommand())
    dispatcher.register(DisWholeBanCommand())
    dispatcher.register(AttachCommand())
    dispatcher.register(TitleCommand())
    dispatcher.register(RmTitleCommand())
    
# ==========================
# WebSocket 处理
# ==========================

def init_cache():
    global GROUP_ENABLE_CACHE
    for tt in SPECIFIC_GROUP_IDS:
        GROUP_ENABLE_CACHE[tt]=True

    print(GROUP_ENABLE_CACHE)

async def handler():
    url=WS_URL
    async with websockets.connect(url) as websocket:
        bot_api.bind(websocket)
        init_scheduler()
        init_command()
        init_cache()
        asyncio.create_task(scheduler.start())
        print("连接LLbot成功")
        while True:
            msg=await websocket.recv()
            data:Dict[str,Any]=json.loads(msg)
#            print(json.dumps(data, indent=4, ensure_ascii=False))
        
            if data.get("post_type")=="notice":
                if data.get("notice_type")=="notify":
                    group_id = str(data.get("group_id"))
                    user_id = str(data.get("user_id"))
                    user_name = extract_user_name(data)
                    if USER_BANNED.get(user_id)==True:
                        print(f"{data.get("user_id")} 消息已全局阻塞") 
                        continue


                    if str(data.get("target_id"))==BOT_QQ:
                        response=random.choice(NOTIFYS)
                        await bot_api.group_poke(group_id=group_id,user_id=user_id)
                        await bot_api.send_group_msg(group_id,response)
                        logging.info(f"机器人被 {user_id} 戳了，回复 {response}")
                        continue

            if data.get("post_type") == "message" and data.get("message_type") == "group":
                group_id=str(data.get("group_id"))
                user_id=str(data.get("user_id"))
                raw_message=data.get("raw_message", "").strip()
                message_id=int(data.get("message_id"))
                if USER_BANNED.get(user_id)==True:
                    print(f"{data.get("user_id")} 消息已全局阻塞") 
                    continue

                if raw_message=="std":
                    bot_api.send_group_msg(group_id,"std")
                    exit()

                pattern=r'\[CQ:reply,id=([0-9-]+)\]'
                match=re.search(pattern, raw_message)
                rpm=None
                if match:
                    reply_id = match.group(1)
                    rpm = await bot_api.get_message(reply_id)

                reply_local_image_path = []
                local_image_path = []
                img_matches = re.findall(r"\[CQ:image,[^\]]*file=([^,]+)", raw_message)
                if img_matches:
                    for file_name in img_matches:
                        local_path = await bot_api.download_image(file_name)
                        local_image_path.append(local_path)
                if rpm:
                    img_matches = re.findall(r"\[CQ:image,[^\]]*file=([^,]+)",rpm.get("raw_message", "").strip())
                    if img_matches:
                        for file_name in img_matches:
                            local_path = await bot_api.download_image(file_name)
                            reply_local_image_path.append(local_path)

                user_name = extract_user_name(data)
                group_name = data.get("group_name", "未知群")
                config:RunnableConfig = {
                    "configurable": {
                        "thread_id": group_id
                    }
                }
                context=UserContext(
                    user_id=user_id,
                    user_name=user_name,
                    group_id=group_id,
                    group_name=group_name
                )
                if ((group_id in SPECIFIC_GROUP_IDS) ):
                    if group_id not in GROUP_MEMBER_CACHE:
                        mem=await bot_api.get_group_member_list(group_id)
                        GROUP_MEMBER_CACHE[group_id]=mem

                    if raw_message in QUICK_REPLIES:
                        await bot_api.send_group_msg(group_id,QUICK_REPLIES[raw_message])
                        continue

                    elif is_at_bot(data) or raw_message.startswith(tuple(TRIGGER_PREFIX)):

                        query=clean_at(raw_message)
                        query=query.replace("@珞樱", "").strip()

                        for tt in TRIGGER_PREFIX:
                            query = query.replace(tt, "").strip()

                        print("收到消息来自 " + user_name +" "+ query)
                        global now_message_id
                        now_message_id[0]=message_id
                        # 统一指令执行器
                        result = await dispatcher.dispatch(query, context)
                        if result=="dismiss":
                            continue
                        if result:
                            at_code = f"[CQ:at,qq={user_id}]"
                            await bot_api.send_group_msg(group_id, f"{at_code} {result}")
                            continue
                        # 统一指令执行器 结束
                        if not GROUP_ENABLE_CACHE.get(group_id):
                            print("消息已阻塞")
                            continue

                        if not query:
                            response =await agent.ainvoke(
                                {"messages": [{"role": "user",
                                               "content": f"QQ号：{user_id}，昵称：{user_name} 艾特了你一下，但是什么都没说，你可以俏皮的或轻松的回复一下，一个emoji，几个字，都可以，请输出且仅输出回复。尽量不要超过6个字"}]},
                                context=context,
                                config=config,
                            )
                            at_code=f"[CQ:at,qq={user_id}]"
                            reply=response["messages"][-1].content
                            await bot_api.send_group_msg(group_id, f"{at_code} "+reply)
                            continue



                        if REPEAT_MODE.get(group_id,False):
                            await bot_api.send_group_msg(
                                group_id,
                                query
                            )
                            continue

                        image_info=""
                        rp_image_info=""
                        if local_image_path:
                            # 将所有图片路径用逗号连接
                            image_paths = ", ".join(local_image_path)
                            image_info = f"，本消息包含图片：{image_paths}"
                        if reply_local_image_path:
                            rp_image_paths = ", ".join(reply_local_image_path)
                            rp_image_info=f"，回复的消息包含图片：{rp_image_paths}"


                        try:
                            logging.info("准备开始调用 Agent")
                            response =await agent.ainvoke(
                                {"messages":[
                                        {
                                            "role": "user",
                                            "content":f"消息发送者qq号：{user_id}，消息发送者昵称：{user_name}，消息内容：{query}{image_info}{rp_image_info}"
                                        }
                                    ]
                                },
                                context=context,
                                config=config,
                            )
                            logging.info("Agent 调用完成")
                        except asyncio.CancelledError:
                            logging.error("键盘输入打断调用！")
                            raise
                        except Exception as e:
                            logging.error(f"Agent 调用出错: {e}")
                            await bot_api.send_group_msg(group_id,f"在调用Agent时抛出异常: {e}")
                            continue

                        at_code=f"[CQ:at,qq={user_id}]"
                        reply = response["messages"][-1].content
                        await bot_api.send_group_msg(group_id,f"{at_code} "+reply)

async def main():
    while True:
        try:
            await handler()
        except Exception as e:
            print("连接异常，5秒后重试", e)
            await asyncio.sleep(5)


if __name__ == "__main__":
    print("LangChain QQ机器人启动（多群独立记忆）")
    asyncio.run(main())

