#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Search drawn cases for libmesh bodies whose real inputs case_search.py cannot reach.

Two kinds of body so far: those that loop over the scan results (esp_mesh_scan_done,
esp_mesh_scan_done_get_channel), and those whose generic cases never pass the pointer
arguments the retail callers pass (esp_mesh_pack_multi_routing_table: the generic cases
give it a1 = 0, so it always returns at the NULL-argument check).

Scan-result bodies:

The generic wave51 stubs never hand a caller an AP, so the loop body of
esp_mesh_scan_done was never executed. wave51_callbacks.SCAN_FEED_* (opt-in by a magic
word) makes the esp_wifi_scan_sort_get_cur_ap_info/_record stubs behave like the
net80211 getters over a small table of sorted BSS entries. case_search.py cannot find
these cases by itself: the stubs read the table from Python, not by guest loads, so the
table is never among the words it mutates.

This search draws domain-valid feed tables and state (values below, argued in the
commit), runs the pinned retail body and keeps a case only when retail returns cleanly
and reaches a branch outcome no earlier case reached. The retail body is the only
oracle that chooses cases; the candidate C is run on each kept case only to report
divergences. Kept cases are appended to mesh_cases/<name>.json (after the existing
searched cases, whose order and content are unchanged), so the verifier replays them in
the same order.

  uv run --script oracle/rv32/mesh_draw_search.py NAME --source FILE.c [--iters N] [--write]
"""
import argparse
import json
import random
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case_search as CS  # noqa: E402
import wave50_callbacks as W50  # noqa: E402
import wave51_callbacks as W  # noqa: E402  (the feed constants live here)

V = CS.V
ARENA = CS.ARENA
CB = W  # this target's family callbacks (layout and RET slots); set in main()
L = W.LAYOUT
FEED_TARGETS = W.SCAN_FEED_TARGETS | W50.SCAN_FEED_TARGETS
FAMILY50 = W50.SCAN_FEED_TARGETS | {"esp_mesh_pack_multi_routing_table"}
DRAWN = FEED_TARGETS | {"esp_mesh_pack_multi_routing_table", "esp_mesh_parent_select",
                        "mesh_wifi_event_cb", "mesh_parent_select_done"}


SYMS = {}  # arena offsets of data symbols, from the built retail image (set in main())


def off(sym, k=0):
    """Arena offset of a data symbol as the image links it. LAYOUT entries without a
    section (g_mesh_topology, g_log_level, g_mesh_is_root, ...) are PROVIDEd by the
    linker script at other addresses, so LAYOUT's offset is not where the body reads."""
    return SYMS[sym] + k if sym in SYMS else L[sym][1] + k


def image_symbols(elf):
    from elftools.elf.elffile import ELFFile
    out = {}
    with open(elf, "rb") as f:
        for sym in ELFFile(f).get_section_by_name(".symtab").iter_symbols():
            v = sym["st_value"]
            if sym.name in L and ARENA <= v < ARENA + 0x4000:
                out[sym.name] = v - ARENA
    return out


def ret(cb):
    return CB.RET_MAP[cb] - ARENA


def put(mem, o, data):
    mem[o:o + len(data)] = data


def draw_pack_multi(rng, mem, args, topo):
    """esp_mesh_pack_multi_routing_table(10, option, mesh_multi_send_ack): the only retail
    caller, esp_mesh_send_rtable_ack, passes the constant 10, its 7-byte option buffer
    and the global multi-ACK state. Fill the child table (g_mesh_conn, 10 x 64 bytes,
    flag bit 0 of +6 = associated), the sub-child counts and arrays (mesh_route_table:
    10 u16 counts, then 10 array pointers), the paging state and the packed
    announcement mesh_pack_rmv_announcement returns (a buffer large enough for one page
    of route_limit() addresses, or NULL)."""
    put(mem, off("g_mesh_is_root"), struct.pack("<I", 0 if rng.random() < 0.9 else 1))
    put(mem, off("g_mesh_topology"), struct.pack("<I", topo))
    put(mem, off("g_log_level"), struct.pack("<I", rng.choice((0, 3, 5))))
    conn = off("g_mesh_conn")
    rt = off("mesh_route_table")
    big = rng.random() < 0.5  # enough sub-children to need more than one page
    arrays = (0x1000, 0x1400, 0x2000)  # readable arena data used as sub-child MAC arrays
    for i in range(10):
        e = bytearray(64)
        e[0:6] = bytes([0x30, 0xae, 0xa4, 2, i, rng.randrange(256)])
        e[6] = 1 if rng.random() < 0.6 else 0
        put(mem, conn + 64 * i, e)
        count = rng.choice((0, 0, 1, 3, 40, 80, 150)) if big else rng.choice((0, 0, 1, 2, 5))
        put(mem, rt + 2 * i, struct.pack("<H", count))
        ptr = 0 if rng.random() < 0.15 else ARENA + rng.choice(arrays) + 6 * rng.randrange(8)
        put(mem, rt + 40 + 4 * i, struct.pack("<I", ptr))
    state = args[2] - ARENA
    mem[state + 6] = rng.choice((0, 0, 1, 2, 3, 0x7f, 0x80, 0x81, 0xff))
    put(mem, state + 8, struct.pack("<H", rng.choice((0, 0, 139, 162, 278, 300))))
    mem[state + 10] = rng.choice((0, 0, 0, 1, 2, 5, 9))
    put(mem, state + 12, struct.pack("<H", rng.choice((0, 0, 1, 2, 30))))
    packed = 0 if rng.random() < 0.1 else ARENA + 0x3100
    put(mem, ret("mesh_pack_rmv_announcement"), struct.pack("<I", packed))


