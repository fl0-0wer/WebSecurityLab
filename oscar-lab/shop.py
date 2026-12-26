from pathlib import Path
import os, sys
from html import escape
root = Path(__file__).resolve().parent
sys.path.insert(0,str(root/"sandbox"))
os.environ["DJANGO_SETTINGS_MODULE"]="settings"
from django.conf import settings
settings.DATABASES={"default":{"ENGINE":"django.db.backends.sqlite3","NAME":":memory:"}}
settings.ALLOWED_HOSTS=["testserver"]
settings.DEBUG=False
settings.MIDDLEWARE=[m for m in settings.MIDDLEWARE if not m.startswith("whitenoise")]
settings.HAYSTACK_CONNECTIONS={"default":{"ENGINE":"haystack.backends.simple_backend.SimpleEngine"}}
settings.EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
settings.CACHES={"default":{"BACKEND":"django.core.cache.backends.locmem.LocMemCache"}}
settings.STATICFILES_DIRS=[]
settings.STORAGES["staticfiles"]["BACKEND"]="django.contrib.staticfiles.storage.StaticFilesStorage"
import django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from oscar.apps.catalogue.models import Product
from oscar.apps.basket.models import Basket
from oscar.apps.partner.strategy import Selector
from oscar.apps.shipping.methods import Free
from oscar.apps.checkout.calculators import OrderTotalCalculator
from oscar.apps.order.utils import OrderCreator

call_command("migrate",interactive=False,verbosity=0)
import json, tempfile
items=json.loads((root/"sandbox/fixtures/multi-stockrecord-product.json").read_text(encoding="utf8"))
for item in items:
    if item["model"]=="catalogue.category" and item["fields"]["description"] is None:
        item["fields"]["description"]=""
with tempfile.TemporaryDirectory() as temp:
    fixture=Path(temp)/"demo.json"
    fixture.write_text(json.dumps(items),encoding="utf8")
    call_command("loaddata",str(fixture),verbosity=0)
users=[get_user_model().objects.create_user(username=n,email=n+"@example.invalid") for n in ("alice","bob")]
product=Product.objects.get(pk=1)
basket=Basket.objects.create(owner=users[0])
basket.strategy=Selector().strategy(user=users[0])
basket.add_product(product,quantity=2)
method=Free()
fee=method.calculate(basket)
total=OrderTotalCalculator().calculate(basket,fee)
order=OrderCreator().place_order(basket=basket,user=users[0],total=total,shipping_method=method,shipping_charge=fee)
basket.submit()
order.refresh_from_db()
print(product.title,order.number,order.total_incl_tax)
results=[]
for user in users:
    client=Client()
    client.force_login(user)
    response=client.get(reverse("customer:order-list"))
    print(user.username,response.status_code,order.number.encode() in response.content)



    detail=client.get(reverse("customer:order",kwargs={"order_number":order.number}))
    results.append((user.username,response.status_code,order.number.encode() in response.content,detail.status_code))
    print(results[-1])
from decimal import Decimal
line=order.lines.get()
if not (line.product_id==product.pk and line.quantity==2 and order.user_id==users[0].pk
        and order.total_incl_tax==Decimal("40.00") and basket.status==Basket.SUBMITTED
        and results==[("alice",200,True,200),("bob",200,False,404)]):
    raise RuntimeError("业务结果变化，请复核控制台，旧报告未更新")
page="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>商城订单可见性</title><style>body{max-width:850px;margin:6vh auto;padding:20px;font:17px/1.7 system-ui;color:#16364a;background:#f3f7fa}
section,details{background:white;padding:20px;margin:16px 0}table{width:100%;text-align:left}td,th{padding:10px;border-bottom:1px solid #d7e3ea}small,a{color:#00695a}summary{cursor:pointer}</style>
<small>03　DJANGO OSCAR　/　本地 SQLite 实测</small><h1>同一笔订单，两个账户看到了什么？</h1>"""
page+=f"<section>商品　{escape(product.title)} × {line.quantity}　→　购物篮 {escape(basket.status)}　→　订单 {escape(order.number)}<br>下单人　{order.user.username}　 ·　总额 {order.currency} {order.total_incl_tax}</section>"
page+="<section><table><tr><th>账户</th><th>列表 HTTP</th><th>列表含订单号</th><th>详情 HTTP</th></tr>"
for user,status,visible,code in results:
    page+=f"<tr><td>{user}</td><td>{status}</td><td>{'是' if visible else '否'}</td><td>{code}</td></tr>"
page+="""</table></section><details open><summary>练习：为什么两个列表都是 200？</summary>
两个人都能打开自己的订单列表。判断数据是否隔离，还要看列表里是否有这笔订单，再核对详情响应。尝试把购物数量改为 1，先预测金额，调整第 66 行附近的金额断言后再运行。</details>
<p><a href="shop.py">查看 shop.py</a> · 44 行加购，48 行创建订单，61 行查看详情。仅验证样例账户与该订单，未走支付、物流或密码登录。</p><a href="../开始演示.html">返回项目首页</a></html>"""
(root/"商城报告.html").write_text(page,encoding="utf8")
