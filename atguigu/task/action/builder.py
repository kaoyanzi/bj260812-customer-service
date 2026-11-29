import importlib
import inspect
import pkgutil

from atguigu.domain.action import  Action
from atguigu.task.action.action_runner import ActionRunner
from atguigu.task.action.custom.lookup_order_status import LookupOrderStatus
from atguigu.task.action.registry import ActionRegistry


# 手动注册Action
def registry_actions()->ActionRegistry:
    registry = ActionRegistry()
    lookup_order_status = LookupOrderStatus()
    registry.register(lookup_order_status)
    return registry

#自动发现符合规范的Action类,将Action对象自动加入注册中心
def registry_custom_actions_to_register()->ActionRegistry:
    #TODO 项目启动调用该方法 完成 自定义Action注册
    registry = ActionRegistry()
    # 导入指定的包,获取包/模块的对象 获取包的名称:入参,获取包的路径:绝对路径
    package = importlib.import_module("atguigu.task.action.custom")
    print("目标包的信息:",package.__path__,package.__name__)

    # 通过pkgutil遍历包/路径下所有的模块 prefix为得到的模块自动拼接前缀
    for _,module_name,is_package in pkgutil.iter_modules(package.__path__,prefix=f"{package.__name__}."):
        #过滤包
        if is_package:
            continue
        #导入指定的模块 获取模块对象
        module = importlib.import_module(module_name)

        #进一步从模块中过滤出是类的(模块中的成员)
        for _,action_class in inspect.getmembers(module, inspect.isclass):

            #如果不是Action子类或者就是Action自己本身过滤掉
            if not issubclass(action_class,Action) or action_class is Action:
                continue

            # 进一步判断类的包的名称 跟 当前模块名称是否一致
            if action_class.__module__ != module.__name__:
                continue
            #将自定义的Action对象注册到注册中心
            registry.register(action_class())

    #返回注册中心
    return registry


def build_action_runner()->ActionRunner:
    """项目启动调用下完成注册中心 获取当前Action对象"""
    #先去扫描自定义action返回注册中心对象
    registry = registry_custom_actions_to_register()
    #将注册中心注入到ActionRunner
    action_runner:ActionRunner = ActionRunner(registry)
    return action_runner



if __name__ == '__main__':
    # registry_actions()
    registry_custom_actions_to_register()