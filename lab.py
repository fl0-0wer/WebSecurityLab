"""离线实验。仅使用合成数据，不连接智途。"""
import json
import sqlite3
from pathlib import Path
from html import escape
from collections import Counter
from policy import can_read
from evidence import evidence

ROOT = Path(__file__).resolve().parent


def read_order(db, actor, number, policy=can_read):
    if actor is None:
        return 401, None
    row = db.execute("SELECT owner, destination FROM orders WHERE id = ?", (number,)).fetchone()
    # 不向其他用户透露这个订单是否存在
    if row is None or not policy(actor, row[0]):
        return 404, None
    return 200, {"destination": row[1]}


def review(events):
    seen, result = {}, []
    for e in events:
        key = e["id"]
        if key in seen:
            if seen[key] != e:
                raise ValueError("重复编号但内容不一致 " + key)
            continue
        seen[key] = e
        actor, owner = e["actor"], e["owner"]
        if 500 <= e["status"] < 600:
            verdict = "服务端错误，待核查"
        elif e["status"] != 200:
            verdict = "请求被拒绝" if e["status"] in (401, 403, 404) else "待核查"
        elif actor is None:
            verdict = "匿名成功，需复核"
        elif owner is None:
            verdict = "归属缺失，待核查"
        elif actor != owner:
            verdict = "非本人成功，需复核"
        else:
            verdict = "本人成功"
        result.append((e, verdict))
    return result


def report():
    events = [json.loads(line) for line in (ROOT/"events.jsonl").read_text(encoding="utf8").splitlines() if line.strip()]
    try: 
        rows = review(events)
    except ValueError as exc:   
        print("日志审计失败", exc)
        return
    counts = Counter(v for _, v in rows)
    flags = sum(n for v,n in counts.items() if "需复核" in v)
    missing_owner = sum(1 for e, _ in rows if e["owner"] is None)
    html = """<!doctype html><html lang="zh"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>订单访问审计 | 实验 01</title>
    <style>body{margin:auto;padding:4vw;max-width:900px;font:16px/1.65 system-ui;color:#142e43;background:#f5f7fa}
    small{color:#00685e;font-weight:bold}h1{margin:8px 0}section{display:flex;gap:1em;flex-wrap:wrap}
    article{flex:1;background:#17364a;color:white;padding:16px;border-radius:12px}b{font-size:30px;display:block}
    table{background:white;width:100%;border-collapse:collapse}td,th{padding:12px;text-align:left;border-bottom:1px solid #dae3eb}
    .flag{background:#fff0df;color:#903e08}details{background:white;padding:16px;margin:14px 0}summary{cursor:pointer;font-weight:bold}
    div{overflow:auto}button{padding:9px 18px;border:none;border-radius:6px;background:#00685e;color:white;cursor:pointer;margin-bottom:12px}</style>
    <small>智途业务模拟　 /　 离线实验 01</small><h1>谁看到了订单？</h1>
    <p>本实验只允许登录用户读取自己的订单。下表来自预设日志，与练习代码的运行结果分开。</p>"""
    html += f"<section><article>原始记录<b>{len(events)}</b></article><article>去重后<b>{len(rows)}</b></article><article>异常成功<b>{flags}</b></article><article>归属缺失<b>{missing_owner}</b></article></section>"
    html += evidence(ROOT, rows, read_order)
    html += """<h2>events.jsonl · 仅按原始日志初筛</h2><p>— 表示字段缺失。先判断 E02 和 E03，再揭晓。</p>
    <button onclick="document.querySelectorAll('#raw tr>*:last-child').forEach(x=>x.hidden=!x.hidden)">显示 / 隐藏研判</button>
    <div><table id="raw"><tr><th>事件</th><th>登录人</th><th>订单</th><th>归属人</th><th>状态码</th><th hidden>研判</th></tr>"""
    for e,v in rows:
        html += "<tr>"+"".join("<td>"+escape(str(e[k]) if e[k] is not None else "—")+"</td>" for k in ("id","actor","order","owner","status"))
        html += '<td hidden class="'+('flag' if '需复核' in v else '')+'">'+escape(v)+'</td></tr>'
    html += """</table></div><details><summary>复盘 · HTTP 200 能证明泄露吗？</summary>
    <p>E03、E04 违反预期，需要核对授权记录、响应业务码和脱敏字段清单。200 也可能只返回错误提示，不能单凭状态码认定泄露。E02 已拒绝，E05 缺少归属证据。</p>
    <p>处理建议：在服务端核对会话身份与订单归属，再返回详情。验收时同时断言状态码、响应内容和正常用户能否继续访问。</p></details>
    <details><summary>E07 · 本人查自己的订单，为什么还会失败？</summary>
    <p>用户 7 查看自己的订单 101，服务端返回 500。与 E01 对照，两次访问的身份和订单相同，结果却不同。
    500 表明服务端处理出错，无法据此判断权限校验是否执行或数据是否泄露。应关联请求日志和异常记录排查原因。</p></details>
    <details><summary>下一步 · 用代码验证</summary><p>编辑 policy.py 中的 can_read，再双击“运行实验.cmd”。预设日志保留原样，用测试结果证明你的改动。</p></details></html>"""
    (ROOT/"报告.html").write_text(html,encoding="utf8")
    print("原始、去重、异常成功、归属缺失数",len(events),len(rows),flags,missing_owner)


if __name__ == "__main__":
    report()
