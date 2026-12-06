#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Live C3 TX/RX probe dashboard (stdlib only).

Reads two ESP32-C3 boards over USB serial and serves a live page:
  * the device under test (busy-count firmware): "CCA ... c1/win=0.4321" lines,
    its own view of how busy channel 6 is;
  * a counter board (promiscuous beacon counter): "SEC ..." and "BSS mac b= p= rssi=" lines,
    how many beacons the DUT (and the neighbours, as a reference) actually get on air.

  python3 c3probe.py [--dut-bssid 02:00:00:00:00:0e] [--port 8765]
then open http://localhost:8765
"""
import argparse, glob, json, os, re, threading, time, tty
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = {"busy": deque(maxlen=600), "dut": deque(maxlen=600), "refs": {}, "ports": {}, "log": deque(maxlen=12), "where": ""}
LOG = os.path.expanduser("~/c3probe/log.csv")
LOCK = threading.Lock()


def note(msg):
    with LOCK:
        STATE["log"].append(time.strftime("%H:%M:%S ") + msg)


def reader(path, dut):
    """Read one serial port forever; classify it by what it prints."""
    while True:
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOCTTY)
            try:
                tty.setraw(fd)
            except Exception:
                pass
            buf = b""
            block = []
            note(f"opened {os.path.basename(path)}")
            while True:
                data = os.read(fd, 4096)
                if not data:
                    time.sleep(0.05)
                    continue
                buf += data
                *lines, buf = buf.split(b"\n")
                for raw in lines:
                    line = raw.decode("latin1", "replace").strip()
                    now = time.time()
                    m = re.search(r"c1/win=([0-9.]+)", line) or re.search(r"busy=(\d+)%", line)
                    if line.startswith("CCA") and m:
                        v = float(m.group(1))
                        pct = v * 100 if v <= 1.0 and "c1/win" in line else v
                        with LOCK:
                            STATE["busy"].append((now, pct))
                            STATE["ports"][path] = "device under test (busy counter)"
                        continue
                    if line.startswith("SEC"):
                        # a second's block ended: publish it
                        seen = {mac: (b, r) for mac, b, r in block}
                        with LOCK:
                            STATE["ports"][path] = "beacon counter"
                            STATE["dut"].append((now, seen.get(dut, (0, None))[0], seen.get(dut, (0, None))[1]))
                            for mac, (b, r) in seen.items():
                                if mac == dut:
                                    continue
                                d = STATE["refs"].setdefault(mac, deque(maxlen=600))
                                d.append((now, b, r))
                        block = []
                        continue
                    b = re.match(r"BSS (\S+) b=(\d+) p=(\d+) rssi=(-?\d+)", line)
                    if b:
                        block.append((b.group(1).lower(), int(b.group(2)), int(b.group(4))))
        except Exception as exc:
            note(f"{os.path.basename(path)}: {exc.__class__.__name__}; retrying")
            time.sleep(2)


def logger():
    new = not os.path.exists(LOG)
    with open(LOG, "a") as f:
        if new:
            f.write("time,location,busy_pct,dut_beacons_per_s,dut_rssi,ref_mac,ref_beacons_per_s,ref_rssi\n")
        while True:
            time.sleep(1)
            s = snapshot(window=1.5)
            ref = s["refs"][0] if s["refs"] else {}
            with LOCK:
                where = STATE["where"]
            row = [time.strftime("%Y-%m-%dT%H:%M:%S"), where.replace(",", ";"), s["busy"], s["dut_rate"], s["dut_rssi"],
                   ref.get("mac"), ref.get("rate") and round(ref["rate"], 1), ref.get("rssi")]
            f.write(",".join("" if v is None else str(v) for v in row) + "\n")
            f.flush()


def snapshot(window=5):
    now = time.time()
    with LOCK:
        def recent(seq, k=1):
            return [x[k] for x in seq if now - x[0] <= window]
        busy = recent(STATE["busy"])
        dut = recent(STATE["dut"])
        dut_rssi = [x[2] for x in STATE["dut"] if now - x[0] <= window and x[2] is not None]
        refs = []
        for mac, seq in STATE["refs"].items():
            vals = recent(seq)
            rs = [x[2] for x in seq if now - x[0] <= window]
            if vals and sum(vals) > 0:
                refs.append({"mac": mac, "rate": sum(vals) / max(1, len(dut) or len(vals)), "rssi": round(sum(rs) / len(rs))})
        refs.sort(key=lambda r: -r["rate"])
        hist = {
            "busy": [(round(t - now, 1), round(v, 1)) for t, v in STATE["busy"] if now - t <= 180],
            "dut": [(round(t - now, 1), b) for t, b, _ in STATE["dut"] if now - t <= 180],
        }
        top = refs[0]["mac"] if refs else None
        if top:
            hist["ref"] = [(round(t - now, 1), b) for t, b, _ in STATE["refs"][top] if now - t <= 180]
        return {
            "busy": round(sum(busy) / len(busy), 1) if busy else None,
            "dut_rate": round(sum(dut) / len(dut), 1) if dut else None,
            "dut_rssi": round(sum(dut_rssi) / len(dut_rssi)) if dut_rssi else None,
            "refs": refs[:4], "hist": hist, "where": STATE["where"], "ports": dict(STATE["ports"]), "log": list(STATE["log"]),
        }


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>C3 probe</title><style>
:root{--bg:#111;--fg:#eee;--dim:#888;--good:#3ddc84;--warn:#ffb020;--bad:#ff4d4d;--card:#1c1c1c}
body{margin:0;background:var(--bg);color:var(--fg);font:16px -apple-system,system-ui,sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:18px}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.tile{background:var(--card);border-radius:14px;padding:16px 18px}
.label{color:var(--dim);font-size:14px;text-transform:uppercase;letter-spacing:.06em}
.big{font-size:84px;font-weight:700;line-height:1.05;font-variant-numeric:tabular-nums}
.sub{color:var(--dim);font-size:15px;min-height:1.3em}
canvas{width:100%;height:260px;background:var(--card);border-radius:14px;margin-top:14px}
.verdict{font-size:26px;font-weight:600;margin:14px 0 4px}
.small{color:var(--dim);font-size:13px;white-space:pre-wrap;margin-top:10px}
</style></head><body><div class="wrap">
<div style="display:flex;gap:10px;align-items:center"><div class="verdict" id="verdict" style="flex:1">waiting for boards…</div><input id="where" placeholder="where are you? (Enter)" style="font-size:18px;padding:8px 10px;border-radius:8px;border:1px solid #444;background:#1c1c1c;color:#eee;width:280px"></div><div class="sub" id="wherenow"></div>
<div class="tiles">
 <div class="tile"><div class="label">DUT thinks channel is busy</div><div class="big" id="busy">–</div><div class="sub">% of time (lower is better)</div></div>
 <div class="tile"><div class="label">DUT beacons on air</div><div class="big" id="dut">–</div><div class="sub" id="dutsub">per second (nominal 9.8)</div></div>
 <div class="tile"><div class="label">Reference AP (counter health)</div><div class="big" id="ref">–</div><div class="sub" id="refsub">per second</div></div>
</div>
<canvas id="c" width="2200" height="520"></canvas>
<div class="small" id="info"></div></div>
<script>
const col=(v,good,bad,lowGood)=>v==null?'var(--dim)':(lowGood?(v<=good?'var(--good)':v>=bad?'var(--bad)':'var(--warn)'):(v>=good?'var(--good)':v<=bad?'var(--bad)':'var(--warn)'));
function draw(h){const c=document.getElementById('c'),x=c.getContext('2d'),W=c.width,H=c.height;x.clearRect(0,0,W,H);
 const px=t=>W*(1+t/180), py=(v,max)=>H-20-(H-40)*Math.min(v,max)/max;
 x.strokeStyle='#333';x.lineWidth=2;for(let i=0;i<=4;i++){x.beginPath();x.moveTo(0,20+(H-40)*i/4);x.lineTo(W,20+(H-40)*i/4);x.stroke();}
 const line=(pts,max,color)=>{if(!pts||!pts.length)return;x.strokeStyle=color;x.lineWidth=5;x.beginPath();pts.forEach(([t,v],i)=>{const X=px(t),Y=py(v,max);i?x.lineTo(X,Y):x.moveTo(X,Y)});x.stroke();};
 line(h.busy,100,'#ffb020'); line(h.dut,12,'#3ddc84'); line(h.ref,12,'#5aa9ff');
 x.fillStyle='#aaa';x.font='26px system-ui';x.fillText('last 3 min — orange: busy % (0–100)   green: DUT beacons/s (0–12)   blue: reference AP beacons/s',20,40);}
document.getElementById('where').addEventListener('keydown',e=>{if(e.key==='Enter'){fetch('/where?label='+encodeURIComponent(e.target.value));e.target.blur();}});
async function tick(){try{const s=await (await fetch('/state')).json();
 const b=document.getElementById('busy'),d=document.getElementById('dut'),r=document.getElementById('ref');
 b.textContent=s.busy==null?'–':Math.round(s.busy);b.style.color=col(s.busy,15,40,true);
 d.textContent=s.dut_rate==null?'–':s.dut_rate.toFixed(1);d.style.color=col(s.dut_rate,6,2,false);
 document.getElementById('dutsub').textContent='per second (nominal 9.8)'+(s.dut_rssi!=null?'  ·  '+s.dut_rssi+' dBm':'');
 const ref=s.refs[0];r.textContent=ref?ref.rate.toFixed(1):'–';r.style.color=col(ref&&ref.rate,4,1.5,false);
 document.getElementById('refsub').textContent=ref?('per second · '+ref.mac+' · '+ref.rssi+' dBm'):'per second';
 let v='waiting for boards…';
 if(s.dut_rate!=null&&ref){ if(ref.rate<1.5) v='⚠ counter is hearing little — numbers unreliable here';
   else if(s.dut_rate>=6) v='✅ DUT beaconing normally'; else if(s.dut_rate>=2) v='🟡 DUT beaconing partially'; else v='❌ DUT beacons suppressed'; }
 else if(s.busy!=null) v='DUT connected; waiting for counter board…';
 document.getElementById('verdict').textContent=v; draw(s.hist); document.getElementById('wherenow').textContent=s.where?('logging at: '+s.where+'  →  ~/c3probe/log.csv'):'logging to ~/c3probe/log.csv (set a location label above)';
 document.getElementById('info').textContent=Object.entries(s.ports).map(([p,k])=>p+': '+k).join('\n')+'\n'+s.log.join('\n');
}catch(e){document.getElementById('verdict').textContent='dashboard disconnected';} setTimeout(tick,1000);} tick();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/where"):
            from urllib.parse import urlparse, parse_qs
            label = parse_qs(urlparse(self.path).query).get("label", [""])[0][:60]
            with LOCK:
                STATE["where"] = label
            note(f"location: {label}")
        body, kind = (json.dumps(snapshot()).encode(), "application/json") if self.path.startswith("/state") \
            else (PAGE.encode(), "text/html; charset=utf-8")
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dut-bssid", default="02:00:00:00:00:0e")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    started = set()

    def watch():
        while True:
            for path in sorted(glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/ttyACM*")):
                if path not in started:
                    started.add(path)
                    threading.Thread(target=reader, args=(path, args.dut_bssid.lower()), daemon=True).start()
            time.sleep(2)
    threading.Thread(target=watch, daemon=True).start()
    threading.Thread(target=logger, daemon=True).start()
    print(f"C3 probe dashboard: open http://localhost:{args.port}")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
