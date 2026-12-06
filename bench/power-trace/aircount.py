#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Count one station's 802.11 traffic in a monitor-mode pcap (radiotap), without tshark or scapy.

    python3 -B bench/power-trace/aircount.py AIR.pcap --station MAC [--json OUT]

For frames the station sends (addr2 == station): data / QoS-data / null counts, the retry-bit
share, bytes on air, rates (legacy Mb/s or HT MCS from radiotap), A-MPDU count, RTS. For frames
to the station (addr1 == station): ACK, BlockAck and CTS counts, and data from the AP. Frames with
a bad FCS are counted separately and otherwise ignored. A monitor card misses some frames, so
compare shares and ratios, not absolute counts, with the board's own power_trace counters.
"""
import argparse
import json
import struct
import sys
from collections import Counter

# radiotap field: (alignment, size) for presence bits 0..22
RT_FIELDS = {0: (8, 8), 1: (1, 1), 2: (1, 1), 3: (2, 4), 4: (2, 2), 5: (1, 1), 6: (1, 1), 7: (2, 2),
             8: (2, 2), 9: (2, 2), 10: (1, 1), 11: (1, 1), 12: (1, 1), 13: (1, 1), 14: (2, 2), 15: (2, 2),
             16: (1, 1), 17: (1, 1), 18: (4, 8), 19: (1, 3), 20: (4, 8), 21: (2, 12), 22: (8, 12)}


def radiotap(packet):
    """Return (header length, flags, legacy rate in 500 kb/s units or None, mcs index or None, dBm or None,
    ampdu reference or None)."""
    version, _pad, length, present = struct.unpack_from("<BBHI", packet, 0)
    words = [present]
    offset = 8
    while words[-1] & 0x80000000:
        words.append(struct.unpack_from("<I", packet, offset)[0])
        offset += 4
    flags = rate = mcs = signal = ampdu = tsft = None
    for bit in range(23):
        if not present & (1 << bit):
            continue
        align, size = RT_FIELDS[bit]
        offset = (offset + align - 1) // align * align
        if offset + size > length:
            break
        if bit == 0:
            tsft = struct.unpack_from("<Q", packet, offset)[0]
        elif bit == 1:
            flags = packet[offset]
        elif bit == 2:
            rate = packet[offset]
        elif bit == 5:
            signal = struct.unpack_from("<b", packet, offset)[0]
        elif bit == 19:
            known, mcs_flags, index = packet[offset:offset + 3]
            if known & 0x02:
                mcs = index
        elif bit == 20:
            ampdu = struct.unpack_from("<I", packet, offset)[0]
        offset += size
    return length, flags or 0, rate, mcs, signal, ampdu, tsft


def pcap_packets(path):
    with open(path, "rb") as stream:
        header = stream.read(24)
        magic = struct.unpack_from("<I", header)[0]
        endian = "<" if magic in (0xa1b2c3d4, 0xa1b23c4d) else ">"
        linktype = struct.unpack_from(endian + "I", header, 20)[0]
        if linktype != 127:
            raise SystemExit(f"{path}: link type {linktype}, expected 127 (radiotap)")
        while True:
            record = stream.read(16)
            if len(record) < 16:
                return
            _sec, _usec, caplen, origlen = struct.unpack(endian + "IIII", record)
            yield stream.read(caplen), origlen


def mac(raw):
    return ":".join(f"{b:02x}" for b in raw)


# What a frame of (type, subtype) from one side expects back, as (type, subtype) of the response.
EXPECT = {(1, 11): {(1, 12)},                 # RTS -> CTS
          (1, 8): {(1, 9)},                   # BAR -> BlockAck
          (2, 0): {(1, 13), (1, 9)},          # data -> ACK (or BlockAck after an A-MPDU)
          (2, 8): {(1, 13), (1, 9)},          # QoS data
          (2, 4): {(1, 13)}, (2, 12): {(1, 13)},  # null, QoS null
          (0, 4): set(), (0, 0): {(1, 13)}, (0, 2): {(1, 13)}, (0, 10): {(1, 13)}, (0, 13): {(1, 13)}}


def responses(frames, sender, receiver):
    """For frames `sender` sends to `receiver` that expect a response, whether the next captured
    frame is that response addressed back to `sender`; and, for retried data, whether the previous
    attempt of the same sequence number was answered on air. Capture order is air order (one
    monitor radio); a frame the monitor missed reads as 'unanswered', so compare the two sides."""
    c = Counter()
    last = {}                              # seq -> answered (previous attempt)
    for i, (ftype, subtype, a1, a2, retry, seq) in enumerate(frames):
        if a2 != sender or a1 != receiver or (ftype, subtype) not in EXPECT or not EXPECT[(ftype, subtype)]:
            continue
        nxt = frames[i + 1] if i + 1 < len(frames) else None
        answered = nxt is not None and (nxt[0], nxt[1]) in EXPECT[(ftype, subtype)] and nxt[2] == sender
        kind = {(1, 11): "rts", (1, 8): "bar"}.get((ftype, subtype), "data" if ftype == 2 else "mgmt")
        c[f"{kind}_{'answered' if answered else 'unanswered'}"] += 1
        if ftype == 2 and seq is not None:
            if retry:
                prev = last.get(seq)
                c["retry_prev_" + ("answered" if prev else "unanswered" if prev is not None else "unseen")] += 1
            last[seq] = answered
    return dict(sorted(c.items()))


def after_unanswered(frames, timing, sender, receiver):
    """What `sender` sends next after an RTS or BAR to `receiver` that has no response on air.

    The same request again means the receiver's answer never reached the sender (it was lost, or
    never sent). Anything else means the sender went on as if answered, so the monitor most likely
    missed the answer. Counts per request kind; 'none' when the capture ends first."""
    c = Counter()
    gaps = {}
    for i, (ftype, subtype, a1, a2, _retry, _seq) in enumerate(frames):
        kind = {(1, 11): "rts", (1, 8): "bar"}.get((ftype, subtype))
        if not kind or a2 != sender or a1 != receiver:
            continue
        nxt = frames[i + 1] if i + 1 < len(frames) else None
        if nxt is not None and (nxt[0], nxt[1]) in EXPECT[(ftype, subtype)] and nxt[2] == sender:
            continue                                   # answered on air
        j = next((k for k in range(i + 1, len(frames)) if frames[k][3] == sender), None)
        if j is None:
            c[f"{kind}_then_none"] += 1
            continue
        follow = frames[j]
        label = ("same" if follow[:2] == (ftype, subtype) else
                 "data" if follow[0] == 2 else "bar" if follow[:2] == (1, 8) else
                 "rts" if follow[:2] == (1, 11) else "other")
        c[f"{kind}_then_{label}"] += 1
        if timing[i] is not None and timing[j] is not None:
            gaps.setdefault(f"{kind}_then_{label}", []).append(timing[j] - timing[i])
    result = dict(sorted(c.items()))
    result["gap_us_p50"] = {k: sorted(v)[len(v) // 2] for k, v in sorted(gaps.items())}
    return result


def count(path, station, ap=None):
    station = station.lower()
    ap = ap.lower() if ap else None
    ordered = []
    timing = []                            # radiotap TSFT per frame in `ordered` (None if absent)
    c = Counter()
    rates = Counter()
    ampdus = set()
    signals = []
    for packet, origlen in pcap_packets(path):
        try:
            rt_len, flags, rate, mcs, signal, ampdu, tsft = radiotap(packet)
        except struct.error:
            c["truncated"] += 1
            continue
        frame = packet[rt_len:]
        if len(frame) < 10:
            continue
        if flags & 0x40:
            c["bad_fcs"] += 1
            continue
        fc0, fc1 = frame[0], frame[1]
        ftype, subtype = (fc0 >> 2) & 3, fc0 >> 4
        addr1 = mac(frame[4:10])
        addr2 = mac(frame[10:16]) if len(frame) >= 16 else None
        air_len = origlen - rt_len - (4 if flags & 0x10 else 0)
        seq = (struct.unpack_from("<H", frame, 22)[0] >> 4) if ftype != 1 and len(frame) >= 24 else None
        ordered.append((ftype, subtype, addr1, addr2, bool(fc1 & 0x08), seq))
        timing.append(tsft)
        if ftype == 1:
            if addr1 == station:
                name = {13: "ack_to", 9: "blockack_to", 12: "cts_to", 8: "bar_to"}.get(subtype)
                if name:
                    c[name] += 1
            elif addr2 == station:
                name = {11: "rts_from", 8: "bar_from", 9: "blockack_from"}.get(subtype)
                if name:
                    c[name] += 1
            continue
        if addr2 == station:
            kind = "data" if ftype == 2 and subtype in (0, 8) else "null" if ftype == 2 else "mgmt"
            c[f"{kind}_from"] += 1
            c["bytes_from"] += air_len
            if fc1 & 0x08:
                c[f"{kind}_from_retry"] += 1
            label = f"MCS{mcs}" if mcs is not None else f"{rate / 2:g}M" if rate else "?"
            rates[label] += 1
            if ampdu is not None:
                ampdus.add(ampdu)
                c["mpdu_in_ampdu_from"] += 1
            if signal is not None:
                signals.append(signal)
        elif addr1 == station:
            kind = "data" if ftype == 2 and subtype in (0, 8) else "null" if ftype == 2 else "mgmt"
            c[f"{kind}_to"] += 1
            if fc1 & 0x08:
                c[f"{kind}_to_retry"] += 1
    result = dict(sorted(c.items()))
    if ap:
        result["station_to_ap"] = responses(ordered, station, ap)
        result["ap_to_station"] = responses(ordered, ap, station)
        result["station_unanswered_next"] = after_unanswered(ordered, timing, station, ap)
        result["ack_to_ap"] = sum(1 for f in ordered if f[:2] == (1, 13) and f[2] == ap)
        # TSFT difference between a station request and the response that follows it, by request
        # type (us). Whether TSFT marks the start or the end of a frame depends on the driver, so
        # compare the distributions between rigs rather than reading absolute SIFS from them.
        gaps = {}
        for i in range(len(ordered) - 1):
            req, rsp = ordered[i], ordered[i + 1]
            if (req[3] == station and req[2] == ap and (req[0], req[1]) in EXPECT
                    and (rsp[0], rsp[1]) in EXPECT[(req[0], req[1])] and rsp[2] == station
                    and timing[i] is not None and timing[i + 1] is not None):
                kind = {(1, 11): "rts", (1, 8): "bar"}.get((req[0], req[1]), "data")
                gaps.setdefault(kind, []).append(timing[i + 1] - timing[i])
        result["response_tsft_gap_us"] = {
            k: {"n": len(v), "p10": sorted(v)[len(v) // 10], "p50": sorted(v)[len(v) // 2],
                "p90": sorted(v)[len(v) * 9 // 10]} for k, v in gaps.items()}
    result["ampdus_from"] = len(ampdus)
    result["rates_from"] = dict(rates.most_common())
    if signals:
        signals.sort()
        result["signal_from_median"] = signals[len(signals) // 2]
    sent = c["data_from"] + c["null_from"] + c["mgmt_from"]
    if sent:
        result["retry_from_pct"] = round(100 * (c["data_from_retry"] + c["null_from_retry"] + c["mgmt_from_retry"]) / sent, 1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pcap")
    parser.add_argument("--station", required=True)
    parser.add_argument("--ap", help="the AP's BSSID: also match requests and responses on air (capture must "
                                     "include frames to the AP, e.g. tcpdump 'wlan addr1 AP')")
    parser.add_argument("--json")
    args = parser.parse_args()
    result = count(args.pcap, args.station, args.ap)
    print(json.dumps(result))
    if args.json:
        with open(args.json, "w") as stream:
            json.dump(result, stream, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
