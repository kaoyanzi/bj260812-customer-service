import json
from dataclasses import asdict

from atguigu.domain.messages import UserMessage, MessageType, BotMessage
from atguigu.domain.state import Turn


class HistoryBuilder:

    @classmethod
    def render_user_message(cls, user_message:UserMessage)->str:
        """处理用户消息"""
        #处理消息类型是文本
        if user_message.type == MessageType.TEXT:
            return f"USER: {user_message.text.strip()}"
        else:
            #处理消息类型是卡片 注意:JSON不能直接对dataclass进行转换
            return f"USER: {json.dumps(asdict(user_message.object),ensure_ascii=False)}"

    @classmethod
    def build(cls, turns:list[Turn])->str:
        """获取历史对话 结果:
                USER:XXX
                BOT:XXXX
        """
        messages:list[str] = []
        for turn in turns:
            # 先处理用户的消息
            messages.append(HistoryBuilder.render_user_message(turn.user_message))
            #在处理客服的回复消息
            for bot_message in turn.bot_message:
                messages.append(HistoryBuilder.render_bot_message(bot_message))
        return "\n".join(messages)

    @classmethod
    def render_bot_message(cls, bot_message:BotMessage)->str:
        """渲染单个客服回复消息"""
        if bot_message.text:
            return f"BOT: {bot_message.text.strip()}"
        else:
            return f"BOT: {json.dumps(asdict(bot_message.object),ensure_ascii=False)}"