def draw_parent_select(rng, mem, args, topo):
    """esp_mesh_parent_select(request, arg1): mesh_nwk_task_main passes two pointers
    into its task state (the scan-done request: u16 kind, flags at +2 +3 +5 +6). The
    callees that pick a parent (mesh_nwk_process_nvs_settings, mesh_select_router,
    mesh_select_parent) return a node of the parent map list or NULL; a node starts
    with the 108-byte AP record (+44 rssi, +92 mesh IE pointer, NULL for the router)."""
    put(mem, off("g_log_level"), struct.pack("<I", rng.choice((0, 3, 5))))
    req = args[0] - ARENA
    put(mem, req, struct.pack("<H", rng.choice((0, 1, 2, 2))))
    for k in (2, 3, 5, 6):
        mem[req + k] = rng.choice((0, 0, 1))
    put(mem, off("mesh_ps_cnt"), struct.pack("<HHBB", rng.choice((0, 1, 5)), rng.choice((0, 2)), rng.choice((0, 3)), rng.choice((0, 4))))
    mem[off("s_history_root_backoff")] = rng.choice((0, 0, 1))
    mem[off("s_parent_map_list", 4)] = rng.choice((0, 1, 1, 2))
    mem[off("s_parent_idle_list", 4)] = rng.choice((0, 0, 1))
    put(mem, off("g_mesh_ext_vote_state"), struct.pack("<I", rng.choice((0, 1, 3))))
    put(mem, off("retry_attemps"), struct.pack("<I", rng.choice((0, 1, 5))))
    put(mem, off("g_mesh_cfg_attemps"), struct.pack("<I", rng.choice((1, 2, 15))))
    put(mem, off("s_vote_ps_times"), struct.pack("<I", rng.choice((0, 1, 14, 20))))
    put(mem, off("s_extra_scan_attempts"), struct.pack("<I", rng.choice((0, 0, 10))))
    put(mem, off("mesh_w51_max_voter_num_33"), struct.pack("<I", rng.choice((0, 0, 3))))
    mem[off("mesh_w51_s_final_struggle_32")] = rng.choice((0, 1))
    put(mem, off("g_mesh_cfg_vote_percent"), struct.pack("<f", rng.choice((0.9, 0.5))))
    put(mem, off("g_mesh_self_map_addr"), bytes([0x30, 0xae, 0xa4, 0, 0, 9]))
    rc = bytearray(10)
    rc[0:6] = bytes([0x30, 0xae, 0xa4, 0, 1, rng.choice((1, 9))])
    rc[6] = rng.choice((0xb0, 0xc4, 0xd8))
    rc[7] = rng.choice((0, 3))
    put(mem, off("s_mesh_rcandidate"), rc)
    node = 0x2b00
    rec = bytearray(160)
    rec[0:6] = bytes([0x24, 0x0a, 0xc4, 0, 0, rng.choice((1, 2))])
    rec[44] = rng.choice((0xb0, 0xc4, 0xd8))
    if rng.random() < 0.5:
        put(rec, 92, struct.pack("<I", ARENA + node + 112))  # a mesh IE right after the record
    put(mem, node, rec)
    nvs = rng.random() < 0.3
    picks = {"mesh_nwk_process_nvs_settings": ARENA + node if nvs else 0,
             "mesh_select_router": ARENA + node if rng.random() < 0.7 else 0,
             "mesh_select_parent": ARENA + node if rng.random() < 0.7 else 0}
    for cb, v in picks.items():
        put(mem, ret(cb), struct.pack("<I", v))
    for cb in ("esp_mesh_is_switch_parent", "esp_mesh_match_self", "esp_mesh_is_roots_found",
               "esp_mesh_ap_list_find_invalid"):
        put(mem, ret(cb), struct.pack("<I", rng.choice((0, 1))))
    for cb in ("esp_mesh_set_parent_candidate_config", "mesh_parent_select_done"):
        put(mem, ret(cb), struct.pack("<I", rng.choice((0, 0, 0x4004))))


def draw_parent_votes(rng, mem, args, topo):
    """esp_mesh_parent_select with the vote-count feed (wave51_callbacks VOTE_FEED_*,
    evidence/libmesh-votes-01): draw_parent_select's state, then the deltas the
    two vote callees add to the caller's u16 counters, in the retail callees' range:
    mesh_find_root_competitor adds d_votes <= d_voters (one esp_mesh_compute_votes per
    candidate node: +1 voter, +1 vote when the node votes for this node);
    mesh_process_root_candidate adds (0, 0), (0, 1) or (1, 1) (its own IE). The vote
    globals then take values their writers produce: the running maximum of voters
    (max_voter_num, esp_mesh_parent_select), the attempt counters (esp_mesh_set_attempts
    accepts any non-negative scan count; esp_mesh_parent_select adds the extra attempts,
    10 or 30 + the overrun) and the vote percentage (esp_mesh_set_vote_percentage
    accepts (0, 1])."""
    draw_parent_select(rng, mem, args, topo)
    ft = rng.choice((0, 0, 1, 2, 3, 4, 6, 9, 20))
    fv = rng.choice((0, ft, ft, rng.randint(0, ft)))
    pv, pt = rng.choice(((0, 0), (0, 1), (1, 1)))
    put(mem, W.VOTE_FEED_OFF, struct.pack("<IHHHH", W.VOTE_FEED_MAGIC, fv, ft, pv, pt))
    mem[off("s_parent_map_list", 4)] = rng.choice((1, 2, 2, 3))
    mem[off("s_parent_idle_list", 4)] = rng.choice((0, 1))
    put(mem, off("mesh_w51_max_voter_num_33"), struct.pack("<I", rng.choice((0, 1, 3, 9, 30, 70))))
    put(mem, off("g_mesh_cfg_attemps"), struct.pack("<I", rng.choice((1, 2, 15, 25, 45))))
    put(mem, off("s_vote_ps_times"), struct.pack("<I", rng.choice((0, 1, 14, 15, 20, 45))))
    put(mem, off("retry_attemps"), struct.pack("<I", rng.choice((0, 1, 14))))
    put(mem, off("s_extra_scan_attempts"), struct.pack("<I", rng.choice((0, 0, 10, 30))))
    put(mem, off("g_mesh_cfg_vote_percent"), struct.pack("<f", rng.choice((0.9, 0.5, 1.0, 0.75))))
    # Own IE flags: mesh_check_rc_expire (mesh_parent.o +0x1ba) sets bit 4 ("expire").
    mem[off("g_mesh_ie", 30)] = rng.choice((0, 0x10))
    req = args[0] - ARENA
    mem[req + 3] = rng.choice((0, 0, 0, 1))
    mem[req + 5] = rng.choice((0, 0, 0, 1))


