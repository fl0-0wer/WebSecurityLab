import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from html import escape
from datetime import datetime
from importlib.metadata import version

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "examples/tutorial"
sys.path.insert(0, str(SRC))
from flaskr import create_app
from flaskr.db import get_db, init_db


def snapshot(app):
    with app.app_context():
        return tuple(get_db().execute("SELECT title, body, author_id FROM post WHERE id=1").fetchone())


def run(folder):
    app = create_app({"TESTING": True, "DATABASE": str(Path(folder)/"sample.sqlite")})
    with app.app_context():
        init_db()
        get_db().executescript((SRC/"tests/data.sql").read_text(encoding="utf8"))
        users = get_db().execute("SELECT id, username FROM user ORDER BY id").fetchall()
    results = []
    for uid, name in users:
        client = app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = uid
        before = snapshot(app)
        title = name + " 的修改"
        body = name + " 的正文"
        response = client.post("/1/update", data={"title":title, "body":body})
        after = snapshot(app)
        author = uid == before[2]
        expected = (title, body, uid) if author else before
        ok = after == expected and response.status_code == (302 if author else 403)
        results.append((name, "作者" if author else "非作者", title, response.status_code,
                        before[0], after[0], "已变化" if before != after else "未变化", "通过" if ok else "失败"))
    return results


with TemporaryDirectory() as folder:
    rows = run(folder)
page = """<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>文章编辑权限实验</title><style>body{font:16px/1.8 system-ui;color:#183647;background:#f3f7fa;max-width:1080px;margin:6vh auto;padding:18px}
small,a{color:#006956}div{overflow:auto}table{background:white;border-collapse:collapse;width:100%}
th,td{white-space:nowrap;text-align:left;padding:14px;border-bottom:1px solid #dae4ec}th{background:#17364a;color:white}details{background:white;padding:16px}summary{cursor:pointer}</style>
<small>权限回归　 /　 02　 FLASKR</small><h1>谁能修改文章 1？</h1>"""
page += f"<p>本地执行于 {datetime.now():%Y-%m-%d %H:%M:%S} · Flask {version('flask')} · 临时 SQLite · 独立测试会话，未测试密码登录</p>"
page += "<div><table><tr>" + "".join(f"<th>{h}</th>" for h in ["用户","身份","提交标题","HTTP","修改前","修改后","数据库","验证"])+"</tr>"
for row in rows:
    print(row)
    page += "<tr>"+"".join("<td>"+escape(str(x))+"</td>" for x in row)+"</tr>"
page += """</table></div><p>两次请求依次访问同一篇文章。302 代表跳转。验证还会比较标题、正文和作者编号，确认作者的输入已保存，非作者没有改动记录。</p>
<p><a href="examples/tutorial/tests/data.sql">data.sql 第 6–8 行</a> 查初始作者 → <a href="examples/tutorial/flaskr/blog.py">blog.py 第 54–55 行</a> 看授权判断 → <a href="demo.py">demo.py 第 34–38 行</a> 看写入验证。</p>
<details><summary>下一步，请你补第三种身份</summary>新建一个没有登录会话的测试客户端。提交一次编辑后，检查它跳转到了哪里，再比较数据库前后快照。为什么同样是跳转，结果可能不同？</details>
<p><a href="../报告.html">返回订单实验</a></p></html>"""
(ROOT/"文章权限.html").write_text(page,encoding="utf8")
if len(rows)!=2 or any(row[-1]!="通过" for row in rows):
    raise SystemExit(1)
