import asyncio
import uuid

import time

from atguigu.clients.http_client import init_http_client
from atguigu.domain.knowledge import KnowledgeIntent, KnowledgeChunk, KNOWLEDGE_INTENTS
from atguigu.domain.messages import UserMessage, BotMessage, MessageType
from atguigu.domain.state import DialogueState, SharedState, Session, FocusObject
from atguigu.knowledge.providers import KnowledgeProvider, build_default_providers
from atguigu.knowledge.responder import KnowledgeResponder


class KnowledgeHandler:

    def __init__(self,knowledge_intents: dict[str, KnowledgeIntent],providers:list[KnowledgeProvider],knowledge_responder:KnowledgeResponder):
        """
            构造
        :param knowledge_intents: 知识意图配置字典 {意图id:意图对象}
        :param providers: 系统支持的提供者对象
        """
        self.knowledge_intents = knowledge_intents
        self.providers_by_id:dict[str,KnowledgeProvider] = {p.provider_id: p for p in providers}
        self.knowledge_responder = knowledge_responder

    async def handle(self,intents:list[str],state:DialogueState,user_message:UserMessage)->list[BotMessage]:
        """
            接受属于知识检索方向经过验证的知识检索的轮次计划,轮次计划包含意图的列表,基于检索到的相关知识结合历史会话和用户消息,生成一条客服自然回复
        :param intents: 知识意图id列表
        :param state: 对话状态,获取对话历史
        :param user_message: 用户消息
        :return: 客服回复
        """
        #遍历意图id列表,得到知识意图对象
        knowledge_intents:list[KnowledgeIntent] = [self.knowledge_intents.get(intent) for intent in intents]
        #获取知识意图内包含的provider_id,得到去重后的provider_ids 调用集合的update方法
        all_provider_ids:set[str] = set()
        for knowledge_intent in knowledge_intents:
            all_provider_ids.update(knowledge_intent.provider_ids)
        #并发的调用不同的provider对象的retrieve方法获取知识片段
        chunks_list = await asyncio.gather(*[self.providers_by_id.get(provider_id).retrieve(state,user_message) for provider_id in all_provider_ids])
        chunks:list[KnowledgeChunk] = [chunk for chunks in chunks_list for chunk in chunks]
        #调用响应渲染器KnowledgeProvider生成一条客服回复
        bot_message:BotMessage = await self.knowledge_responder.respond(state.shared_state.current_session().turns,user_message,chunks)
        return [bot_message]

if __name__ == '__main__':
    # 初始化
    init_http_client()

    #构建KnowledgeHandler构造需要的参数
    #系统支持的意图knowledge_intents
    knowledge_intents = KNOWLEDGE_INTENTS
    #系统支持的信息提供者列表
    providers:list[KnowledgeProvider] = build_default_providers()
    #创建知识检索响应器
    knowledge_responder = KnowledgeResponder()
    #创建对象KnowledgeHandler
    knowledge_handler = KnowledgeHandler(knowledge_intents,providers,knowledge_responder)

    #准备下处理知识检索的入参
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
        text="这款商品的屏幕怎么样,还有库存吗"
    )

    async def test():
        #模拟llm产生的意图列表
        bot_messages:list[BotMessage] = await knowledge_handler.handle(['product_info'],state,user_message)
        print(bot_messages)
    asyncio.run(test())
