# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import serial, time, re, sys, os, threading
counter, dut_path, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
T0 = time.time(); present = []; rows = []
def poll():
    while time.time() - T0 < secs:
        present.append((time.time(), os.path.exists(dut_path))); time.sleep(0.2)
threading.Thread(target=poll, daemon=True).start()
s = serial.Serial(counter, 115200, timeout=0.2); b = b""
while time.time() - T0 < secs:
    b += s.read(4096); *ls, b = b.split(b"\n")
    for l in ls:
        m = re.search(rb"dut ok_bcn=(\d+) ok_other=(\d+) fail=(\d+)", l)
        if m: rows.append((time.time(), *map(int, m.groups())))
def state_at(t):
    st = [p for (tt, p) in present if tt <= t]
    return st[-1] if st else None
agg = {True: [0, 0, 0, 0], False: [0, 0, 0, 0]}; timeline = []
for t, bcn, oth, fail in rows:
    st = state_at(t - 0.5)
    if st is None: continue
    a = agg[st]; a[0] += 1; a[1] += bcn; a[2] += oth; a[3] += fail
    timeline.append(f"{'U' if st else '-'}{bcn}")
for st, (n, b, o, f) in agg.items():
    if n: print(f"USB {'CONNECTED (enumerated)' if st else 'PADS OFF (no activity)':24s} secs={n:3d} beacons ok/s={b/n:4.1f} other ok/s={o/n:4.1f} FCS-fail/s={f/n:4.1f}")
print("timeline (U=usb up, -=pads off; digit=beacons ok that second):")
print(" ".join(timeline))
