# 全局共享常量

BOT_QQ="3949843218"
BOT_name="珞樱"
MAX_MEMBER_THRESHOLD = 100

TRIGGER_PREFIX = ["luoying ","珞樱 ","@珞樱 "]
SPECIFIC_GROUP_IDS = [
    "1087614373",#测试群

]

"""    "955571307",#备用基地
    "1029036630",#dwy粉丝群
    "1084518681",#宝宝群
    "1075529120",#蔡志豪
 
    "796218622",#zjy
    "828963630",#棋牌室
    "1042887156",#鹿群
    "694230511",
    "589669232"
 #   "855041390" """

NOTIFYS=[
    "🌸",
    "(轻轻戳回去)",
    "(探头)",
    "😊",
    "(轻轻歪头)嗯？",
    "(´▽｀)ノ♪",
    "诶？",
    "(轻轻挥手)",
    "(戳回去)",
    "(◕ᴗ◕✿)",
    "(´▽｀)ノ",
    "(✧ω✧)",
]

FORBIDDEN_PATTERNS = [
    "import os",
    "from os",
    "import subprocess",
    "from subprocess",
    "import dotenv",
    "from dotenv",
    "open(",
    "pathlib.",
    "from pathlib",
    "import pathlib",
    "shutil.",
    "import shutil",
    "from shutil",
    "socket.",
    "import socket",
    "from socket",
    "requests.",
    "import requests",
    "from requests",
    "httpx.",
    "import httpx",
    "from httpx",
    "__import__(",
    "eval(",
    "exec(",
]

SENSITIVE_WORDS = [
    "API_KEY",
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "DEEPSEEK",
    "OPENAI",
    "DATABASE_URL",
    "ACCESS_KEY",
    "PRIVATE_KEY",
]


HELP="https://www.cnblogs.com/mornhus-xsylf-123/p/19654225"
LOG="https://www.cnblogs.com/mornhus-xsylf-123/p/19665490"

QUICK_REPLIES = {
    "早": "[CQ:face,id=147,raw=&#91;object Object&#93;]",
    "旱": "[CQ:face,id=424,raw=&#91;object Object&#93;]",
    "luoying": "我在这！",
    "珞樱": "我在这！",
    "来自中原一群伙伴":"结庐东南山~"
}

WHU_colleges={
    "人文科学学部":["哲学学院","文学院","外国语言文学学院","新闻与传播学院","历史学院","艺术学院"],
    "社会科学学部":["经济与管理学院","法学院","政治与公共管理学院","马克思主义学院","社会学院","信息管理学院"],
    "理学部":["数学与统计学院","物理科学与技术学院","化学与分子科学学院","生命科学学院","资源与环境科学学院","地球与空间科学技术学院"],
    "工学部":["动力与机械学院","电气与自动化学院","土木建筑工程学院","水利水电学院","城市设计学院"],
    "信息科学学部":["电子信息学院","计算机学院","遥感信息工程学院","测绘学院","国家网络安全学院","人工智能学院"],
    "医学部":["基础医学院","公共卫生学院","药学院","第一临床学院","第二临床学院","口腔医学院","护理学院"],
    "跨学科类":["弘毅学堂","前沿交叉学科研究院","卓越工程师学院"],
}

WHU_colleges_site="https://www.whu.edu.cn/new20241/jgsz/yxsz.htm"

OPS=[
    "2564664062",#creator

]