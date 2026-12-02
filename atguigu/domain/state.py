import time
import uuid
from dataclasses import dataclass, field
from typing import List, Any

from anyio import TaskCancelled

from atguigu.domain.messages import UserMessage, BotMessage
from atguigu.domain.task_event import TaskEvent, TaskStarted, TaskRef, TaskSwitched, TaskResumed


@dataclass
class Turn:
    """代表一轮对话"""
    turn_id: str#每次对话轮次id
    user_message:UserMessage
    bot_message:list[BotMessage]=field(default_factory=list)#客服的回复

@dataclass
class Session:
    """代表用户的会话 间隔时间的阈值为1小时"""
    session_id: str
    started_at: float#会话创建时间
    last_activity_at: float#活跃时间
    closed_at: float | None = None
    turns: List[Turn] = field(default_factory=list)

@dataclass
class FocusObject:
    """焦点对象"""
    type:str#卡片的类型
    id:str
    title:str|None = None
    attributes:dict[str,Any] = field(default_factory=dict)

@dataclass
class SharedState:
    focus_object:FocusObject | None = None
    sessions:List[Session] = field(default_factory=list)

    def current_session(self)->Session:
        """获取当前用户的Session"""
        if self.sessions:
            return self.sessions[-1]
        return None

    def start_session(self):
        """创建新的session,将session添加到sessions"""
        now = time.time() #获取到的是距离纪元时间的秒数
        session = Session(
            session_id=str(uuid.uuid4()),
            started_at=now,
            last_activity_at=now,
        )
        self.sessions.append(session)

    def close_current_session(self):
        """
        关闭当前的session
        :return:
        """
        session = self.current_session()
        session.closed_at = time.time()


@dataclass
class TaskInstance:
    """基于yaml流程产生的任务实例"""
    flow_id: str
    step_id: str
    slots: dict[str,Any] = field(default_factory=dict)
    task_id: str= field(default_factory=lambda :str(uuid.uuid4()))

    def to_ref(self)->TaskRef:
        return TaskRef(flow_id=self.flow_id,task_id=self.task_id)

@dataclass
class TaskState:
    """任务的状态"""
    active_task: TaskInstance|None = None
    paused: list[TaskInstance] = field(default_factory=list)

    def start(self, task:TaskInstance)->TaskEvent:
        """启动任务,返回任务事件"""
        if self.active_task is None:
            #说明当前不存在活跃任务
            self.active_task = task
            #返回任务启动事件
            return TaskStarted(task=task.to_ref())
        else:
            #说明当前存在活跃任务
            previous = self.active_task
            self.paused.append(previous)
            #将传入任务设置为当前任务
            self.active_task = task
            #返回任务切换的事件
            return TaskSwitched(previous=previous.to_ref(),current=task.to_ref())

    def set_slots(self, slots:dict[str,Any]):
        """给当前任务设置槽位的值(填槽)"""
        self.active_task.slots = slots

    def cancel(self, task_id:str)->TaskEvent:
        """取消指定的任务,响应任务的事件"""
        #判断要被取消的任务,是否是当前活跃的任务
        if self.active_task and task_id == self.active_task.task_id:
            cancel = self.active_task
            self.active_task = None
            return TaskCancelled(task=cancel.to_ref())
        else:
            # for paused_task in self.paused:
            #     if paused_task.task_id == task_id:
            #         cancel = paused_task
            #         self.paused.remove(paused_task)
            #         return TaskCancelled(task=cancel.to_ref())
            cancel = next(paused_task for paused_task in self.paused if paused_task.task_id == task_id)
            self.paused.remove(cancel)
            return TaskCancelled(task=cancel.to_ref())

        #判断要被取消的任务,是否在暂停的列表中

    def resume(self, task_id:str)->TaskEvent:
        """从暂停的列表中恢复指定的任务"""
        resume = next(task for task in self.paused if task.task_id == task_id)
        self.paused.remove(resume)

        #判断是否存在活跃的任务
        #有活跃的任务,产生的是任务切换事件
        if self.active_task:
            previous = self.active_task
            self.paused.append(self.active_task)
            self.active_task = resume
            return TaskSwitched(previous=previous.to_ref(),current=resume.to_ref())
        else:
            #没有活跃的任务,产生任务恢复事件
            self.active_task = resume
            return TaskResumed(task=resume.to_ref())


@dataclass
class DialogueState:
    """对话的状态:某个用户所有跟对话有关的信息,将DialogueState跟dialogue_states表中的state_json去对应"""
    # 第一类:任务的状态: 只有任务流程轨道处理所需要的信息  包含:当前正在处理的任务实例;暂停任务实例列表
    # 第二类:三种轨道共享状态: 任务处理,知识检索,闲聊共享
    sender_id: str
    shared_state: SharedState = field(default_factory=SharedState)
    task_state: TaskState = field(default_factory=TaskState)

    def reset_runtime_for_new_session(self):
        """清空上下文,包括焦点对象,活跃和暂停任务"""
        self.shared_state.focus_object = None
        self.task_state.active_task = None
        self.task_state.paused.clear()