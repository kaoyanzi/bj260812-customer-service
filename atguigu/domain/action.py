from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from atguigu.clients import http_client
from atguigu.conf.config import settings
from atguigu.domain.state import DialogueState


@dataclass
class ActionResult:
    """调用不同action返回的结果"""
    slot_updates:dict[str,Any] = field(default_factory=dict)

class Action(ABC):
    """所有action的父类 / 规范"""
    name:str#action名称,与action步骤取值要一致

    @abstractmethod
    async def run(self,state:DialogueState)->ActionResult:
       pass

