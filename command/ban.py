from .base import BaseCommand
from configs.constants import OPS

class BanCommand(BaseCommand):
    name="/ban"
    op_required=True

    required_args = {
        "--id":["-i"],
    }

    async def _argsValid(self,args:dict)->dict:
        id=args.get("--id")
        if not id.isdigit():
            raise ValueError("--id 必须是QQID")
        return args

    async def _execute(self,context,args:dict,services):
        banned=services["banned"]
        
        if args.get("--id") in OPS:
            raise ValueError("操作对管理员无效")
        
        banned[args.get("--id")]=True
        return f"已在全局阻塞来自 {args.get("--id")} 的消息" 