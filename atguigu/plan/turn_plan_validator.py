from atguigu.domain.command import StartFlowCommand, ResumeTaskCommand, SetSlotsCommand, CancelTaskCommand
from atguigu.domain.flow_catalog import FlowCatalog
from atguigu.domain.knowledge import KnowledgeIntent
from atguigu.domain.plan import TurnPlan, TurnPlanValidationResult, ClarifyReason, TaskTurnPlan, KnowledgeTurnPlan
from atguigu.domain.state import DialogueState


class TurnPlanValidator:

    def __init__(self):
        pass

    def validate(self,turn_plan: TurnPlan,state: DialogueState, flow_catalog:FlowCatalog, knowledge_intents:dict[str,KnowledgeIntent]) -> TurnPlanValidationResult:
        """对轮次计划进行校验,返回的是轮次计划校验的结果"""
        #获取计划中的处理方向,只能有一个方向
        active_tracks:list[str] = []
        if turn_plan.task is not None:
            active_tracks.append("task")
        if turn_plan.knowledge is not None:
            active_tracks.append("knowledge")
        if turn_plan.chitchat is not None:
            active_tracks.append("chitchat")
        if not active_tracks:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MISSING_TRACK
            )
        if len(active_tracks) > 1:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MULTIPLE_TRACKS
            )
        active_track = active_tracks[0]
        #进一步校验任务的方法
        if active_track == "task":
            validation_result:TurnPlanValidationResult = self._validate_task(turn_plan.task, state, flow_catalog)
            return validation_result
        #进一步校验知识检索的方向
        if active_track == "knowledge":
            validation_result:TurnPlanValidationResult = self._validate_knowledge(turn_plan.knowledge, knowledge_intents, state)
            return validation_result
        #校验通过
        return TurnPlanValidationResult(valid=True)

    def _validate_task(self, task_turn_plan:TaskTurnPlan,state:DialogueState, flow_catalog:FlowCatalog)->TurnPlanValidationResult:
        """对任务方向携带额外参数进行进一步校验"""
        if not task_turn_plan.commands:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MISSING_TASK_COMMANDS
            )
        #对每个指令(启动流程,设置槽位,恢复任务,取消任务)进行校验
        #判断commands列表中是否存在多个 启动流程和恢复任务的指令
        start_flow_commands:list[StartFlowCommand] = [command for command in task_turn_plan.commands if isinstance(command,StartFlowCommand)]
        if len(start_flow_commands) !=1 and start_flow_commands:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MULTIPLE_START_COMMANDS
            )
        resume_flow_commands: list[ResumeTaskCommand] = [command for command in task_turn_plan.commands if isinstance(command, ResumeTaskCommand)]
        if len(resume_flow_commands) != 1 and resume_flow_commands:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MULTIPLE_RESUME_COMMANDS
            )

        for command in task_turn_plan.commands:
            #进一步验证启动流程命令中 流程ID是否是系统支持
            if isinstance(command,StartFlowCommand):
                if command.flow not in flow_catalog.flows:
                    return TurnPlanValidationResult(valid=False,reason=ClarifyReason.INVALID_TASK_COMMAND)
                # 进一步验证设置槽位命令中 槽位名称是否是系统支持
            if isinstance(command,SetSlotsCommand):
                for slot_name in command.slots.keys():
                    #确保生成设置槽位名称真实存在
                    if slot_name not in flow_catalog.slots:
                        return TurnPlanValidationResult(valid=False,reason=ClarifyReason.INVALID_TASK_COMMAND)
            # 进一步验证恢复任务命令中 要恢复的task_id是否在paused暂停列表中是否是系统支持
            if isinstance(command,ResumeTaskCommand):
                paused_task_ids = [paused_task.task_id for paused_task in state.task_state.paused]
                if command.task_id not in paused_task_ids:
                    return TurnPlanValidationResult(valid=False,reason=ClarifyReason.INVALID_TASK_COMMAND)

            # 进一步验证取消任务命令中 取消的task_id是否为当前任务或者在paused暂停列表中
            if isinstance(command,CancelTaskCommand):
                all_task_ids = [paused_task.task_id for paused_task in state.task_state.paused]
                if state.task_state.active_task:
                    all_task_ids.append(state.task_state.active_task.task_id)
                if command.task_id not in all_task_ids:
                    return TurnPlanValidationResult(valid=False,reason=ClarifyReason.INVALID_TASK_COMMAND)
        return TurnPlanValidationResult(valid=True)

    def _validate_knowledge(self, knowledge_turn_plan:KnowledgeTurnPlan, knowledge_intents:dict[str,KnowledgeIntent], state:DialogueState)->TurnPlanValidationResult:
        """进一步校验知识处理方法额外的参数是否合法"""
        if not knowledge_turn_plan.intents:
            return TurnPlanValidationResult(valid=False,reason=ClarifyReason.MISSING_KNOWLEDGE_INTENT)

        #判断意图id是否是系统支持的
        for intent_id in knowledge_turn_plan.intents:
            if intent_id not in knowledge_intents:
                return TurnPlanValidationResult(valid=False,reason=ClarifyReason.UNKNOWN_KNOWLEDGE_INTENT)

            #对于有些知识意图配置要求必须有卡片对象(焦点对象)
            knowledge_intent:KnowledgeIntent = knowledge_intents.get(intent_id)
            requires_object = knowledge_intent.requires_object#当前意图要求的类型 product/order
            #获取状态中的焦点对象
            focus_object = state.shared_state.focus_object
            #如果知识意图requires_object有值
            if requires_object and (focus_object is None or focus_object.type != requires_object):
                return TurnPlanValidationResult(valid=False,reason=ClarifyReason.MISSING_FOCUSED_OBJECT)
        return TurnPlanValidationResult(valid=True)
