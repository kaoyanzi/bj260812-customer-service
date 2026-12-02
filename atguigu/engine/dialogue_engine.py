import asyncio
import time
import uuid
from dataclasses import asdict
from pathlib import Path

from atguigu.chitchat.chitchat_handler import ChitchatHandler
from atguigu.chitchat.chitchat_responder import ChitchatResponder
from atguigu.clarify.clarify_responder import ClarifyResponder
from atguigu.clients.http_client import init_http_client
from atguigu.domain.command import SetSlotsCommand
from atguigu.domain.flow_catalog import Flow, FlowStep, CollectFlowStep
from atguigu.domain.knowledge import KNOWLEDGE_INTENTS
from atguigu.domain.messages import UserMessage, ProcessResult, MessageType, BotMessage, MessageObject
from atguigu.domain.plan import TurnPlan, TurnPlanValidationResult, ClarifyReason
from atguigu.domain.state import DialogueState, Turn, FocusObject, SharedState, Session
from atguigu.knowledge.knowledge_handler import KnowledgeHandler
from atguigu.knowledge.providers import build_default_providers, KnowledgeProvider
from atguigu.knowledge.responder import KnowledgeResponder
from atguigu.plan.turn_plan_validator import TurnPlanValidator
from atguigu.plan.turn_planner import TurnPlanner
from atguigu.task.action.builder import build_action_runner
from atguigu.task.command.processor import CommandProcessor
from atguigu.task.flow.flow_executor import FlowExecutor
from atguigu.task.flow.load_flow import FlowLoader
from atguigu.task.lifecycle.responder import TaskLifecycleResponder
from atguigu.task.response.response_renderer import ResponseRenderer
from atguigu.task.task_handler import TaskHandler


class DialogueEngine:

    def __init__(self, turn_planner: TurnPlanner, turn_plan_validator: TurnPlanValidator,
                 clarify_responder: ClarifyResponder, task_handler: TaskHandler,
                 knowledge_handler: KnowledgeHandler, chitchat_handler: ChitchatHandler):
        self.turn_planner = turn_planner
        self.turn_plan_validator = turn_plan_validator
        self.clarify_responder = clarify_responder
        self.task_handler = task_handler
        self.knowledge_handler = knowledge_handler
        self.chitchat_handler = chitchat_handler

    async def process_message(self, state: DialogueState, user_message: UserMessage) -> ProcessResult:
        """对话引擎处理本轮消息,得到客服回复,封装ProcessResult"""
        # 1.准备当前会话 确保state中当前的session是有效的
        self._prepare_session(state)
        # 2.准备本轮的会话 绑定用户消息 暂未设置客服回复
        turn = Turn(
            turn_id=str(uuid.uuid4()),
            user_message=user_message,
        )
        # 根据消息类型分流
        if user_message.type == MessageType.TEXT:
            # 处理文本消息
            messages: list[BotMessage] = await self._handle_text_message(state, user_message)
        else:
            # 处理卡片消息
            messages: list[BotMessage] = await self._handle_object_message(state, user_message)

        # 汇总本轮产生的客服回复
        turn.bot_message.extend(messages)

        # 将完整轮次写入会话历史
        state.shared_state.current_session().turns.append(turn)
        return ProcessResult(
            sender_id=user_message.sender_id,
            message_id=user_message.message_id,
            messages=messages,
        )

    def _prepare_session(self, state: DialogueState):
        # 1.准备当前会话 确保state中当前的session是有效的
        current_session = state.shared_state.current_session()
        # 如果当前session为空,创建新的session
        if current_session is None:
            state.shared_state.start_session()
        else:
            # 如果存在session,进一步判断session是否可用
            if time.time() - current_session.last_activity_at > 60 * 60:
                # 如果session过期,关闭旧的session,清空运行的上下文,创建一个新的session
                state.shared_state.close_current_session()
                state.reset_runtime_for_new_session()
                state.shared_state.start_session()
            else:
                # 如果可用说明间隔时间小于1小时 更新session活跃时间
                current_session.last_activity_at = time.time()

    async def _handle_text_message(self, state: DialogueState, user_message: UserMessage) -> list[BotMessage]:
        """处理文本的消息,得到客服的回复"""
        # 调用TurnPlanner轮次计划生成器,生成本轮的计划
        turn_plan: TurnPlan = await self.turn_planner.predict(
            state, user_message,
            self.task_handler.flow_catalog,
            self.knowledge_handler.knowledge_intents,
        )
        # 调用轮次计划校验器,校验计划是否有效
        validate_result: TurnPlanValidationResult = self.turn_plan_validator.validate(
            turn_plan, state,
            self.task_handler.flow_catalog,
            self.knowledge_handler.knowledge_intents,
        )
        # 如果无效,调用澄清组件
        if not validate_result.valid:
            bot_messages: list[BotMessage] = await self.clarify_responder.respond(
                validate_result.reason, state, user_message
            )
            return bot_messages
        else:
            # 有效,调用不同处理器(轨道)
            if turn_plan.task:
                # 处理任务方向,调用任务处理器
                bot_messages: list[BotMessage] = await self.task_handler.handle(
                    turn_plan.task.commands, state, user_message
                )
                return bot_messages
            if turn_plan.knowledge:
                # 处理知识检索轨道,判断如果存在处理的任务,将当前处理的任务加入到暂停的列表中
                self.pause_active_task(state)
                # 调用知识处理器得到咨询相关信息
                bot_messages: list[BotMessage] = await self.knowledge_handler.handle(
                    turn_plan.knowledge.intents, state, user_message
                )
                return bot_messages
            if turn_plan.chitchat:
                # 处理闲聊的方向 判断如果存在处理的任务,将当前处理的任务加入到暂停的列表中
                self.pause_active_task(state)
                bot_messages: list[BotMessage] = await self.chitchat_handler.handle(state, user_message)
                return bot_messages

    def pause_active_task(self, state: DialogueState):
        active_task = state.task_state.active_task
        if active_task:
            state.task_state.paused.append(active_task)
            state.task_state.active_task = None

    async def _handle_object_message(self, state: DialogueState, user_message: UserMessage) -> list[BotMessage]:
        """处理卡片类型消息"""
        # 将用户发送的卡片保存到焦点对象
        message_object: MessageObject = user_message.object
        focus_object = FocusObject(**asdict(message_object))
        state.shared_state.focus_object = focus_object

        # 使用当前的卡片对象对正在处理的任务进行填槽 True:可以填充槽位 False:走澄清
        if_can_fill_slot: bool = self._can_fill_slots_from_focused_object(state)
        if if_can_fill_slot:
            if focus_object.type == 'order':
                slots_command = SetSlotsCommand(command="set_slots", slots={"order_number": focus_object.id})
            elif focus_object.type == 'product':
                slots_command = SetSlotsCommand(command="set_slots", slots={"product_id": focus_object.id})
            else:
                # 类型不匹配已由 _can_fill_slots_from_focused_object 保证,此处兜底
                return await self.clarify_responder.respond(
                    ClarifyReason.OBJECT_REQUIRES_INTENT, state, user_message
                )
            # 调用TaskHandler处理命令
            return await self.task_handler.handle([slots_command], state, user_message)
        else:
            # 不能填充槽位,调用澄清组件生成询问卡片用途的回复消息
            return await self.clarify_responder.respond(
                ClarifyReason.OBJECT_REQUIRES_INTENT, state, user_message
            )

    def _can_fill_slots_from_focused_object(self, state: DialogueState) -> bool:
        """判断焦点对象是否可以填充正在执行任务的槽位"""
        # 先获取活跃任务,没有活跃任务返回false
        active_task = state.task_state.active_task
        if not active_task:
            return False

        # 获取当前正在处理的Flow流程,从流程中获取当前正在处理的步骤
        flow: Flow = self.task_handler.flow_catalog.get_flow(active_task.flow_id)
        step: FlowStep = flow.get_step(active_task.step_id)
        # 如果步骤是collect,判断目前收集槽位的名称跟焦点对象类型是否匹配 完成填充槽位返回true
        if not isinstance(step, CollectFlowStep):
            return False
        focus_object = state.shared_state.focus_object
        if step.slot_name == 'order_number' and focus_object.type == 'order':
            return True
        if step.slot_name == 'product_id' and focus_object.type == 'product':
            return True
        return False


