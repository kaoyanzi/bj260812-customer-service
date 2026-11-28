from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ResponseMode(Enum):
    STATIC = "static"#渲染后直接返回
    REPHRASE = "rephrase"#渲染后调用大模型润色后返回

@dataclass
class ResponseTemplate:
    """获取客服回复文本"""
    mode:ResponseMode = ResponseMode.STATIC
    text:str | None = ""#等待渲染的文本
    prompt:str | None = ""#需要调大模型参考的提示词

    @classmethod
    def from_dict(cls, data:dict[str, Any])->"ResponseTemplate":
        return cls(
            mode=ResponseMode(data.get("mode")or ResponseMode.STATIC.value),
            text=data.get("text",""),
            prompt=data.get("prompt",""),
        )


@dataclass
class SlotValidation:
    """用于收集槽位节点校验搜集到的槽位信息"""
    condition: str | None = None#用于校验的表达式
    failure_template: ResponseTemplate|None = None#校验失败后响应的文本

@dataclass
class FlowStepLink:
    """节点跳转next连接线对象"""
    target: str = ""

    @classmethod
    def bulid_links(cls, next_data:str|list[dict])->list["FlowStepLink"]:
        #如果next取值是字符串 直接返回[StaticLink]
        if isinstance(next_data,str):
            return [StaticLink(target=next_data)]
        else:
            links:list[FlowStepLink] = []
            # 遍历next列表,返回[ConditionalLink,FallbackLink]
            for link_dict in next_data:
                if "if" in link_dict:
                    links.append(ConditionalLink(
                        condition=link_dict.get("if"),
                        target=link_dict.get("then")
                    ))
                else:
                    links.append(FallbackLink(target=link_dict.get("else")))

            return links


@dataclass
class StaticLink(FlowStepLink):
    """固定跳转的连接线 例如: next: ask_order_number"""
    pass

@dataclass
class ConditionalLink(FlowStepLink):
    """带条件的连接线
        next:
          - if: "slots.get('product_id')"if的值是跳转的条件
            then: respond 后续跳转的id
    """
    condition: str = ""

@dataclass
class FallbackLink(FlowStepLink):
    """最后兜底跳转的连接线
        next:
          - if: "slots.get('product_id')"
            then: respond
          - else: missing_product_context 兜底跳转
    """
    pass

class FlowStepType(Enum):
    """步骤/节点的枚举"""
    START = "start"
    ACTION = "action"
    RESPONSE = "response"
    COLLECT = "collect"
    END = "end"

@dataclass
class FlowStep:
    """流程内固定的步骤父类,包含五种步骤类型公共的属性"""
    id: str
    type: FlowStepType
    next: list[FlowStepLink] = field(default_factory=list)#连接线 决定下一个步骤

    @classmethod
    def from_dict(cls, step_data:dict[str, Any])->"FlowStep":
        """将流程内不同类型步骤的字典转为不同步骤对象"""
        #根据步骤字典中的step类型,获取到step子类
        clzz = STEP_TYPE_TO_CLASS.get(step_data["type"])
        #调用五种不同子类类方法from_dict,目的是在子类中返回不同步骤对象
        return clzz.from_dict(step_data)

    @classmethod
    def base_fields(cls, step_data:dict[str, Any])->dict[str, str]:
        """将所有子类步骤公有属性进行统一处理"""
        return {
            "id": step_data.get("id"),
            "type": step_data.get("type"),
            #获取当前步骤中的next跳转的值 可能是str 或者 list[dict] 最终得到连接线的列表对象
            "next": FlowStepLink.bulid_links(step_data.get("next"))
        }


@dataclass
class StartFlowStep(FlowStep):
    """开始的步骤/节点"""
    @classmethod
    def from_dict(cls, step_data:dict[str, Any])->"StartFlowStep":
        #调用父类获取三个基础字段属性id,type,next字典
        base_field_dict:dict[str,str] = FlowStep.base_fields(step_data)
        #调用子类构造,产生子类对象 获取公共属性,在单独处理子类特有属性
        return cls(**base_field_dict)

@dataclass
class ActionFlowStep(FlowStep):
    """执行电商后端接口的调用"""
    action: str = ""

    @classmethod
    def from_dict(cls, step_data: dict[str, Any]) -> "ActionFlowStep":
        return cls(
            **FlowStep.base_fields(step_data),
            action = step_data.get("action")
        )


@dataclass
class CollectFlowStep(FlowStep):
    """收集槽位的步骤"""
    slot_name: str = ""
    template: ResponseTemplate = field(default_factory=ResponseTemplate)#要求用户提供信息的文本
    validation: SlotValidation | None = None#收集到的槽位是否校验可选

    @classmethod
    def from_dict(cls, step_data: dict[str, Any]) -> "CollectFlowStep":
        # TODO 处理当前节点特有的属性
        return cls(
            **FlowStep.base_fields(step_data),
            slot_name=step_data.get("slot_name"),
            template=ResponseTemplate.from_dict(step_data.get("template")),
            validation=SlotValidation(
                condition=step_data.get("validation").get("condition"),
                failure_template=ResponseTemplate.from_dict(step_data.get("validation").get("failure_template"))
            ) if "validation" in step_data else None,
        )

@dataclass
class ResponseFlowStep(FlowStep):
    template: ResponseTemplate = field(default_factory=ResponseTemplate)

    @classmethod
    def from_dict(cls, step_data: dict[str, Any]) -> "ResponseFlowStep":
        return cls(
            **FlowStep.base_fields(step_data),
            template = ResponseTemplate.from_dict(step_data.get("template"))
        )

@dataclass
class EndFlowStep(FlowStep):
    """结束的步骤"""

    @classmethod
    def from_dict(cls, step_data: dict[str, Any]) -> "EndFlowStep":
        return cls(**FlowStep.base_fields(step_data))


#定义字典 step类型的名称 跟 step类映射
STEP_TYPE_TO_CLASS = {
    "start": StartFlowStep,
    "action": ActionFlowStep,
    "collect": CollectFlowStep,
    "response": ResponseFlowStep,
    "end": EndFlowStep,
}


@dataclass
class FlowSlot:
    """槽位信息"""
    name: str = ""
    type: str = "any"
    label: str = ""
    description: str = ""

@dataclass
class Flow:
    """流程定义"""
    id : str
    description : str = ""
    steps: list[FlowStep] = field(default_factory=list)
    slots: list[FlowSlot] = field(default_factory=list)
    name: str | None = None

    def get_start_step(self)->StartFlowStep:
        """获取当前流程起始步骤"""
        for step in self.steps:
            if isinstance(step, StartFlowStep):
                return step

        return None

    def get_step(self, step_id:str)->FlowStep|None:
        """根据步骤id查询步骤对象"""
        for step in self.steps:
            if step.id == step_id:
                return step
        return None


@dataclass
class FlowCatalog:
    """流程定义清单"""
    flows: dict[str, Flow] = field(default_factory=dict)
    slots: dict[str, FlowSlot] = field(default_factory=dict)

    def get_flow(self, flow_id:str)->Flow:
        """根据流程ID获取流程配置"""
        return self.flows.get(flow_id)