def vote_boundary_key(mem, result):
    """For --boundary: the relations between esp_mesh_parent_select's vote inputs that its
    vote tests compare at their boundaries, or None when retail did not reach the vote
    path (no mesh_process_root_candidate call). The relations are computed from the
    case's own inputs only (feed deltas, max_voter_num, s_vote_ps_times + 1 against the
    attempt limit, the vote ratio against the percentage); retail still decides whether
    the case runs cleanly, and the candidate C never chooses one."""
    if not any(isinstance(c, tuple) and c and c[0] == "mesh_process_root_candidate" for c in result[2]):
        return None
    _, fv, ft, pv, pt = struct.unpack_from("<IHHHH", mem, W.VOTE_FEED_OFF)
    find = mem[off("s_parent_map_list", 4)] != 1 or mem[off("s_parent_idle_list", 4)] != 0
    votes, voters = (fv if find else 0) + pv, (ft if find else 0) + pt
    mx = max(struct.unpack_from("<i", mem, off("mesh_w51_max_voter_num_33"))[0], voters)
    tries = struct.unpack_from("<i", mem, off("s_vote_ps_times"))[0] + 1
    limit = struct.unpack_from("<i", mem, off("g_mesh_cfg_attemps"))[0]
    pct = struct.unpack_from("<f", mem, off("g_mesh_cfg_vote_percent"))[0]
    sign = lambda x: (x > 0) - (x < 0)
    ratio = sign(votes / voters - pct) if voters else None
    return (sign(3 * voters - mx), votes == voters, votes == 0, sign(tries - limit), ratio, (fv, ft) != (0, 0))


PATH_KEYED = {"mesh_wifi_event_cb", "mesh_parent_select_done"}


def _sign(x):
    return (x > 0) - (x < 0)


def wifi_event_key(mem, args, walk):
    """For --boundary on mesh_wifi_event_cb: the case's path plus the relations its tests
    and its message depend on, computed from the case's own inputs: the event id, the
    disconnect counter against the two limits (6, 12) and the healing limit
    (delay / auth time, retail's div), the vote-scan count against 14, the log level
    against 2 and the data words the handler branches on."""
    u32 = lambda o: struct.unpack_from("<I", mem, o)[0]
    wid, d = args[2], args[3] - ARENA
    count = (u32(off("s_sta_discnx_times")) + 1) & 0xffffffff
    count = count - (1 << 32) if count >= 1 << 31 else count
    delay = struct.unpack_from("<i", mem, off("g_mesh_root_healing_delay"))[0]
    auth = u32(ret("mesh_sta_auth_expire_time"))
    limit = delay // auth if delay >= 0 else delay
    return (walk, wid, _sign(count - 6), _sign(count - 12), _sign(delay), _sign(limit), _sign(count - limit),
            mem[d + 39] in (5, 201), _sign(u32(off("s_vote_scan_times")) - 14), u32(off("g_log_level")) > 2,
            mem[d + 5] != 0, mem[d + 7] != 0, u32(d) != 0)


def select_done_key(mem, args, walk):
    """For --boundary on mesh_parent_select_done: the case's path plus the relations its
    tests compare, from the case's own inputs: the node's rssi against the backoff
    threshold, its layer against 1 and g_mesh_max_layer, the backoff count, the router
    bssid and the root-candidate address against zero, the log level against 2."""
    node = args[0] - ARENA
    ie_p, rie_p = struct.unpack_from("<II", mem, node + 92)
    topo = struct.unpack_from("<I", mem, off("g_mesh_topology"))[0]
    layer = (struct.unpack_from("<H", mem, node + 102)[0] if topo else mem[ie_p - ARENA + 15]) if ie_p else 0
    mx = struct.unpack_from("<H", mem, off("g_mesh_max_layer"))[0]
    thr = struct.unpack_from("<i", mem, off("g_mesh_cfg_switch_parent", 16))[0]
    rssi = struct.unpack_from("<b", mem, node + 44)[0]
    rc = bytes(mem[ie_p - ARENA + 31:ie_p - ARENA + 37]) if ie_p else b""
    bssid = bytes(mem[rie_p - ARENA + 7:rie_p - ARENA + 13]) if rie_p else b""
    key = (walk, _sign(rssi - thr), layer == 1, _sign(layer - mx), mem[off("mesh_w51_cnx_backoff_30")],
           rc == bytes(6), bssid == bytes(6), struct.unpack_from("<I", mem, off("g_log_level"))[0] > 2)
    fed = W.router_feed_snapshot(mem)
    if fed is None or not rie_p:
        return key
    # --router: which bytes of the fed BSSID differ from the router sub-IE's (first, last).
    diff = [k for k in range(6) if fed[k] != bssid[k]]
    return key + ((diff[0], diff[-1]) if diff else None,)


def boundary_key(name, mem, args, result, walk):
    if name == "mesh_wifi_event_cb":
        return wifi_event_key(mem, args, walk)
    if name == "mesh_parent_select_done":
        if W.router_feed_snapshot(mem) is not None and not any(
                isinstance(c, tuple) and c and c[0] == "esp_mesh_get_router_bssid" for c in result[2]):
            return None  # --router: keep fed cases for the feed's call only
        return select_done_key(mem, args, walk)
    return vote_boundary_key(mem, result)


