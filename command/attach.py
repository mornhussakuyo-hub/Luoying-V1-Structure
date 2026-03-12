from .base import BaseCommand

class AttachCommand(BaseCommand):
    name="/attach"
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        bot=services["bot_api"]
        id=int(services["now_message_id"][0])
        await bot.set_msg_emoji_like(context.group_id,id)
        return "dismiss"
