import asyncio
import time
import uuid
from pathlib import Path

from atguigu.clients.http_client import init_http_client
from atguigu.domain.command import Command
from atguigu.domain.flow_catalog import FlowCatalog
from atguigu.domain.messages import UserMessage, BotMessage, MessageType
from atguigu.domain.state import DialogueState, SharedState, Session
from atguigu.domain.task_event import TaskEvent
from atguigu.task.action.builder import build_action_runner
from atguigu.task.command.processor import CommandProcessor
from atguigu.task.flow.flow_executor import FlowExecutor
from atguigu.task.flow.load_flow import FlowLoader
from atguigu.task.lifecycle.responder import TaskLifecycleResponder
from atguigu.task.response.response_renderer import ResponseRenderer


class TaskHandler:

    def __init__(self,command_processor:CommandProcessor,task_lifecycle_responder:TaskLifecycleResponder,flow_executor:FlowExecutor,flow_catalog:FlowCatalog):
        self.command_processor = command_processor
        self.task_lifecycle_responder = task_lifecycle_responder
        self.flow_executor = flow_executor
        self.flow_catalog = flow_catalog

    async def handle(self, commands:list[Command], state:DialogueState, user_message:UserMessage)->list[BotMessage]:
        """
            任务型对话处理器
        :param commands: llm轮次规划命中任务处理轨道所产生的任务指令:可能包括四种指令 : 启动流程,设置槽位,恢复任务,取消任务
        :param state: 对话状态
        :param user_message: 用户消息
        :return: 客服回复列表
        """
        all_bot_messages:list[BotMessage]=[]
        #调用命令处理器command_executor,将命令应用对话状态,,产生任务事件列表
        task_events:list[TaskEvent] = self.command_processor.run(commands=commands,state=state,flow_catalog=self.flow_catalog)
        #调用任务生命周期响应器TaskLifecycleResponder将任务事件列表转为(客服回复)任务变更的相关提示->list[BotMessage]
        task_tips_bot_messages:list[BotMessage] = self.task_lifecycle_responder.respond(task_events=task_events)
        all_bot_messages.extend(task_tips_bot_messages)
        #调用流程推进器flow_executor推进流程产生客服的回复
        bot_messages:list[BotMessage] = await self.flow_executor.run_task(state=state,user_message=user_message,flow_catalog=self.flow_catalog)
        all_bot_messages.extend(bot_messages)
        # 将二者产生的回复合并后返回
        return all_bot_messages

if __name__ == '__main__':
    #测试前提 电商后端,Mysql数据库服务必须启动,执行相关基础设施的初始化 http_client'

    #初始化工作
    init_http_client()

    #准备TaskHandler构造需要的对象,用于创建TaskHandler
    #加载系统目前所有流程清单
    flow_path = Path(__file__).parents[2] / "flow_config" / "user_flows.yml"
    loader = FlowLoader()
    # flow_catalog = loader.load(flow_path)
    flow_catalog = loader.load_many([flow_path])
    #创建命令处理器
    command_processor = CommandProcessor()
    #创建生命周期响应器
    task_lifecycle_responder = TaskLifecycleResponder(flow_catalog)
    #创建流程推进器对象
        #创建ActionRunner对象
    action_runner = build_action_runner()
        #创建响应模板渲染器
    response_renderer = ResponseRenderer()
    flow_executor = FlowExecutor(action_runner,response_renderer)
    #创建TaskHandler
    task_handler = TaskHandler(command_processor=command_processor,task_lifecycle_responder=task_lifecycle_responder,flow_executor=flow_executor,flow_catalog=flow_catalog)
    #准备任务方法所需要的入参对象 模拟用户消息: 我要查询订单状态


    async def test_task_handler_order():
        # 模拟轮次计划产生的指令 将指令字典转成指令对象
        commands = [
            {
                "command": "start_flow",
                "flow": "order_status_query"
            },
            {
                "command": "set_slots",
                "slots": {
                    "order_number": "A20260410001"
                }
            }
        ]
        commands_list: list[Command] = [Command.from_dict(command_dict) for command_dict in commands]

        # 创建对话状态 注意:调用TaskHandler的时候,Session已经准备好了,现在手动设置Session
        state = DialogueState(
            sender_id="u1001",
            shared_state=SharedState(
                sessions=[Session(
                    session_id=str(uuid.uuid4()),
                    started_at=time.time(),
                    last_activity_at=time.time(),
                )]
            )
        )
        # 创建用户消息
        user_message = UserMessage(
            sender_id="u1001",
            message_id="xx",
            type=MessageType.TEXT,
            text="我要查询订单状态"
        )
        #调用处理任务消息方法
        bot_messages:list[BotMessage] = await task_handler.handle(commands=commands_list, state=state, user_message=user_message)
        print(bot_messages)

    async def test_task_handler_logistics():
        # 模拟轮次计划产生的指令 将指令字典转成指令对象
        commands = [
            {
                "command": "start_flow",
                "flow": "logistics_tracking"
            },
            {
                "command": "set_slots",
                "slots": {
                    "order_number": "A20260408002"
                }
            }
        ]
        commands_list: list[Command] = [Command.from_dict(command_dict) for command_dict in commands]

        # 创建对话状态 注意:调用TaskHandler的时候,Session已经准备好了,现在手动设置Session
        state = DialogueState(
            sender_id="u1001",
            shared_state=SharedState(
                sessions=[Session(
                    session_id=str(uuid.uuid4()),
                    started_at=time.time(),
                    last_activity_at=time.time(),
                )]
            )
        )
        # 创建用户消息
        user_message = UserMessage(
            sender_id="u1001",
            message_id="xx",
            type=MessageType.TEXT,
            text="我要查询A20260410001订单物流信息"
        )
        #调用处理任务消息方法
        bot_messages:list[BotMessage] = await task_handler.handle(commands=commands_list, state=state, user_message=user_message)
        print(bot_messages)
    asyncio.run(test_task_handler_logistics())