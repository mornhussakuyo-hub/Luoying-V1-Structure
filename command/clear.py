from .base import BaseCommand

class ClearCommand(BaseCommand):
    name="/clear"
    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        checkpointer=services["checkpointer"]
        group_id=context.group_id

        if group_id in checkpointer.storage:
            del checkpointer.storage[group_id]

        return "已清除本群对话记忆"