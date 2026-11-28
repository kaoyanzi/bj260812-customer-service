from pathlib import Path


from loguru import logger

from atguigu.domain.command import Command, StartFlowCommand, CancelTaskCommand, ResumeTaskCommand, SetSlotsCommand
from atguigu.domain.flow_catalog import FlowCatalog, Flow, FlowStep
from atguigu.domain.state import DialogueState, TaskInstance
from atguigu.domain.task_event import TaskEvent
from atguigu.task.flow.load_flow import FlowLoader


class CommandProcessor:

    def __init__(self):
        pass

    def run(self, commands:list[Command], state:DialogueState, flow_catalog:FlowCatalog)->list[TaskEvent]:
        """
         将前面轮次计划所产生的指令列表遍历,修改任务状态,返回任务的事件列表 用于生成任务的提示信息
        :param commands: 指令集 start_flow,set_slots(不需要任务提示),cancel_task,resume_task
        :param state: 对话状态
        :param flow_catalog: 流程定义清单列表
        :return:
        """
        events:list[TaskEvent] = []
        for command in commands:
            event:TaskEvent = self._apply(command, state, flow_catalog)
            logger.info("命令处理器,已处理的命名:{},得到的任务事件:{}", command,event)
            if event:
                events.append(event)
        return events

    def _apply(self, command:Command, state:DialogueState, flow_catalog:FlowCatalog)->TaskEvent|None:
        """将指令应用到state状态(修改状态中的某些值)"""
        if isinstance(command, StartFlowCommand):
            #用户要启动任务流程 创建任务实例对象
            #根据指令中的流程ID拿到流程定义
            flow:Flow = flow_catalog.get_flow(command.flow)
            #获取流程定义中开始步骤 ID
            start_step:FlowStep = flow.get_start_step()
            #创建任务实例
            task = TaskInstance(
                flow_id = flow.id,
                step_id=start_step.id,
            )
            #修改任务状态,返回任务的事件
            task_event:TaskEvent = state.task_state.start(task)
            return task_event
        if isinstance(command, SetSlotsCommand):
            #判断当前是否存在活跃的任务,存在就填充槽位
            if state.task_state.active_task:
                state.task_state.set_slots(command.slots)
            return None
        if isinstance(command, CancelTaskCommand):
            task_event:TaskEvent = state.task_state.cancel(command.task_id)
            return task_event
        if isinstance(command, ResumeTaskCommand):
            task_event:TaskEvent = state.task_state.resume(command.task_id)
            return task_event

if __name__ == '__main__':
    # 测试命令处理器 用户:请帮我查询下10001订单信息
    #伪造一个轮次计划:task任务处理指令
    commands_list = [
        {"command": "start_flow", "flow": "order_status_query"},
        {"command": "set_slots", "slots": {"order_number": "10001"}}
    ]
    #将命令指定的列表从字典结构转为command对象
    commans:list[Command] = [Command.from_dict(command) for command in commands_list]
    print(commans)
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
    print(events)
