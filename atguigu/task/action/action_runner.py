from atguigu.domain.action import ActionResult, Action
from atguigu.domain.state import DialogueState
from atguigu.task.action.registry import ActionRegistry


class ActionRunner:

    def __init__(self,regstry:ActionRegistry):
        self.regstry = regstry

    async def run(self,action_name:str,state:DialogueState) -> ActionResult:
        """通过名称调用action从注册中心获取Action对象,调用Action逻辑返回结果"""
        #根据action_name获取Action对象
        action:Action = self.regstry.get(action_name)
        #调用Action的run方法 返回结果
        return await action.run(state)