if __name__ == '__main__':
    # 测试前提 电商后端,Mysql数据库服务必须启动,执行相关基础设施的初始化 http_client
    # 初始化工作
    init_http_client()

    # 准备TaskHandler构造需要的对象
    flow_path = Path(__file__).parents[2] / "flow_config" / "user_flows.yml"
    loader = FlowLoader()
    flow_catalog = loader.load_many([flow_path])
    command_processor = CommandProcessor()
    task_lifecycle_responder = TaskLifecycleResponder(flow_catalog)
    action_runner = build_action_runner()
    response_renderer = ResponseRenderer()
    flow_executor = FlowExecutor(action_runner, response_renderer)
    task_handler = TaskHandler(
        command_processor=command_processor,
        task_lifecycle_responder=task_lifecycle_responder,
        flow_executor=flow_executor,
        flow_catalog=flow_catalog,
    )

    # 构建KnowledgeHandler构造需要的参数
    knowledge_intents = KNOWLEDGE_INTENTS
    providers: list[KnowledgeProvider] = build_default_providers()
    knowledge_responder = KnowledgeResponder()
    knowledge_handler = KnowledgeHandler(knowledge_intents, providers, knowledge_responder)

    dialogue_engine = DialogueEngine(
        turn_planner=TurnPlanner(),
        turn_plan_validator=TurnPlanValidator(),
        clarify_responder=ClarifyResponder(),
        task_handler=task_handler,
        knowledge_handler=knowledge_handler,
        chitchat_handler=ChitchatHandler(ChitchatResponder()),
    )

    async def test():
        state = DialogueState(
            sender_id="u1001",
            shared_state=SharedState(
                sessions=[Session(
                    session_id=str(uuid.uuid4()),
                    started_at=time.time(),
                    last_activity_at=time.time(),
                )],
                focus_object=FocusObject(
                    id="SKU10001",
                    type="product",
                    title="iPhone 15 Pro 256G",
                )
            )
        )
        # 创建用户消息
        user_message = UserMessage(
            sender_id="u1001",
            message_id="xx",
            type=MessageType.TEXT,
            text="你好我很不开心"
        )
        process_result: ProcessResult = await dialogue_engine.process_message(state, user_message)
        print(process_result)

    asyncio.run(test())