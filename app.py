#!/usr/bin/env python3
"""Darcy 热点雷达 — lightweight always-on hot-list aggregator.

Stdlib only, no secrets, no user data. Data: NewsNow public API.
"""
import html
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

PORT = int(os.environ.get("PORT", "3000"))
CACHE_TTL = 600  # 10 minutes
BJ = timezone(timedelta(hours=8))

# (id, name, category) — all boards verified live against the NewsNow API
SOURCES = [
    # 选题 / 综合
    ("douyin", "抖音热榜", "选题"),
    ("weibo", "微博热搜", "选题"),
    ("zhihu", "知乎热榜", "选题"),
    ("bilibili-hot-search", "B站热搜", "选题"),
    ("baidu", "百度热搜", "选题"),
    ("toutiao", "今日头条", "选题"),
    ("thepaper", "澎湃新闻", "选题"),
    ("tieba", "贴吧热议", "选题"),
    ("hupu", "虎扑热帖", "选题"),
    ("douban", "豆瓣热门电影", "选题"),
    ("coolapk", "酷安今日最热", "选题"),
    ("ifeng", "凤凰网", "选题"),
    ("chongbuluo", "虫部落最热", "选题"),
    # 科技
    ("aihot", "AI HOT", "科技"),
    ("github-trending-today", "GitHub 趋势", "科技"),
    ("hackernews", "Hacker News", "科技"),
    ("producthunt", "Product Hunt", "科技"),
    ("v2ex-share", "V2EX 分享", "科技"),
    ("juejin", "掘金", "科技"),
    ("sspai", "少数派", "科技"),
    ("ithome", "IT之家", "科技"),
    ("solidot", "Solidot", "科技"),
    ("pcbeta", "远景论坛", "科技"),
    ("freebuf", "FreeBuf 安全", "科技"),
    # 财经
    ("cls-hot", "财联社热门", "财经"),
    ("cls-telegraph", "财联社电报", "财经"),
    ("cls-depth", "财联社深度", "财经"),
    ("wallstreetcn-hot", "华尔街见闻热门", "财经"),
    ("wallstreetcn-quick", "华尔街见闻快讯", "财经"),
    ("wallstreetcn", "华尔街见闻最新", "财经"),
    ("gelonghui", "格隆汇", "财经"),
    ("xueqiu-hotstock", "雪球热门股", "财经"),
    ("jin10", "金十数据", "财经"),
    ("fastbull", "法布财经", "财经"),
    ("mktnews", "MKTNews", "财经"),
    # 国际
    ("zaobao", "联合早报", "国际"),
    ("sputniknewscn", "卫星通讯社", "国际"),
    ("cankaoxiaoxi", "参考消息", "国际"),
    ("steam", "Steam 热门", "国际"),
]

KEYWORDS = [
    "AI", "人工智能", "大模型", "模型", "免费", "Token", "token", "VPS",
    "服务器", "副业", "骗局", "诈骗", "币", "交易所", "开源", "机器人",
    "智能体", "Agent", "agent", "云", "会员", "剪辑", "短视频", "抖音",
]

_cache = {"at": 0.0, "boards": [], "egress": ""}
_lock = threading.Lock()


def fetch_json(url, timeout=12):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (darcy-hot-radar)"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def fetch_board(src):
    sid, name, cat = src
    try:
        data = fetch_json(f"https://newsnow.busiyi.world/api/s?id={sid}")
        items = []
        for it in (data.get("items") or [])[:8]:
            title = str(it.get("title") or "").strip()
            url = str(it.get("url") or it.get("mobileUrl") or "").strip()
            if not title or not url.startswith(("http://", "https://")):
                continue
            items.append({
                "title": title,
                "url": url,
                "hot": any(k in title for k in KEYWORDS),
            })
        return {"id": sid, "name": name, "cat": cat, "items": items,
                "ok": bool(items)}
    except Exception:
        return {"id": sid, "name": name, "cat": cat, "items": [], "ok": False}


def get_boards():
    now = time.time()
    with _lock:
        if _cache["boards"] and now - _cache["at"] < CACHE_TTL:
            return _cache["boards"], _cache["at"], _cache["egress"]
    with ThreadPoolExecutor(max_workers=12) as ex:
        boards = list(ex.map(fetch_board, SOURCES))
    egress = _cache["egress"]
    try:
        egress = str(fetch_json("https://api.ipify.org?format=json", 8).get("ip", ""))
    except Exception:
        pass
    if any(b["ok"] for b in boards):
        with _lock:
            _cache.update(at=now, boards=boards, egress=egress)
        return boards, now, egress
    return _cache["boards"], _cache["at"], egress


