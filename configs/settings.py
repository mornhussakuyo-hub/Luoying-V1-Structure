# 负责从环境读取配置。

import os
from dotenv import load_dotenv

load_dotenv()

DEEPSEEK_API_KEY=os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL=os.getenv("DEEPSEEK_BASE_URL")

WS_URL=os.getenv("ws_url")

TAVILY_API_KEY=os.getenv("TAVILY_API_KEY")

QWEN_API_KEY=os.getenv("QWEN_API_KEY")
QWEN_BASE_URL=os.getenv("QWEN_BASE_URL")

WEATHER_API_KEY=os.getenv("WEATHER_API_KEY")
WEATHER_BASE_URL=os.getenv("WEATHER_BASE_URL")

