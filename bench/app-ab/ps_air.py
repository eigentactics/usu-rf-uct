#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Power-save view of run_ab.py --idle-cycles runs: the AP's TIM against the board's wake frames.

For each run directory (with air.pcap from --sniffer, ap-ps.jsonl from --ap-sample-s, and
run.json's idle probes) this reports:
- the AP's beacons: count, DTIM period, and how many set the board's AID bit in the TIM;
- the board's frames: PS-Poll, null/QoS-null (with the PM bit), data, and their PM bits;
- per idle probe: how long the probe took, the beacons with the board's bit set inside it, the
  delay from the first such beacon to the board's next frame, frames the AP sent to the board,
  and the AP's own view (mac80211 PS_STA and its buffered-frame count, where the driver keeps it).

The board's MAC and AID come from serial.log (`APP connected` / the AID line) or the AP sampler;
pass --aid to override. Standard library only (pcap with radiotap, linktype 127).

    python3 -B bench/app-ab/ps_air.py RUNS_DIR [--json OUT]
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path

# Radiotap fields before Flags: TSFT (bit 0, 8 bytes, 8-aligned). Flags is bit 1.
RT_BAD_FCS = 0x40


def pcap_frames(path):
    data = path.read_bytes()
    if len(data) < 24:
        return
    magic = struct.unpack("<I", data[:4])[0]
    endian, nano = {0xA1B2C3D4: ("<", False), 0xA1B23C4D: ("<", True),
                    0xD4C3B2A1: (">", False), 0x4D3CB2A1: (">", True)}[magic]
    linktype = struct.unpack(endian + "I", data[20:24])[0]
    if linktype != 127:
        raise SystemExit(f"{path}: linktype {linktype}, expected radiotap (127)")
    offset = 24
    while offset + 16 <= len(data):
        sec, frac, incl, _ = struct.unpack(endian + "IIII", data[offset:offset + 16])
        offset += 16
        yield sec + frac / (1e9 if nano else 1e6), data[offset:offset + incl]
        offset += incl


def radiotap(frame):
    """(header length, bad FCS) of a radiotap header."""
    length = struct.unpack("<H", frame[2:4])[0]
    present = struct.unpack("<I", frame[4:8])[0]
    pos, word = 8, present
    while word & 0x80000000:
        word = struct.unpack("<I", frame[pos:pos + 4])[0]
        pos += 4
    flags = 0
    if present & 1:
        pos = (pos + 7) & ~7
        pos += 8
    if present & 2:
        flags = frame[pos]
    return length, bool(flags & RT_BAD_FCS)


def mac(raw):
    return ":".join(f"{b:02x}" for b in raw)


def parse(frame):
    """A dict for the 802.11 frame, or None."""
    try:
        length, bad = radiotap(frame)
    except (struct.error, IndexError):
        return None
    if bad:
        return None
    w = frame[length:]
    if len(w) < 10:
        return None
    fc = w[0] | w[1] << 8
    ftype, subtype, flags = (fc >> 2) & 3, (fc >> 4) & 15, w[1]
    item = {"type": ftype, "subtype": subtype, "pm": bool(flags & 0x10), "retry": bool(flags & 0x08),
            "a1": mac(w[4:10])}
    if len(w) >= 16:
        item["a2"] = mac(w[10:16])
    if ftype == 1 and subtype == 10 and len(w) >= 16:      # PS-Poll: duration field is the AID
        item["kind"] = "pspoll"
        item["aid"] = (w[2] | w[3] << 8) & 0x3FFF
    elif ftype == 1:
        item["kind"] = "ctrl"
    elif ftype == 0 and subtype == 8 and len(w) >= 36:      # beacon
        item["kind"] = "beacon"
        pos = 36
        while pos + 2 <= len(w):
            eid, elen = w[pos], w[pos + 1]
            body = w[pos + 2:pos + 2 + elen]
            if eid == 5 and len(body) >= 3:
                item["dtim_count"], item["dtim_period"] = body[0], body[1]
                control = body[2]
                item["multicast"] = bool(control & 1)
                item["tim_offset"] = control & 0xFE          # N1: the bitmap offset field (bits 1-7) times 2
                item["tim_bitmap"] = bytes(body[3:])
                break
            pos += 2 + elen
    elif ftype == 0:
        item["kind"] = "mgmt"
    elif ftype == 2:
        item["kind"] = {4: "null", 12: "qosnull"}.get(subtype, "data")
    return item


def aid_set(beacon, aid):
    if "tim_bitmap" not in beacon:
        return False
    octet = aid // 8 - beacon["tim_offset"]
    if octet < 0 or octet >= len(beacon["tim_bitmap"]):
        return False
    return bool(beacon["tim_bitmap"][octet] & (1 << (aid % 8)))


def board_identity(run_dir):
    serial = (run_dir / "serial.log").read_text(errors="replace") if (run_dir / "serial.log").exists() else ""
    aid = re.search(r"\baid[ =:]+(\d+)", serial)
    station = None
    dump = run_dir / "station-dump.txt"
    if dump.exists():
        found = re.search(r"^Station (\S+)", dump.read_text(), re.M)
        station = found[1].lower() if found else None
    return station, int(aid[1]) if aid else None


def analyse(run_dir, bssid, aid_override=None):
    record = json.loads((run_dir / "run.json").read_text())
    station, aid = board_identity(run_dir)
    aid = aid_override or aid or 1
    frames = []
    if (run_dir / "air.pcap").exists():
        for t, raw in pcap_frames(run_dir / "air.pcap"):
            item = parse(raw)
            if item:
                item["t"] = t
                frames.append(item)
    beacons = [f for f in frames if f.get("kind") == "beacon" and f.get("a2") == bssid]
    board = [f for f in frames if station and f.get("a2") == station and f.get("kind") != "beacon"]
    to_board = [f for f in frames if station and f.get("a1") == station and f.get("a2") == bssid
                and f.get("kind") in ("data", "qosnull", "null", "mgmt")]
    samples = []
    if (run_dir / "ap-ps.jsonl").exists():
        samples = [json.loads(l) for l in (run_dir / "ap-ps.jsonl").read_text().splitlines() if l.strip()]
    kinds = {}
    for f in board:
        key = f["kind"] + ("+pm" if f["pm"] else "")
        kinds[key] = kinds.get(key, 0) + 1
    span = (frames[-1]["t"] - frames[0]["t"]) if frames else 0
    summary = {
        "run": run_dir.name, "image": record.get("image"), "station": station, "aid": aid,
        "air_frames": len(frames), "air_seconds": round(span, 1),
        "beacons": len(beacons), "beacons_per_s": round(len(beacons) / span, 2) if span else None,
        "dtim_period": beacons[0].get("dtim_period") if beacons else None,
        "beacons_aid_set": sum(aid_set(b, aid) for b in beacons),
        "beacons_any_unicast_bit": sum(any(b.get("tim_bitmap", b"")) for b in beacons),
        "beacons_multicast_bit": sum(bool(b.get("multicast")) for b in beacons),
        "board_frames": kinds, "ap_to_board_frames": len(to_board),
        "ap_ps_sta_samples": sum(1 for s in samples if s.get("ps_sta")), "ap_samples": len(samples),
        "ap_ps_buf_max": max((s.get("ps_buf") or 0 for s in samples), default=None),
        "probes": [],
    }
    for probe in record.get("idle_probes", []):
        start = probe.get("wall_start")
        if start is None:
            continue
        end = start + probe["seconds"]
        window_beacons = [b for b in beacons if start <= b["t"] <= end + 0.2]
        set_beacons = [b for b in window_beacons if aid_set(b, aid)]
        first_set = set_beacons[0]["t"] if set_beacons else None
        reply = None
        if first_set is not None:
            after = [f for f in board if f["t"] > first_set]
            if after:
                reply = {"kind": after[0]["kind"], "pm": after[0]["pm"], "delay_s": round(after[0]["t"] - first_set, 3)}
        board_in = [f for f in board if start <= f["t"] <= end + 0.2]
        idle_board = [f for f in board if start - 20 <= f["t"] < start]
        win_samples = [s for s in samples if start <= s["wall"] <= end + 1]
        summary["probes"].append({
            "cycle": probe["cycle"], "ok": probe["ok"], "seconds": probe["seconds"],
            "beacons": len(window_beacons), "beacons_aid_set": len(set_beacons),
            "first_aid_set_s": round(first_set - start, 3) if first_set else None,
            "board_reply_to_tim": reply,
            "board_frames": len(board_in),
            "board_pspolls": sum(f["kind"] == "pspoll" for f in board_in),
            "board_frames_idle_before": len(idle_board),
            "ap_to_board": sum(1 for f in to_board if start <= f["t"] <= end + 0.2),
            "ap_ps_sta": (sum(1 for s in win_samples if s.get("ps_sta")), len(win_samples)),
            "ap_ps_buf_max": max((s.get("ps_buf") or 0 for s in win_samples), default=None),
        })
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("runs", type=Path, help="a run_ab.py --output directory")
    parser.add_argument("--bssid", help="the rig AP's BSSID (default: from summary.json argv)")
    parser.add_argument("--aid", type=int)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--table", action="store_true", help="also print a per-image markdown table")
    args = parser.parse_args()
    bssid = args.bssid
    if not bssid:
        argv = json.loads((args.runs / "summary.json").read_text())["argv"]
        bssid = argv[argv.index("--bssid") + 1]
    bssid = bssid.lower()
    results = [analyse(d, bssid, args.aid) for d in sorted(args.runs.iterdir())
               if d.is_dir() and (d / "run.json").exists()]
    for r in results:
        print(f"== {r['run']} ({r['image']}) station {r['station']} aid {r['aid']}: {r['beacons']} beacons "
              f"({r['beacons_per_s']}/s, DTIM {r['dtim_period']}), {r['beacons_aid_set']} with the AID bit "
              f"({r['beacons_any_unicast_bit']} with any unicast bit, {r['beacons_multicast_bit']} multicast); "
              f"board {r['board_frames']}; AP->board {r['ap_to_board_frames']}; "
              f"AP PS_STA {r['ap_ps_sta_samples']}/{r['ap_samples']} samples, max buffered {r['ap_ps_buf_max']}")
        for p in r["probes"]:
            print(f"   cycle {p['cycle']}: {'ok' if p['ok'] else 'LOST'} {p['seconds']:6.2f} s | beacons {p['beacons']:4d}, "
                  f"AID set {p['beacons_aid_set']:4d} (first +{p['first_aid_set_s']}) | reply {p['board_reply_to_tim']} | "
                  f"board frames {p['board_frames']} (PS-Poll {p['board_pspolls']}, idle-before {p['board_frames_idle_before']}) | "
                  f"AP->board {p['ap_to_board']} | AP PS_STA {p['ap_ps_sta'][0]}/{p['ap_ps_sta'][1]} buf {p['ap_ps_buf_max']}")
    if args.table:
        print("\n| image | runs | probes | median s | max s | over 10 s | lost (over 90 s) | beacons sniffed "
              "| with the board's AID bit | board replies to the bit (median ms) | AP PS_STA samples |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        images = []
        for r in results:
            if r["image"] not in images:
                images.append(r["image"])
        for image in images:
            runs = [r for r in results if r["image"] == image]
            probes = [p for r in runs for p in r["probes"]]
            seconds = sorted(p["seconds"] for p in probes)
            replies = sorted(p["board_reply_to_tim"]["delay_s"] * 1000 for p in probes if p["board_reply_to_tim"])
            median = lambda v: v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
            print(f"| {image} | {len(runs)} | {len(probes)} | {median(seconds):.2f} | {max(seconds):.2f} "
                  f"| {sum(x > 10 for x in seconds)} | {sum(not p['ok'] for p in probes)} "
                  f"| {sum(r['beacons'] for r in runs)} | {sum(r['beacons_aid_set'] for r in runs)} "
                  f"| {f'{median(replies):.0f} ({len(replies)} probes)' if replies else '-'} "
                  f"| {sum(r['ap_ps_sta_samples'] for r in runs)} / {sum(r['ap_samples'] for r in runs)} |")
    if args.json:
        args.json.write_text(json.dumps(results, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
