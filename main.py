from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from datetime import datetime, timezone
import os, time, uuid, random
import psutil

app = FastAPI(title="XCW Session Monitor", version="1.0.0")
NODE_COUNT = 20
SESSION_TTL = 360
started = time.time()
sessions = {}
node_ids = [f"xcw-session-{i:02d}" for i in range(1, NODE_COUNT + 1)]
_last_net = psutil.net_io_counters()
_last_net_time = time.time()

def cleanup():
    now = time.time()
    expired = [sid for sid, s in sessions.items() if now - s["created_at"] >= SESSION_TTL]
    for sid in expired:
        sessions.pop(sid, None)

def snapshot():
    global _last_net, _last_net_time
    cleanup()
    now = time.time()
    net = psutil.net_io_counters()
    elapsed = max(now - _last_net_time, 0.001)
    sent = max(net.bytes_sent - _last_net.bytes_sent, 0)
    recv = max(net.bytes_recv - _last_net.bytes_recv, 0)
    _last_net, _last_net_time = net, now
    counts = {n: 0 for n in node_ids}
    for s in sessions.values():
        counts[s["node_id"]] += 1
    total = len(sessions)
    nodes = []
    for n in node_ids:
        count = counts[n]
        nodes.append({
            "id": n, "sessions": count,
            "load_percent": min(100, round(count * 8.5, 1)),
            "status": "online"
        })
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_seconds": int(now - started),
        "sessions_active": total,
        "sessions_ttl_seconds": SESSION_TTL,
        "node_count": NODE_COUNT,
        "cpu_percent": psutil.cpu_percent(interval=None),
        "ram_percent": psutil.virtual_memory().percent,
        "ram_used_mb": round(psutil.virtual_memory().used / 1024 / 1024),
        "ram_total_mb": round(psutil.virtual_memory().total / 1024 / 1024),
        "network_sent_kbps": round(sent / elapsed / 1024, 2),
        "network_recv_kbps": round(recv / elapsed / 1024, 2),
        "nodes": nodes
    }

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return HTML

@app.get("/health")
def health():
    cleanup()
    return {"status": "ok", "service": "XCW Session Monitor", "nodes": NODE_COUNT}

@app.get("/api/status")
def status():
    return snapshot()

@app.get("/api/sessions")
def session_status():
    cleanup()
    now = time.time()
    return {
        "active": len(sessions),
        "ttl_seconds": SESSION_TTL,
        "sessions": [
            {"id": sid, "node_id": s["node_id"],
             "remaining_seconds": max(0, SESSION_TTL - int(now - s["created_at"]))}
            for sid, s in sessions.items()
        ]
    }

@app.post("/api/demo-session")
def create_demo_session():
    cleanup()
    loads = {n: 0 for n in node_ids}
    for s in sessions.values():
        loads[s["node_id"]] += 1
    node = min(node_ids, key=lambda n: (loads[n], node_ids.index(n)))
    sid = str(uuid.uuid4())
    sessions[sid] = {"node_id": node, "created_at": time.time()}
    return {"id": sid, "node_id": node, "ttl_seconds": SESSION_TTL,
            "mode": "offline-demo"}

HTML = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>XCW Session Monitor</title>
<style>
:root{color-scheme:dark;--bg:#0b0d12;--panel:#141923;--line:#252d3b;--muted:#8d9aaf;--text:#eef3fb;--accent:#9b8cff;--green:#58d6a2}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px system-ui,-apple-system,sans-serif}
main{max-width:1120px;margin:auto;padding:24px 18px 48px}.top{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:22px}
h1{font-size:21px;margin:0}.sub{color:var(--muted);margin-top:5px}.live{color:var(--green);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}
.k{color:var(--muted);font-size:12px}.v{font-size:25px;font-weight:700;margin-top:8px}.unit{font-size:12px;color:var(--muted);font-weight:500}
.section{margin:22px 0 12px;font-size:15px}.nodes{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.node{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:13px}.nodehead{display:flex;justify-content:space-between;gap:8px;font-size:12px}
.online{color:var(--green)}.bar{height:6px;background:#252d3b;border-radius:9px;margin:12px 0 8px;overflow:hidden}.fill{height:100%;background:var(--accent);width:0}
.small{font-size:11px;color:var(--muted)}.foot{margin-top:22px;color:var(--muted);font-size:11px;line-height:1.6}
@media(max-width:760px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.nodes{grid-template-columns:repeat(2,minmax(0,1fr))}main{padding:18px 12px 32px}}
</style></head><body><main>
<div class="top"><div><h1>XCW Session Monitor</h1><div class="sub">20 logical nodes · 6-minute demo sessions</div></div><div class="live">● LIVE · <span id="updated">연결 중</span></div></div>
<div class="grid">
<div class="card"><div class="k">CPU 사용률</div><div class="v" id="cpu">--<span class="unit"> %</span></div></div>
<div class="card"><div class="k">RAM 사용률</div><div class="v" id="ram">--<span class="unit"> %</span></div><div class="small" id="ramdetail"></div></div>
<div class="card"><div class="k">활성 세션</div><div class="v" id="sessions">--</div></div>
<div class="card"><div class="k">네트워크 수신 / 송신</div><div class="v" style="font-size:20px" id="network">--</div><div class="small">KB/s</div></div>
</div>
<h2 class="section">서버 노드 상태</h2><div class="nodes" id="nodes"></div>
<div class="foot">자동 갱신: 3초 · 세션 만료: 360초(6분)<br>주의: 20개는 단일 호스트 안의 논리 노드이며 물리 서버 20대가 아닙니다. CPU/RAM/네트워크는 배포 호스트 전체 기준입니다. 이 서비스는 VALORANT 또는 Riot 서버와 연결되지 않는 독립형 데모 모니터입니다.</div>
</main><script>
const $=id=>document.getElementById(id);
async function refresh(){try{
 const r=await fetch('/api/status',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const d=await r.json();
 $('cpu').innerHTML=d.cpu_percent+'<span class="unit"> %</span>';
 $('ram').innerHTML=d.ram_percent+'<span class="unit"> %</span>';
 $('ramdetail').textContent=d.ram_used_mb.toLocaleString()+' / '+d.ram_total_mb.toLocaleString()+' MB';
 $('sessions').textContent=d.sessions_active;
 $('network').textContent=d.network_recv_kbps+' / '+d.network_sent_kbps;
 $('updated').textContent=new Date(d.timestamp).toLocaleTimeString();
 $('nodes').innerHTML=d.nodes.map(n=>`<div class="node"><div class="nodehead"><b>${n.id}</b><span class="online">● ${n.status}</span></div><div style="margin-top:10px">${n.sessions} 세션 <span class="small">· 부하 ${n.load_percent}%</span></div><div class="bar"><div class="fill" style="width:${n.load_percent}%"></div></div></div>`).join('');
 }catch(e){$('updated').textContent='연결 오류';}}
refresh();setInterval(refresh,3000);
</script></body></html>"""
