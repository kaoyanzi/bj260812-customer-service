import asyncio
import json
import uuid
from dataclasses import asdict
from pathlib import Path

import time
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from loguru import logger

from atguigu.clarify.clarify_responder import ClarifyResponder
from atguigu.clients.llm_client import llm
from atguigu.domain.flow_catalog import FlowCatalog
from atguigu.domain.knowledge import KnowledgeIntent, KNOWLEDGE_INTENTS
from atguigu.domain.messages import UserMessage, MessageType
from atguigu.domain.plan import TurnPlan
from atguigu.domain.state import DialogueState, SharedState, Session, FocusObject
from atguigu.plan.turn_plan_validator import TurnPlanValidator
from atguigu.prompts.history_builder import HistoryBuilder
from atguigu.prompts.prompt_loader import load_prompt
from atguigu.task.flow.load_flow import FlowLoader


class TurnPlanner:



    async def predict(self,state:DialogueState,user_message:UserMessage,flow_catalog:FlowCatalog,knowledge_intents:dict[str,KnowledgeIntent])->TurnPlan:
        """
            基于对话状态+用户消息+系统支持的用户流程+系统支持的知识意图配置,调用大模型产生本轮的计划
        :param state: 对话状态
        :param user_message: 用户消息
        :param flow_catalog: 系统支持的用户流程
        :param knowledge_intents: 系统支持的知识意图配置
        :return: 本轮次的计划对象
        """
        #准备生成计划提示词上下文变量
        #对话历史conversation_history
        conversation_history = HistoryBuilder.build(state.shared_state.current_session().turns)
        #用户消息user_message
        user_message = HistoryBuilder.render_user_message(user_message=user_message)
        #焦点对象focused_object_json FocusedObject 将dataclass转为字典,将字典转为JSON
        focused_object_json = json.dumps(asdict(state.shared_state.focus_object),ensure_ascii=False,indent=2) if state.shared_state.focus_object else None
        #任务状态 包含活跃任务和暂停任务的列表 task_state_json 将dataclass转为字典,将字典转为JSON
        task_state_json = json.dumps(asdict(state.task_state),ensure_ascii=False,indent=2)
        #系统支持的知识意图配置knowledge_intents_json 同上
        knowledge_intents_dict = [{knowledge_intent.id:knowledge_intent.description} for knowledge_intent in knowledge_intents.values()]
        knowledge_intents_json = json.dumps(knowledge_intents_dict,ensure_ascii=False,indent=2)
        #系统支持的流程flows_json
        #先获取所有流程
        # [flow for flow in flow_catalog.flows.values()]
        #将流程对象转为字典
        # [asdict(flow) for flow in flow_catalog.flows.values()]
        #将流程字典中steps key过滤掉
        flows_dict = [{k:v  for k,v in asdict(flow).items() if k != 'steps'} for flow in flow_catalog.flows.values()]
        #将流程字典转为JSON字符串
        flows_json = json.dumps(flows_dict,ensure_ascii=False,indent=2)
        #调用大模型生成本轮计划
        prompt = PromptTemplate.from_template(load_prompt('turn_plan'),template_format='jinja2')
        chain = prompt | llm | JsonOutputParser()
        turn_plan_dict = await chain.ainvoke({
            'user_message': user_message,
            'conversation_history': conversation_history,
            'focused_object_json': focused_object_json,
            'task_state_json': task_state_json,
            'knowledge_intents_json': knowledge_intents_json,
            'flows_json': flows_json
        })
        #将大模型产生的本轮计划JSON对像/Python字典转为TurnPlan
        turn_plan:TurnPlan = TurnPlan.from_dict(turn_plan_dict)
        logger.info("生成本轮计划JSON对象:{}",turn_plan_dict)
        return turn_plan

if __name__ == '__main__':
    #测试大模型产生的轮次计划字典转为对象
    # turn_plan_dict = {
    #     "task": {
    #         "commands": [
    #             {
    #                 "command": "start_flow",
    #                 "flow": "refund_request"
    #             }
    #         ]
    #     },
    #     "knowledge": {
    #         "intents": ["shipping_policy"]
    #     },
    #     "chitchat": None
    # }
    # print(TurnPlan.from_dict(turn_plan_dict))
    # 加载系统目前所有流程清单
    flow_path = Path(__file__).parents[2] / "flow_config" / "user_flows.yml"
    loader = FlowLoader()
    # flow_catalog = loader.load(flow_path)
    flow_catalog = loader.load_many([flow_path])

    knowledge_intents:list[str,KnowledgeIntent] = KNOWLEDGE_INTENTS

    state = DialogueState(
        sender_id="u1001",
        shared_state=SharedState(
            sessions=[Session(
                session_id=str(uuid.uuid4()),
                started_at=time.time(),
                last_activity_at=time.time(),
            )],
            focus_object=FocusObject(
                id="SKU10001",
                title="iPhone 15 Pro 256G 远峰蓝",
                type="product",
            )
        )
    )
    # 创建用户消息
    user_message = UserMessage(
        sender_id="u1001",
        message_id="xx",
        type=MessageType.TEXT,
        text="我要查询订单,我还要聊天"
    )

    async def test():
        turn_planner = TurnPlanner()
        turn_plan:TurnPlan = await turn_planner.predict(state,user_message,flow_catalog,knowledge_intents)
        #对产生的轮次计划进行校验
        validator = TurnPlanValidator()
        turn_plan_validation_result = validator.validate(turn_plan, state, flow_catalog, knowledge_intents)

        #将轮次计划校验结果,如果校验失败调用澄清组件生成回复
        if not turn_plan_validation_result.valid:
            responder = ClarifyResponder()
            result = await responder.respond(turn_plan_validation_result.reason,state,user_message)
            print("澄清的回复:",result)
            return result

    asyncio.run(test())

