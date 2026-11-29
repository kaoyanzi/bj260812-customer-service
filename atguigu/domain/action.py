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
        #从当前活跃的任务槽位字典中获取订单编号
        order_number = state.task_state.active_task.slots.get("order_number")
        #发送http请求调用电商后端接口
        url = f"{settings.commerce_api_base_url}/orders/{order_number}"
        response = await http_client.http_client.get(url)
        #解析获取订单的状态
        order_status = response.json().get("data").get("status")
        order_desc = response.json().get("data").get("status_desc")
        amount = response.json().get("data").get("amount")
        #封装action结果
        return ActionResult(
            slot_updates={
                "order_status": order_status or order_desc,
                "order_summary": f"订单金额: {amount}元"
            }
        )

