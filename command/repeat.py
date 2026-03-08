from .base import BaseCommand
class RepeatCommand(BaseCommand):
    name = "/repeat"
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        repeat_mode=services["repeat_mode"]

        group_id=context.group_id
        current=repeat_mode.get(group_id,False)
        repeat_mode[group_id]=not current
        return "复读模式已开启" if not current else "复读模式已关闭"