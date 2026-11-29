from atguigu.task.action.custom.lookup_order_status import LookupOrderStatus
from atguigu.task.action.registry import ActionRegistry


# 手动注册Action
def register_actions()->ActionRegistry:
    """项目启动调用下完成注册中心 获取当前Action对象"""
    registry = ActionRegistry()
    lookup_order_status = LookupOrderStatus()
    registry.register(lookup_order_status)
    return registry

if __name__ == '__main__':
    register_actions()