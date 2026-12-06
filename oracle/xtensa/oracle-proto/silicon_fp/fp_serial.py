#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Host side of the FP runner (main/main.c).  Runs on the machine the board is plugged into.

Usage: fp_serial.py PORT INPUTS.bin OUTDIR
  INPUTS.bin: per family, u32 family, u32 count, then count x 16 bytes (make_inputs in fp_silicon.py).
  Resets the board through RTS, records the boot text (torture_fp digests) up to FPV-READY, then
  sends every family in batches of up to 1024 vectors.  A batch that panics the board is recorded
  with the panic text; the script waits for the reboot and goes on with the next family.
  Writes OUTDIR/boot.txt, OUTDIR/results.json (status per family) and OUTDIR/out.bin (rows of the
  families that completed, in family order).
"""
import json, struct, sys, time
from pathlib import Path
import serial

PORT, INPUTS, OUTDIR = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
OUTDIR.mkdir(parents=True, exist_ok=True)
BATCH = 1024


def families():
    data = INPUTS.read_bytes()
    at = 0
    while at < len(data):
        n, count = struct.unpack_from("<II", data, at)
        at += 8
        yield n, count, data[at:at + 16 * count]
        at += 16 * count


class Link:
    def __init__(self):
        self.s = None
        self.text = bytearray()

    def open(self, reset=False):
        deadline = time.time() + 30
        while True:
            try:
                self.s = serial.Serial(PORT, 115200, timeout=1)
                break
            except (serial.SerialException, OSError):
                if time.time() > deadline:
                    raise
                time.sleep(0.3)
        if reset:
            self.s.dtr = False; self.s.rts = True; time.sleep(0.1); self.s.rts = False

    def wait_ready(self, limit=120):
        """Read text until FPV-READY, reopening across USB re-enumeration; returns the text."""
        got = bytearray()
        deadline = time.time() + limit
        while time.time() < deadline:
            try:
                chunk = self.s.read(4096)
            except (serial.SerialException, OSError):
                time.sleep(0.5)
                self.open()
                continue
            got += chunk
            if b"FPV-READY\n" in got:
                return got.decode(errors="replace")
        raise SystemExit("board never reported FPV-READY:\n" + got.decode(errors="replace")[-2000:])

    def exact(self, n, limit):
        buf = bytearray()
        deadline = time.time() + limit
        while len(buf) < n and time.time() < deadline:
            buf += self.s.read(n - len(buf))
        return bytes(buf)


link = Link()
link.open(reset=True)
(OUTDIR / "boot.txt").write_text(link.wait_ready())
results, out = [], bytearray()
for n, count, blob in families():
    rows, status, note = bytearray(), "ok", ""
    for start in range(0, count, BATCH):
        k = min(BATCH, count - start)
        try:
            link.s.write(struct.pack("<4sII", b"FPVR", n, k) + blob[16 * start:16 * (start + k)])
            head = link.exact(12, 20)
        except (serial.SerialException, OSError) as e:
            head = b""
            note = f"serial error {e}"
        if len(head) == 12 and head[:4] == b"FPVO" and struct.unpack_from("<II", head, 4) == (n, k):
            body = link.exact(16 * k + 4, 20)
            words = struct.unpack(f"<{4 * k}I", body[:16 * k]) if len(body) == 16 * k + 4 else ()
            if len(body) != 16 * k + 4 or sum(words) & 0xFFFFFFFF != struct.unpack_from("<I", body, 16 * k)[0]:
                status, note = "error", "short or bad checksum"
                break
            rows += body[:16 * k]
            continue
        status = "fault"
        try:
            text = link.wait_ready()
        except SystemExit as e:
            text = str(e)
        note = (head.decode(errors="replace") + text)
        (OUTDIR / f"fault_{n}.txt").write_text(note)
        note = " | ".join(line for line in note.splitlines() if "Guru" in line or "EXCVADDR" in line or "Debug" in line)[:400]
        break
    results.append(dict(family=n, count=count, status=status, note=note, offset=len(out) if status == "ok" else None))
    if status == "ok":
        out += rows
    print(f"family {n}: {status} {note}", flush=True)
(OUTDIR / "out.bin").write_bytes(out)
(OUTDIR / "results.json").write_text(json.dumps(results, indent=0))
print("done:", sum(r["status"] == "ok" for r in results), "of", len(results), "families completed")
