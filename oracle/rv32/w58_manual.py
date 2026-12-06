#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand-written wave58 fixture cases, emitted in w58_fuzz.py's output format.

    python3 -B oracle/rv32/w58_manual.py local/w58manual
"""
import json
import sys
from pathlib import Path
from struct import pack

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wave58_callbacks as w58  # noqa: E402

ARENA = 0x400000
BUF = [ARENA + 0x2800 + i * 0x180 for i in range(6)]
LAYOUT_OFF = {"tcp": 4652, "udp": 4656, "icmp": 4664}


def w(addr, data):
    return [addr, data.hex()]


def remove_all(kind, close):
    # The session list head names two sessions; each Close() unlinks the head as the
    # real Close() does (the stub's effect), so the loop sees non-empty then empty.
    head = ARENA + LAYOUT_OFF[kind]
    return [{"seed": 0, "args": [], "writes": [w(head, pack("<I", BUF[0]))], "high": [],
             "script": {close: [[0, head, pack("<I", BUF[1]).hex()], [0, head, pack("<I", 0).hex()]]}}]


def pbuf(addr, payload, length, tot=None, nxt=0):
    """lwIP struct pbuf: next, payload, tot_len, len (ESP-IDF lwIP layout)."""
    return w(addr, pack("<IIHH", nxt, payload, length if tot is None else tot, length))


def ip6_packet(dst_first=b"\xff\x02", hop=2, body=b""):
    hdr = bytearray(40)
    hdr[0] = 0x60
    hdr[6] = 58
    hdr[7] = hop
    hdr[8:24] = bytes(range(0x20, 0x30))          # source
    hdr[24:26] = dst_first
    hdr[39] = 0x16
    return bytes(hdr) + body


def hook_ip6_input():
    pb, pkt, netif = BUF[0], BUF[1], BUF[2]
    cases = []

    def add(packet, length, tot=None, script=None, netif_arg=netif):
        cases.append({"seed": 0, "args": [pb, netif_arg], "writes": [pbuf(pb, pkt, length, tot), w(pkt, packet)],
                      "high": [], "script": script or {}})

    def mld(icmp, ret_add=0, nh=58, skip=None):
        packet = ip6_packet(body=icmp)
        sk = pkt + 40 if skip is None else skip
        return packet, {"esp_openthread_get_lwip_backbone_netif": [netif],
                        "skip_ipv6_header_and_extensions": [[sk, 2, bytes([nh]).hex()]],
                        "esp_openthread_multicast_listener_add": [ret_add],
                        "esp_openthread_multicast_listener_remove": [ret_add]}
    add(ip6_packet(), 48, tot=50)                       # len != tot_len
    add(ip6_packet(), 39)                               # shorter than an IPv6 header
    add(ip6_packet(dst_first=b"\xfe\x80"), 48)          # unicast destination
    for first, hop in ((b"\xff\x01", 5), (b"\xff\x02", 1), (b"\xff\x05", 3)):
        add(ip6_packet(dst_first=first, hop=hop), 48, script={"esp_openthread_get_lwip_backbone_netif": [netif ^ 4]})
    add(*mld(b"")[:1], 48, script={**mld(b"")[1], "skip_ipv6_header_and_extensions": [[0, 2, "3a"]]})
    pkt_b, sc = mld(bytes(8), nh=17)
    add(pkt_b, 48, script=sc)
    for icmp_type, size, ret in ((131, 4, 0), (131, 16, 0), (131, 24, 0), (131, 24, 1), (132, 24, 0), (132, 24, 5),
                                 (143, 28, 0), (130, 20, 0), (130, 28, 0), (128, 28, 0), (129, 8, 0)):
        body = bytes([icmp_type]) + bytes(7) + bytes(range(0x40, 0x40 + size - 8)) if size >= 8 else bytes([icmp_type]) + bytes(size - 1)
        pkt_b, sc = mld(body, ret_add=ret)
        add(pkt_b, 40 + size, script=sc)
    return cases


def skip_ext():
    pkt, out = BUF[1], BUF[3]
    cases = []
    # (next header in the IPv6 header, extension chain [(type, hdr_ext_len)], packet length)
    chains = [(6, [], 40), (17, [], 60), (58, [], 48), (0, [], 40), (0, [], 47),
              (0, [(58, 0)], 48), (0, [(43, 1), (17, 0)], 80), (60, [(44, 0), (6, 2)], 100),
              (0, [(58, 3)], 60), (0, [(0, 0), (0, 0)], 56), (0, [(59, 0)], 48)]
    for first, chain, length in chains:
        pk = bytearray(ip6_packet()[:40] + bytes(80))
        pk[6] = first
        cur = 40
        for nh, ext in chain:
            pk[cur], pk[cur + 1] = nh, ext
            cur += (ext + 1) * 8
        cases.append({"seed": 0, "args": [pkt, length, out], "writes": [w(pkt, bytes(pk)), w(out, b"\xee")],
                      "high": [], "script": {}})
    cases.append({"seed": 0, "args": [pkt, 39, out], "writes": [], "high": [], "script": {}})
    return cases


def resolver(kind):
    """class Resolver { Transaction *mTransactions; uint32_t mCount; }; Transaction { query; fd }."""
    res, tx, ctx = BUF[0], BUF[1], BUF[2]
    q = [BUF[3], BUF[3] + 0x20, BUF[3] + 0x40, BUF[3] + 0x60]
    tables = [
        [(0, 0xffffffff), (q[0], 3), (q[1], 0xffffffff), (q[2], 40)],
        [(q[0], 70), (0, 5), (q[3], 33), (q[1], 0x80000005)],
        [(q[2], 63), (q[2], 0), (q[0], 31), (q[1], 32)],
    ]
    cases = []
    for t, table in enumerate(tables):
        for count in (0, 1, 4):
            for fds in ((0, 0), (1 << 3 | 1 << 31, 1 << 8), (0xffffffff, 0xffffffff)):
                arr = b"".join(pack("<II", a, b) for a, b in table)
                context = pack("<IIIIIIi", fds[0], fds[1], 0, 0, fds[1], fds[0], (-1, 2, 50)[t])
                args = {"deinit": [res], "fdset": [res, ctx], "process": [res, ctx],
                        "close": [res, (q[0], q[1], q[2], q[3])[(t + count) % 4]]}[kind]
                cases.append({"seed": 0, "args": args, "high": [],
                              "writes": [w(res, pack("<II", tx, count)), w(tx, arr), w(ctx, context)],
                              "script": {}})
    return cases


def raw_recv(kind):
    """nat64 raw_pcb receive callbacks: (arg, pcb, struct pbuf *p, const ip_addr_t *src)."""
    pb, pkt, src, sess, heap = BUF[0], BUF[1], BUF[2], BUF[4], BUF[5]
    minimum = {"tcp": 40, "icmp": 28}[kind]
    find = {"tcp": "_ZN3idf10TcpSession11FindSessionERK8ip4_addrtt",
            "icmp": "_ZN3idf11IcmpSession11FindSessionERK8ip4_addrt"}[kind]
    fwd = {"tcp": "_ZN3idf10TcpSession9ForwardV4EPht", "icmp": "_ZN3idf11IcmpSession10Forward2V6EPht"}[kind]
    packet = bytes([0x45, 0, 0, 60]) + bytes(8) + bytes([192, 168, 1, 7, 10, 0, 0, 2]) + bytes([0x12, 0x34, 0x01, 0xbb, 0xab, 0xcd]) + bytes(range(40))
    cases = []
    for length, tot, nxt, found, fret in ((60, 62, 0, 1, 0), (minimum - 1, None, 0, 1, 0), (minimum, None, 0, 0, 0),
                                          (minimum, None, 0, 1, 0), (60, None, 0, 1, 7), (60, None, BUF[3], 1, 0),
                                          (60, None, BUF[3], 0, 0)):
        script = {find: [sess if found else 0], fwd: [fret], "malloc": [heap]}
        cases.append({"seed": 0, "args": [BUF[3], BUF[3] + 0x40, pb, src], "high": [],
                      "writes": [pbuf(pb, pkt, length, tot, nxt), w(pkt, packet), w(src, bytes([192, 168, 1, 7, 0, 0, 0, 0])),
                                 w(heap, bytes(range(0x80, 0xc0)))], "script": script})
    return cases


def ip6_hdr(dst, hop=255, nh=58, src=bytes(range(0xa0, 0xb0))):
    return bytes([0x60, 0, 0, 0, 0, 0, nh, hop]) + src + dst


FF02_1 = bytes([0xff, 2]) + bytes(13) + b"\x01"
FF02_2 = bytes([0xff, 2]) + bytes(13) + b"\x02"


def rio(prefix_len, flags=0x08, words=3, lifetime=1800, prefix=bytes([0xfd]) + bytes(range(1, 16))):
    body = bytes([24, words, prefix_len, flags]) + pack(">I", lifetime) + prefix
    return body[:words * 8].ljust(words * 8, b"\0")


def icmp6_raw_recv():
    pb, pkt, netif, heap = BUF[0], BUF[1], BUF[2], BUF[5]
    ra_hdr = bytes([134, 0, 0, 0, 64, 0, 0x07, 0x08]) + bytes(8)
    cases = []

    def add(hdr, icmp, length=None, script=None):
        total = 40 + len(icmp) if length is None else length
        sc = {"malloc": [heap], "is_address_from_netif": [0, 0, 1, 0], "esp_openthread_route_table_add_route_entry": [0, 5, 0]}
        sc.update(script or {})
        cases.append({"seed": 0, "args": [BUF[3], BUF[3] + 0x40, pb, BUF[3] + 0x80, netif], "high": [],
                      "writes": [pbuf(pb, pkt, total), w(pkt, hdr), w(heap, icmp.ljust(0xc0, b"\0"))], "script": sc})
    na = bytes([136]) + bytes(23)
    for dst in (FF02_1, FF02_2, FF02_1[:15] + b"\x03", bytes([0xff, 5]) + FF02_1[2:], FF02_1[:4] + b"\x01" + FF02_1[5:],
                FF02_1[:8] + b"\x01" + FF02_1[9:], bytes([0xfe, 0x80]) + bytes(14)):
        add(ip6_hdr(dst), na)
    add(ip6_hdr(FF02_1, hop=64), na)
    add(ip6_hdr(FF02_1, nh=17), na)
    add(ip6_hdr(FF02_1), na, script={"malloc": [0]})
    add(ip6_hdr(FF02_1), bytes([133]) + bytes(7))
    add(ip6_hdr(FF02_1), bytes([135]) + bytes(23))
    opts = [
        [rio(64), rio(48, flags=0x18), rio(0, words=1)],
        [rio(64, flags=0x10), bytes([1, 1, 0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff]), rio(129)],
        [rio(128, words=2), rio(64, words=1), rio(16, words=2)],
        [bytes([3, 0]) + bytes(6)],
        [bytes([25, 30]) + bytes(6)],
        [rio(56, flags=0x00), rio(8)],
    ]
    for chain in opts:
        add(ip6_hdr(FF02_1), ra_hdr + b"".join(chain))
    add(ip6_hdr(FF02_1), ra_hdr + rio(64), script={"is_address_from_netif": [1]})
    add(ip6_hdr(FF02_1), ra_hdr + b"\x18")
    return cases


def mld_record(rtype, aux=0, nsrc=0, group=bytes([0xff, 0x05]) + bytes(13) + b"\x07"):
    return bytes([rtype, aux]) + pack(">H", nsrc) + group + bytes(4 * aux)  # retail strides by aux only


def mldv2_input():
    hdr, rep = BUF[1], BUF[2]
    cases = []
    sets = [
        ([mld_record(4), mld_record(3)], [0, 0]),
        ([mld_record(4), mld_record(3), mld_record(4)], [1, 2, 0]),
        ([mld_record(1), mld_record(2, nsrc=1), mld_record(4, nsrc=1), mld_record(3, aux=1)], [0, 3]),
        ([mld_record(5), mld_record(6)], [0]),
    ]
    for records, rets in sets:
        body = b"".join(records)
        for count, length in ((len(records), 8 + len(body)), (1, 8 + len(body)), (len(records), 8 + 19), (0, 8 + len(body)),
                              (len(records), 7), (len(records) + 2, 8 + len(body))):
            report = bytes([143, 0, 0, 0, 0, 0]) + pack(">H", count) + body
            cases.append({"seed": 0, "args": [hdr, rep, length, BUF[3]], "high": [],
                          "writes": [w(hdr, ip6_hdr(FF02_1)), w(rep, report)],
                          "script": {"esp_openthread_multicast_listener_add": list(rets),
                                     "esp_openthread_multicast_listener_remove": list(rets)}})
    return cases


ROUTES = ARENA + 68864        # s_route_entries: 10 x 56-byte route_entry in the 0x410000 region


def route_entry(prefix, plen, netif, pref=0, lifetime=1800):
    """{ip6_addr_t prefix (20); u8 prefix_len; ip6_addr_t next_hop (20); s8 preference; u32 lifetime; netif *}."""
    e = bytearray(56)
    e[0:len(prefix)] = prefix
    e[20] = plen
    e[24:40] = bytes([0xfe, 0x80]) + bytes(13) + b"\x09"
    e[44] = pref & 0xff
    e[48:52] = pack("<I", lifetime)
    e[52:56] = pack("<I", netif)
    return bytes(e)


def ip6_route():
    dst = BUF[1]
    dst_addr = bytes([0xfd, 0x11, 0x22, 0x33]) + bytes(11) + b"\x05"
    cases = []

    def onmesh(prefix, plen, flags):
        cfg = bytearray(36)
        cfg[0:len(prefix)] = prefix
        cfg[16] = plen
        cfg[17] = flags
        return [0, 2, bytes(cfg).hex()]
    tables = [
        [],
        [route_entry(dst_addr[:8], 64, BUF[4]), route_entry(b"\xfd\x99", 16, BUF[5]), route_entry(b"", 0, BUF[4] + 4)],
        [route_entry(dst_addr[:4], 32, 0), route_entry(dst_addr[:6], 48, BUF[5]), route_entry(dst_addr[:8], 64, BUF[4])],
    ]
    meshes = [
        [1],
        [onmesh(dst_addr[:8], 64, 0x80)],
        [onmesh(dst_addr[:8], 64, 0x00), onmesh(b"\xfd\x99", 64, 0x80), 2],
        [onmesh(dst_addr[:2], 16, 0xc0)],
    ]
    for t, table in enumerate(tables):
        for mesh in meshes:
            for better in ([1, 1, 1], [0, 1, 0], [1, 0, 1]):
                high = [[ROUTES, b"".join(table).ljust(560, b"\0").hex()]]
                cases.append({"seed": 0, "args": [BUF[0], dst], "writes": [w(dst, dst_addr + bytes(4))], "high": high,
                              "script": {"otNetDataGetNextOnMeshPrefix": list(mesh) + [1], "is_better_route": better}})
    return cases


def route_tables():
    nA, nB = BUF[4], BUF[5]
    pfx = bytes([0xfd, 0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77])
    base = route_entry(pfx, 64, nA)
    other_hop = bytearray(base)
    other_hop[30] = 0x77
    full = [route_entry(b"\xfd\x01", 16, nA), route_entry(pfx, 64, nB), route_entry(pfx, 56, nA), bytes(other_hop),
            route_entry(b"\xfd\x11\x22\x34", 64, nA)] + [route_entry(bytes([0xfd, k]), 16, nB) for k in range(5)]
    tables = {
        "empty": [b""] * 10,
        "match": full[:6] + [base] + full[6:9],
        "full_nomatch": full,
        "hole": full[:4] + [bytes(56)] + full[5:],
    }
    return tables, base


def route_add():
    tables, base = route_tables()
    src = BUF[1]
    cases = [{"seed": 0, "args": [0], "writes": [], "high": [], "script": {}}]
    for tname, table in tables.items():
        for lifetime, hop in ((1800, b"\xfe\x80"), (0xffffffff, b"\xfe\xbf"), (0x200000, b"\xfd\x00"), (0x10624d, b"\xfe\xc0")):
            route = bytearray(base)
            route[24:26] = hop
            route[44] = 0xff
            route[48:52] = pack("<I", lifetime)
            if tname == "match":
                route[24:26] = base[24:26]
            cases.append({"seed": 0, "args": [src], "writes": [w(src, bytes(route)), w(BUF[4] + 528, bytes([0, 0, 3]))],
                          "high": [[ROUTES, b"".join(e.ljust(56, b"\0") for e in table).hex()]], "script": {}})
    return cases


def route_remove(kind):
    tables, base = route_tables()
    cases = []
    for tname, table in tables.items():
        tbl = [bytearray(e.ljust(56, b"\0")) for e in table]
        tbl[2][48:52] = pack("<I", 0xffffffff)
        tbl[7][52:56] = bytes(4)
        tbl[7][48:52] = pack("<I", 0x180000)   # between one and two capped timer periods
        high = [[ROUTES, b"".join(tbl).hex()]]
        if kind == "all":
            cases.append({"seed": 0, "args": [], "writes": [], "high": high, "script": {}})
            continue
        for addr in ((ROUTES, ROUTES + 112, ROUTES + 280, ROUTES + 504, ROUTES + 560, ROUTES + 564, ROUTES - 56)
                     if kind == "remove" else (ROUTES, ROUTES + 112, ROUTES + 392)):
            cases.append({"seed": 0, "args": [addr], "writes": [], "high": high, "script": {}})
    return cases


LISTENER_LISTS = ARENA + 4704   # s_netif_listener_lists (list head pointer)


def listener_lists(shape):
    """netif_listener_list {netif; listener *head; next}; listener {ip6 group (20); ?; next @24}."""
    lists, entries = BUF[1], BUF[2]
    writes, ent_i = [], 0
    for li, n in enumerate(shape):
        heads = []
        for k in range(n):
            addr = entries + 32 * ent_i
            ent_i += 1
            heads.append(addr)
        for k, addr in enumerate(heads):
            nxt = heads[k + 1] if k + 1 < len(heads) else 0
            writes.append(w(addr, bytes([0xff, 0x05]) + bytes(13) + bytes([ent_i + k]) + bytes(8) + pack("<I", nxt) + bytes(4)))
        nxt_list = lists + 16 * (li + 1) if li + 1 < len(shape) else 0
        writes.append(w(lists + 16 * li, pack("<IIII", BUF[4] + li, heads[0] if heads else 0, nxt_list, 0)))
    head = lists if shape else 0
    return [w(LISTENER_LISTS, pack("<I", head)), *writes]


def mldv2_report():
    cases = []
    pb, out = BUF[3], BUF[5]
    for shape in ((), (0,), (2, 1), (1, 0, 3)):
        for alloc, sent in ((pb, 0), (pb, 0xffffffff), (0, 0)):
            cases.append({"seed": 0, "args": [], "high": [],
                          "writes": [*listener_lists(shape), pbuf(pb, out, 0x100)],
                          "script": {"pbuf_alloc": [alloc], "raw_sendto": [sent]}})
    return cases


G1 = bytes([0xff, 0x05]) + bytes(13) + b"\x01"
G2 = bytes([0xff, 0x0e]) + bytes(13) + b"\x02"
S1 = bytes([0xfd, 0xaa]) + bytes(13) + b"\x11"
S2 = bytes([0xfd, 0xbb]) + bytes(13) + b"\x22"


def listener_world(netif, singleton=False):
    """Two netif lists; the second (netif) holds listener L1 {G1: S1 -> S2} -> L2 {G2: S2}."""
    lists, ls = BUF[1], BUF[2]
    l1, l2, s1, s2, s3 = ls, ls + 0x20, ls + 0x40, ls + 0x60, ls + 0x80
    return [
        w(LISTENER_LISTS, pack("<I", lists)),
        w(lists, pack("<III", BUF[4] + 0x10, 0, lists + 16)),
        w(lists + 16, pack("<III", netif, l1, 0)),
        w(l1, G1 + bytes(4) + pack("<II", s1, l2)),
        w(l2, G2 + bytes(4) + pack("<II", s3, 0)),
        w(s1, S1 + bytes(4) + pack("<I", 0 if singleton else s2)),
        w(s2, S2 + bytes(4) + pack("<I", 0)),
        w(s3, S2 + bytes(4) + pack("<I", 0)),
    ]


def listener_add_remove(kind):
    netif, grp, src = BUF[4], BUF[3], BUF[3] + 0x20
    heap = [BUF[5], BUF[5] + 0x40]
    cases = []

    def add(group, source, script, netif_arg=netif, singleton=False):
        cases.append({"seed": 0, "args": [grp, src, netif_arg], "high": [],
                      "writes": [*listener_world(netif, singleton), w(grp, group + bytes(4)), w(src, source + bytes(4))],
                      "script": script})
    ok = {"to_underlying_lwip_netif": [netif, netif], "find_or_create_netif_listener_list": [BUF[1] + 16],
          "malloc": list(heap), "esp_openthread_get_lwip_backbone_netif": [netif, netif],
          "send_mldv2_joinleave_netif": [0], "leave_multicast_group_on_backbone_netif": [0]}
    for g in (b"\xfd" + G1[1:], bytes([0xff, 0x02]) + G1[2:], bytes([0xff, 0x01]) + G1[2:], bytes([0xff, 0x12]) + G1[2:]):
        add(g, S1, dict(ok))
    for group, source in ((G1, S1), (G1, S2), (G1, bytes(16)), (G2, S2), (G2, S1), (bytes([0xff, 0x05]) + bytes(14), S1)):
        add(group, source, dict(ok))
        if kind == "add":
            add(group, source, {**ok, "to_underlying_lwip_netif": [0, netif]})
            add(group, source, {**ok, "to_underlying_lwip_netif": [0, 0]})
            add(group, source, {**ok, "find_or_create_netif_listener_list": [0]})
            add(group, source, {**ok, "malloc": [0]})
            add(group, source, {**ok, "malloc": [heap[0], 0]})
            add(group, source, {**ok, "esp_openthread_get_lwip_backbone_netif": [BUF[0], BUF[0]]})
            add(group, source, {**ok, "esp_openthread_get_lwip_backbone_netif": [BUF[0], BUF[0]], "send_mldv2_joinleave_netif": [3]})
        else:
            add(group, source, dict(ok), netif_arg=BUF[0])
            add(group, source, dict(ok), singleton=True)
            add(group, source, {**ok, "leave_multicast_group_on_backbone_netif": [7]}, singleton=True)
    if kind == "remove":
        cases.append({"seed": 0, "args": [grp, src, netif], "high": [],
                      "writes": [w(LISTENER_LISTS, bytes(4)), w(grp, G1 + bytes(4)), w(src, S1 + bytes(4))], "script": dict(ok)})
    return cases


def netif_init_internal():
    # netif_add_ip6_address(netif, addr, s8 *idx): result and the index it writes.
    return [{"seed": 0, "args": [BUF[0]], "writes": [], "high": [],
             "script": {"netif_add_ip6_address": [[ret, 2, bytes([idx]).hex()]]}}
            for ret, idx in ((0, 0), (0, 3), (0, 0xff), (0xfffffff6, 0), (0xfffffff6, 0xff))]


def ot_netif_ip6_addrs():
    """otNetifAddress {otIp6Address (16); u8 prefix_len; u8 origin; u16 flags (bit0 valid); next @20}."""
    e = [BUF[1] + 0x20 * k for k in range(3)]
    nodes = [BUF[4] + 0x20 * k for k in range(3)]

    def entry(k, flags, nxt):
        return w(e[k], bytes([0xfd, 0x10 + k]) + bytes(13) + bytes([k + 1, 64, 1]) + pack("<HI", flags, nxt))
    writes = [entry(0, 1, e[1]), entry(1, 3, e[2]), entry(2, 0, 0)]
    cases = []
    for mesh, mal in (([0, 0, 0], nodes), ([1, 0, 0], nodes), ([0, 0, 0], [nodes[0], 0]), ([0, 0, 0], [0]), ([0, 1, 0], [nodes[0], 0])):
        cases.append({"seed": 0, "args": [], "writes": writes, "high": [],
                      "script": {"otIp6GetUnicastAddresses": [e[0]], "is_openthread_internal_mesh_local_addr": mesh, "malloc": mal}})
    cases.append({"seed": 0, "args": [], "writes": [], "high": [], "script": {"otIp6GetUnicastAddresses": [0]}})
    return cases


def append_query_result():
    """pending_query_t: buffers at +256/+512, type @1000; mdns_result_t: hostname @28, addr @48, txt @36, count @44."""
    q, r, host = BUF[0], BUF[4], BUF[5]
    cases = []
    for qtype in (1, 2):
        for host_ptr in (host, 0):
            for naddr in (0, 2):
                cases.append({"seed": 0, "args": [q, r], "high": [],
                              "writes": [w(r, bytes(28) + pack("<I", host_ptr) + bytes(4) + pack("<III", 0, 0, 0) + pack("<I", BUF[5] + 0x40)),
                                         w(host, b"otbr-host\0"), w(q + 1000, pack("<I", qtype))],
                              "script": {"_ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s": [naddr],
                                         "_ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s": [BUF[5] + 0x80]}})
    return cases


def session_list(head_off, link, port_off, ports):
    nodes = [BUF[1] + 0x40 * k for k in range(len(ports))]
    writes = [w(ARENA + head_off, pack("<I", nodes[0] if nodes else 0))]
    for k, (n, port) in enumerate(zip(nodes, ports)):
        node = bytearray(0x30)
        node[port_off:port_off + 2] = pack("<H", port)
        node[link:link + 4] = pack("<I", nodes[k + 1] if k + 1 < len(nodes) else 0)
        writes.append(w(n, bytes(node)))
    return writes


def tcp_next_port():
    cases = []
    for start, ports in ((0xc000, []), (0xc005, [0xc005, 0xc006, 0xc100]), (0xceff, [0xceff]), (0xceff, [0xc000, 0xceff, 0xc001]),
                         (0xcefe, [0xcefe, 0xceff])):
        cases.append({"seed": 0, "args": [], "high": [], "script": {},
                      "writes": [*session_list(4652, 40, 32, ports), w(ARENA + 4648, pack("<H", start))]})
    return cases


def icmp_find_ip6():
    cases = []
    for matches in ([0], [1], [0, 0, 1], [0, 0, 0]):
        cases.append({"seed": 0, "args": [BUF[3], 7, BUF[3] + 0x20], "high": [],
                      "writes": session_list(4664, 36, 32, [1, 2, 3]),
                      "script": {"_ZN3idf11IcmpSession5MatchERK8ip6_addrtRK8ip4_addr": matches}})
    cases.append({"seed": 0, "args": [BUF[3], 7, BUF[3] + 0x20], "high": [], "writes": session_list(4664, 36, 32, []), "script": {}})
    return cases


IP_DATA = ARENA + 68096          # lwIP ip_data (current_iphdr_dest etc.) in the 0x410000 region
INPUT_STUB = w58.ADDR_MAP["netif_add"]   # nat64 netif->input points at a recorded stub


def nat64_netif(ret_seq):
    """nat64_netif_get() returns a struct netif whose input (+472) is a stub returning ret_seq."""
    netif = BUF[5]
    return [w(netif + 472, pack("<I", INPUT_STUB))], {"nat64_netif_get": [netif] * 4, "netif_add": list(ret_seq)}


def ipv4_tcp(ttl=64, flags=0x12):
    ip = bytes([0x45, 0x20, 0, 60, 0, 1, 0, 0, ttl, 6, 0, 0, 192, 168, 1, 7, 10, 0, 0, 2])
    tcp = pack(">HHIIBBHHH", 443, 0xc001, 1, 2, 0x50, flags, 1024, 0, 0) + bytes(20)
    return ip + tcp


def tcp_forward(v):
    sess, data, pb, out = BUF[0], BUF[1], BUF[2], BUF[3]
    cases = []
    for state in (0, 1, 2, 4, 5, 3):
        for flags in (0x02, 0x04, 0x01, 0x10, 0x03):
            for inp in (0, 1):
                netw, sc = nat64_netif([inp])
                sc.update({"pbuf_alloc": [pb], "lwip_htons": [flags, 0x2800, 0x2800], "lwip_htonl": [0x60000000],
                           "to_underlying_lwip_netif": [BUF[4]]})
                session = bytearray(0x30)
                session[4:20] = bytes([0x64, 0xff, 0x9b]) + bytes(12) + b"\x09"
                session[24:28] = pack("<HH", 0xc001, 0)
                session[28:32] = bytes([192, 168, 1, 7])
                session[32:36] = pack("<HH", 0xc002, 443)
                session[36:40] = pack("<I", state)
                cases.append({"seed": 0, "args": [sess, data, 60], "high": [],
                              "writes": [w(sess, bytes(session)), w(data, ipv4_tcp(flags=flags)), pbuf(pb, out, 80), *netw],
                              "script": sc})
    for length, ttl, alloc in ((39, 64, 1), (19, 64, 1), (60, 1, 1), (60, 0, 1), (60, 64, 0)):
        netw, sc = nat64_netif([0])
        sc.update({"pbuf_alloc": [pb if alloc else 0], "lwip_htons": [2], "to_underlying_lwip_netif": [0]})
        cases.append({"seed": 0, "args": [sess, data, length], "high": [],
                      "writes": [w(sess + 36, pack("<I", 1)), w(data, ipv4_tcp(ttl=ttl)), pbuf(pb, out, 80), *netw], "script": sc})
    return cases


def udp_dest_received():
    sess, rx, pb, out, hdr = BUF[0], BUF[1], BUF[2], BUF[3], BUF[4]
    cases = []
    for ttl, alloc, inp in ((64, 1, 0), (64, 1, 1), (1, 1, 0), (0, 1, 0), (64, 0, 0), (2, 1, 3)):
        netw, sc = nat64_netif([inp])
        sc.update({"pbuf_alloc": [pb if alloc else 0], "lwip_htonl": [0x60000000], "lwip_htons": [0x2000],
                   "ip6_chksum_pseudo": [0xbeef]})
        ipv4 = bytes([0x45, 0x10, 0, 40, 0, 1, 0, 0, ttl, 17, 0, 0, 10, 0, 0, 2, 192, 168, 1, 7])
        cases.append({"seed": 0, "args": [sess, rx], "high": [[IP_DATA, pack("<III", 0, 0, hdr).hex()]],
                      "writes": [w(sess, bytes(range(0x30))), pbuf(rx, BUF[1] + 0x40, 20), pbuf(pb, out, 68), w(hdr, ipv4), *netw],
                      "script": sc})
    return cases


def infra_send_nd():
    pb, out, dst, msg = BUF[0], BUF[1], BUF[2], BUF[3]
    cases = []
    for first, length, alloc, take, state, role, sent in (
            (134, 16, 1, 0, 1, 0, 0), (134, 16, 1, 0, 1, 3, 1), (134, 16, 1, 0, 0, 0, 0), (135, 24, 1, 0, 1, 0, 0),
            (134, 0, 1, 0, 1, 0, 0), (134, 16, 0, 0, 1, 0, 0), (134, 16, 1, 1, 1, 0, 0), (136, 24, 1, 0, 0, 2, 5)):
        cases.append({"seed": 0, "args": [BUF[4], 1, dst, msg, length], "high": [],
                      "writes": [pbuf(pb, out, 0x40), w(dst, FF02_1), w(msg, bytes([first]) + bytes(range(1, 24)))],
                      "script": {"pbuf_alloc": [pb if alloc else 0], "pbuf_take": [take],
                                 "esp_openthread_second_netif_nd6_get_state": [state], "otThreadGetDeviceRole": [role],
                                 "esp_openthread_second_netif_get_prefix": [[0, 0, (bytes([0xfd, 0x42]) + bytes(14) + b"\x40").hex()]],
                                 "icmp6_raw_send": [sent]}})
    return cases


NAT64_PREFIX = bytes([0x00, 0x64, 0xff, 0x9b]) + bytes(12)   # 64:ff9b::/96


def nat64_translate():
    """nat64_translate_ip6(netif, struct pbuf *p, const ip6_addr_t *dest); nat64_get_prefix fills an
    ip6_addr_t (20) plus the prefix length at +20."""
    pb, pkt, dest, heap = BUF[0], BUF[1], BUF[2], BUF[5]
    prefix = (NAT64_PREFIX + bytes(4) + bytes([96])).hex()
    cases = []

    def add(proto, tlen, hop=64, dst=NAT64_PREFIX[:12] + bytes([192, 168, 1, 7]), nxt=0, mal=1, sess=1, icmp_type=128, total=None):
        transport = bytes([icmp_type, 0, 0, 0, 0x12, 0x34, 0, 1]) if proto == 58 else pack(">HH", 0xc001, 53) + bytes(16)
        packet = ip6_hdr(dst, hop=hop, nh=proto) + transport.ljust(tlen, b"\0")[:max(tlen, 0)]
        tot = 40 + tlen if total is None else total
        script = {"nat64_get_prefix": [[0, 0, prefix]],
                  "skip_ipv6_header_and_extensions": [[(heap if nxt else pkt) + 40, 2, bytes([proto]).hex()]],
                  "malloc": [heap if mal else 0],
                  "_ZN3idf10UdpSession10GetSessionERK8ip6_addrtS3_t": [BUF[4] if sess else 0],
                  "_ZN3idf10TcpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtS5_t": [BUF[4] if sess else 0],
                  "_ZN3idf11IcmpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtRK8ip4_addr": [BUF[4] if sess else 0],
                  "_ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr": [0x0701a8c0]}
        writes = [pbuf(pb, pkt, tot, nxt=BUF[3] if nxt else 0), w(pkt, packet), w(dest, dst + bytes(4))]
        if nxt:
            writes.append(w(heap, packet))
        cases.append({"seed": 0, "args": [BUF[4] + 0x40, pb, dest], "high": [], "writes": writes, "script": script})
    for proto in (17, 6, 58):
        for tlen in (4, 7, 8, 19, 24):
            add(proto, tlen)
        add(proto, 24, sess=0)
    add(58, 24, icmp_type=129)
    add(43, 24)
    add(17, 24, hop=1)
    add(17, 24, hop=0)
    add(17, 24, dst=bytes([0xfd]) + bytes(15))
    add(17, 24, nxt=1)
    add(17, 24, nxt=1, mal=0)
    add(17, 0, total=40)
    add(17, 0, total=12)
    return cases


def second_icmp6_recv():
    pb, pkt = BUF[0], BUF[1]
    cases = []
    for length, rs_type, handled, own, enabled in ((40, 133, 0, 0, 1), (60, 133, 1, 0, 1), (60, 133, 0, 0, 1), (60, 134, 0, 0, 1),
                                                     (60, 133, 0, 1, 1), (60, 133, 0, 0, 0)):
        cases.append({"seed": 0, "args": [BUF[2], BUF[3], pb, BUF[4]], "high": [],
                      "writes": [pbuf(pb, pkt, length), w(pkt, ip6_hdr(FF02_2) + bytes([rs_type]) + bytes(19)),
                                 w(ARENA + 4708, bytes([enabled]))],
                      "script": {"icmp6_raw_recv_handler": [handled], "is_address_from_netif": [own]}})
    return cases


NAT64_NETIF = ARENA + 65792     # s_nat64_netif (struct netif) in the 0x410000 region


def nat64_netif_init():
    cases = []
    for init, flags, rets in ((0, 0, [0, 0]), (1, 0, [0, 0]), (1, 1, [0, 0]), (1, 0, [5, 0]), (0, 0, [0, 3])):
        cases.append({"seed": 0, "args": [], "writes": [w(ARENA + 4636, bytes([init]))],
                      "high": [[NAT64_NETIF + 524, bytes([0, 0, 0, flags]).hex()]],
                      "script": {"esp_netif_tcpip_exec": rets}})
    return cases


def resolver_alloc():
    res, tx, newtx = BUF[0], BUF[1], BUF[2]
    q = [BUF[3] + 0x20 * k for k in range(4)]
    tables = {
        "free_slot": [(q[0], 3), (0, 0xffffffff), (q[1], 0x80000001)],
        "match": [(q[1], 4), (q[0], 5)],
        "full": [(q[1], 4), (q[2], 6)],
        "big": [(q[1], 4 + k) for k in range(16)],
    }
    cases = []

    def add(table, family, script, query=q[0]):
        arr = b"".join(pack("<II", a, b) for a, b in table)
        sc = {"esp_openthread_get_backbone_netif": [BUF[4]], "heap_caps_realloc": [newtx], "lwip_socket": [9],
              "lwip_setsockopt": [0], "lwip_getsockopt": [[0, 3, pack("<i", 1 if family == 10 else 0).hex()]] * 4}
        sc.update(script)
        cases.append({"seed": 0, "args": [res, query, family], "high": [],
                      "writes": [w(res, pack("<II", tx, len(table))), w(tx, arr), w(newtx, arr + bytes(8))], "script": sc})
    for name, table in tables.items():
        for family in (2, 10):
            add(table, family, {})
            add(table, family, {}, query=q[3])
    add(tables["match"], 10, {"lwip_getsockopt": [[0, 3, pack("<i", 0).hex()]]})
    add(tables["match"], 2, {"lwip_getsockopt": [[0, 3, pack("<i", 1).hex()]]})
    add(tables["free_slot"], 2, {"esp_openthread_get_backbone_netif": [0]})
    add(tables["full"], 2, {"heap_caps_realloc": [0]})
    add(tables["full"], 2, {"lwip_socket": [0xffffffff]})
    # lwip_setsockopt() < 0 reads errno through the TLS pointer (tp), which the harness does not map.
    add([], 2, {})
    return cases


def txt_alloc():
    """otDnsTxtEntry {const char *key; const uint8_t *value; uint16_t value_length}; mdns_txt_item_t {key; value; u8 len}."""
    data, count, strs = BUF[0], BUF[1], BUF[2]
    items, heap = BUF[3], BUF[4]
    k_id, k_long, v_val, raw_kv, raw_nokey, raw_eq = strs, strs + 0x10, strs + 0x60, strs + 0x80, strs + 0xa0, strs + 0xc0
    texts = [w(k_id, b"rv\0"), w(k_long, b"k" * 70 + b"\0"), w(v_val, b"1.4.0"), w(raw_kv, b"dn=dev"),
             w(raw_nokey, b"novalue"), w(raw_eq, b"=x")]

    def ent(key, value, length):
        return [0, 1, pack("<IIH", key, value, length).hex()]
    entries = [ent(k_id, v_val, 5), ent(0, raw_kv, 6), ent(0, raw_nokey, 7), ent(k_long, v_val, 5), ent(k_id, 0, 0),
               ent(k_id, v_val, 70), ent(0, raw_eq, 2), ent(k_id, v_val, 0), ent(k_id, 0, 5)]
    cases = []

    def add(args, nxt, script):
        sc = {"otDnsGetNextTxtEntry": nxt, "calloc": [items], "malloc": [heap + 0x20 * k for k in range(16)]}
        sc.update(script)
        cases.append({"seed": 0, "args": args, "high": [], "writes": texts, "script": sc})
    ok = [0] * len(entries) + [23] + entries + [23]
    add([data, 40, count], ok, {})
    add([data, 40, 0], ok, {})
    add([0, 40, count], ok, {})
    add([data, 0, count], ok, {})
    add([data, 40, count], [23], {})
    add([data, 40, count], ok, {"calloc": [0]})
    add([data, 40, count], ok, {"malloc": [0]})
    add([data, 40, count], ok, {"malloc": [heap, 0]})
    add([data, 40, count], ok, {"malloc": [heap, heap + 0x20, heap + 0x40, 0]})
    return cases


def mcast_forward():
    pb, pkt = BUF[0], BUF[1] + 0x100
    IN, OUT, BB = BUF[3] + 0x100, BUF[5] + 0x80, BUF[5] + 0xc0
    pcb_u, pcb_i, out_pb = BUF[5] + 0x100, BUF[5] + 0x140, BUF[3] + 0x140
    cases = []

    def add(dst, proto=17, enabled=1, tul=None, world_netif=OUT, skip=True, filt=1, alloc=1, sent=0, hop=5):
        packet = ip6_hdr(dst, hop=hop, nh=proto) + bytes(16)
        script = {"to_underlying_lwip_netif": tul if tul is not None else [IN, IN, BB],
                  "skip_ipv6_header_and_extensions": [[pkt + 40 if skip else 0, 2, bytes([proto]).hex()]],
                  "esp_openthread_mcast_filter": [filt], "pbuf_alloc": [out_pb if alloc else 0], "raw_sendto_if_src": [sent]}
        writes = [*listener_world(world_netif), w(ARENA + 4688, bytes([enabled])), pbuf(pb, pkt, 56), w(pkt, packet),
                  w(ARENA + 4728, pack("<I", pcb_u)), w(ARENA + 4676, pack("<I", pcb_i)), pbuf(out_pb, BUF[4], 16)]
        cases.append({"seed": 0, "args": [pb, IN], "high": [], "writes": writes, "script": script})
    G3 = bytes([0xff, 0x05]) + bytes(13) + b"\x03"
    add(G1, enabled=0)
    add(G1, tul=[BB, BB])                # neither backbone nor OT netif is the input
    add(G1, tul=[BB, IN, IN, BB])        # input is the OT netif
    add(G1)                              # UDP to a listened group -> forward on OUT
    add(G1, proto=58)
    add(G1, proto=6)
    add(G1, skip=False)
    add(FF02_1)
    add(bytes([0xff, 0x01]) + G1[2:])
    add(bytes([0xfd]) + G1[1:])
    add(G1, filt=0)
    add(G1, alloc=0)
    add(G1, sent=3)
    add(G1, world_netif=IN)              # only the input netif listens -> fallback
    add(G1, world_netif=0)               # a listener entry without a netif -> fallback
    for scope in (0x0e, 0x04, 0x05, 0x08, 0x1e, 0x8e, 0x84):
        g = bytes([0xff, scope]) + bytes(13) + b"\x03"
        add(g, tul=[IN, IN, BB])
        add(g, tul=[IN, IN, 0])
        add(g, tul=[IN, IN, IN])
        add(g, tul=[IN, BB, BB])
    add(G3, tul=[BB, IN, BB, BB])
    return cases


def resolver_query():
    """esp_netif_get_dns_info(netif, type, esp_netif_dns_info_t *) fills an ip_addr_t: addr[4], zone, type @+20."""
    res, query, msg = BUF[0], BUF[1], BUF[2]
    tx4, tx6, lwip_netif = BUF[3], BUF[3] + 0x20, BUF[4]

    def dns(addr, kind):
        return [0, 2, (addr.ljust(16, b"\0") + bytes(4) + bytes([kind, 0, 0, 0])).hex()]
    v4 = dns(bytes([8, 8, 8, 8]), 0)
    v4zero = dns(bytes(4), 0)
    v6 = dns(bytes([0x20, 0x01, 0x0d, 0xb8]) + bytes(11) + b"\x01", 6)
    v6ll = dns(bytes([0xfe, 0x80]) + bytes(13) + b"\x01", 6)
    v6zero = dns(b"", 6)
    other = dns(bytes([1, 2, 3, 4]), 46)
    cases = []

    def add(infos, alloc=(tx4, tx6), length=40, read=None, scope=4, lwip=lwip_netif):
        sc = {"otMessageGetLength": [length], "otMessageRead": [length if read is None else read],
              "esp_netif_get_dns_info": list(infos), "_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh": list(alloc),
              "lwip_sendto": [40, 40, 40], "esp_openthread_get_lwip_backbone_netif": [lwip, lwip]}
        cases.append({"seed": 0, "args": [res, query, msg], "high": [],
                      "writes": [w(tx4, pack("<Ii", 0, 5)), w(tx6, pack("<Ii", 0, 6)), w(lwip_netif + 528, bytes([0, 0, scope, 0]))],
                      "script": sc})
    add([v4, v6, v4])
    add([v6, v6ll, v4zero])
    add([other, v6zero, v4zero])
    add([v4, v4, v6], alloc=(0, tx6))
    add([v6, v4, v6], alloc=(0, 0))
    add([v6ll, v4, v4], scope=0xff)
    add([v6ll, v4, v4], lwip=0)
    add([v4, v4, v4], length=512)
    add([v4, v4, v4], length=511, read=500)
    return cases


def discovery_subscribe():
    """handle_discovery_subscribe(ctx, "<name>.default.service.arpa."): strstr/strchr/strncpy are
    stubs, so the script places the match the way the real call would on this string."""
    full, rec = BUF[3], BUF[0]
    cases = []

    def add(text, strstr, strchr=(0,), mal=rec):
        cases.append({"seed": 0, "args": [BUF[5], full], "high": [],
                      "writes": [w(full, text.encode() + b".default.service.arpa.\0"), w(rec, bytes(0x40))],
                      "script": {"strstr": list(strstr), "strchr": list(strchr), "malloc": [mal],
                                 "mdns_query_async_new": [BUF[4], BUF[4] + 0x40]}})
    add("myhost", [0])
    add("x" * 200, [full + 300])
    add("myhost", [full + 6], mal=0)
    add("", [full])
    add("myhost", [full + 6, 0, 0])
    add("myhost.", [full + 7, 0, 0])
    add(".abc", [full + 4, 0, 0])
    add("_srv._udp", [full + 9, 0, full + 5])
    add("_srv._tcp.", [full + 10, full + 5])
    add("inst._srv._tcp", [full + 14, full + 10], strchr=[{"arg": 0, "plus": 4}])
    add("inst.x._srv._udp", [full + 16, 0, full + 12], strchr=[{"arg": 0, "plus": 4}])
    add("a." + "p" * 70, [full + 72, 0, 0])
    add("n" * 140 + ".x", [full + 142, 0, 0])
    add("n" * 129 + ".x", [full + 131, 0, 0])
    add("a." + "p" * 64, [full + 66, 0, 0])
    return cases


PENDING = ARENA + 66560        # s_pending_queries sentinel (1024 bytes); list head at +1004
QUERY_AREA = 0x426000          # pending_query_t records (1008 bytes each) in the ENV_BUF area


def pending_query(kind, h0, h1, nxt, host_byte=0, result_word=0):
    q = bytearray(1008)
    q[256] = host_byte
    q[768:774] = b"myhost"
    q[832:837] = b"_srv\0"
    q[896:901] = b"_udp\0"
    q[960:964] = pack("<I", result_word)
    q[992:1008] = pack("<IIII", h0, h1, kind, nxt)
    return bytes(q)


def discovery_process():
    ctx, nodes, res = BUF[0], BUF[1], BUF[2]
    S = [0x5100, 0x5200, 0x5300]
    Q = [QUERY_AREA + 0x400 * k for k in range(3)]
    cases = []

    def add(queries, completed, script, fd=5, fdset=1 << 5):
        high = [[PENDING + 1004, pack("<I", Q[0] if queries else 0).hex()]]
        for k, q in enumerate(queries):
            high.append([Q[k], q.hex()])
        writes = [w(ARENA + 4616, pack("<I", fd)), w(ctx, pack("<II", fdset, fdset)),
                  w(ARENA + 4628, pack("<I", nodes if completed else 0)), w(ARENA + 4632, pack("<I", 0))]
        for k, srch in enumerate(completed):
            writes.append(w(nodes + 8 * k, pack("<II", srch, nodes + 8 * (k + 1) if k + 1 < len(completed) else 0)))
        writes.append(w(res, pack("<I", res + 0x40) + bytes(60) + pack("<I", 0)))
        sc = {"mdns_query_async_get_results": [[0, 2, pack("<I", r).hex()] for r in script.pop("results", [0, 0, 0])]}
        sc.update(script)
        cases.append({"seed": 0, "args": [BUF[5], ctx], "high": high, "writes": writes, "script": sc})
    add([], [], {}, fd=64)
    add([], [], {}, fdset=1 << 6)
    add([], [], {})
    local = lambda status, ptr: [[status, 4, pack("<I", ptr).hex()]]
    for kind in (0, 1, 2):
        for results in (0, res):
            for status, lptr in ((0, res), (1, res), (0, 0)):
                for other in (0, S[2]):
                    q1 = pending_query(kind, S[0], other, Q[1], host_byte=0x6d, result_word=1)
                    q2 = pending_query(kind, other, S[1], 0, host_byte=0, result_word=0)
                    add([q1, q2], [S[0], S[1]], {
                        "results": [results, 0],
                        "mdns_lookup_selfhosted_service": local(status, lptr) * 2,
                        "mdns_hostname_get": [[status, 0, b"myhost\0".hex()]] * 2,
                        "strncmp": [status, 0], "strchr": [{"arg": 0, "plus": 2}] * 8,
                        "_ZL29get_openthread_netif_ip6_addrv": [res + 0x80, 0],
                        "_ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s": [2, 0]})
    add([pending_query(2, S[0], 0, 0)], [S[0]], {"mdns_hostname_get": [[0, 0, b"otherhost\0".hex()]], "strncmp": [1]})
    q_other = pending_query(3, S[0], 0, 0)
    add([q_other], [S[0]], {})
    add([pending_query(1, S[2], 0, 0)], [S[0]], {})
    return cases


def srp_host_update():
    """handle_host_update(update_id, const otSrpServerHost *): SRP host -> mDNS delegate host and services.
    String helpers (strchr/strncpy/strcasecmp) are stubs; strchr returns the real offsets in these strings."""
    strs = BUF[0]
    full, inst1, inst2, sub1, addrs = strs, strs + 0x40, strs + 0x80, strs + 0xc0, strs + 0x100
    raw_kv, raw_bad, raw_long, key1, val1 = strs + 0x140, strs + 0x150, strs + 0x160, BUF[3], BUF[3] + 0x10
    raw_eq2, raw_kv2, raw_kvlong = BUF[3] + 0x20, BUF[3] + 0x28, BUF[3] + 0x30
    texts = [w(full, b"myhost.default.service.arpa.\0"), w(inst1, b"inst._srv._udp.default.service.arpa.\0"),
             w(inst2, b"other._ipp._tcp.default.service.arpa.\0"), w(sub1, b"_print._sub._ipp._tcp.\0"),
             w(addrs, bytes([0xfd]) + bytes(14) + b"\x01" + bytes([0xfd]) + bytes(14) + b"\x02"),
             w(raw_kv, b"dn=dev"), w(raw_bad, b"novalue"), w(raw_long, b"k" * 70), w(key1, b"rv\0"), w(val1, b"1.4"),
             w(raw_eq2, b"=x"), w(raw_kv2, b"a="), w(raw_kvlong, b"a=" + b"v" * 70)]
    heap = [0x426000 + 0x50 * k for k in range(40)]
    S1, S2 = BUF[5], BUF[5] + 0x20

    def ent(key, value, size):
        return [0, 1, pack("<IIH", key, value, size).hex()]

    def strchr_for(name_addr, text):
        idx = [i for i, ch in enumerate(text) if ch == "."]
        return [name_addr + idx[0], name_addr + idx[1], name_addr + idx[2]]
    txt_default = [ent(key1, val1, 3), ent(0, raw_kv, 6), ent(0, raw_bad, 7), ent(key1, 0, 0), ent(raw_long, val1, 3),
                   ent(key1, val1, 70), ent(0, raw_long, 70)]
    cases = []

    def add(n_addr=2, host_status=1, exists=0, casecmp=1, delegate=0, services=(S1, S2), deleted=((0,), (1, 1)),
            remove=0, txt=None, txt_mal=True, svc_exists=0, port_err=0, txt_err=0, add_err=0, n_sub=1, sub_ptr=True,
            label_mal=True, sub_err=0, convert=0, mal_fail_at=None, host_convert=0):
        txt = txt_default if txt is None else txt
        chrs = [full + 6]
        for svc in services:
            chrs += strchr_for(inst1, "inst._srv._udp.default.service.arpa.") if svc == S1 else strchr_for(inst2, "other._ipp._tcp.default.service.arpa.")
        chrs += [sub1 + 6] * 4
        mal = list(heap)
        if mal_fail_at is not None:
            mal[mal_fail_at] = 0
        dele = []
        for svc, d in zip(services, deleted):
            dele += list(d)
        nexttxt = ([0] * len(txt) + [23] + txt + [23]) * 2
        sc = {"otSrpServerHostGetFullName": [full], "strchr": chrs, "malloc": mal,
              "mdns_hostname_get": [[host_status, 0, b"myhost\0".hex()]], "mdns_hostname_exists": [exists],
              "otSrpServerHostGetAddresses": [[addrs, 1, bytes([n_addr]).hex()]], "strcasecmp": [casecmp],
              "mdns_delegate_hostname_set_address": [delegate], "mdns_delegate_hostname_add": [delegate],
              "convert_to_ot_srp_error_code": [host_convert, convert, convert, convert],
              "otSrpServerHostGetNextService": list(services) + [0],
              "otSrpServerServiceGetInstanceName": [inst1 if svc == S1 else inst2 for svc in services],
              "mdns_service_exists_with_instance": [svc_exists] * 2, "otSrpServerServiceIsDeleted": dele,
              "mdns_service_remove_for_host": [remove],
              "otSrpServerServiceGetTxtData": [[BUF[4], 1, pack("<H", 12).hex()]] * 2, "otDnsGetNextTxtEntry": nexttxt,
              "otSrpServerServiceGetPort": [5353] * 2, "mdns_service_port_set_for_host": [port_err],
              "mdns_service_txt_set_for_host": [txt_err], "mdns_service_add_for_host": [add_err],
              "otSrpServerServiceGetNumberOfSubTypes": [n_sub] * 2,
              "otSrpServerServiceGetSubTypeServiceNameAt": [sub1 if sub_ptr else 0] * 4,
              "mdns_service_subtype_update_multiple_items_for_host": [sub_err]}
        cases.append({"seed": 0, "args": [7, BUF[2]], "high": [], "writes": texts, "script": sc})
    add()
    add(n_addr=0)
    add(mal_fail_at=0)
    add(mal_fail_at=1)
    add(host_status=0, casecmp=0)
    add(host_status=0, casecmp=1, exists=1)
    add(delegate=5, host_convert=7)
    add(services=())
    add(services=(S2,), deleted=((1, 1),), remove=261)
    add(services=(S2,), deleted=((1, 1),), remove=5)
    add(services=(S2,), deleted=((1, 0),))
    add(txt=[])
    add(mal_fail_at=2)              # TXT item array
    add(svc_exists=1)
    add(svc_exists=1, port_err=3, convert=2)
    add(svc_exists=1, txt_err=3, convert=2)
    add(add_err=4, convert=9)
    add(n_sub=0)
    add(n_sub=2)
    add(sub_ptr=False)
    add(sub_err=6, convert=1)
    add(sub_err=6, convert=1, n_sub=0)
    add(mal_fail_at=19)
    add(mal_fail_at=20)
    add(mal_fail_at=21)
    add(txt=[ent(0, raw_kv, 6)] * 2 + [ent(key1, val1, 3)])
    add(txt=[ent(0, raw_bad, 7), ent(0, raw_eq2, 2)])               # every TXT entry discarded
    add(txt=[ent(0, raw_eq2, 2), ent(0, raw_kv2, 2), ent(0, raw_kvlong, 72), ent(0, raw_kv, 6)])
    for k in range(3, 24):
        add(mal_fail_at=k)
        add(mal_fail_at=k, txt=[ent(0, raw_kv, 6), ent(key1, val1, 3)])
    return cases


def mcast_filter():
    """esp_openthread_mcast_filter(src, dst, in_netif, out_netif): src/dst are the 20-byte
    ip6_addr_t copies (addr[4], zone @16) esp_openthread_multicast_forward_packet passes, the
    netifs non-NULL. Cache entry {next; prev; src (20) @8; dst (20) @28; in @48; out @52}, 56 bytes.
    Every address byte is distinct, so a load or store at a neighbouring offset reads other bytes."""
    head = ARENA + 4684
    src, dst, n_in, n_out = BUF[0], BUF[1], BUF[2], BUF[3]
    src_b = bytes([0xfd]) + bytes(range(0x11, 0x20)) + bytes([0x02, 0, 0, 0])
    dst_b = bytes([0xff, 0x05]) + bytes(range(0x31, 0x3f)) + bytes([0x03, 0, 0, 0])
    pool = [BUF[4] + 0x40 + 56 * i for i in range(10)]

    def entry(at, nxt, s, d, i, o, prev=0):
        return w(at, pack("<II", nxt, prev) + s + d + pack("<II", i, o))

    def near(k):
        # Differs from (src, dst) in word k only (k 0-3 source, 4-7 destination).
        s, d = bytearray(src_b), bytearray(dst_b)
        (s if k < 4 else d)[4 * (k & 3) + 1] ^= 0x80
        return bytes(s), bytes(d)
    cases = []

    def add(match_in, match_out):
        writes = [w(src, src_b), w(dst, dst_b), w(head, pack("<I", pool[0]))]
        for k in range(8):
            writes.append(entry(pool[k], pool[k + 1], *near(k), n_in, n_out))
        writes.append(entry(pool[8], 0, src_b, dst_b, match_in, match_out))
        cases.append({"seed": 4, "args": [src, dst, n_in, n_out], "high": [], "writes": writes, "script": {}})
    add(n_in, n_out)            # eight near misses, then a hit: timer re-armed on the hit entry
    add(n_in ^ 0x40, n_out)     # hit on addresses, input netif differs: 0
    add(n_in, n_out ^ 0x40)     # output netif differs: 0
    # Miss on a one-entry list: a new entry is linked in front of the old head (prev set).
    new = BUF[5] + 0x40
    old = pool[9]
    s, d = near(2)
    cases.append({"seed": 4, "args": [src, dst, n_in, n_out], "high": [],
                  "writes": [w(src, src_b), w(dst, dst_b), w(head, pack("<I", old)), entry(old, 0, s, d, n_in, n_out),
                             w(new, bytes(56))],
                  "script": {"heap_caps_calloc": [new]}})
    # Miss on an empty list: the new entry becomes the only one.
    cases.append({"seed": 4, "args": [src, dst, n_in, n_out], "high": [],
                  "writes": [w(src, src_b), w(dst, dst_b), w(head, pack("<I", 0)), w(new, bytes(56))],
                  "script": {"heap_caps_calloc": [new]}})
    return cases


MANUAL = {
    "handle_host_update": srp_host_update(),
    "_ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t": discovery_process(),
    "_ZL26handle_discovery_subscribePvPKc": discovery_subscribe(),
    "_ZN8Resolver5QueryEP22otPlatDnsUpstreamQueryPK9otMessage": resolver_query(),
    "esp_openthread_multicast_forward_packet": mcast_forward(),
    "alloc_txt_list_with_explicit_value_len": txt_alloc(),
    "_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh": resolver_alloc(),
    "nat64_netif_init": nat64_netif_init(),
    "icmp6_recv_second_handler": second_icmp6_recv(),
    "_ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr": nat64_translate(),
    "otPlatInfraIfSendIcmp6Nd": infra_send_nd(),
    "_ZN3idf10TcpSession9ForwardV4EPht": tcp_forward(4),
    "_ZN3idf10TcpSession9ForwardV6EPht": tcp_forward(6),
    "_ZN3idf10UdpSession17OnDestUdpReceivedEP4pbuf": udp_dest_received(),
    "_ZL19netif_init_internalP5netif": netif_init_internal(),
    "_ZL29get_openthread_netif_ip6_addrv": ot_netif_ip6_addrs(),
    "_ZL22append_to_query_resultP15pending_query_tP13mdns_result_s": append_query_result(),
    "_ZN3idf10TcpSession17FindNextLocalPortEv": tcp_next_port(),
    "_ZN3idf11IcmpSession11FindSessionERK8ip6_addrtRK8ip4_addr": icmp_find_ip6(),
    "esp_openthread_multicast_listener_add": listener_add_remove("add"),
    "esp_openthread_multicast_listener_remove": listener_add_remove("remove"),
    "send_mldv2_report_netif": mldv2_report(),
    "esp_openthread_mcast_filter": mcast_filter(),
    "esp_openthread_route_table_add_route_entry": route_add(),
    "esp_openthread_route_table_remove_route_entry": route_remove("remove"),
    "route_table_remove_all_routes": route_remove("all"),
    "route_timeout_handler": route_remove("timeout"),
    "lwip_hook_ip6_route": ip6_route(),
    "handle_mldv2_input": mldv2_input(),
    "icmp6_raw_recv_handler": icmp6_raw_recv(),
    "_ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr": raw_recv("tcp"),
    "_ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr": raw_recv("icmp"),
    "_ZN8Resolver6DeinitEv": resolver("deinit"),
    "_ZN8Resolver11UpdateFdSetEP33esp_openthread_mainloop_context_t": resolver("fdset"),
    "_ZN8Resolver7ProcessEPK33esp_openthread_mainloop_context_t": resolver("process"),
    "_ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery": resolver("close"),
    "skip_ipv6_header_and_extensions": skip_ext(),
    "lwip_hook_ip6_input": hook_ip6_input(),
    "_ZN3idf10TcpSession23remove_all_tcp_sessionsEv": remove_all("tcp", "_ZN3idf10TcpSession5CloseEv"),
    "_ZN3idf10UdpSession23remove_all_udp_sessionsEv": remove_all("udp", "_ZN3idf10UdpSession5CloseEv"),
    "_ZN3idf11IcmpSession24remove_all_icmp_sessionsEv": remove_all("icmp", "_ZN3idf11IcmpSession5CloseEv"),
}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, cases in MANUAL.items():
        (out / f"{name}.json").write_text(json.dumps({"name": name, "manual": True, "missing": [], "cases": cases}) + "\n")
    print(len(MANUAL), "functions")
