# 03 ｜ 商城订单可见性

打开「商城报告.html」查看最近一次通过验证的本地结果。双击 shop.cmd 重跑。只使用项目同级 .websecurity-oscar 中已有的 Python 环境，不下载或安装任何组件。压缩包不含依赖，其他机器缺少环境时可直接看静态报告。依赖清单见 requirements.txt。

## 读代码

shop.py 第 32 行导入官方 multi-stockrecord-product.json，保留原件，仅临时将分类描述 null 改为空字符串。第 44 行用 Oscar 购物篮添加两件商品，第 48 行调用官方 OrderCreator 创建订单。第 61 行用 Django 测试客户端读取详情。每次使用内存 SQLite，运行结束数据消失。报告只在断言通过后更新。

实测 David's book 两件共 40 GBP。Alice 列表含订单且详情 200，Bob 列表不含该订单且详情 404。两个列表均为 200。练习：解释这与订单实验 E03 有什么区别。

## 复用和限制

来源 https://github.com/django-oscar/django-oscar/tree/4.0/sandbox ，原许可见 LICENSE。保留官方 sandbox 配置、路由、辅助模块与一份商品库存样例，settings.py 改为每次生成临时密钥。商城业务来自 django-oscar 4.0，Django 4.2.30。自编脚本负责串联和测试。非完整站点，不用于生产。关闭静态资源中间件，使用内存邮件及缓存，搜索改为简单后端，提示 update 未实现不影响订单验证。未验证后台、搜索、支付、物流、注册登录、浏览器全流程或其他权限。购物篮和下单通过领域接口执行，账户用 force_login，只有订单列表和详情通过测试客户端请求。无真实交易。

