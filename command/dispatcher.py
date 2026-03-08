from typing import Optional

class CommandDispatcher:
    def __init__(self,services):
        self.commands={}
        self.services=services

    def register(self,command):
        self.commands[command.name]=command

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