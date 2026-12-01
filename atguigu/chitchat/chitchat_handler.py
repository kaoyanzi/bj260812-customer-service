import asyncio
import uuid

import time

from atguigu.chitchat.chitchat_responder import ChitchatResponder
from atguigu.domain.messages import UserMessage, BotMessage, MessageType
from atguigu.domain.state import DialogueState, Turn, SharedState, Session, FocusObject


class ChitchatHandler:

    def __init__(self,chitchat_responder:ChitchatResponder):
        self.chitchat_responder:ChitchatResponder = chitchat_responder

    async def handle(self,state:DialogueState,user_message:UserMessage)->list[BotMessage]:
        """
            闲聊处理器
        :param state:状态
        :param user_message:用户消息
        :return: 客服的回复
        """
        #获取当前会话对话历史+用户消息
        recent_turns:list[Turn] = state.shared_state.current_session().turns
        #调用闲聊响应器生成客服回复
        bot_message:BotMessage = await self.chitchat_responder.respond(recent_turns,user_message)
        return [bot_message]

if __name__ == '__main__':
    #创建闲聊响应器
    responder = ChitchatResponder()
    #创建处理方法的入参
    state = DialogueState(
        sender_id="u1001",
        shared_state=SharedState(
            sessions=[Session(
                session_id=str(uuid.uuid4()),
                started_at=time.time(),
                last_activity_at=time.time(),
            )],
            focus_object=FocusObject(
                type="product",
                id="SKU10001",
                title="iPhone 15 Pro 256G 远峰蓝"
            )
        )
    )

    user_message = UserMessage(
        sender_id="u1001",
        message_id="xx",
        type=MessageType.TEXT,
        text="你好,给我讲一个笑话"
    )

    handler = ChitchatHandler(responder)

    async def test():
        bot_messages:list[BotMessage] = await handler.handle(state,user_message)
        print(bot_messages)
    asyncio.run(test())