def draw_get_channel(rng, mem, args, topo):
    """esp_mesh_scan_done_get_channel(event, &out[5], &channel_flag, scan_router): the
    pointers mesh_nwk_process_scan_done passes, its u8 flag, and a feed table."""
    put(mem, off("g_mesh_topology"), struct.pack("<I", topo))
    put(mem, off("g_log_level"), struct.pack("<I", rng.choice((0, 3, 5))))
    put(mem, off("mesh_w50_scan_times_3"), struct.pack("<I", rng.choice((0, 7))))
    put(mem, off("g_mesh_rt_capacity"), struct.pack("<I", rng.choice((0, 1, 10, 300))))
    mesh_id = bytes(rng.choice((0, 0x11, 0x77)) for _ in range(6))
    put(mem, off("g_mesh_ie", 8), mesh_id)
    mem[off("g_mesh_ie", 30)] = rng.randrange(256)
    ssid = (b"router-ssid-" + bytes([0x41 + rng.randrange(3)]))
    cfg_ssid = ssid if rng.random() < 0.7 else b"other"
    put(mem, off("g_mesh_ext_cfg", 12), cfg_ssid.ljust(32, b"\0"))
    mem[off("g_mesh_ext_cfg", 44)] = len(cfg_ssid)
    router = bytes([0x24, 0x0a, 0xc4, 0, 0, rng.choice((1, 2))])
    put(mem, off("g_mesh_ext_cfg", 190), router)
    mem[off("g_mesh_ext_cfg", 196)] = rng.randrange(4)
    put(mem, off("g_mesh_ext_cfg", 51), (b"password" if rng.random() < 0.5 else b"").ljust(64, b"\0"))
    mem[off("g_mesh_ext_cfg", 4)] = rng.choice((0, 1, 6))
    for cb in ("esp_mesh_is_same_router", "esp_mesh_is_root_conflicts_allowed"):
        put(mem, ret(cb), struct.pack("<I", rng.choice((0, 1, 1))))
    put(mem, ret("mesh_malloc"), struct.pack("<I", 1))
    mem[args[0] - ARENA + 1] = rng.choice((1, 6, 13))
    n = rng.choice((1, 2, 3, 3))
    base = W.SCAN_FEED_OFF
    put(mem, base, struct.pack("<II", W.SCAN_FEED_MAGIC, n))
    for i in range(n):
        e = bytearray(W.SCAN_FEED_ENTRY)
        e[0:6] = router if rng.random() < 0.5 else bytes([0x30, 0xae, 0xa4, 1, i, rng.choice((7, 8, 9))])
        s_ = ssid if rng.random() < 0.7 else b"neighbour"
        e[6] = len(s_)
        e[7:7 + len(s_)] = s_
        e[39] = rng.choice((1, 6, 11))
        e[40] = rng.choice((0, 1, 2))
        e[41] = rng.choice((0x88, 0xc4, 0xd8, 0xe2))
        e[42] = rng.choice((0, 0, 3, 4))
        e[43] = rng.choice((0, 0, 1, 3, 3, 2))
        ie = bytearray(rng.randrange(256) if rng.random() < 0.1 else 0 for _ in range(62))
        ie[7] = rng.choice((0, 1, 1, 2, 3, 4))
        ie[8:14] = mesh_id if rng.random() < 0.8 else bytes([0x22] * 6)
        put(ie, 20, struct.pack("<H", rng.choice((0, 1, 5, 10, 300))))
        ie[30] = rng.randrange(256) if rng.random() < 0.5 else rng.choice((0, 8))
        e[44:106] = ie
        e[106:119] = bytes(rng.randrange(256) for _ in range(13))
        put(mem, base + 8 + i * W.SCAN_FEED_ENTRY, e)


