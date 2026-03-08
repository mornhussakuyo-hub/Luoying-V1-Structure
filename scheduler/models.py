from dataclasses import dataclass
from typing import Callable,Union,List
from datetime import datetime

@dataclass
class ScheduledTask:
    task_id:str
    group_id:Union[str,List[str]]
    user_id:str
    run_time:datetime
    callback:Callable
    content:str=None
    repeat:bool=False


