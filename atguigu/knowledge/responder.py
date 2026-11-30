from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from atguigu.clients.llm_client import llm
from atguigu.domain.knowledge import KnowledgeChunk
from atguigu.domain.messages import UserMessage, BotMessage
from atguigu.domain.state import Turn
from atguigu.prompts.history_builder import HistoryBuilder
from atguigu.prompts.prompt_loader import load_prompt


class KnowledgeResponder:

    async def respond(self, turns:list[Turn], user_message:UserMessage, chunks:list[KnowledgeChunk]) -> BotMessage:
        """基于目前检索到的相关知识片段结合历史对话以及当前的用户消息生成一条回复"""
        prompt_text = load_prompt("knowledge_respond")

        prompt = PromptTemplate.from_template(prompt_text,template_format="jinja2")
        chain = prompt | llm | StrOutputParser()
        knowledge_content = "\n\n".join([chunk.content for chunk in chunks])
        result = await chain.ainvoke({
            "knowledge_content": knowledge_content,
            "history":HistoryBuilder.build(turns),
            "user_message":HistoryBuilder.render_user_message(user_message),
        })
        return BotMessage(
            text=result
        )