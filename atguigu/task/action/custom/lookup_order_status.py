from atguigu.clients import http_client
from atguigu.conf.config import settings
from atguigu.domain.action import Action, ActionResult
from atguigu.domain.state import DialogueState


class LookupOrderStatus(Action):

    name = "action_lookup_order_status"

    async def run(self, state: DialogueState) -> ActionResult:
        """负责调用电商系统接口获取订单相关信息"""
        # 从当前活跃的任务槽位字典中获取订单编号
        order_number = state.task_state.active_task.slots.get("order_number")
        # 发送http请求调用电商后端接口
        url = f"{settings.commerce_api_base_url}/orders/{order_number}"
        response = await http_client.http_client.get(url)
        # 解析获取订单的状态
        payload = response.json()
        data = payload.get("data")  # 第 19 行附近，这里是判空，不是 .get("status")

        if not data:  # data 为 null / 不存在
            return ActionResult(slot_updates={
                "order_status": "not_found",
                "order_summary": f"订单号 {order_number} 不存在",
            })

        return ActionResult(slot_updates={
            "order_status": data.get("status") or data.get("status_desc"),
            "order_summary": f"订单金额: {data.get('amount')}元",
        })

