from .base import BaseCommand

class TitleCommand(BaseCommand):
    name="/title"

    required_args={
        "--title":["-t"]
    }
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        return args
    async def _execute(self,context,args,services):
        bot=services["bot_api"]
        group_id=context.group_id
        user_id=context.user_id
        await bot.set_group_special_title(group_id,user_id,args.get("--title"))
        return "dismiss"
