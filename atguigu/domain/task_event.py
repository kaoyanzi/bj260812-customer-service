from dataclasses import dataclass
from typing import TypeAlias

#   任务事件产生任务提示信息
#启动任务提示1  好的,我们先来处理{退款申请}
#任务切换提示2  好的,我们把{退款申请}放一放,先帮您处理{订单状态查询}
#任务取消提示3 好的,{退款申请}已经帮你取消了
#任务恢复提示4 好的,继续为你办理{退款申请}
@dataclass
class TaskRef:
    """产生任务TaskInstance引用 包含:流程ID和任务ID"""
    flow_id: str
    task_id: str

@dataclass
class TaskStarted:
    """某个任务刚刚开始执行，带上这个任务的引用。"""
    task: TaskRef


@dataclass
class TaskSwitched:
    """从【上一个任务】切到【当前任务】同时持有旧任务、新任务两个引用。"""
    previous: TaskRef
    current: TaskRef


@dataclass
class TaskResumed:
    """任务之前被挂起，现在重新跑起来。"""
    task: TaskRef


@dataclass
class TaskCanceled:
    """务被取消，不再继续执行。"""
    task: TaskRef

#提供类的别名TaskEvent
TaskEvent: TypeAlias = TaskStarted|TaskSwitched|TaskResumed|TaskCanceled