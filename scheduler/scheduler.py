import asyncio
from datetime import datetime,timedelta
from typing import Dict
from .models import ScheduledTask

class TaskScheduler:
    def __init__(self):
        self.tasks:Dict[str,ScheduledTask]={}
        self.running=False

    def add_task(self,task:ScheduledTask):
        self.tasks[task.task_id]=task

    def remove_task(self,task_id:str):
        if task_id in self.tasks:
            del self.tasks[task_id]

    async def start(self):
        self.running=True
        while self.running:
            now=datetime.now()
            to_remove=[]

            for task_id,task in self.tasks.items():
                if now>=task.run_time:
                    await task.callback(task)
                    if task.repeat:
                        task.run_time+=timedelta(days=1)
                    else:
                        to_remove.append(task_id)

            for tid in to_remove:
                self.remove_task(tid)

            await asyncio.sleep(1)

    def stop(self):
        self.running=False