def render(boards, fetched_at, egress):
    updated = (
        datetime.fromtimestamp(fetched_at, BJ).strftime("%m-%d %H:%M")
        if fetched_at else "—"
    )
    cards = []
    for b in boards:
        if b["ok"]:
            lis = "".join(
                f'<li class="{"hot" if it["hot"] else ""}">'
                f'<a href="{html.escape(it["url"], quote=True)}" '
                f'target="_blank" rel="noopener noreferrer">'
                f'{html.escape(it["title"])}</a>'
                f'{"<span class=tag>相关</span>" if it["hot"] else ""}</li>'
                for it in b["items"]
            )
            body = f"<ol>{lis}</ol>"
        else:
            body = '<p class="err">这个榜暂时拉不到，稍后自动重试。</p>'
        cards.append(
            f'<section class="card" data-cat="{html.escape(b["cat"])}">'
            f'<h2>{html.escape(b["name"])}<span>{html.escape(b["cat"])}</span></h2>'
            f"{body}</section>"
        )
    egress_html = (
        f' · 服务器出口 <code>{html.escape(egress)}</code>' if egress else ""
    )
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Darcy 热点雷达</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#0b1220;color:#e8edf7}}
header{{padding:22px 16px 10px;max-width:1200px;margin:auto}}
h1{{margin:0;font-size:26px}} .sub{{color:#93a4c3;font-size:13px;margin-top:6px;line-height:1.6}}
code{{color:#7dd3fc}} .bar{{display:flex;gap:8px;flex-wrap:wrap;padding:10px 16px;max-width:1200px;margin:auto;position:sticky;top:0;background:#0b1220ee;backdrop-filter:blur(6px);z-index:2}}
button{{background:#16233f;color:#cbd5e1;border:1px solid #2b3d63;border-radius:999px;padding:7px 14px;font-size:14px}}
button.on{{background:#2563eb;color:#fff;border-color:#2563eb}}
input{{flex:1;min-width:140px;background:#101b31;color:#e8edf7;border:1px solid #2b3d63;border-radius:999px;padding:8px 14px;font-size:14px}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px;padding:8px 16px 20px;max-width:1200px;margin:auto}}
.card{{background:#111c33;border:1px solid #22345c;border-radius:14px;padding:14px 16px}}
.card h2{{margin:0 0 10px;font-size:17px}} .card h2 span{{float:right;font-size:12px;color:#7dd3fc;font-weight:400}}
ol{{margin:0;padding-left:22px}} li{{margin:8px 0;line-height:1.45;font-size:14.5px}}
a{{color:#dbe7ff;text-decoration:none}} a:active,a:hover{{color:#7dd3fc;text-decoration:underline}}
.tag{{background:#7c2d12;color:#fdba74;border-radius:6px;font-size:11px;padding:1px 6px;margin-left:6px;white-space:nowrap}}
.err{{color:#fca5a5;font-size:14px}} footer{{max-width:1200px;margin:auto;padding:0 16px 28px;color:#7c8db0;font-size:13px;line-height:1.9}}
footer a{{color:#93c5fd}} .hide{{display:none}}
</style></head><body>
<header><h1>📡 Darcy 热点雷达</h1>
<div class="sub">全部题材一页扫完：选题综合 · AI/科技 · 财经 · 国际，共 {len(boards)} 个榜。标「相关」的是和 AI、免费资源、副业避坑沾边的。<br>
更新于北京时间 {updated}，每 10 分钟自动刷新{egress_html}</div></header>
<div class="bar">
<button class="on" data-f="全部">全部</button><button data-f="选题">选题</button>
<button data-f="科技">科技</button><button data-f="财经">财经</button><button data-f="国际">国际</button>
<button id="only">只看相关</button>
<input id="q" type="search" placeholder="搜标题…">
</div>
<main>{''.join(cards)}</main>
<footer>数据来自 <a href="https://newsnow.busiyi.world" target="_blank" rel="noopener">NewsNow</a> 公开接口 ·
深挖去 <a href="https://tophub.today" target="_blank" rel="noopener">今日热榜</a> /
<a href="https://buzzing.cc" target="_blank" rel="noopener">Buzzing</a><br>
跑在 DeployVera 免费档上，常驻不休眠。</footer>
<script>
let cat='全部',only=false;
const cards=[...document.querySelectorAll('.card')];
function apply(){{
 const q=document.getElementById('q').value.trim().toLowerCase();
 cards.forEach(c=>{{
  let show=(cat==='全部'||c.dataset.cat===cat);
  c.querySelectorAll('li').forEach(li=>{{
   const ok=(!only||li.classList.contains('hot'))&&(!q||li.textContent.toLowerCase().includes(q));
   li.classList.toggle('hide',!ok); if(ok&&show){{}} }});
  const any=[...c.querySelectorAll('li')].some(li=>!li.classList.contains('hide'));
  c.classList.toggle('hide',!(show&&(any||!c.querySelector('li'))));
 }});
}}
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('[data-f]').forEach(x=>x.classList.remove('on'));
 b.classList.add('on');cat=b.dataset.f;apply();}});
document.getElementById('only').onclick=e=>{{only=!only;e.target.classList.toggle('on',only);apply();}};
document.getElementById('q').oninput=apply;
setTimeout(()=>location.reload(),600000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_body(self, body, ctype, status=200):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "public, max-age=120")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/healthz", "/health"):
            self.send_body(json.dumps({"ok": True, "app": "darcy-hot-radar"}),
                           "application/json; charset=utf-8")
        elif path == "/api/hot":
            boards, at, egress = get_boards()
            self.send_body(json.dumps(
                {"updated_at": at, "egress_ip": egress, "boards": boards},
                ensure_ascii=False), "application/json; charset=utf-8")
        elif path == "/":
            boards, at, egress = get_boards()
            self.send_body(render(boards, at, egress),
                           "text/html; charset=utf-8")
        else:
            self.send_body("not found", "text/plain; charset=utf-8", 404)


if __name__ == "__main__":
    print(f"darcy-hot-radar listening on 0.0.0.0:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
