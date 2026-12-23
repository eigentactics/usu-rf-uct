#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Count-only power check for a cert-test TX burst (evidence/c3-cert-01).

Reads a monitor-mode pcap stream (tcpdump -w -) on stdin and never stores a frame. Two kinds of frame
are kept, as counts and received signal levels only:

  ref    probe requests (802.11 management, subtype 4) whose transmitter address is the board's own
         --ref-mac: the board's esp_wifi active scans at esp_wifi_set_max_tx_power(40) (10 dBm);
  burst  1 Mbps frames whose 802.11 length (with FCS) lies in --burst-len-min..--burst-len-max: the
         board's esp_phy_wifi_tx test frames, sent with a distinctive PSDU length (burst_retry_flagged
         counts those with the frame-control Retry bit).

Every other frame is dropped unread past its radiotap header and frame control, so nothing about
other devices is kept. On end of input (or SIGINT/SIGTERM) it writes --json:

  {"ref": {"count", "dbm": [...]}, "burst": {"count", "dbm": [...]}, "other_frames": N,
   "bursts": [{"count", "median_dbm"}, ...], "ref_median_dbm", "burst_median_dbm",
   "burst_minus_ref_db", "limit_db", "verdict"}

Burst frames more than --burst-gap seconds apart (default 0.1 s: the workload sends a frame every
~20 ms) start a new burst, and each burst records its frame count, duration and median. A burst
is only a candidate for the board's: other 1 Mbps senders with the same length can match, so the
caller must check that a burst's count and duration fit the commanded burst (2026-12-23: a loose 1 s
gap merged 20 such frames spread over a minute into one "burst"). burst_median_dbm is the highest
burst median. verdict is "pass" when burst_median - ref_median <= --limit-db, "over" when it
is above, and "no-data" when either set is empty (no conclusion: the caller treats it as a failed
check).

    sudo tcpdump -i MON -s 128 -U -w - | python3 -B tools/cert_tx_rssi.py --ref-mac AA:BB:.. --json OUT
"""
import argparse
import json
import signal
import statistics
import struct
import sys

# radiotap fields up to dBm antenna signal (bit 5): (alignment, size)
FIELDS = {0: (8, 8), 1: (1, 1), 2: (1, 1), 3: (2, 4), 4: (1, 2), 5: (1, 1)}


def radiotap(data):
    """(header length, flags, rate in 500 kb/s, dBm signal) of one radiotap header, or None."""
    if len(data) < 8 or data[0] != 0:
        return None
    length = struct.unpack_from("<H", data, 2)[0]
    presents = []
    offset = 4
    while True:
        if offset + 4 > length:
            return None
        word = struct.unpack_from("<I", data, offset)[0]
        presents.append(word)
        offset += 4
        if not word & 0x80000000:
            break
    first = presents[0]
    flags = rate = signal_dbm = None
    for bit in range(6):
        if not first & (1 << bit):
            continue
        align, size = FIELDS[bit]
        offset = (offset + align - 1) // align * align
        if offset + size > length:
            return None
        if bit == 1:
            flags = data[offset]
        elif bit == 2:
            rate = data[offset]
        elif bit == 5:
            signal_dbm = struct.unpack_from("<b", data, offset)[0]
        offset += size
    return length, flags, rate, signal_dbm


def frames(stream):
    """(captured bytes, original length, seconds) of each pcap record."""
    header = stream.read(24)
    if len(header) < 24:
        return
    magic = struct.unpack_from("<I", header)[0]
    endian = "<" if magic in (0xA1B2C3D4, 0xA1B23C4D) else ">"
    while True:
        record = stream.read(16)
        if len(record) < 16:
            return
        sec, frac, caplen, origlen = struct.unpack(endian + "IIII", record)
        data = stream.read(caplen)
        if len(data) < caplen:
            return
        yield data, origlen, sec + frac / (1e9 if magic in (0xA1B23C4D, 0x4D3CB2A1) else 1e6)


def classify(data, origlen, ref_mac, len_min, len_max):
    parsed = radiotap(data)
    if parsed is None:
        return None, None
    rtlen, flags, rate, signal_dbm = parsed
    if signal_dbm is None or len(data) < rtlen + 16:
        return None, None
    length = origlen - rtlen + (0 if flags is not None and flags & 0x10 else 4)  # with FCS
    fc0 = data[rtlen]
    if fc0 == 0x40 and data[rtlen + 10:rtlen + 16] == ref_mac:
        return "ref", signal_dbm
    if rate == 2 and len_min <= length <= len_max:
        return ("burst-retry" if data[rtlen + 1] & 0x08 else "burst"), signal_dbm
    return None, None


def bursts(times_levels, gap=0.1):
    """[(first time, last time, [levels])] of frames no more than gap seconds apart."""
    groups = []
    for when, level in times_levels:
        if not groups or when - groups[-1][1] > gap:
            groups.append([when, when, []])
        groups[-1][1] = when
        groups[-1][2].append(level)
    return groups


def summary(kept, other, limit, burst_times=None, gap=0.1):
    groups = bursts(burst_times, gap) if burst_times else ([[0.0, 0.0, kept["burst"]]] if kept["burst"] else [])
    out = {"ref": {"count": len(kept["ref"]), "dbm": kept["ref"]},
           "burst": {"count": len(kept["burst"]), "dbm": kept["burst"]},
           "bursts": [{"count": len(g), "duration_s": round(b - a, 3), "median_dbm": statistics.median(g)}
                      for a, b, g in groups],
           "other_frames": other, "limit_db": limit}
    if kept["ref"] and kept["burst"]:
        ref, burst = statistics.median(kept["ref"]), max(statistics.median(g) for _, _, g in groups)
        out.update(ref_median_dbm=ref, burst_median_dbm=burst, burst_minus_ref_db=burst - ref,
                   verdict="pass" if burst - ref <= limit else "over")
    else:
        out["verdict"] = "no-data"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref-mac", required=True, help="the board's Wi-Fi station MAC address")
    ap.add_argument("--burst-len-min", type=int, default=1107)
    ap.add_argument("--burst-len-max", type=int, default=1111)
    ap.add_argument("--limit-db", type=float, default=1.0)
    ap.add_argument("--burst-gap", type=float, default=0.1)
    ap.add_argument("--json", required=True)
    args = ap.parse_args(argv)
    ref_mac = bytes.fromhex(args.ref_mac.replace(":", ""))
    if len(ref_mac) != 6:
        ap.error("--ref-mac: six octets")
    kept = {"ref": [], "burst": []}
    burst_times = []
    other = retries = 0

    def finish(*_):
        with open(args.json, "w") as stream:
            json.dump(dict(summary(kept, other, args.limit_db, burst_times, args.burst_gap), burst_retry_flagged=retries),
                      stream, indent=1)
            stream.write("\n")
        sys.exit(0)

    signal.signal(signal.SIGINT, finish)
    signal.signal(signal.SIGTERM, finish)
    for data, origlen, when in frames(sys.stdin.buffer):
        kind, level = classify(data, origlen, ref_mac, args.burst_len_min, args.burst_len_max)
        if kind == "burst-retry":
            retries += 1
            kind = "burst"
        if kind:
            kept[kind].append(level)
            if kind == "burst":
                burst_times.append((when, level))
        else:
            other += 1
    finish()


if __name__ == "__main__":
    main()
