"""第一课：只动这个文件。actor 来自服务端会话，owner 来自订单表。"""


def can_read(actor, owner):
    # 练习 1：把下面一行改成你的判断。默认拒绝，直到你写出规则。
    
    return actor is not None and owner is not None and actor == owner
