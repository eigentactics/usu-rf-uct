# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import serial, time, re, sys
port, secs = sys.argv[1], float(sys.argv[2])
s = serial.Serial(port, 115200, timeout=0.3); t = time.time(); b = b""
while time.time() - t < secs: b += s.read(4096)
rows = re.findall(r"dut ok_bcn=(\d+) ok_other=(\d+) fail=(\d+) \| strong ok=(\d+) fail=(\d+) rssi\[(-?\d+)\.\.(-?\d+)\]", b.decode("latin1", "replace"))
n = len(rows); S = lambda k: sum(int(r[k]) for r in rows)
print(f"seconds={n}  beacons ok/s={S(0)/n:.1f}  other ok/s={S(1)/n:.1f}  addr-matched FCS-fail/s={S(2)/n:.1f}  "
      f"strong ok/s={S(3)/n:.1f}  strong fail/s={S(4)/n:.1f}  strong fail%={100*S(4)/max(1,S(3)+S(4)):.0f}  max rssi={max(int(r[6]) for r in rows)}")
print("per-second beacons ok:", [int(r[0]) for r in rows])
