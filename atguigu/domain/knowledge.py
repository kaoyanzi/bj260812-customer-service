from dataclasses import dataclass,field


@dataclass
class KnowledgeChunk:
    """信息检索后得到相关内容片段"""
    content: str

from dataclasses import dataclass, field


@dataclass
class KnowledgeIntent:
    id: str  # 知识意图的唯一标识 例如：product_info
    description: str  # 知识意图的自然语言说明，供 Planning 模块理解其含义。
    provider_ids: list = field(default_factory=list)  # 处理该意图时需要访问的 Provider ID。
    requires_object: str | None = None

# 意图跟 provider_ids提供者映射
KNOWLEDGE_INTENTS: dict[str, KnowledgeIntent] = {

    "product_info": KnowledgeIntent(
        id="product_info",
        description="商品信息咨询",
        provider_ids=["api.product"],
        requires_object="product",
    ),
    "order_info": KnowledgeIntent(
        id="order_info",
        description="订单信息咨询",
        provider_ids=["api.order"],
        requires_object="order",
    ),
    "refund_policy": KnowledgeIntent(
        id="refund_policy",
        description="退款政策咨询",
        provider_ids=["faq.default", "rag.default"],
    ),
    "return_policy": KnowledgeIntent(
        id="return_policy",
        description="退货政策咨询",
        provider_ids=["faq.default", "rag.default"],
    ),
    "shipping_policy": KnowledgeIntent(
        id="shipping_policy",
        description="配送政策咨询",
        provider_ids=["faq.default", "rag.default"],
    ),
    "platform_rule": KnowledgeIntent(
        id="platform_rule",
        description="平台规则咨询",
        provider_ids=["rag.default"],
    ),
    "general_ecommerce_info": KnowledgeIntent(
        id="general_ecommerce_info",
        description="电商通用信息咨询",
        provider_ids=["faq.default", "rag.default"],
    ),
}