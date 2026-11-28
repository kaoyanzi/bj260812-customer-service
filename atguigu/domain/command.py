from dataclasses import dataclass, field
from typing import Any


@dataclass
class Command:
    """LLM轮次计划产生指令 父类"""
    command: str

    @classmethod
    def from_dict(cls, data:dict[str,Any]) -> "Command":
        """将llm产生指令的字典转为命令对象"""
        clz = COMMAND_NAME_TO_CLASS.get(data.get("command"))
        return clz(**data)

@dataclass
class StartFlowCommand(Command):
    """启动任务的指令"""
    flow: str# 流程id

@dataclass
class SetSlotsCommand(Command):
    """设置槽位任务指令"""
    slots: dict[str,Any] = field(default_factory=dict)#用户提交槽位的取值

@dataclass
class CancelTaskCommand(Command):
    """取消任务的指令"""
    task_id: str #被取消的任务id

@dataclass
class ResumeTaskCommand(Command):
    """恢复任务的指令"""
    task_id: str #要恢复继续运行的任务id

# 定义四种指令分类映射的字典
COMMAND_NAME_TO_CLASS:dict[str,type[Command]] = {
    "start_flow": StartFlowCommand,
    "set_slots": SetSlotsCommand,
    "cancel_task": CancelTaskCommand,
    "resume_task": ResumeTaskCommand,
}

if __name__ == '__main__':
    commands = [
        {"command": "start_flow", "flow": "order_status_query"},
        {"command": "set_slots", "slots": {"order_number": "10001"}}
    ]
    commands_list = [Command.from_dict(command) for command in commands]
    print(commands_list)