def draw_wifi_event_cb(rng, mem, args, topo):
    """mesh_wifi_event_cb(arg, base, id, data) (libmesh-unreached-01). mesh.o registers it
    with esp_event_handler_register for WIFI_EVENT and WIFI_MESH_EVENT, any id, so the event
    loop passes the id and a pointer to the posted event data. Ids are those its own jump
    tables and wifi_event_id2str (mesh_utilities.o, `li 68; bltu`) know, 0..68; the data is
    the posted structure: wifi_event_sta_disconnected_t for 5 (reason u8 at +39, which this
    body reads with lbu), wifi_event_ap_staconnected_t (+7 is_mesh_child) for 14 and the
    blob-internal 68, 12-byte payloads for 56..59. State globals take their writers' values:
    is_root, self_organized, root_fixed, is_started are bools; topology TREE/CHAIN;
    g_mesh_ie[15] and g_mesh_chain+2 a layer; g_mesh_root_healing_delay any int
    (esp_mesh_set_root_healing_delay stores a0 unchecked); mesh_sta_auth_expire_time returns
    1000 on a root, else 1200 or 1500 plus 500 per connection attempt past 3 (never <= 0);
    the counters are what this body and its siblings store (s_sta_discnx_times counts up
    from 0, last_event_id is the previous id)."""
    wid = args[2]
    data = args[3] - ARENA
    put(mem, off("g_log_level"), struct.pack("<I", rng.choice((0, 3, 5))))
    put(mem, off("g_mesh_topology"), struct.pack("<I", topo))
    mem[off("g_mesh_is_root")] = rng.choice((0, 1))
    put(mem, off("g_mesh_self_organized"), struct.pack("<I", rng.choice((0, 1, 1))))
    mem[off("g_is_root_fixed")] = rng.choice((0, 0, 1))
    mem[off("g_mesh_is_started")] = rng.choice((0, 1, 1))
    put(mem, off("mesh_w51_last_event_id_1"), struct.pack("<I", rng.choice((0, 1, 4, 5, 5, 14))))
    put(mem, off("s_sta_discnx_times"), struct.pack("<I", rng.choice((0, 1, 5, 6, 7, 11, 12, 13, 20))))
    put(mem, off("s_vote_scan_times"), struct.pack("<I", rng.choice((0, 14, 15, 30))))
    mem[off("g_mesh_ie", 15)] = rng.choice((1, 2, 2, 3, 6))
    put(mem, off("g_mesh_chain"), struct.pack("<HH", rng.choice((0, 5)), rng.choice((1, 2, 2, 3))))
    put(mem, off("g_mesh_root_healing_delay"), struct.pack("<i", rng.choice((-1, 0, 500, 1000, 6000, 12000))))
    put(mem, ret("mesh_sta_auth_expire_time"), struct.pack("<I", rng.choice((1000, 1200, 1500, 2000))))
    router = bytes([0x24, 0x0a, 0xc4, 0, 0, rng.choice((1, 2))])
    mem[off("g_mesh_ext_cfg", 196)] = rng.randrange(4)
    mem[off("g_mesh_ext_cfg", 115)] = rng.choice((0, 1))
    put(mem, off("g_mesh_ext_cfg", 45), rng.choice((bytes(6), router)))
    # The configured router (mesh_cfg_t copy): ssid at +12 with its length at +44, bssid at +190.
    put(mem, off("g_mesh_ext_cfg", 12), b"router-ssid-A".ljust(32, b"\0"))
    mem[off("g_mesh_ext_cfg", 44)] = 13
    put(mem, off("g_mesh_ext_cfg", 51), rng.choice((b"password", b"")).ljust(64, b"\0"))
    put(mem, off("g_mesh_ext_cfg", 190), bytes([0x24, 0x0a, 0xc4, 0, 0, rng.choice((1, 2, 3))]))
    put(mem, off("MESH_ZERO_ADDR"), bytes(6))
    d = bytearray(48)
    if wid == 5:
        ssid = b"router-ssid-A"
        d[0:len(ssid)] = ssid
        d[32] = len(ssid)
        d[33:39] = router
        d[39] = rng.choice((201, 201, 5, 5, 2, 8, 15, 200, 202))
        d[40] = rng.choice((0xb0, 0xc4, 0xd8))
    elif wid in (14, 68):
        d[0:6] = bytes([0x30, 0xae, 0xa4, 2, 0, rng.choice((1, 2))])
        d[6] = rng.choice((1, 2, 10))
        d[7] = rng.choice((0, 1))
        d[8:11] = bytes(rng.randrange(256) for _ in range(3))
    else:
        d[0:48] = bytes(rng.randrange(256) for _ in range(48))
    put(mem, data, d)


