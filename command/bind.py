from .base import BaseCommand
from user_db import UserDB
from configs.other_config import WHU_colleges,WHU_colleges_site
db=UserDB()

class BindCommand(BaseCommand):
    name="/bind"

    required_args = {
        "--college":["-c"],
        "--year":["-y"],
        "--department":["-d"],
    }

    optional_args = {
        "--name":["-n"],
    }

    async def _argsValid(self,args:dict)->dict:
        co=args.get("--college")
        de=args.get("--department")
        y=args.get("--year")
        if not y.isdigit():
            raise ValueError("--year 必须是数字")
        if not (de in WHU_colleges):
            raise ValueError(f"--department 学部不存在，请访问 {WHU_colleges_site} 获取武汉大学最新的院系设置，若误报错请联系管理员")
        if not (co in WHU_colleges.get(de)):
            raise ValueError(f"--college 学院不存在或不在此学部，请访问 {WHU_colleges_site} 获取武汉大学最新的院系设置，若误报错请联系管理员")
        return args

    async def _execute(self,context,args:dict,services):
        try:
            db.bind_user(context.user_id, {"college": args.get("--college"), "year": args.get("--year"),"department":args.get("--department")})
        except Exception as e:
            raise
        return "绑定信息成功！"