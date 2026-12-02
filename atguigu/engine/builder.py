from pathlib import Path

from atguigu.chitchat.chitchat_handler import ChitchatHandler
from atguigu.chitchat.chitchat_responder import ChitchatResponder
from atguigu.clarify.clarify_responder import ClarifyResponder
from atguigu.domain.knowledge import KNOWLEDGE_INTENTS
from atguigu.engine.dialogue_engine import DialogueEngine
from atguigu.knowledge.knowledge_handler import KnowledgeHandler
from atguigu.knowledge.providers import KnowledgeProvider, build_default_providers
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


def build_engine():
    """实例化对话引擎"""
    # 准备TaskHandler构造需要的对象,用于创建TaskHandler
    # 加载系统目前所有流程清单
    flow_path = Path(__file__).parents[2] / "flow_config" / "user_flows.yml"
    loader = FlowLoader()
    # flow_catalog = loader.load(flow_path)
    flow_catalog = loader.load_many([flow_path])
    # 创建命令处理器
    command_processor = CommandProcessor()
    # 创建生命周期响应器
    task_lifecycle_responder = TaskLifecycleResponder(flow_catalog)
    # 创建流程推进器对象
    # 创建ActionRunner对象
    action_runner = build_action_runner()
    # 创建响应模板渲染器
    response_renderer = ResponseRenderer()
    flow_executor = FlowExecutor(action_runner, response_renderer)
    # 创建TaskHandler
    task_handler = TaskHandler(command_processor=command_processor, task_lifecycle_responder=task_lifecycle_responder,
                               flow_executor=flow_executor, flow_catalog=flow_catalog)

    # 构建KnowledgeHandler构造需要的参数
    # 系统支持的意图knowledge_intents
    knowledge_intents = KNOWLEDGE_INTENTS
    # 系统支持的信息提供者列表
    providers: list[KnowledgeProvider] = build_default_providers()
    # 创建知识检索响应器
    knowledge_responder = KnowledgeResponder()
    # 创建对象KnowledgeHandler
    knowledge_handler = KnowledgeHandler(knowledge_intents, providers, knowledge_responder)

    return DialogueEngine(
        turn_planner=TurnPlanner(),
        turn_plan_validator=TurnPlanValidator(),
        clarify_responder=ClarifyResponder(),
        task_handler=task_handler,
        knowledge_handler=knowledge_handler,
        chitchat_handler=ChitchatHandler(ChitchatResponder()),
    )
