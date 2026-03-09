from configs.constants import HELP,LOG
from .base import BaseCommand

class HelpCommand(BaseCommand):
    name="/help"
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        bot=services["bot_api"]
        LIS=[]
        LIS.append(HELP)
        await bot.send_group_msg(context.group_id,f"请访问博客园链接获取帮助：{HELP}\n也可以在这个链接查看开发日志：{LOG}")
        return "dismiss done"