def draw_parent_select_done(rng, mem, args, topo):
    """mesh_parent_select_done(node, votes, voters) (libmesh-unreached-01). Its one retail
    caller, esp_mesh_parent_select, passes the chosen node of the parent map list (an
    esp_mesh_ap_enqueue node: the 108-byte AP record, +44 rssi, +48 authmode, +92 a copy of
    the 58-byte mesh IE or NULL for the router, +96 a copy of the 13-byte router sub-IE or
    NULL, each copied only when the scan record had it, +100/+102 the chain capacity and
    layer) and its u16 vote counters (printed only). Globals take their writers' values:
    topology TREE/CHAIN, g_mesh_max_layer 2..25 (esp_mesh_set_max_layer), the switch-parent
    backoff RSSI (+16, esp_mesh_set_switch_parent_paras), the backoff count this body and
    esp_mesh_parent_select store (0..3 before the increment), bools for root_fixed and
    ps_type, and mesh_malloc returns a 184-byte buffer or NULL."""
    put(mem, off("g_log_level"), struct.pack("<I", rng.choice((0, 3, 5))))
    put(mem, off("g_mesh_topology"), struct.pack("<I", topo))
    put(mem, off("g_mesh_init_ps_type"), struct.pack("<I", rng.choice((0, 1))))
    mem[off("g_is_root_fixed")] = rng.choice((0, 1))
    put(mem, off("g_mesh_max_layer"), struct.pack("<H", rng.choice((2, 3, 6, 25))))
    put(mem, off("g_mesh_cfg_switch_parent", 16), struct.pack("<i", rng.choice((-78, -60, -90))))
    mem[off("mesh_w51_cnx_backoff_30")] = rng.choice((0, 1, 2, 3))
    mem[off("g_mesh_ext_cfg", 196)] = rng.randrange(4)
    ssid = b"router-ssid-A"
    put(mem, off("g_mesh_ext_cfg", 12), (ssid if rng.random() < 0.7 else b"other").ljust(32, b"\0"))
    put(mem, off("g_mesh_ext_cfg", 200), struct.pack("<I", rng.choice((0, 3, 4))))
    put(mem, off("g_mesh_chain"), struct.pack("<HH", rng.choice((0, 5)), rng.choice((1, 2))))
    mem[off("g_mesh_ie", 15)] = rng.choice((1, 2, 3))
    mem[off("g_mesh_ie", 29)] = rng.choice((0, 0xc4))
    mem[off("g_mesh_ie", 30)] = rng.randrange(256)
    # Own IE fields the body overwrites, at values their writers leave: type (+7), mesh id
    # (+8..13), and the root-candidate vote words (+44..+50) that mesh_process_root_candidate
    # and esp_mesh_compute_my_votes store.
    mem[off("g_mesh_ie", 7)] = rng.choice((1, 2, 3))
    put(mem, off("g_mesh_ie", 6), bytes([rng.choice((0, 1)), 0, 0x77, 0x77, 0x77, 0x77, 0x77, 0x77]))
    put(mem, off("g_mesh_ie", 44), bytes(rng.choice((0, 1, 2, 3)) for _ in range(7)))
    # Own IE: its root candidate (+31..+36 address, +37 rssi, mesh_set_root_candidate_ie)
    # and the flag bytes +24..+26 an earlier selection left.
    put(mem, off("g_mesh_ie", 31), rng.choice((bytes(6), bytes([0x30, 0xae, 0xa4, 0, 2, 7]))) + bytes([rng.choice((0, 0xc4))]))
    put(mem, off("g_mesh_ie", 24), bytes(rng.choice((0, 1)) for _ in range(3)))
    put(mem, off("g_mesh_ext_vote_state"), bytes([rng.randrange(4), rng.randrange(4)]))
    # The rest of the configured router and mesh AP settings: router password (+51..114),
    # AP password (+116..179), max connections (+180), router bssid (+190..195, zero until
    # set) next to its flags (+196).
    put(mem, off("g_mesh_ext_cfg", 51), rng.choice((b"password", b"")).ljust(64, b"\0"))
    put(mem, off("g_mesh_ext_cfg", 116), rng.choice((b"meshpassword", b"")).ljust(64, b"\0"))
    mem[off("g_mesh_ext_cfg", 180)] = rng.choice((6, 10))
    put(mem, off("g_mesh_ext_cfg", 190), rng.choice((bytes(6), bytes([0x24, 0x0a, 0xc4, 0x12, 0x34, 1]))))
    put(mem, off("mesh_ps_cnt"), struct.pack("<HHBB", rng.choice((0, 1, 5)), rng.choice((0, 2)), rng.choice((0, 3)), rng.choice((0, 4))))
    node = args[0] - ARENA
    rec = bytearray(116)
    router = rng.random() < 0.3
    rec[0:6] = bytes([0x24, 0x0a, 0xc4, 0, 0, 1]) if router else bytes([0x30, 0xae, 0xa4, 1, 0, rng.choice((1, 2))])
    rec[6:6 + len(ssid)] = ssid
    rec[39] = rng.choice((1, 6, 11))
    rec[44] = rng.choice((0xce, 0xba, 0xb0, 0xa6))
    put(rec, 48, struct.pack("<I", rng.choice((0, 3, 4))))
    ie_at, rie_at = ARENA + 0x2980, ARENA + 0x2b00
    put(rec, 92, struct.pack("<I", 0 if router else ie_at))
    put(rec, 96, struct.pack("<I", rie_at if rng.random() < 0.6 else 0))
    put(rec, 100, struct.pack("<HH", rng.choice((0, 3, 10)), rng.choice((1, 1, 2, 3, 24, 25))))
    put(mem, node, rec)
    ie = bytearray(58)
    ie[7] = rng.choice((1, 2, 3))
    ie[14] = rng.choice((0, 3, 10))
    ie[15] = rng.choice((1, 1, 2, 3, 24, 25))
    ie[17] = rng.choice((0, 3))
    ie[20:22] = bytes([rng.choice((0, 1, 5)), 0])
    ie[30] = rng.randrange(256)
    ie[31:37] = rng.choice((bytes(6), bytes([0x30, 0xae, 0xa4, 0, 1, 9])))
    ie[37] = rng.choice((0xb0, 0xc4))
    ie[57] = rng.randrange(256)
    put(mem, ie_at - ARENA, ie)
    rie = bytearray(13)
    rie[7:13] = rng.choice((bytes(6), bytes([0x24, 0x0a, 0xc4, 0, 0, 2])))
    put(mem, rie_at - ARENA, rie)
    put(mem, ret("esp_mesh_is_roots_found"), struct.pack("<I", rng.choice((0, 1))))
    put(mem, ret("mesh_malloc"), struct.pack("<I", 0 if rng.random() < 0.1 else ARENA + 0x3200))
    put(mem, ret("esp_wifi_disconnect"), struct.pack("<I", rng.choice((0, 0, 0x3002))))


def draw_router_feed(rng, mem, args):
    """--router (libmesh-callee-args-01): the router-BSSID feed (wave51_callbacks ROUTER_FEED_*)
    for mesh_parent_select_done's esp_mesh_get_router_bssid call. The value is the router
    BSSID net80211 holds: any BSSID the application configured (esp_mesh_set_config,
    esp_mesh_set_router_bssid) or the one an earlier selection stored (this body's own
    esp_mesh_set_router_bssid, mirrored at g_mesh_ext_cfg+190), and zero until one is set.
    Drawn relative to the parent's router sub-IE BSSID (+7) that the body compares it with:
    equal, one byte different (first, middle or last), mesh's own copy, or zero."""
    node = args[0] - ARENA
    rie_p = struct.unpack_from("<I", mem, node + 96)[0]
    target = bytes(mem[rie_p - ARENA + 7:rie_p - ARENA + 13]) if rie_p else bytes([0x24, 0x0a, 0xc4, 0, 0, 2])
    kind = rng.choice(("equal", "byte", "byte", "byte", "own", "zero"))
    if kind == "equal":
        value = target
    elif kind == "byte":
        k = rng.choice((0, 2, 5, 5))
        value = bytearray(target)
        value[k] ^= rng.choice((1, 0x80))
        value = bytes(value)
    elif kind == "own":
        value = bytes(mem[off("g_mesh_ext_cfg", 190):off("g_mesh_ext_cfg", 196)])
    else:
        value = bytes(6)
    put(mem, W.ROUTER_FEED_OFF, W.ROUTER_FEED_MAGIC.to_bytes(4, "little") + value)


