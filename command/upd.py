from .base import BaseCommand
from user_db import UserDB
from configs.other_config import WHU_colleges,WHU_colleges_site

db=UserDB()

class UpdCommand(BaseCommand):
    name="/upd"
    optional_args = {
        "--college": ["-c"],
        "--year": ["-y"],
        "--department": ["-d"],
        "--name": ["-n"],
    }

    async def _argsValid(self,args:dict)->dict:
        if ((args.get("--department")==None) ^ (args.get("--college")==None)):
            raise ValueError("--department 和 --college 参数必须成对出现")
        co = args.get("--college")
        de = args.get("--department")
        y = args.get("--year")
        if y and (not y.isdigit()):
            raise ValueError("--year 必须是数字")
        if de:
            if not (de in WHU_colleges):
                raise ValueError(f"--department 学部不存在，请访问 {WHU_colleges_site} 获取武汉大学最新的院系设置，若误报错请联系管理员")

            if not (co in WHU_colleges.get(de)):
                raise ValueError(
                    f"--college 学院不存在或不在此学部，请访问 {WHU_colleges_site} 获取武汉大学最新的院系设置，若误报错请联系管理员")

        return args

    async def _execute(self, context, args: dict, services):
        co = args.get("--college")
        de = args.get("--department")
        y = args.get("--year")
        errors = []
        try:
            if y is not None:
                db.update_user(context.user_id, "year", y)
            if de is not None:
                db.update_user(context.user_id, "department", de)
            if co is not None:
                db.update_user(context.user_id, "college", co)
        except Exception as e:
            errors.append(str(e))
        if co is None and de is None and y is None:
            return "没有需要更新的字段"
        if errors:
            return f"更新用户信息失败：{'；'.join(errors)}"
        return "更新用户信息成功！"