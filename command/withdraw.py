from .base import BaseCommand
from user_db import UserDB

db=UserDB()

class WithdrawCommand(BaseCommand):
    name="/withdraw"
    async def _argsValid(self,args:dict)->dict:
        pass
    async def _execute(self,context,args,services):
        tr=db.delete_user(context.user_id)
        if tr:
            return f"已删除用户 {context.user_id} 的信息"
        else:
            return "用户信息不存在，无法删除"
        pass