def draw(rng, mem, args, topo):
    """Fill one candidate: global state, request bytes, callee results and a feed table."""
    put(mem, off("g_mesh_topology"), struct.pack("<I", topo))
    put(mem, off("g_log_level"), struct.pack("<I", rng.choice((0, 3, 5))))
    mesh_id = bytes(rng.choice((0, 0x11, 0x77)) for _ in range(6))
    put(mem, off("g_mesh_ie", 8), mesh_id)
    mem[off("g_mesh_ie", 7)] = rng.choice((0, 1, 2, 3, 4))
    mem[off("g_mesh_ie", 26)] = rng.choice((0, 1, 2, 3))
    mem[off("g_mesh_ie", 27)] = rng.choice((0, 0, 1))
    mem[off("g_mesh_ie", 29)] = rng.choice((0, 0xc4, 0xd8))
    mem[off("g_mesh_ie", 30)] = rng.randrange(256)
    mem[off("g_mesh_ie", 50)] = rng.choice((0, 1))
    router = bytes([0x24, 0x0a, 0xc4, 0, 0, rng.choice((1, 2))])
    put(mem, off("g_mesh_ext_cfg", 190), router)
    mem[off("g_mesh_ext_cfg", 196)] = rng.randrange(4)
    mem[off("g_mesh_ext_cfg", 115)] = rng.choice((0, 1))
    put(mem, off("g_mesh_ext_cfg", 45), rng.choice((bytes(6), router)))
    put(mem, off("MESH_ZERO_ADDR"), bytes(6))
    me = bytes([0x30, 0xae, 0xa4, 0, 0, rng.choice((7, 8))])
    put(mem, off("g_mesh_self_sta_addr"), me)
    put(mem, off("s_mesh_last_layer"), struct.pack("<H", rng.choice((0, 1, 2))))
    mem[off("g_mesh_ext_vote_state")] = rng.randrange(4)
    mem[off("g_is_root_fixed")] = rng.choice((0, 1))
    mem[off("g_is_standalone_sta")] = rng.choice((0, 1))
    mem[off("g_is_wifi_connected")] = rng.choice((0, 1))
    mem[off("s_mesh_print_scan_result_enable")] = rng.choice((0, 1))
    # Request (mesh_nwk_process_scan_done's scan-done message): layer limit, flags, channel.
    req = args[0] - ARENA
    put(mem, req, struct.pack("<H", rng.choice((0, 1, 2, 3, 6, 25))))
    for k in (3, 4, 5):
        mem[req + k] = rng.choice((0, 0, 1))
    mem[req + 7] = rng.choice((1, 6, 11, 13))
    for cb in ("esp_mesh_is_same_router", "is_mesh_child", "esp_mesh_ap_list_find"):
        put(mem, ret(cb), struct.pack("<I", rng.choice((0, 1))))
    put(mem, ret("mesh_malloc"), struct.pack("<I", 1))
    # Feed table.
    n = rng.choice((1, 2, 3, 3))
    base = W.SCAN_FEED_OFF
    put(mem, base, struct.pack("<II", W.SCAN_FEED_MAGIC, n))
    for i in range(n):
        e = bytearray(W.SCAN_FEED_ENTRY)
        e[0:6] = router if rng.random() < 0.3 else bytes([0x30, 0xae, 0xa4, 1, i, rng.choice((7, 8, 9))])
        e[6] = rng.choice((0, 4, 32))
        e[7:39] = (b"mesh-router-ssid" * 2)[:32]
        e[39] = rng.choice((1, 6, 11))
        e[40] = rng.choice((0, 1, 2))
        e[41] = rng.choice((0xc4, 0xd8, 0xe2))
        e[42] = rng.choice((0, 3, 4))
        e[43] = rng.choice((0, 1, 1, 3, 3, 2))
        ie = bytearray(rng.randrange(256) if rng.random() < 0.1 else 0 for _ in range(62))
        ie[7] = rng.choice((0, 1, 2, 3, 4))
        ie[8:14] = mesh_id if rng.random() < 0.8 else bytes([0x22] * 6)
        ie[14] = rng.choice((0, 1, 5))
        ie[15] = rng.choice((0, 1, 2, 3, 6, 25))
        ie[16] = rng.choice((0, 2, 6, 10))
        ie[17] = rng.choice((0, 1, 2, 5, 6, 9, 10))
        ie[30] = rng.randrange(256) if rng.random() < 0.5 else rng.choice((0, 1, 2, 8, 10))
        ie[51:57] = me if rng.random() < 0.5 else bytes(6)
        if topo:
            put(ie, 58, struct.pack("<HH", rng.choice((0, 1, 5)), rng.choice((0, 1, 2, 3, 25))))
        e[44:106] = ie
        e[106:119] = bytes(rng.randrange(256) for _ in range(13))
        put(mem, base + 8 + i * W.SCAN_FEED_ENTRY, e)


