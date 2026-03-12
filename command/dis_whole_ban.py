from .base import BaseCommand

class DisWholeBanCommand(BaseCommand):
    name="/dis_whole_ban"
    op_required=True
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        bot=services["bot_api"]
   
        await bot.set_group_whole_ban(context.group_id,False)
        return "dismiss"