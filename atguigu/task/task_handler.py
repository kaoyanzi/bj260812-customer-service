from atguigu.domain.command import Command
from atguigu.domain.messages import UserMessage, BotMessage
from atguigu.domain.state import DialogueState


class TaskHandler:

    def __init__(self):
        pass

    async def run_task(self,commands:list[Command],state:DialogueState,user_message:UserMessage)->list[BotMessage]:
        """任务型对话处理器"""
        #调用命令处理器command_executor,将命令应用对话状态,,产生任务事件列表

        #调用任务生命周期响应器TaskLifecycleResponder将任务事件列表转为(客服回复)任务变更的相关提示->list[BotMessage]

        #调用流程推进器flow_executor推进流程产生客服的回复 将二者产生的回复合并后返回
        pass