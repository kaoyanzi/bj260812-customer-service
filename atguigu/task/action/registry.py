from dataclasses import field

from atguigu.domain.action import Action


class ActionRegistry:
    """注册中心将所有Action的对象注入到容器中 对外提供注册Action方法,获取Action方法"""

    def __init__(self):
        self._actions:dict[str,Action] = {}

    def register(self,action:Action):
        """将自定义的Action对象注入到注册中心"""
        self._actions[action.name] = action

    def get(self,action_name:str) -> Action:
        return self._actions.get(action_name)