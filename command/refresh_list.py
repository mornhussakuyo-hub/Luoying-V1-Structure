import logging

from .base import BaseCommand

class RefreshListCommand(BaseCommand):
    name="/refresh_list"
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        memlist=services["members"]
        bot_api=services["bot_api"]
        try:
            memlist[context.group_id]=await bot_api.get_group_member_list(context.group_id)
        except Exception as e:
            logging.error(f"拉取成员列表出错：{e}")
            raise
        return "已刷新群聊信息"