from typing import Optional
import os
import importlib
import inspect

from command.base import BaseCommand

class CommandDispatcher:
    def __init__(self,services):
        self.commands={}
        self.services=services

    def register(self,command):
        self.commands[command.name]=command

    def auto_register(self):
        command_dir = os.path.dirname(__file__)

        for filename in os.listdir(command_dir):
            if not filename.endswith(".py"):
                continue
            if filename in {"base.py", "dispatcher.py", "__init__.py"}:
                continue

            module_name = filename[:-3]   # 去掉 .py
            module = importlib.import_module(f"command.{module_name}")

            for _, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, BaseCommand) and obj is not BaseCommand:
                    command_instance = obj()
                    self.register(command_instance)

    async def dispatch(self,query:Optional[str],context)->str:
        if not query :
            return None
        parts=query.split()
        cmd_name=parts[0]
        args=parts[1:]
        if cmd_name in self.commands:
            return await self.commands[cmd_name].process(
                context,
                args,
                self.services
            )
        return None