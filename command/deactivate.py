from .base import BaseCommand
class DeActivateCommand(BaseCommand):
    name="/deactivate"
    op_required = True

    async def _argsValid(self,args:dict)->dict:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass
    async def _execute(self,context,args,services):
        enables=services["enables"]

        enables[context.group_id]=False
        return "反激活成功！"