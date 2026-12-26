# WebSecurityLab ｜ Web 权限验证与审计

从请求身份、资源归属和实际返回内容三个角度核对授权结果。全部使用本地教学数据。

| 模块 | 验证内容 | 入口 |
| --- | --- | --- |
| 订单日志审计 | 事件去重、冲突拦截、归属缺失统计与策略重放 | [实验说明](订单实验.md) |
| Flaskr 文章权限 | 比较作者和非作者提交后的状态码及数据库快照 | [演示脚本](flaskr-lab/demo.py) |
| Django Oscar 商城 | 核对双账号订单列表和单笔详情的可见性 | [商城说明](oscar-lab/README.md) |

### 从源码运行

订单审计只依赖 Python 标准库。文章模块在独立 Python 环境中运行以下命令。

```shell
python -m pip install -r requirements.txt
python flaskr-lab/demo.py
python -m pytest flaskr-lab/examples/tutorial/tests
```

商城使用另一个独立环境，在仓库根目录执行以下命令。

```shell
python -m pip install -r oscar-lab/requirements.txt
python oscar-lab/shop.py
```

双击「开始演示.html」看三份本地报告。目录整体复制或压缩即可，解压后再打开。静态页面显示上次执行结果。

## 重新执行

Windows、Python 3.10.10 验证。run.cmd 仅运行前两个模块，使用本机已有 Python 和 Flask。启动脚本优先从项目同级 .websecurity-pytest 读取 pytest 9.2.0，仅在脚本内设置路径，无需手动设置环境变量。压缩包不含外置依赖，在其他机器需已有 Flask 和 pytest，缺少依赖时可看静态报告。此命令依次生成订单报告、运行订单测试、生成文章权限报告、运行 Flaskr 官方测试。仅运行订单模块可双击「运行实验.cmd」，只需标准库。没有启动网络服务。

## 01 订单读取

先看「订单实验.md」。events.jsonl 保留重复记录，evidence.py 提供独立构造的历史解释和重放，不能用于证明真实事件。demo.sqlite3 首次运行创建，之后只读。报告.html 和订单表.html 会更新。

## 02 文章编辑

flaskr-lab/examples/tutorial/tests/data.sql 第 6–8 行定义文章 1。flaskr/blog.py 第 54–55 行核对作者。新增的 flaskr-lab/demo.py 第 34–38 行通过 Flask 本地测试客户端发起编辑并核验 HTTP 状态、标题、正文与作者。每次建临时 SQLite 库，直接设置独立测试会话，不验证密码登录。练习：补未登录用户，比较跳转地址和数据库快照。

## 开源来源与边界

flaskr-lab/examples/tutorial 为 Pallets 官方 Flaskr 教程原样副本，来自 https://github.com/pallets/flask/tree/49943b5a94413a530761350f04e896f76e8d620e/examples/tutorial 。保留 flaskr-lab/LICENSE.txt 和示例内 LICENSE.txt。官方应用及 24 项官方测试归上游；本地扩展为订单审计、双用户编辑验证和中文报告。仅含教学样例账号和开发配置，不可用于生产。

## 03 商城进阶主线
打开 oscar-lab/商城报告.html 或在本机双击 oscar-lab/shop.cmd。使用已有隔离环境，不会下载依赖。运行方式和官方来源见 oscar-lab/README.md。压缩包不含虚拟环境。
