from typing import Any

from loguru import logger

from atguigu.domain.action import Action, ActionResult
from atguigu.domain.flow_catalog import FlowCatalog, Flow, FlowStep, StartFlowStep, ResponseFlowStep, CollectFlowStep, \
    ActionFlowStep, EndFlowStep, StaticLink, ConditionalLink, FallbackLink
from atguigu.domain.messages import BotMessage, UserMessage
from atguigu.domain.state import DialogueState
from atguigu.task.action.action_runner import ActionRunner
from atguigu.task.action.registry import ActionRegistry
from atguigu.task.response.response_renderer import ResponseRenderer


class FlowExecutor:

    def __init__(self,action_runner:ActionRunner,response_render:ResponseRenderer,max_count:int=100):
        self.max_count = max_count
        self.response_render = response_render
        self.action_runner = action_runner

    async def run_task(self,state:DialogueState,user_message:UserMessage,flow_catalog:FlowCatalog)->list[BotMessage]|None:
        #循环中处理不同步骤类型逻辑,某个任务流程最多循环100次 获取"客服"回复
        bot_messages:list[BotMessage]=[]
        for _ in range(0,self.max_count):
            #从DialogueState中任务状态获取当前活跃任务,如果不存在活跃任务,则当前累加的客服回复返回即可
            active_task = state.task_state.active_task
            if active_task is None:
                return bot_messages
            #说明当前的任务未结束,根据活跃任务中flow_id得到流程信息,根据目前step_id获取当前步骤
            flow:Flow = flow_catalog.get_flow(active_task.flow_id)
            step:FlowStep = flow.get_step(active_task.step_id)

            logger.info("流程推进器目前正在处理:{},目前处理的步骤:{}",flow.name,step.id)
            #处理步骤类型 "start":StartFlowStep
            if isinstance(step,StartFlowStep):
                #开始步骤知识任务开始的标识,不处理业务,只需要将流程推进到下一个步骤
                self._advance(step,state)
                #循环继续
                continue

            #处理步骤类型 "response":ResponseFlowStep
            if isinstance(step,ResponseFlowStep):
                # 调用响应渲染器生成一条客服服务
                bot_message:BotMessage = await self.response_render.respond(step.template,state,user_message)
                bot_messages.append(bot_message)
                # 调用推进流程的推进流程
                self._advance(step,state)
                # 循环继续
                continue
            #处理步骤类型 "collect":CollectFlowStep
            if isinstance(step,CollectFlowStep):
                #处理收集槽位步骤的逻辑
                should_wait:bool = await self._run_collect(bot_messages,state,user_message,step)
                if should_wait:
                    #需要等待用户的输入,并且返回客服的询问信息
                    return bot_messages
                else:
                    #当前步骤填槽成功且经过校验,推进流程即可
                    self._advance(step,state)
                    continue

            #处理步骤类型 "action":ActionFlowStep
            if isinstance(step,ActionFlowStep):
                # 手动注册Action 不具备可扩展性 扩展新的业务接口Action需要现有的代码 已经优化为自动注册
                action_result:ActionResult = await self.action_runner.run(step.action,state)
                state.task_state.set_slots(action_result.slot_updates)
                self._advance(step,state)
                continue

            # 处理步骤类型 "end":EndFlowStep
            if isinstance(step, EndFlowStep):
                #清理当前活跃的任务
                state.task_state.active_task = None
                #将目前累计的客服回复一次性返回
                return bot_messages

    def _advance(self, step:FlowStep, state:DialogueState):
        """抽取通用的方法,用于流程的推进,本质上就是修改活跃任务的step_id"""
        #获取当前步骤的连接线列表
        for link in step.next:
            #如果是固定跳转步骤,link类StaticLink
            if isinstance(link,StaticLink):
                #修改当前活跃任务的step_id
                state.task_state.active_task.step_id = link.target
                return
            #如果是有条件跳转,必须满足条件才能跳转对应步骤,link类型ConditionalLink
            if isinstance(link,ConditionalLink) and self.condition_validate(link.condition, {"slots":state.task_state.active_task.slots}):
                state.task_state.active_task.step_id = link.target
                return
            #如果是兜底跳转步骤,link类型FallBackLink
            if isinstance(link,FallbackLink):
                state.task_state.active_task.step_id = link.target
                return

    def condition_validate(self, condition:str, data:dict[str,Any])->bool:
        """判断条件表达式是否成立"""
        return bool(eval(condition,{"__builtins__":{}},data))

    async def _run_collect(self, bot_messages:list[BotMessage], state:DialogueState, user_message:UserMessage, step:CollectFlowStep)->bool:
        """
            尝试自动填槽,处理无法填充槽位的情况,生成询问的回复信息  处理填槽成功的情况:校验,生成回复等
        :param bot_messages: 将填槽失败或者校验槽位失败信息,加入到本轮对话客服的回复列表中
        :param state: 从当前任务获取已收集到的槽位 或 焦点对象(订单,商品)
        :param user_message: 可能填槽失败后,llm改写回复可能需要的
        :param step: 收集步骤对象 获取目前需要槽位的key
        :return: true:需要等待 返回客服的一些提示信息  false:说明填槽成功
        """
        #尝试从当前任务已经收集到的槽位信息获取step步骤槽位所需要的值
        slot_value = state.task_state.active_task.slots.get(step.slot_name)
        #如果获取到的槽位值为空
        if slot_value is None:
            #尝试通过焦点对象来填槽
            self._try_fill_slot_from_focus_object(state,step)
        #再次获取槽位的值
        slot_value = state.task_state.active_task.slots.get(step.slot_name)
        #如果失败,调用响应渲染器组件生成一个询问信息,将消息加入bot_messages 返回true
        if slot_value is None:
            bot_message:BotMessage = await self.response_render.respond(step.template,state,user_message)
            bot_messages.append(bot_message)
            return True

        #如果填槽成功
        #如果不需要校验 返回false后续继续推进流程即可
        if not step.validation:
            return False
        #如果需要校验则进行校验
        else:
            result = self.condition_validate(step.validation.condition, {"slots": state.task_state.active_task.slots})
            #校验失败,当前任务的slots中删除已收集到的槽位 返回错误的提示加入bot_messages 返回true
            if not result:
                state.task_state.active_task.slots.pop(step.slot_name)
                bot_message:BotMessage = self.response_render.respond(step.validation.failure_template,state,user_message)
                bot_messages.append(bot_message)
                return True
            else:
                #校验成功,返回false后续继续推进流程即可
                return False

    def _try_fill_slot_from_focus_object(self, state:DialogueState,step:CollectFlowStep):
        """从焦点对象卡片(订单对象,商品对象)中填充运行任务收集到的槽位字典slots"""
        #先获取焦点对象,如果为空结束即可
        focused_object = state.shared_state.focus_object
        if focused_object is None:
            return
        #填充槽位条件: 当前槽位的名称是: order_number 焦点对象:order
        if step.slot_name == 'order_number' and focused_object.type=='order':
            state.task_state.set_slots({step.slot_name:focused_object.id})
        #填充槽位条件: 当前槽位的名称是: product_id 焦点对象:product
        if step.slot_name == 'product_id' and focused_object.type=='product':
            state.task_state.set_slots({step.slot_name:focused_object.id})