def run_path(s, args, memory, index):
    """Searcher.try_case, also returning the case's own path: the set of (branch, target)
    outcomes retail took in this case alone (for --paths). The searcher's cumulative edges
    and its return value are as try_case leaves them."""
    union = s.m.edges
    s.m.edges = {pc: set() for pc in union}
    got = s.try_case(args, memory, index)
    per = s.m.edges
    s.m.edges = {pc: union[pc] | per.get(pc, set()) for pc in union}
    if got is None:
        s.m.edges = union
        return None, None
    _, _, saved, result = got
    new = sum(len(per[pc] - union[pc]) for pc in union)
    path = frozenset((pc, t) for pc, ts in per.items() for t in ts)
    return (new, union, saved, result), path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name", choices=sorted(DRAWN))
    p.add_argument("--source", required=True)
    p.add_argument("--iters", type=int, default=4000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--write", action="store_true")
    p.add_argument("--boundary", type=int, default=0, metavar="N",
                   help="also keep up to N cases (in all) with a boundary key no kept case had (boundary_key: "
                        "vote_boundary_key with --votes, wifi_event_key, select_done_key)")
    p.add_argument("--paths", type=int, default=0, metavar="N",
                   help="also keep up to N cases (in all) whose retail run takes a set of branch "
                        "outcomes (its path) that no earlier case took (path_key)")
    p.add_argument("--router", action="store_true",
                   help="mesh_parent_select_done: also draw the router-BSSID feed (draw_router_feed)")
    p.add_argument("--votes", action="store_true",
                   help="esp_mesh_parent_select: draw with the vote-count feed (draw_parent_votes)")
    a = p.parse_args()
    global CB, L
    CB = W50 if a.name in FAMILY50 else W
    L = CB.LAYOUT
    cfg = CS.MeshConfig()
    rng = random.Random(a.seed)
    path = HERE / "mesh_cases" / f"{a.name}.json"
    stored = json.loads(path.read_text()) if path.is_file() else {"function": a.name, "seed": 1,
                                                                    "generator": "mesh_cases.py", "cases": []}
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        code, err = V.build(work, a.name, Path(a.source))
        if code:
            raise SystemExit(f"build failed: {err}")
        s = CS.Searcher(work / "retail.elf", a.name, cfg, work / "candidate.elf")
        SYMS.update(image_symbols(work / "retail.elf"))
        cand_syms = image_symbols(work / "candidate.elf")
        bad = {k: (v, cand_syms[k]) for k, v in SYMS.items() if k in cand_syms and cand_syms[k] != v}
        if bad:
            raise SystemExit(f"retail and candidate place data symbols differently: {bad}")
        base = cfg.base_cases(a.name)
        index = 0
        paths = set()
        for args, memory in [*base, *cfg.stored_cases(a.name, base)]:
            got, walk = run_path(s, args, memory, index) if a.paths or a.name in PATH_KEYED else (s.try_case(args, memory, index), None)
            if got is None:
                raise SystemExit(f"existing case {index} fails on retail")
            paths.add(walk)
            s.commit_candidate(args, memory, index, got[3])  # keep the candidate's state in step
            index += 1
        start = sum(len(e) == 2 for e in s.m.edges.values())
        kept, divergences, keys = [], [], set()
        bases = [i for i, (_, m) in enumerate(base) if a.name not in FEED_TARGETS
                 or int.from_bytes(m[ret("mesh_malloc"):ret("mesh_malloc") + 4], "little")]
        for _ in range(a.iters):
            bi = rng.choice(bases)
            _, memory = base[bi]
            mem = bytearray(memory)
            if a.name == "esp_mesh_scan_done":
                # Both arguments are pointers in every retail call (mesh_nwk_process_scan_done
                # passes its scan-done message and a result pair); bufs[0] and bufs[1].
                args = (ARENA + 0x2800, ARENA + 0x2980)
                draw(rng, mem, args, rng.choice((0, 1)))
            elif a.name == "esp_mesh_parent_select":
                # The two task-state pointers (bufs[0], bufs[1]); a2/a3 as in the base case.
                args = (ARENA + 0x2800, ARENA + 0x2980, *base[bi][0][2:])
                (draw_parent_votes if a.votes else draw_parent_select)(rng, mem, args, 0)
            elif a.name == "mesh_wifi_event_cb":
                # (handler arg, event base, id, data): the arg mesh.o registers is NULL and the
                # body reads neither; data is bufs[3], as in the stored cases.
                # Ids: every id its jump tables name (1..15, 54..68), the others of
                # wifi_event_id2str's 0..68 (default arm), weighted to the disconnect path.
                wid = rng.choice((5,) * 12 + (4, 68, 68, 14, 14) + tuple(range(0, 16)) + tuple(range(54, 69)) + (20, 40, 52))
                args = (0, ARENA + 0x2980, wid, ARENA + 0x2c80)
                draw_wifi_event_cb(rng, mem, args, rng.choice((0, 1)))
            elif a.name == "mesh_parent_select_done":
                # The chosen node (bufs[0]) and esp_mesh_parent_select's u16 counters.
                votes = rng.choice((0, 1, 3))
                args = (ARENA + 0x2800, votes, votes + rng.choice((0, 2)), *base[bi][0][3:])
                draw_parent_select_done(rng, mem, args, rng.choice((0, 1)))
                if a.router:
                    draw_router_feed(rng, mem, args)
            elif a.name == "esp_mesh_pack_multi_routing_table":
                # 10, the caller's option buffer (bufs[0]) and the multi-ACK state (bufs[1]).
                args = (10, ARENA + 0x2800, ARENA + 0x2980)
                draw_pack_multi(rng, mem, args, rng.choice((0, 1)))
            else:
                # event, &out[5], &channel_flag (bufs[0..2]) and the u8 scan-router flag.
                args = (ARENA + 0x2800, ARENA + 0x2985, ARENA + 0x2b00 - 0x10, rng.choice((0, 1)))
                draw_get_channel(rng, mem, args, rng.choice((0, 1)))
            got, walk = run_path(s, args, bytes(mem), index) if a.paths or a.name in PATH_KEYED else (s.try_case(args, bytes(mem), index), None)
            if got is None:
                continue
            new, before, saved, result = got
            key = None
            if not new and a.boundary and len(kept) < a.boundary:
                key = boundary_key(a.name, mem, args, result, walk)
                new = key is not None and key not in keys
            if not new and a.paths and len(kept) < a.paths:
                new = walk not in paths
            paths.add(walk)
            if not new:
                s.m.edges = before
                s.restore(s.m, saved)
                continue
            d = s.commit_candidate(args, bytes(mem), index, result)
            if d:
                divergences.append(dict(case=index, diagnostic=d))
            keys.add(key if key is not None else boundary_key(a.name, mem, args, result, walk) if a.boundary else None)
            kept.append({"base": bi, "args": list(args), "diff": CS.diff(memory, mem)})
            index += 1
        both = sum(len(e) == 2 for e in s.m.edges.values())
        print(json.dumps({"function": a.name, "kept": len(kept), "both_ways_before": start,
                          "both_ways_after": both, "edges": len(s.m.edges), "divergences": divergences},
                         default=str, indent=1))
        if a.write and kept:
            stored["cases"].extend(kept)
            path.write_text(json.dumps(stored, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
