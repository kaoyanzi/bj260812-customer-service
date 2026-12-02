from dataclasses import dataclass, field
from typing import Any

from atguigu.domain.command import Command


@dataclass
class ChitchatTurnPlan:
    pass

@dataclass
class KnowledgeTurnPlan:
    """知识检索计划"""
    intents: list[str] = field(default_factory=list) #知识意图id列表

    @classmethod
    def from_dict(cls, data:dict[str,Any])->"KnowledgeTurnPlan":
        return cls(**data)


@dataclass
class TaskTurnPlan:
    """任务处理方向"""
    commands:list[Command] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data:dict[str,Any]) -> "TaskTurnPlan":
        return cls(commands=[Command.from_dict(command_dict) for command_dict in data.get("commands")])


@dataclass
class TurnPlan:
    """产出的轮次计划对象"""
    task:TaskTurnPlan|None = None
    knowledge:KnowledgeTurnPlan|None = None
    chitchat:ChitchatTurnPlan|None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TurnPlan":
        return cls(
            task=TaskTurnPlan.from_dict(data.get("task")) if data.get("task") is not None else None,
            knowledge=KnowledgeTurnPlan.from_dict(data.get("knowledge")) if data.get("knowledge") is not None else None,
            chitchat=ChitchatTurnPlan() if data.get("chitchat") is not None else None,
        )
from enum import Enum

class ClarifyReason(str, Enum):
    MISSING_TRACK = "missing_track"
    MULTIPLE_TRACKS = "multiple_tracks"
    MISSING_TASK_COMMANDS = "missing_task_commands"
    MISSING_KNOWLEDGE_INTENT = "missing_knowledge_intent"
    MISSING_FOCUSED_OBJECT = "missing_focused_object"
    OBJECT_REQUIRES_INTENT = "object_requires_intent"
    INVALID_TASK_COMMAND = "invalid_task_command"
    UNKNOWN_KNOWLEDGE_INTENT = "unknown_knowledge_intent"
    MULTIPLE_START_COMMANDS = "multiple_start_commands"#确定是任务方向 存在多个启动任务指令
    MULTIPLE_RESUME_COMMANDS = "multiple_resume_commands"#确定是任务方向 存在多个恢复任务指令


@dataclass
class TurnPlanValidationResult:
    valid: bool
    reason: ClarifyReason | None = None