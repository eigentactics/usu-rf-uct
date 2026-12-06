# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import serial, time, sys, threading, re
adv, orig, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
ev = []; L = threading.Lock(); T0 = time.time()
def g(p, tag):
    s = serial.Serial(p, 115200, timeout=0.2); b = b""
    while time.time() - T0 < secs:
        b += s.read(4096); *ls, b = b.split(b"\n")
        for l in ls:
            l = l.decode("latin1", "replace").strip()
            if l.startswith(("TXPOW", "FCS")):
                with L: ev.append((time.time() - T0, tag, l))
th = [threading.Thread(target=g, args=(adv, "A")), threading.Thread(target=g, args=(orig, "C"))]
[t.start() for t in th]; [t.join() for t in th]
ev.sort(); level = None; agg = {}
for t, tag, l in ev:
    if tag == "A":
        m = re.search(r"\(([-0-9.]+) dBm", l)
        if m: level = m.group(1)
        continue
    m = re.search(r"dut ok_bcn=(\d+) ok_other=(\d+) fail=(\d+) \| strong ok=(\d+) fail=(\d+) rssi\[(-?\d+)\.\.(-?\d+)\]", l)
    if not m or level is None: continue
    bcn, oth, df, so, sf, lo, hi = map(int, m.groups())
    a = agg.setdefault(level, [0, 0, 0, 0, []]); a[0] += 1; a[1] += bcn; a[2] += so; a[3] += sf
    if so + sf: a[4].append(hi)
print("TX dBm  secs  dut-beacons-ok/s  strong-ok/s  strong-FCSfail/s  fail%  max-rssi")
for lv, (n, b, so, sf, his) in agg.items():
    print(f"{lv:>6} {n:5d} {b/n:17.1f} {so/n:12.1f} {sf/n:17.1f} {100*sf/max(1,so+sf):6.0f} {max(his) if his else '-':>9}")
