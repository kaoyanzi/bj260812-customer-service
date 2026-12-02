import json
import uuid
from dataclasses import asdict

import time
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from atguigu.clients.llm_client import llm
from atguigu.domain.messages import UserMessage, BotMessage, MessageType
from atguigu.domain.plan import ClarifyReason
from atguigu.domain.state import DialogueState, SharedState, Session, FocusObject
from atguigu.prompts.history_builder import HistoryBuilder
from atguigu.prompts.prompt_loader import load_prompt


class ClarifyResponder:

    def __init__(self):
        pass

    async def respond(self,reason:ClarifyReason,state:DialogueState,user_message:UserMessage)->list[BotMessage]:
        """基于产生的澄清原因,先生成一个基础回复,在调用大模型改写,响应客服询问信息"""
        #基于产生的澄清原因,先生成一个基础回复
        clarify_message = self._build_clarify_message(reason,state)
        #加载提示词,调用大模型改写回复
        prompt = PromptTemplate.from_template(template=load_prompt('clarify_respond'),template_format='jinja2')
        chain = prompt | llm | StrOutputParser()
        text = await chain.ainvoke({
            "reason":reason.value,
            "clarify_message":clarify_message,
            "focused_object":json.dumps(asdict(state.shared_state.focus_object),ensure_ascii=False) if state.shared_state.focus_object else None,
            "history":HistoryBuilder.build(state.shared_state.current_session().turns),
            "user_message":HistoryBuilder.render_user_message(user_message),
        })
        #响应结果
        return [BotMessage(text=text)]


    def _build_clarify_message(self, reason:ClarifyReason,state: DialogueState)->str:
        """生成基础回复的文本"""
        if reason is ClarifyReason.MISSING_TRACK:
            return "你是想先处理业务问题，还是先咨询信息呢？"
        if reason is ClarifyReason.MULTIPLE_TRACKS:
            return (
                "你这次同时提到了多个方向。我们先处理一个，"
                "你想先办业务还是先咨询信息呢？"
            )
        if reason is ClarifyReason.MISSING_TASK_COMMANDS:
            return (
                "你这次是想办理什么业务呢？"
                "比如查订单、查物流，或者申请退款。"
            )
        if reason is ClarifyReason.MISSING_KNOWLEDGE_INTENT:
            return (
                "你是想了解商品信息、订单信息，"
                "还是售后配送规则呢？"
            )
        if reason is ClarifyReason.MISSING_FOCUSED_OBJECT:
            return "请先发送你想咨询的对象，我再继续帮你看。"
        if reason is ClarifyReason.OBJECT_REQUIRES_INTENT:
            focused_object = state.shared_state.focus_object
            if (
                    focused_object is not None
                    and focused_object.type == "order"
            ):
                return (
                    "我已经收到这个订单了。你想查订单状态、"
                    "查物流，还是申请退款呢？"
                )
            if (
                    focused_object is not None
                    and focused_object.type == "product"
            ):
                return (
                    "我已经收到这个商品了。你想了解它的商品信息、"
                    "发货情况，还是售后相关问题呢？"
                )
        if reason is ClarifyReason.INVALID_TASK_COMMAND:
            return (
                "当前任务状态不支持这个操作，"
                "请告诉我你想开始、继续还是取消哪个任务。"
            )
        if reason is ClarifyReason.UNKNOWN_KNOWLEDGE_INTENT:
            return (
                "我暂时无法识别这个咨询方向，"
                "你可以具体说说想了解的商品、订单或售后问题。"
            )
        return (
            "我还需要再确认一下你的意思，"
            "你可以换个更具体的说法告诉我。"
        )

