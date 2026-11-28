from pathlib import Path

from loguru import logger

from atguigu.domain.command import Command
from atguigu.domain.flow_catalog import FlowCatalog, Flow
from atguigu.domain.messages import BotMessage
from atguigu.domain.state import DialogueState
from atguigu.domain.task_event import TaskEvent, TaskStarted, TaskSwitched, TaskResumed, TaskCanceled
from atguigu.task.command.processor import CommandProcessor
from atguigu.task.flow.load_flow import FlowLoader


class TaskLifecycleResponder:

    def __init__(self,flow_catalog:FlowCatalog):
        """为响应器注入系统支持流程清单"""
        self.flow_catalog = flow_catalog

    def respond(self,task_events:list[TaskEvent])->list[BotMessage]:
        """
            将命名处理器CommandProcessor产生的任务事件列表,转为客服的回复列表
        :param task_events: 任务事件列表
        :return: 客服的回复列表
        """
        messages:list[BotMessage]=[]
        for task_event in task_events:
            bot_message:BotMessage = self._message_for(task_event)
            messages.append(bot_message)
        return messages

    def _message_for(self, task_event:TaskEvent)->BotMessage:
        """将单个的任务事件对象转为客服任务提示回复"""
        #处理事件的类型 TaskStarted
        if isinstance(task_event,TaskStarted):
            #获取任务事件中任务引用对象的流程ID查询流程的名称
            flow_name:str = self._flow_name(task_event.task.flow_id)
            return BotMessage(
                text=f"好的,接下来为您处理{flow_name}"
            )
        #处理事件的类型 TaskSwitch
        if isinstance(task_event,TaskSwitched):
            previous_flow_name = self._flow_name(task_event.previous.flow_id)
            current_flow_name = self._flow_name(task_event.current.flow_id)
            return BotMessage(
                text=f"好的,先暂停处理{previous_flow_name},接下来为您处理{current_flow_name}"
            )
        #处理事件的类型 TaskResumed
        if isinstance(task_event,TaskResumed):
            flow_name:str = self._flow_name(task_event.task.flow_id)
            return BotMessage(
                text=f"好的,接下来继续为您处理{flow_name}"
            )
        #处理事件的类型 TaskCanceled
        if isinstance(task_event,TaskCanceled):
            flow_name:str = self._flow_name(task_event.task.flow_id)
            return BotMessage(
                text=f"好的,已为您取消{flow_name},有任何需要可以随时沟通"
            )
        logger.error("任务状态响应器:{}不存在",task_event)
        raise ValueError(f"任务状态事件不支持:{task_event}")


    def _flow_name(self, flow_id:str)->str:
        """根据流程ID查询流程名称"""
        flow:Flow = self.flow_catalog.get_flow(flow_id)
        return flow.name or flow_id

if __name__ == '__main__':
    # 测试命令处理器 用户:请帮我查询下10001订单信息
    #伪造一个轮次计划:task任务处理指令
    commands_list = [
        {"command": "start_flow", "flow": "order_status_query"},
        {"command": "set_slots", "slots": {"order_number": "10001"}}
    ]
    #将命令指定的列表从字典结构转为command对象
    commans:list[Command] = [Command.from_dict(command) for command in commands_list]
    #创建命令处理器对象
    processor = CommandProcessor()
    #创建对话状态,加载流程清单
    state:DialogueState = DialogueState(
        sender_id="u1001"
    )
    flow_path = Path(__file__).parents[3] / "flow_config" / "user_flows.yml"
    loader = FlowLoader()
    # flow_catalog = loader.load(flow_path)
    flow_catalog = loader.load_many([flow_path])
    events:list[TaskEvent] = processor.run(commans,state,flow_catalog)
    responder = TaskLifecycleResponder(flow_catalog)
    print(responder.respond(events))
