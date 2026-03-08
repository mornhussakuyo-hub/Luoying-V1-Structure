from .base import BaseCommand
class DiceCommand(BaseCommand):
    name = "/dice"
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        bot=services["bot_api"]

        await bot.send_group_msg(context.group_id,"[CQ:dice]")

        return "dismiss done"


