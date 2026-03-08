import logging

from .base import BaseCommand
import random

class RandomOneCommand(BaseCommand):
    name="/random_one"
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):

        memlist = services["members"]
        bot_api = services["bot_api"]
        try:
            memlist[context.group_id] = await bot_api.get_group_member_list(context.group_id)
        except Exception as e:
            logging.error(f"拉取成员列表出错：{e}")
            raise

        members=memlist[context.group_id]
        member=random.choice(members)
        picked_id=member["nickname"]
        return f"幸运儿是 {picked_id}({member['user_id']}) 🎉"