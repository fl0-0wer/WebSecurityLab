"""独立的教学场景。历史记录是构造数据，重放只调用本地函数。"""
import sqlite3
from html import escape
from contextlib import closing

ORDERS = [(101,7,"成都"), (102,8,"重庆"), (103,7,"西安")]
# 编号、请求人、订单、当时归属、执行归属检查、决定、HTTP、返回订单数据、模拟说明
HISTORY = [
 ("E01",7,101,7,1,"允许",200,1,"本人读到订单"),
 ("E02",8,101,7,1,"拒绝",404,0,"隐藏他人订单"),
 ("E03",8,101,7,1,"拒绝",200,0,"旧接口以 200 包装拒绝提示"),
 ("E04",None,102,8,0,"未登录",200,0,"旧接口返回登录提示，未进入归属检查"),
 ("E05",7,103,7,1,"允许",200,1,"采集时漏记归属字段"),
 ("E06",None,102,8,0,"未登录",401,0,"登录检查提前拒绝"),
 ("E07",7,101,7,1,"允许",500,0,"通过检查后响应生成失败"),
]


def open_fixture(path):
    if not path.exists():
        path.touch(exist_ok=False)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, owner INTEGER NOT NULL, destination TEXT)")
            db.execute("CREATE TABLE audit(event TEXT PRIMARY KEY, actor INTEGER, order_id INTEGER REFERENCES orders(id), owner INTEGER, checked INTEGER, decision TEXT, status INTEGER, returned INTEGER, note TEXT)")
            db.executemany("INSERT INTO orders VALUES(?,?,?)", ORDERS)
            db.executemany("INSERT INTO audit VALUES(?,?,?,?,?,?,?,?,?)", HISTORY)
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)


def replay(db, rows, read):
    output = []
    for e,_ in rows:
        ref = db.execute("SELECT * FROM audit WHERE event=?", (e["id"],)).fetchone()
        if not ref:
            continue  # 新日志没有对应的历史场景，不能补猜
        key,actor,num,owner,checked,decision,status,data,note = ref
        current = db.execute("SELECT owner FROM orders WHERE id=?", (num,)).fetchone()
        if (actor,num,status) != (e["actor"],e["order"],e["status"]) or current != (owner,) or e["owner"] not in (None,owner):
            raise ValueError(f"{key} 与教学场景不一致，请检查输入。已有数据库不会被覆盖。")
        code,body = read(db,actor,num)
        expected = 401 if actor is None else 200 if actor == owner else 404
        if code != expected or (body is not None) != (expected == 200):
            raise ValueError(f"{key} 当前策略重放未通过，检查 policy.py")
        output.append((key,actor,num,owner,checked,decision,status,data,note,code,body is not None))
    return output


def table(headers, rows):
    def cell(v):
        return escape(str(v)) if v is not None else "匿名"
    return ("<div><table><tr>"+''.join(f"<th>{cell(h)}</th>" for h in headers)+"</tr>"+
            ''.join('<tr id="row-'+cell(row[0])+'">'+''.join(f"<td>{cell(v)}</td>" for v in row)+"</tr>" for row in rows)+"</table></div>")


def evidence(root, rows, read):
    with closing(open_fixture(root/"demo.sqlite3")) as db:
        orders = db.execute("SELECT * FROM orders ORDER BY id").fetchall()
        results = replay(db, rows, read)
    order_table = table(["订单号","归属用户","目的地"],orders)
    page = """<!doctype html><html lang="zh"><meta charset="utf-8"><title>模拟订单表</title>
    <style>body{max-width:660px;margin:5vh auto;font:18px/1.7 system-ui;color:#17364a}table{width:100%}td,th{text-align:left;padding:12px;border-bottom:1px solid #cbd8df}tr:target{background:#fff0cf}</style>
    <h1>模拟订单表</h1><p>demo.sqlite3 · orders 表 · 运行实验时导出的快照</p>"""
    (root/"订单表.html").write_text(page+order_table+'<p><a href="报告.html#row-E05">返回报告查看 E05 授权记录</a></p></html>',encoding="utf8")
    yn = ["否","是"]
    shown = [(k,a,n,o,yn[c],d,f"{s} / {yn[b]}",f"{code} / {yn[now]}",note)
             for k,a,n,o,c,d,s,b,note,code,now in results]
    print("Verified replays:",len(results))
    intro = """<style>tr:target{background:#fff0cf}td,th{white-space:nowrap}a{color:#00685e}</style>
    <h2 id="trace">E05 · 从日志查到授权决定</h2>
    <p>① <a href="events.jsonl">events.jsonl 第 6 行</a>　用户 7 查订单 103，HTTP 200，日志缺少归属。仅凭这一行无法定性。</p>
    <p>② <a href="订单表.html#row-103">订单表.html 第 103 号订单</a>　点击查库快照，再返回这里。</p>
    <p>③ <a href="#row-E05">demo.sqlite3 的 audit 表 · E05</a>　下表是新增教学假设。归属列来自场景快照，未登录时不执行归属检查。最后两组数字分别表示 HTTP 状态和是否返回订单数据。</p>
    <p>只有“当前重放”由本次运行 read_order 和 policy.py 得到。历史决定与原因是模拟设定，不能用重放证明过去发生了什么。宽表可横向滚动。</p>"""
    grid = table(["事件","请求人","订单","归属","查归属","历史决定","历史 HTTP / 数据","当前重放 / 数据","模拟说明"],shown)
    return intro+grid+"""<details><summary>④ E05 结论与其他差异</summary>
    <p>模拟设定中，103 归用户 7，授权通过并返回订单。E05 属于采集漏记，建议修复归属字段采集并验证完整性。原始日志仍保留未知值。</p>
    <p>E03、E04 的历史 200 只返回提示，未提供订单数据。E07 模拟授权后生成响应失败，重放不注入该故障。E03 在原文件出现两次，按事件编号只关联一次。</p></details>"""
