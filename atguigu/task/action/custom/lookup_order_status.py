from atguigu.domain.action import Action, ActionResult
from atguigu.domain.state import DialogueState


class LookupOrderStatus(Action):

    name = "action_lookup_order_status"

    async def run(self, state: DialogueState) -> ActionResult:
        """负责调用电商系统接口获取订单相关信息"""
        url = f""
        pass

