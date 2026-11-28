from typing import Any

from atguigu.domain.flow_catalog import FlowCatalog, Flow, FlowStep, StartFlowStep, ResponseFlowStep, CollectFlowStep, \
    ActionFlowStep, EndFlowStep, StaticLink, ConditionalLink, FallbackLink
from atguigu.domain.messages import BotMessage, UserMessage
from atguigu.domain.state import DialogueState


class FlowExecutor:

    def __init__(self,max_count:int=100):
        self.max_count = max_count

    async def run_task(self,state:DialogueState,user_message:UserMessage,flow_catalog:FlowCatalog)->list[BotMessage]:
        #循环中处理不同步骤类型逻辑,某个任务流程最多循环100次 获取"客服"回复
        messages:list[BotMessage]=[]
        for _ in range(0,self.max_count):
            #从DialogueState中任务状态获取当前活跃任务,如果不存在活跃任务,则当前累加的客服回复返回即可
            active_task = state.task_state.active_task
            if active_task is None:
                return messages
            #说明当前的任务未结束,根据活跃任务中flow_id得到流程信息,根据目前step_id获取当前步骤
            flow:Flow = flow_catalog.get_flow(active_task.flow_id)
            step:FlowStep = flow.get_step(active_task.step_id)
            #处理步骤类型 "start":StartFlowStep
            if isinstance(step,StartFlowStep):
                #开始步骤知识任务开始的标识,不处理业务,只需要将流程推进到下一个步骤
                self._advance(step,state)
                #循环继续
                continue

            #处理步骤类型 "response":ResponseFlowStep
            if isinstance(step,ResponseFlowStep):
                pass#TODO

            #处理步骤类型 "collect":CollectFlowStep
            if isinstance(step,CollectFlowStep):
                pass#TODO

            #处理步骤类型 "action":ActionFlowStep
            if isinstance(step,ActionFlowStep):
                pass#TODO

            # 处理步骤类型 "end":EndFlowStep
            if isinstance(step, EndFlowStep):
                pass#TODO

        return messages

    def _advance(self, step:FlowStep, state:DialogueState):
        """抽取通用的方法,用于流程的推进,本质上就是修改活跃任务的step_id"""
        #获取当前步骤的连接线列表
        for link in step.next:
            #如果是固定跳转步骤,link类StaticLink
            if isinstance(link,StaticLink):
                #修改当前活跃任务的step_id
                state.task_state.active_task.task_id = link.target
                return
            #如果是有条件跳转,必须满足条件才能跳转对应步骤,link类型ConditionalLink
            if isinstance(link,ConditionalLink) and self.condition_validate(link.condition, {"slots":state.task_state.active_task.slots}):
                state.task_state.active_task.task_id = link.target
                return
            #如果是兜底跳转步骤,link类型FallBackLink
            if isinstance(link,FallbackLink):
                state.task_state.active_task.task_id = link.target
                return

    def condition_validate(self, condition:str, data:dict[str,Any])->bool:
        """判断条件表达式是否成立"""
        return bool(eval(condition,{"__builtins__":{}},data))

