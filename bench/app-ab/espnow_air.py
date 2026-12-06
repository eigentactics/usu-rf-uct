#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""On-air format of the ESP-NOW pair's frames, from espnow_ab.py --sniffer captures.

For every run directory with air.pcap and run.json, classifies each frame the two boards
transmit (addr2 = board MAC) and summarises the fields that would show an on-air format
difference between images: frame control flags, duration, PHY rate, frame length per phase,
retry fraction, sequence-number step, the ESP-NOW vendor element header, the CCMP header of
encrypted frames, and the ACKs the sniffer saw to each board. Groups are per transmitting image.

    python3 -B bench/app-ab/espnow_air.py RUNS_DIR [--json OUT]

No dependency beyond the standard library (a small pcap + radiotap reader).
"""
import argparse
import collections
import json
import struct
import sys
from pathlib import Path

ESP_OUI = bytes.fromhex("18fe34")
# radiotap fields in bit order: (alignment, size) for the ones before the ones we need.
RT_FIELDS = {0: (8, 8), 1: (1, 1), 2: (1, 1), 3: (2, 4), 4: (1, 2), 5: (1, 1), 6: (1, 1), 7: (2, 2), 8: (2, 2),
             9: (2, 2), 10: (1, 1), 11: (1, 1), 12: (1, 1), 13: (1, 1), 14: (2, 2), 15: (2, 2), 16: (1, 1),
             17: (1, 1), 18: (1, 1), 19: (1, 3)}


def packets(path):
    data = Path(path).read_bytes()
    if len(data) < 24:
        return
    magic = data[:4]
    endian = "<" if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
    nano = magic in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d")
    linktype = struct.unpack(endian + "I", data[20:24])[0]
    if linktype != 127:
        raise SystemExit(f"{path}: linktype {linktype}, expected radiotap (127)")
    off = 24
    while off + 16 <= len(data):
        sec, frac, incl, orig = struct.unpack(endian + "IIII", data[off:off + 16])
        off += 16
        yield sec + frac / (1e9 if nano else 1e6), data[off:off + incl], orig
        off += incl


def radiotap(pkt):
    """(header length, flags, rate in 500 kb/s or None, mcs or None)."""
    length = struct.unpack("<H", pkt[2:4])[0]
    words, i = [], 4
    while True:
        word = struct.unpack("<I", pkt[i:i + 4])[0]
        words.append(word)
        i += 4
        if not word & 0x80000000:
            break
    present = words[0]
    pos, flags, rate, mcs = i, 0, None, None
    for bit in range(20):
        if not present & (1 << bit):
            continue
        align, size = RT_FIELDS[bit]
        pos = (pos + align - 1) // align * align
        if bit == 1:
            flags = pkt[pos]
        elif bit == 2:
            rate = pkt[pos]
        elif bit == 19:
            mcs = pkt[pos + 2]
        pos += size
    return length, flags, rate, mcs


def mac(b):
    return ":".join(f"{x:02x}" for x in b)


def analyse(run_dir):
    if not (run_dir / "run.json").exists():
        return None
    run = json.loads((run_dir / "run.json").read_text())
    if not run.get("ok") or not (run_dir / "air.pcap").exists():
        return None
    boards = {run["mac_a"].lower(): ("A", run["image_a"]), run["mac_b"].lower(): ("B", run["image_b"])}
    groups = {}
    acks = collections.Counter()
    last_seq = {}
    for t, pkt, orig in packets(run_dir / "air.pcap"):
        if len(pkt) < 8:
            continue
        rlen, rflags, rate, mcs = radiotap(pkt)
        frame = pkt[rlen:]
        length = orig - rlen  # on-air length; the capture is cut at 512 bytes
        if rflags & 0x10:  # FCS at end
            if rflags & 0x40:
                continue  # bad FCS
            length -= 4
            if len(pkt) == orig:
                frame = frame[:-4]
        if len(frame) < 10:
            continue
        fc0, fc1 = frame[0], frame[1]
        ftype, sub = (fc0 >> 2) & 3, fc0 >> 4
        if ftype == 1 and sub == 13:  # ACK: addr1 only
            ra = mac(frame[4:10])
            if ra in boards:
                acks[boards[ra][0]] += 1
            continue
        if len(frame) < 24:
            continue
        ta = mac(frame[10:16])
        if ta not in boards:
            continue
        role, image = boards[ta]
        image_name = "ours" if "/ours/" in image else "retail" if "/retail/" in image else image
        dur = struct.unpack("<H", frame[2:4])[0]
        seq = struct.unpack("<H", frame[22:24])[0] >> 4
        bcast = frame[4:10] == b"\xff" * 6
        protected = bool(fc1 & 0x40)
        body = frame[24:]
        kind = f"type{ftype}/sub{sub}"
        header = None
        if ftype == 0 and sub == 13:
            if protected:
                kind = "action protected"
                header = f"ccmp keyid={body[3] >> 6} extiv={(body[3] >> 5) & 1}" if len(body) >= 8 else "short"
                pn = body[0] | body[1] << 8 | body[4] << 16 | body[5] << 24 if len(body) >= 8 else None
            elif body[:1] == b"\x7f" and body[1:4] == ESP_OUI:
                kind = "espnow"
                # category, OUI, random(4), then vendor element: 0xdd len OUI type version (+ v2 fields)
                elem = body[8:]
                header = f"elem={elem[:1].hex()} oui={elem[2:5].hex()} type={elem[5:6].hex()} ver={elem[6:7].hex()}"
            else:
                kind = f"action cat={body[:1].hex()}"
        g = groups.setdefault((role, image_name, kind, "bc" if bcast else "uni"), {
            "frames": 0, "fc_flags": collections.Counter(), "duration": collections.Counter(),
            "rate": collections.Counter(), "length": collections.Counter(), "retry": 0, "header": collections.Counter(),
            "seq_step": collections.Counter()})
        g["frames"] += 1
        g["fc_flags"][f"{fc1 & ~0x08:02x}"] += 1
        g["duration"][dur] += 1
        g["rate"][f"{rate / 2:g}M" if rate is not None else f"mcs{mcs}"] += 1
        g["length"][length] += 1
        g["retry"] += bool(fc1 & 0x08)
        if header:
            g["header"][header] += 1
        if not fc1 & 0x08:
            if ta in last_seq:
                g["seq_step"][(seq - last_seq[ta]) % 4096] += 1
            last_seq[ta] = seq
    return {"run": run_dir.name, "pair": run["pair"], "groups": groups, "acks_to": dict(acks)}


def top(counter, n=4):
    return ", ".join(f"{k}:{v}" for k, v in counter.most_common(n))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    results = [r for d in sorted(args.runs.iterdir()) if d.is_dir() and (r := analyse(d))]
    out = [f"# ESP-NOW on-air format: {args.runs}", ""]
    out.append("| run | tx | image | kind | dst | frames | retry % | fc1 flags | duration us | rate | lengths | "
               "header | seq step | ACKs to board |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in results:
        for (role, image, kind, dst), g in sorted(r["groups"].items()):
            if g["frames"] < 5:
                continue
            out.append(f"| {r['run']} | {role} | {image} | {kind} | {dst} | {g['frames']} | "
                       f"{100 * g['retry'] / g['frames']:.1f} | {top(g['fc_flags'])} | {top(g['duration'])} | "
                       f"{top(g['rate'])} | {top(g['length'])} | {top(g['header'], 2)} | {top(g['seq_step'], 3)} | "
                       f"{r['acks_to'].get(role, 0)} |")
    text = "\n".join(out) + "\n"
    print(text)
    (args.runs / "air.md").write_text(text)
    if args.json:
        args.json.write_text(json.dumps([{**r, "groups": {"|".join(k): v for k, v in r["groups"].items()}}
                                         for r in results], indent=1, default=dict) + "\n")


if __name__ == "__main__":
    main()
