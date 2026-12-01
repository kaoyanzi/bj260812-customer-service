from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from atguigu.clients.llm_client import llm
from atguigu.domain.messages import UserMessage, BotMessage
from atguigu.domain.state import Turn
from atguigu.prompts.history_builder import HistoryBuilder
from atguigu.prompts.prompt_loader import load_prompt


class ChitchatResponder:

    async def respond(self,recent_turns:list[Turn],user_message:UserMessage)->BotMessage:
        """
            结合历史对话+用户消息调用大模型生成客服回复
        :param recent_turns:
        :param user_message:
        :return:
        """
        #加载提示词,构建提示词对象
        prompt = PromptTemplate.from_template(template=load_prompt('chitchat_respond'),template_format='jinja2')
        #构建chain
        chain = prompt | llm | StrOutputParser()
        #执行异步调用
        text = await chain.ainvoke({
            "history":HistoryBuilder.build(recent_turns),
            "user_message":HistoryBuilder.render_user_message(user_message),
        })
        #封装结果
        return BotMessage(text=text)