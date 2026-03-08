from abc import ABC,abstractmethod
from typing import Optional
import logging
from configs.other_config import OPS

logging.basicConfig(level=logging.INFO)

class BaseCommand(ABC):
    name:str
    op_required:bool=False
    
    required_args: dict[str, dict[str]] = {}
    optional_args: dict[str, list[str]] = {}

    async def _argsAnalys(self,args:Optional[list[str]]):
        # 这个函数负责将原始的命令行参数解析成一个完整的带键值的字典
        # 只进行最基础的检查，即是否是 --arg1 value1 --arg2 value2... 的形式
        if not args:
            return {}
        ans={}
        if len(args) % 2 != 0:
            e = ValueError(f"参数数量应为偶数，但收到 {len(args)} 个参数: {args}")
            logging.error(f"初步分析出错：{e}")
            raise e

        for key, value in zip(args[::2], args[1::2]):
            if key.startswith("--") or key.startswith("-"):
                if key in ans:
                    e = ValueError(f"参数 '{key}' 重复出现")
                    logging.error(f"初步分析出错：{e}")
                    raise e
                ans[key] = value
            else:
                e = ValueError(f"参数键 '{key}' 必须以 '--' 或 '-' 开头")
                logging.error(f"初步分析出错：{e}")
                raise e

        return ans

    def _build_alias_map(self) -> dict[str, str]:
        """
        这个函数构建别名到规范名的映射
        例如:
        {
            "--college": "--college",
            "-c": "--college",
            "--year": "--year",
            "-y": "--year"
        }
        """
        alias_map = {}

        all_args = {}
        all_args.update(self.required_args)
        all_args.update(self.optional_args)

        for canonical_key, aliases in all_args.items():
            # 规范名自己也加入映射
            if canonical_key in alias_map and alias_map[canonical_key] != canonical_key:
                raise ValueError(f"参数别名冲突：{canonical_key}")
            alias_map[canonical_key] = canonical_key

            for alias in aliases:
                if alias in alias_map and alias_map[alias] != canonical_key:
                    raise ValueError(
                        f"参数别名冲突：'{alias}' 同时映射到 "
                        f"'{alias_map[alias]}' 和 '{canonical_key}'"
                    )
                alias_map[alias] = canonical_key

        return alias_map

    async def _normalize_and_check_args(self, args: dict[str, str]) -> dict[str, str]:
        """
        做统一的参数结构校验：
        1. 别名转规范名
        2. 检查未知参数
        3. 检查必填参数缺失
        4. 检查不同别名是否重复传同一参数
        """
        alias_map = self._build_alias_map()
        normalized = {}

        for raw_key, value in args.items():
            if raw_key not in alias_map:
                e = ValueError(f"未知参数: {raw_key}")
                logging.error(f"参数结构校验出错：{e}")
                raise e

            canonical_key = alias_map[raw_key]

            if canonical_key in normalized:
                e = ValueError(
                    f"参数 '{canonical_key}' 重复传入，可能同时使用了不同别名"
                )
                logging.error(f"参数结构校验出错：{e}")
                raise e

            normalized[canonical_key] = value

        missing = [key for key in self.required_args if key not in normalized]
        if missing:
            e = ValueError(f"缺少必需参数: {', '.join(missing)}")
            logging.error(f"参数结构校验出错：{e}")
            raise e

        return normalized
    @abstractmethod
    async def _argsValid(self,args:Optional[dict])->Optional[dict]:
        # 请每个类自行实现对参数字典的检查函数
        # 无参数指令可以忽视
        pass

    @abstractmethod
    async def _execute(self,context,args:dict,services):
        pass

    async def process(self, context, args: Optional[list[str]], services):
        if self.op_required and (context.user_id not in OPS):
            return "权限不足"

        try:
            analys = await self._argsAnalys(args)                 # 原始解析
            analys = await self._normalize_and_check_args(analys) # 基类统一结构校验
            analys = await self._argsValid(analys)                # 子类检查值
            return await self._execute(context, analys, services)
        except Exception as e:
            return f"出错：{e}"



