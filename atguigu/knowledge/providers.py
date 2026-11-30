import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any

from atguigu.clients import http_client
from atguigu.clients.http_client import init_http_client
from atguigu.conf.config import settings
from atguigu.domain.knowledge import KnowledgeChunk
from atguigu.domain.messages import UserMessage, MessageType
from atguigu.domain.state import DialogueState, SharedState, FocusObject


class KnowledgeProvider(ABC):
    """各种信息提供者的父类"""

    provider_id: str # 信息提供者id/唯一标识

    @abstractmethod
    async def retrieve(self,state:DialogueState,user_message:UserMessage) -> list[KnowledgeChunk]:
        """信息检索的抽象方法"""
        pass

class ProductAPIProvider(KnowledgeProvider):
    """调用电商后端接口,获取商品信息"""
    provider_id = "api.product"

    async def retrieve(self, state: DialogueState, user_message: UserMessage) -> list[KnowledgeChunk]:
        """
            根据商品id查询商品信息
        :param state: 从共享状态获取卡片(商品)的ID
        :param user_message: 用户消息
        :return: 商品相关内容
        """
        #焦点对象获取商品id
        product_id = state.shared_state.focus_object.id
        if product_id:
            #调用电商后端接口,获取商品信息
            url = f"{settings.commerce_api_base_url}/products/{product_id}"
            response = await http_client.http_client.get(url)
            #解析数据
            data = response.json().get("data",{})
            text = json.dumps(
                data,
                ensure_ascii=False,
                indent=2,
            )
            return [KnowledgeChunk(content="商品信息:\n"+text)]
        return []

class OrderAPIProvider(KnowledgeProvider):

    provider_id = "api.order"

    async def retrieve(self, state: DialogueState, user_message: UserMessage) -> list[KnowledgeChunk]:
        #获取订单编号
        order_number = state.shared_state.focus_object.id
        if order_number:
            order_payload,logistics_payload = await asyncio.gather(self._fetch_order_info(order_number),self._fetch_order_logistics(order_number))
            #处理结果
            content = json.dumps(
                {
                    "order_number": order_number,
                    "order": order_payload,
                    "logistics": logistics_payload,
                },
                ensure_ascii=False,
                indent=2,
            )
            return [KnowledgeChunk(content="订单信息:\n"+content)]
        return []

    async def _fetch_order_info(self, order_number)->dict[str,Any]:
        url = f"{settings.commerce_api_base_url}/orders/{order_number}"
        response = await http_client.http_client.get(url)
        return response.json().get("data",{"order_desc":"暂无信息"})

    async def _fetch_order_logistics(self, order_number):
        url = f"{settings.commerce_api_base_url}/orders/{order_number}/logistics"
        response = await http_client.http_client.get(url)
        return response.json().get("data", {"logistics_desc": "暂无信息"})

class FAQProvider(KnowledgeProvider):
    provider_id = "faq.default"

    async def retrieve(
        self,
        state: DialogueState,
        user_message: UserMessage,
    ) -> list[KnowledgeChunk]:
        return [
            KnowledgeChunk(content="未检索到相关问题")
        ]


class RAGProvider(KnowledgeProvider):
    provider_id = "rag.default"

    async def retrieve(
        self,
        state: DialogueState,
        user_message: UserMessage,
    ) -> list[KnowledgeChunk]:
        return [
            KnowledgeChunk(content="未检索到相关信息")
        ]

# 返回所有提供者对象
def build_default_providers() -> list[KnowledgeProvider]:
    """调用该方法返回系统能支持的系统提供者实例列表,将provider列表转为字典:{"provider_id":Provider实例对象}"""
    return [OrderAPIProvider(), ProductAPIProvider(), FAQProvider(), RAGProvider()]


if __name__ == '__main__':
    init_http_client()
    api_provider = OrderAPIProvider()
    async def test():
        result:list[KnowledgeChunk] = await api_provider.retrieve(state=DialogueState(
            sender_id="xxx",
            shared_state=SharedState(
                focus_object=FocusObject(
                    id="A20260410001",
                    type="order",
                    title="订单标题"
                )
            )
        ),user_message=UserMessage(
            text="帮我查询这个订单的信息",
            sender_id="xx",
            message_id="xx",
            type=MessageType.TEXT,
        ))
        print(result)
    asyncio.run(test())


