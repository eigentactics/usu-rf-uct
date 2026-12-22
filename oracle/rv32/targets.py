# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Scope and case data for the first shared RV32 scan and channel fixtures."""

from itertools import product
from struct import pack

import chm_callbacks
import scan_lock
import wave5_callbacks
import wave6_callbacks
import wave7_callbacks
import wave8_callbacks
import wave9_callbacks
import wave10_callbacks
import wave11_callbacks


from catalog import TARGETS


WORDS = (0, 1, 120, 360, 1500, 0x80FF0012, 0xFFFFFFFF)
BYTES = (0, 1, 14, 30, 150, 255)


def country_cases(name, arena, nvs, ic, case):
    station = arena + 0x1800
    network = arena + 0x2400
    if name == "ieee80211_add_countryie":
        frm = arena + 0x2c00
        profiles = ((0, 0, 0, 0), (0, station, 5, network), (1, station, 5, network))
        for (policy, sta, state, link), cc, peer_cc in product(
                profiles, (b"01 ", b"US ", b"JP "), (b"01 ", b"DE ")):
            yield case((frm,), [
                (frm, b"\xaa" * 16),
                (nvs + 1028, pack("<3sBBBHI", cc, 1, 11, 20, 0, policy)),
                (ic + 16, pack("<I", sta)), (station + 152, pack("<I", state)),
                (station + 228, pack("<I", link)),
                (network + 684, pack("<3sBBBHI", peer_cc, 1, 13, 17, 0, 1)),
            ])
        return
    if name == "ieee80211_is_40mhz_valid_bw":
        reg_tbl = arena + 0x3400
        reg_data = arena + 0x3500
        # 3-byte entries: [c0, c1, idx], terminated by '#'
        table_bytes = b"US\x00JP\x01DE\x02#"
        # 10-byte regulatory_data records: [nrules, 0, s0, e0, bw0_lo, bw0_hi, s1, e1, bw1_lo, bw1_hi]
        data_bytes = (
            pack("<BBBBHBBH", 2, 0, 1, 11, 2, 12, 13, 1) +
            pack("<BBBBHBBH", 2, 0, 1, 11, 1, 12, 13, 2) +
            pack("<BBBBHBBH", 1, 0, 1, 13, 2, 0, 0, 0)
        )
        for cc, chan in product((b"US ", b"JP ", b"DE ", b"ZZ "), (1, 6, 11, 12, 13, 14)):
            yield case((chan,), [
                (reg_tbl, table_bytes), (reg_data, data_bytes),
                (nvs + 1028, pack("<3sBBBHI", cc, 1, 11, 20, 0, 1)),
                (ic + 16, pack("<I", 0)),
            ])
        return
    if name == "get_channel_max_bandwidth":
        rd = arena + 0x2c00
        # rd NULL case
        yield case((6, 0), [(nvs + 1028, pack("<3sBBBHI", b"US ", 1, 11, 20, 0, 1)), (ic + 16, pack("<I", 0))])
        # Non-null rd with 2 rules: [2..5] -> bw 1, [6..11] -> bw 2 (and fallback min_chan=1, 3, 7, 13)
        rd_bytes = pack("<BBBBHBBH", 2, 0, 2, 5, 1, 6, 11, 2)
        for min_ch, chan in product((1, 3, 7, 13), (1, 2, 5, 6, 11, 12, 14)):
            yield case((chan, rd), [
                (rd, rd_bytes),
                (nvs + 1028, pack("<3sBBBHI", b"US ", min_ch, 11, 20, 0, 1)),
                (ic + 16, pack("<I", 0)),
            ])
        return
    profiles = ((0, 0, 0, 0), (0, station, 4, network), (0, station, 5, 0),
                (0, station, 5, network), (1, station, 5, network))
    for (policy, sta, state, link), (first, count), (peer_first, peer_count), band in product(
            profiles, ((0, 0), (1, 11), (6, 6), (14, 1)), ((0, 0), (6, 6), (11, 1)), (1, 2)):
        args = (band,) if TARGETS[name][2] != "void" else ()
        yield case(args, [(nvs + 1028, pack("<3sBBBHI", b"US ", first, count, 20, 0, policy)),
                          (ic + 16, pack("<I", sta)), (station + 152, pack("<I", state)),
                          (station + 228, pack("<I", link)),
                          (network + 684, pack("<3sBBBHI", b"US ", peer_first, peer_count, 17, 0, 1))])


def _w57_llm_acad(arena, w57, attach):
    """r_llm_scan_sync_acad_{attach,detach}(sync_idx[, ...]): the index is
    checked against byte 13 of the platform config (plf slot 56), then the
    sync activity at p_llm_env->sync[idx] (68-byte entries, +8) must be in
    state 15 at +64."""
    env, tab = arena + 0x3480, arena + 0x3500
    rows = bytearray(68 * 3)
    rows[64] = 15            # sync 0 active
    rows[68 + 64] = 7        # sync 1 in another state
    rows[2 * 68 + 64] = 15   # sync 2 active
    # plf slot 56 returns ENV_BUF in this family, whose byte 13 is 0x54
    # (the pointer fill), so index 100 is the out-of-range case.
    writes = [(arena + w57.LAYOUT["p_llm_env"][1], pack("<I", env)),
              (env, pack("<III", 0, 0, tab)), (tab, bytes(rows))]
    extra = (0x5a, 0x1234) if attach else ()
    return [((idx, *extra), writes) for idx in (0, 1, 2, 100)]


_W58_EXTRA = None


def w58_extra_cases():
    global _W58_EXTRA
    if _W58_EXTRA is None:
        import json
        from pathlib import Path
        path = Path(__file__).resolve().parent / "wave58_cases.json"
        _W58_EXTRA = json.loads(path.read_text()) if path.exists() else {}
    return _W58_EXTRA


W57_EXTRA = {
    "r_llm_scan_sync_acad_attach": lambda a, w: _w57_llm_acad(a, w, True),
    "r_llm_scan_sync_acad_detach": lambda a, w: _w57_llm_acad(a, w, False),
}


class CaseMemory(bytes):
    """Arena bytes of a case, plus writes to fixture memory outside the arena.

    `overlay` lists (address, data) pairs that the verifier's Machine.run applies
    after its per-family fill of the out-of-arena fixture regions (libbtdm_app:
    the big-BSS block at 0x410000, ENV_BUF and the 0x3fcX0000 RAM block), so a
    searched case can set controller state that lives there. `ret_by_cb` maps
    callback names to per-callback return values (or lists of per-call values).
    Plain bytes carry none."""
    overlay = ()
    ret_by_cb = None
    fill_by_cb = None
    mmio_reads = None
    read_seq = None  # verify.py READ_SEQ_TARGETS only: {address: [value per read, ...]}


def with_read_seq(item, read_seq):
    """A generated case (args, memory) whose reads of each address in read_seq = {address: [value
    per read, ...]} follow the list (verify.py READ_SEQ_TARGETS bodies only)."""
    args, memory = item
    out = CaseMemory(memory)
    out.__dict__.update(getattr(memory, "__dict__", {}))
    out.read_seq = {address: list(values) for address, values in read_seq.items()}
    return args, out


def searched_cases(directory, name, base):
    """Searched cases (case_search.py) stored in <directory>/<name>.json, applied as
    sparse byte diffs to their base case (and optional out-of-arena overlays)."""
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parent / directory / f"{name}.json"
    if not path.is_file():
        return
    for entry in json.loads(path.read_text())["cases"]:
        memory = bytearray(base[entry["base"]][1])
        for offset, data in entry["diff"]:
            chunk = bytes.fromhex(data)
            memory[offset:offset + len(chunk)] = chunk
        if entry.get("beyond_domain"):
            import domain_label
            memory = domain_label.label(CaseMemory(memory), entry["beyond_domain"])
            if entry.get("overlay"):
                memory.overlay = tuple((address, bytes.fromhex(data)) for address, data in entry["overlay"])
            if entry.get("ret_by_cb"):
                memory.ret_by_cb = entry["ret_by_cb"]
            yield tuple(entry["args"]), memory
        elif entry.get("overlay") or entry.get("ret_by_cb"):
            memory = CaseMemory(memory)
            if entry.get("overlay"):
                memory.overlay = tuple((address, bytes.fromhex(data)) for address, data in entry["overlay"])
            if entry.get("ret_by_cb"):
                memory.ret_by_cb = entry["ret_by_cb"]
            yield tuple(entry["args"]), memory
        else:
            yield tuple(entry["args"]), bytes(memory)


def mesh_extra_cases(name, base):
    """Searched libmesh cases (mesh_cases.py) applied as byte diffs to their base case."""
    yield from searched_cases("mesh_cases", name, base)


def mesh_board_cases(name, base):
    """Board-derived libmesh cases (c3-snowball-08 option ii; tools/mesh_state_dump/to_cases.py) in
    mesh_board_cases/<name>.json: opt-in per body (no file, no cases), applied as byte diffs to their
    generic base case and run after every other libmesh case, so the cases before them are unchanged."""
    yield from searched_cases("mesh_board_cases", name, base)


def mesh_ret_cases(name, base):
    """Scripted callee-return libmesh cases (c3-snowball-08; tools/mesh_ret_search.py) in
    mesh_ret_cases/<name>.json: a generic base case plus a ret_by_cb script (per-call results of one
    callee, each in domain by a written rule). Opt-in per body, run after every other libmesh case."""
    yield from searched_cases("mesh_ret_cases", name, base)


def sc_extra_cases(name, base):
    """Searched libsmartconfig cases (sc_cases.py) applied as byte diffs to their base case.
    Argument domain (C3 snowball 07): sc_is_sync_frame's a4 is the RX channel, which
    sc_recv_callback stores from wifi_pkt_rx_ctrl_t's primary channel (1..14) and
    sc_recv_callback_broadcast+0x3e passes; a searched case with channel 0 is labelled
    beyond-domain (it still runs and compares; its outcomes do not count)."""
    import domain_label
    for args, memory in searched_cases("sc_cases", name, base):
        if name == "sc_is_sync_frame" and len(args) > 4 and args[4] == 0 and not domain_label.reason_of(memory):
            memory = domain_label.label(memory, "sc_is_sync_frame a4 (RX channel) 0: the primary channel is 1..14")
        yield args, memory


# libbtdm_app families whose generic cases are followed by searched cases in btdm_cases/.
BTDM_SEARCH_FAMILIES = ("wave53", "wave54", "wave55", "wave56", "wave57")
# libphy (wave43/wave44), librftest (wave52), libpp and libcoexist searched-case directories.
PHY_SEARCH_DIRS = {"wave43": "phy_cases", "wave44": "phy_cases", "wave52": "rftest_cases",
                   # libpp (wave31, wave39..42) and libcoexist (wave45)
                   **dict.fromkeys(("wave31", "wave39", "wave40", "wave41", "wave42"), "pp_cases"),
                   "wave45": "coex_cases",
                   # libespnow (wave48; the family also holds a few smartconfig bodies, which
                   # have no file there and so get no searched cases)
                   "wave48": "espnow_cases"}


def phy_bufs(family, arena):
    """The six 0x180-byte argument buffers of the wave43/wave44 libphy fixtures.

    They start at arena + 0x1000, but wave44's RET_MAP (RET_SLOT_BASE 0x400980, one word for
    each of its 454 callbacks) ends at arena + 0x1098 and the cases write the RET slots after
    the buffers, so wave44's bufs[0] would hold stub return values. wave44's bufs[0] is
    therefore at arena + 0x3700, after phy_hooks' block (0x3400..0x36a4) and clear of every
    other wave43/wave44 fixture region. wave43's RET_MAP ends at 0x400e98: unchanged."""
    bufs = [arena + 0x1000 + 0x180 * i for i in range(6)]
    if family == "wave44":
        bufs[0] = arena + 0x3700
    return bufs


FALLTHROUGH = object()  # a family block ran off its end: continue to the generic default


def _relabel(gen, fn):
    """Yield fn(case) for each case of gen; return gen's return value (FALLTHROUGH or None)."""
    while True:
        try:
            item = next(gen)
        except StopIteration as stop:
            return stop.value
        yield fn(item)


def _pm_handle_tbtt_interval_domain(item):
    """Label a searched pm_handle_tbtt_interval case beyond-domain when g_pm+11 (the stored DTIM
    period, wave42's g_pm = arena + 0x2000) is 0 (C3 snowball 07; re-checked in the 2026-12-19
    anchor audit, evidence/c3-snowball-07/anchor-audit/README.md). The writers (pm.o, all through
    .LANCHOR0) are pm_attach 0x56, pm_start 0x120 and pm_stop 0x106, which store 1, and
    pm_parse_beacon:
    - 0x12a stores the TIM DTIM period with 0 replaced by 1 (0x184..0x18c). Its other value, 0
      (0xa8), comes only with no TIM (*out == 0 at 0xa6), and then 0x114 returns first.
    - 0x1a2 is skipped when *out == 0 (0x1a0), and 0x1a6..0x1ae rewrite a 0 as 1.
    *out is pm_on_beacon_rx's stack slot sp+20 (zeroed at 0x2a, address passed only at 0xa4), the
    only reachable caller. The ROM pm_on_beacon_rx that loads pp_wdev_funcs+660 is reached only
    through __call_pm_on_beacon_rx, which no ROM code or C3 ld script references."""
    import domain_label
    args, memory = item
    if bytes(memory)[0x2000 + 11] == 0 and not domain_label.reason_of(memory):
        return args, domain_label.label(memory, "g_pm+11 (stored DTIM period) 0: no writer stores 0 "
                                                "after pm_attach (pm_attach/pm_stop store 1, pm_parse_beacon 1..255)")
    return item


# Searched libpp cases that can leave a body's domain, labelled per target (domain_label).
PP_SEARCH_DOMAIN = {"pm_handle_tbtt_interval": _pm_handle_tbtt_interval_domain}


def _w49_domain(item):
    """Label a wave49 case beyond-domain when it leaves the OS adapter or its log slot NULL."""
    import domain_label
    import wave49_callbacks
    args, memory = item
    if wave49_callbacks.adapter_cleared(memory) and not domain_label.reason_of(memory):
        return args, domain_label.label(memory, wave49_callbacks.BEYOND_OSI)
    return item


def w49_pre_init_cases(name, base):
    """Public libsmartconfig APIs called directly before esp_wifi_init() (in domain; review 26 and
    coordinator ruling 2026-12-18). g_osi_funcs_p is still 0 (wifi_osi_funcs_register has not run)
    and every libsmartconfig global still has its linked initial value. These cases are not passed
    through _w49_domain: a NULL adapter is the real pre-init state here, not a cleared one.
    - esp_smartconfig_get_rvd_data(buf, len): its first test reads g_SC_Select (.data initial value 2,
      written only by esp_smartconfig_set_type_local after init); 2 != 3 takes the log path, which
      loads g_osi_funcs_p (0) at 0x22 and returns -1 at 0x28/0x56. That path reads nothing else."""
    import wave49_callbacks as w49
    if name != "esp_smartconfig_get_rvd_data" or not base:
        return
    args, memory = base[0]
    mem = bytearray(memory)
    mem[w49.OSI_PTR_OFF:w49.OSI_PTR_OFF + 4] = bytes(4)
    off = w49.LAYOUT["g_SC_Select"][1]
    mem[off:off + 4] = (2).to_bytes(4, "little")
    yield args, CaseMemory(bytes(mem))


SC_CHAINS = "sc_chains"  # stored libsmartconfig chain cases (sc_pipeline.py convert)
# Case attribute naming the stored case (its index in sc_chains/<body>.json) a case is, or is a twin of.
# Diagnostic only: verify.py --case-edges reports it so sc_pipeline.prune finds the stored cases and
# their twins exactly; case_digest leaves it out, so no domain_overrides.json key depends on it.
SC_CHAIN_TAG = "sc_chain_index"
# Bodies whose stored fault_at cases use the fixture allocation-failure mask (wave49_callbacks.INIT_MODELS).
_SC_CHAIN_INIT_FAILED = frozenset({"KISS_Find_channel_end", "KISS_Find_channel_direct"})


def sc_chain_cases(name, base, arena, only=None):
    """libsmartconfig cases captured on real chains of retail transitions (sc_pipeline.py;
    coordinator approval 2026-12-18): the body's entry state (arena + argument registers) at one
    invocation inside a stored chain, with the archive callees' stub results set to what the real
    callees returned there. The arena is the body's base case plus a stored diff; it must hash to
    the capture's sha256 or loading fails. Tier 2 (tools/check-case-pools.sh) replays every chain.
    Not passed through _w49_domain: the OS adapter and log slot are the chain's real ones.
    only: a predicate on the stored case entry (e.g. w49_recv_header_cases' "header_base")."""
    import hashlib
    import json
    from pathlib import Path
    import wave49_callbacks as w49
    path = Path(__file__).resolve().parent / SC_CHAINS / f"{name}.json"
    if not base or not path.is_file():
        return
    base_args, base_mem = base[0]
    for k, c in enumerate(json.loads(path.read_text())["cases"]):
        if only is not None and not only(c):
            continue
        mem = bytearray(bytes(base_mem))
        for off, data in c["arena_diff"]:
            o, d = int(off, 16), bytes.fromhex(data)
            mem[o:o + len(d)] = d
        if hashlib.sha256(mem).hexdigest() != c["arena_sha256"]:
            raise ValueError(f"{path}: case at chain step {c['step']}: arena does not match its capture")
        for callee, value in c["ret_map"].items():
            o = w49.RET_MAP[callee] - arena
            mem[o:o + 4] = (int(value, 16) & 0xffffffff).to_bytes(4, "little")
        if "fault_at" in c and name in _SC_CHAIN_INIT_FAILED:
            # Stored case uses the fixture allocation-failure mask (first allocation of the run).
            o = w49.ALLOC_FAIL_OFF
            mem[o:o + 8] = w49.ALLOC_FAIL_MAGIC + (0b1).to_bytes(4, "little")
        for off, data in c.get("stack_args", {}).values():
            # A caller's stack local the body reads through its argument, relocated into the
            # arena (sc_pipeline.STACK_ARG_TARGETS); the stored regs point at it.
            o, d = int(off, 16), bytes.fromhex(data)
            mem[o:o + len(d)] = d
        case = CaseMemory(bytes(mem))
        if "log_hook" in c:
            # The recorded re-entrant log hook of this capture (wave49_callbacks.LOG_HOOK_TARGETS).
            case.log_hook = {"ordinal": c["log_hook"]["ordinal"], "writes": c["log_hook"]["writes"],
                             "freed": [tuple(r) for r in c["log_hook"]["freed"]]}
        setattr(case, SC_CHAIN_TAG, k)
        yield tuple(int(r, 16) for r in c["regs"][:c["arity"]]), case


_W49_HELD = {"sc_get_ssid_passwd": (24, 25)}

# sc_ciper_type_transfer's results (sc_esptouch_v2.o: its 6-byte table 0, 1, 1, 2, 3, 4, else 255),
# the values sc_add_bss stores at a scan node's +48 and +49.
_W49_CIPHER = frozenset({0, 1, 2, 3, 4, 255})
LIST_REPAIRED = "w49_list_repaired"   # attribute on a case memory whose scan list was emptied


def _w49_scan_list_problem(mem, arena):
    """Why the scan list reachable from pAPListHead in case memory `mem` is not one sc_add_bss
    builds (sc_sniffer.o: nodes linked through +88, next 0 on append, +48/+49 from
    sc_ciper_type_transfer), or None when it is. A pAPListHead that is not a node in the arena is
    not judged here (returns None)."""
    import wave49_callbacks as w49
    ok = lambda p: p % 4 == 0 and w49.ALLOC_END <= p - arena and p - arena + 92 <= len(mem)
    head_off = w49.LAYOUT["pAPListHead"][1]
    head = int.from_bytes(mem[head_off:head_off + 4], "little")
    if not ok(head):
        return None
    seen, node = set(), int.from_bytes(mem[head - arena + 88:head - arena + 92], "little")
    while node:
        o = node - arena
        if not ok(node):
            return f"link {node:#x} is not a node in the arena outside the allocator window"
        if node in seen:
            return f"cycle at {node:#x}"
        if len(seen) >= 32:
            return "more than 32 nodes"
        if mem[o + 48] not in _W49_CIPHER or mem[o + 49] not in _W49_CIPHER:
            return f"node {node:#x} cipher types {mem[o + 48]}/{mem[o + 49]}"
        seen.add(node)
        node = int.from_bytes(mem[o + 88:o + 92], "little")
    return None


def _w49_scan_list_domain(item, arena):
    """The scan list a real sc_cmp_bssid_crc walks (wave49_callbacks.KEEP_REAL). Fixture memory
    fills pAPListHead's words like any other, so most base cases' "next" words are not links any
    transition stores. When the list is not one sc_add_bss builds (_w49_scan_list_problem), the
    case's list is emptied (the head's +88 set to 0): the state before any scan result arrives
    (coordinator approval 2026-12-19). The repaired memory carries LIST_REPAIRED ("list repaired:
    <reason>"), so no repair is silent."""
    args, memory = item
    mem = bytes(memory)
    why = _w49_scan_list_problem(mem, arena)
    if why is None:
        return item
    import wave49_callbacks as w49
    head = int.from_bytes(mem[w49.LAYOUT["pAPListHead"][1]:][:4], "little")
    out = bytearray(mem)
    out[head - arena + 88:head - arena + 92] = bytes(4)
    cls = CaseMemory if type(memory) in (bytes, bytearray) else type(memory)
    repaired = cls(bytes(out))
    repaired.__dict__.update(getattr(memory, "__dict__", {}))
    setattr(repaired, LIST_REPAIRED, f"list repaired: {why}")
    return args, repaired


# Entry-state results a body can see from its in-domain entries, as callee results. esp_smartconfig_start_local
# (audit A-1222; review 75, coordinator ruling 2026-12-22): from an app's esp_smartconfig_start,
# smartconfig_get_status is 0 (esp_smartconfig.h @attention 2 binds the app); from the library's own
# sc_smartconfig_restart_local, whose esp_smartconfig_internal_stop result is ignored, a failed stop IPC
# allocation leaves the run active and the status is 1 (REVIEW-75.md item 1). Other results (2, 3) are
# not shown reachable at entry and stay labelled; their twin takes 1, the in-domain non-zero result.
_W49_PRECONDITIONS = {
    "esp_smartconfig_start_local": (("smartconfig_get_status", frozenset({0, 1}),
                                     "not a status shown reachable at entry (0 after an app start; 1 via "
                                     "sc_smartconfig_restart_local after a failed stop IPC allocation, review 75)"),),
}


def _w49_global_fields(name, gw=None, facts=None):
    """Audit A-1222: the libsmartconfig global fields the body (and its KEEP_REAL callees) load directly,
    with the values an in-domain writer can leave there: [(label, arena offset, width, admitted)], where
    admitted is a frozenset or an inclusive (lo, hi) range. From w49_global_writers.json
    (tools/mesh_global_writers.py --bodies-archive libsmartconfig.a --all-archives --data: anchor- and
    addend-aware, initial value plus every store constant; escaping, non-constant and mixed-width fields
    are unconstrained and not checked), with w49_global_facts.json's proven values in place of a
    non-constant census row, or of an escaping one when the fact's proof covers the escapes and was
    independently reviewed (the fact's "reviewed"). The fixture fills every LAYOUT global with a byte pattern, so without this
    a case could reach arms through a value no writer stores (g_SC_Select >= 4, A-1222 finding 1)."""
    import json
    from pathlib import Path
    import wave49_callbacks as w49
    here = Path(__file__).resolve().parent
    if gw is None:   # (tables are parameters only for the controls, tools/test_wave49_globals.py)
        gw = json.loads((here / "w49_global_writers.json").read_text())
    if facts is None:
        facts = json.loads((here / "w49_global_facts.json").read_text())["fields"]
    out, seen = [], set()
    for body in (name, *sorted(w49.KEEP_REAL.get(name, ()))):
        for gid, off, width in gw["loads"].get(body, ()):
            row = gw["objects"].get(gid)
            if row is None or (gid, off, width) in seen:
                continue
            seen.add((gid, off, width))
            field = row["fields"].get(f"{off}:{width}", {})
            fact = facts.get(f"{row['name']}+{off}:{width}")
            # a fact replaces a non-constant, non-escaping census row; it replaces an escaping row only when its
            # proof covers the escapes and was independently reviewed ("reviewed", audit A-1222-full: the
            # approved SnifGlob+20 fact of review 32)
            if fact is not None and ((not row["escapes"] and field.get("unconstrained") == "non_constant")
                                     or (fact.get("reviewed") and field.get("unconstrained") == "escape")):
                admitted = frozenset(fact["values"]) if "values" in fact else tuple(fact["range"])
            elif "values" in field:
                admitted = frozenset(field["values"])
            else:
                continue
            base = w49.LAYOUT.get(row["name"])
            if base is None:
                base = next((v for v in w49.LAYOUT.values() if row["section"] in v[0]), None)
            if base is None or off + width > base[2]:
                continue
            out.append((f"{row['name']}+{off}", base[1] + off, width, admitted))
    return out


def _w49_admits(admitted, v):
    return admitted[0] <= v <= admitted[1] if isinstance(admitted, tuple) else v in admitted


def _w49_nearest(admitted, v):
    """The admitted value nearest V (the twin's value; ties to the smaller)."""
    if isinstance(admitted, tuple):
        return min(max(v, admitted[0]), admitted[1])
    return min(sorted(admitted), key=lambda x: abs(x - v))


def _w49_global_bad(gfields, memory):
    """[(label, at, width, value, admitted)] for each screened field the case's memory holds out of set."""
    bad = []
    for g, at, width, admitted in gfields:
        if at + width <= len(memory):
            v = int.from_bytes(bytes(memory[at:at + width]), "little")
            if not _w49_admits(admitted, v):
                bad.append((g, at, width, v, admitted))
    return bad


def _w49_stub_domain(name, arena):
    """Label a wave49 case beyond domain when its body calls a stub whose result in the case is not
    one the real callee returns (wave49_callbacks.STUB_RETURNS; tools/stub_retsets.py over retail).
    The label names the stub and the value. Bodies' direct stub calls: w49_stub_callers.json
    (relocations of the pinned archive). Each labelled case also gets an in-domain twin with real
    results, yielded after all the body's other cases (label.twins).
    Audit A-1222 (coordinator rulings 2026-12-22) adds two checks with the same label-and-twin rule:
    a global field the body loads holding a value no in-domain writer stores (_w49_global_fields; the
    twin takes the nearest admitted value), and a documented API precondition on a callee result
    (_W49_PRECONDITIONS; the twin takes the allowed result)."""
    import json
    from pathlib import Path
    import domain_label
    import wave49_callbacks as w49
    callers = json.loads((Path(__file__).resolve().parent / "w49_stub_callers.json").read_text())
    # A real callee's own stub calls (wave49_callbacks.KEEP_REAL) run inside the target too.
    called = sorted({cb for n in (name, *sorted(w49.KEEP_REAL.get(name, ()))) for cb in callers.get(n, [])})
    checks = [(cb, w49.RET_MAP[cb] - arena) for cb in called if cb in w49.STUB_RETURNS]

    twins = []
    # g_wifi_nvs->band_mode (+1480) is in {0, 1} on the C3 (PROOF-band-mode.md, review 29); only these
    # bodies read it. A case whose word is not 1 is labelled.
    # A case diff (searched pools) can overwrite the 1 case_families/wave49.py writes.
    band_reader = name in ("TOUCH_Deal_with", "sc_recv_completed")
    # g_change_ap (sc_esptouch_v2.o, .LANCHOR3) is 0 in domain: its only non-zero store,
    # sc_recv_completed 0x3ce, is in the block review 29 approved unreachable (band mode 3), and its
    # other store (sc_get_ssid_passwd 0x4ca) writes 0 (PROOF-g_change_ap.md). Only these bodies read
    # it; a fixture-filled non-zero byte is labelled, with a cleared twin (coordinator 2026-12-19).
    flag_reader = name in ("sc_get_ssid_passwd", "sc_cmp_bssid_crc") or "sc_cmp_bssid_crc" in w49.KEEP_REAL.get(name, ())
    flag_off = w49.LAYOUT["g_change_ap"][1]

    def band_off(memory):
        ptr = int.from_bytes(bytes(memory[0x810:0x814]), "little")   # g_wifi_nvs (wave49 nvs_ptr)
        off = ptr - arena + 1480
        return off if 0 <= off <= len(memory) - 4 else None

    list_walker = "sc_cmp_bssid_crc" in w49.KEEP_REAL.get(name, ())
    gfields = _w49_global_fields(name)
    precond = [(cb, w49.RET_MAP[cb] - arena, allowed, why) for cb, allowed, why in _W49_PRECONDITIONS.get(name, ())]

    def label(item):
        if list_walker:
            item = _w49_scan_list_domain(item, arena)
        args, memory = item
        if not (checks or band_reader or flag_reader or gfields or precond) or domain_label.reason_of(memory):
            return item
        bad = [(cb, off, int.from_bytes(bytes(memory[off:off + 4]), "little")) for cb, off in checks]
        bad = [b for b in bad if b[2] not in w49.STUB_RETURNS[b[0]]]
        pre = [(cb, off, v, allowed, why) for cb, off, allowed, why in precond
               for v in [int.from_bytes(bytes(memory[off:off + 4]), "little")] if v not in allowed]
        boff = band_off(memory) if band_reader else None
        band = int.from_bytes(bytes(memory[boff:boff + 4]), "little") if boff is not None else 1
        flag = memory[flag_off] if flag_reader else 0
        gbad = _w49_global_bad(gfields, memory)
        if not bad and band == 1 and flag == 0 and not gbad and not pre:
            return item
        # The in-domain twin: every out-of-table result replaced by the callee's first non-zero real
        # result (an impossible value was always non-zero: 0 is in every table). Twins run after all
        # other cases of the body (label.twins), so the allocator state the others carry is unchanged.
        mem = bytearray(memory)
        for cb, off, _ in bad:
            real = min(v for v in w49.STUB_RETURNS[cb] if v)
            mem[off:off + 4] = real.to_bytes(4, "little")
        if band != 1:
            mem[boff:boff + 4] = (1).to_bytes(4, "little")
        if flag:
            mem[flag_off] = 0
        for cb, off, v, allowed, why in pre:
            nonzero = sorted(a for a in allowed if a)
            mem[off:off + 4] = (nonzero[0] if v and nonzero else min(allowed)).to_bytes(4, "little")
        # Global fields, after the fixes above (a field they already set, such as g_change_ap := 0, keeps
        # their value): one twin with each out-of-set field at its nearest admitted value and, when that
        # differs, one with each at its smallest and one at its largest (a branch the fill value took one way
        # may need any of them).
        gb = _w49_global_bad(gfields, mem)
        variants = []
        for pick in (lambda adm, v: _w49_nearest(adm, v), lambda adm, v: adm[0] if isinstance(adm, tuple) else min(adm),
                     lambda adm, v: adm[1] if isinstance(adm, tuple) else max(adm)):
            fix = [(at, width, pick(adm, v)) for g, at, width, v, adm in gb]
            if fix not in variants:
                variants.append(fix)
        for fix in variants:
            out = bytearray(mem)
            for at, width, val in fix:
                out[at:at + width] = val.to_bytes(width, "little")
            twin = CaseMemory(bytes(out))
            if getattr(memory, LIST_REPAIRED, None):
                setattr(twin, LIST_REPAIRED, getattr(memory, LIST_REPAIRED))
            if getattr(memory, SC_CHAIN_TAG, None) is not None:
                setattr(twin, SC_CHAIN_TAG, getattr(memory, SC_CHAIN_TAG))
            twins.append((args, twin))
        if not bad and pre:
            # a documented API precondition the case breaks (coordinator ruling 2026-12-22)
            cb, _, v, _, why = pre[0]
            return args, domain_label.label(memory, f"{cb} result {v:#x}: {why}")
        if not bad and band == 1 and flag == 0:
            g, at, width, v, _ = gbad[0]
            return args, domain_label.label(memory, f"global {g} = {v:#x}: no in-domain writer stores it "
                                                    "(w49_global_writers.json, w49_global_facts.json; audit A-1222)")
        if not bad and band == 1:
            return args, domain_label.label(memory, "band-mode flag (g_change_ap) set only for band AUTO; "
                                                    "out of domain on C3, review 29 (PROOF-g_change_ap.md)")
        if not bad:
            why = ("g_wifi_nvs band mode 0x0: held (private); see coordinator" if band == 0 else
                   f"g_wifi_nvs band mode {band:#x}: the word is in {{0, 1}} on the C3 (PROOF-band-mode.md)")
            return args, domain_label.label(memory, why)
        cb, _, v = bad[0]
        return args, domain_label.label(memory, f"{cb} result {v:#x} is not one the callee returns")
    label.twins = twins
    return label


# Audit A-1222-full (coordinator rulings 2026-12-22: screens check fields reached through pointer
# arguments, not only registers). Argument registers and argument-memory fields that every real caller
# fixes, per wave49 body. Each rule: (kind, where, admitted, twin, why).
#   kind "arg": argument register `where`; "nonnull" (admitted None) or a frozenset or an inclusive
#     (lo, hi) range.
#   kind "global": byte at a LAYOUT global + offset, `where` = (name, offset).
#   kind "stub_ptr_bytes": `where` = (stub, (offsets...)): when the stub's result slot holds an arena
#     address, each byte at that address + offset must be admitted (the record the real callee returns).
# twin True: a labelled case gets in-domain twins with the field at its nearest, smallest and largest
# admitted value (duplicates dropped); False: no twin (the value cannot be repaired into a real state).
# A rule that is wrong can only label more cases, never admit one; twins take only values the cited
# writer or caller produces.
_W49_ARG_RULES = {
    "sc_set_key": (
        ("arg", 0, None, False,
         "sc_set_key a0 (key) NULL: its only caller, esp_smartconfig_start_local, calls it only after "
         "beqz on cfg->esp_touch_v2_key (+0x25a) (PROOF-sc_set_key-nonnull.md)"),),
    "sc_add_bss": (
        ("arg", 0, None, False,
         "sc_add_bss a0 (scan node) NULL: both call sites in sc_wifi_scan_done pass the loop node it tested "
         "bnez (+0x104) and dereferenced (PROOF-sc_add_bss-nonnull.md)"),),
    "sc_ieee80211_data_extract": (
        ("arg", 0, None, False,
         "sc_ieee80211_data_extract a0 (frame) NULL: its only caller, sc_recv_callback, passes the rx buffer + 48 "
         "(PROOF-sc_ieee80211_data_extract-domain.md)"),
        ("arg", 1, (123, 1196), False,
         "sc_ieee80211_data_extract a1 (length) outside [123, 1196]: sc_pack_handle forwards only lengths "
         "in [127, 1200], less 4 (PROOF-sc_ieee80211_data_extract-domain.md)"),
        ("arg", 3, None, False,
         "sc_ieee80211_data_extract a3 (out record) NULL: sc_recv_callback passes sp+8"),
        ("stub_ptr_bytes", ("sc_get_apinfo", (48, 49)), frozenset({0, 1, 2, 3, 4, 255}), False,
         "AP node cipher byte (+48/+49) no writer stores: only sc_add_bss writes it, with "
         "sc_ciper_type_transfer's result 0..4 or 255 (PROOF-sc_ieee80211_data_extract-domain.md)"),),
    "sc_get_ssid_passwd": (
        ("arg", 0, frozenset({0, 1}), True,
         "sc_get_ssid_passwd a0 (packet slot) not 0/1: its only caller, sc_recv_callback_broadcast, passes "
         "the record's ToDS slot (lbu 20, stored as (frame[1] & 3) == 1)",
         # the slot indexes g_config_data's per-slot tables (1248 bytes at +40 + 1248 * slot): besides the plain
         # twins, one per admitted slot that reads the table the case's own slot pointed at (moved there)
         {"move": ("g_config_data", 40, 1248)}),
        ("global", ("SnifGlob", 24), frozenset({0, 1}), True,
         "SnifGlob+24 (enable_log) not 0/1: esp_smartconfig_start_local stores cfg->enable_log, a C bool"),),
    "sc_wifi_scan_done": (
        ("arg", 1, frozenset({0, 1}), True,
         "sc_wifi_scan_done a1 (scan status) not 0/1: libnet80211 scan_done forwards its a1, and its three "
         "call sites pass 1 (scan_start +0x112), 0 (scan_next_channel +0x276), 0 or 1 (scan_op_end +0x114, "
         "+0x172); scan_done_restore_mac_wrapper keeps a1"),),
}


def _w49_rule_value(rule, args, memory, arena):
    """[(value, setter)] for each value the rule checks in the case (setter(args, mem, v) -> args)."""
    import wave49_callbacks as w49
    kind, where = rule[0], rule[1]
    if kind == "arg":
        if where >= len(args):
            return []

        def set_arg(a, mem, v, k=where):
            a = list(a)
            a[k] = v
            return a
        return [(args[where] & 0xffffffff, set_arg)]
    if kind == "global":
        off = w49.LAYOUT[where[0]][1] + where[1]

        def set_byte(a, mem, v, o=off):
            mem[o] = v
            return a
        return [(memory[off], set_byte)] if off < len(memory) else []
    if kind == "stub_ptr_bytes":
        cb, offs = where
        slot = w49.RET_MAP[cb] - arena
        ptr = int.from_bytes(bytes(memory[slot:slot + 4]), "little") - arena
        if not (0 <= ptr and ptr + max(offs) < len(memory)):
            return []
        return [(memory[ptr + o], None) for o in offs]
    raise ValueError(kind)


def _w49_rule_admits(admitted, v):
    if admitted is None:
        return v != 0
    return admitted[0] <= v <= admitted[1] if isinstance(admitted, tuple) else v in admitted


def _w49_arg_domain(name, arena):
    """Label a wave49 case beyond domain when an argument or argument-memory field breaks one of the body's
    _W49_ARG_RULES (audit A-1222-full); twins as each rule says. Applied after _w49_stub_domain, to its
    twins too (a stub twin inherits the case's arguments)."""
    import domain_label
    rules = _W49_ARG_RULES.get(name, ())
    twins = []

    def screen(item):
        args, memory = item
        if not rules or domain_label.reason_of(memory):
            return item
        bad = []
        for rule in rules:
            for v, setter in _w49_rule_value(rule, args, memory, arena):
                if not _w49_rule_admits(rule[2], v):
                    bad.append((rule, v, setter))
                    break
        if not bad:
            return item
        if all(rule[3] and setter for rule, _, setter in bad):
            variants = []
            for pick in (lambda adm, v: _w49_nearest(adm, v), lambda adm, v: min(adm), lambda adm, v: max(adm)):
                fix = [(setter, pick(rule[2], v)) for rule, v, setter in bad]
                if fix not in variants:
                    variants.append(fix)
            for fix in variants:
                mem = bytearray(memory)
                a = list(args)
                for setter, v in fix:
                    a = setter(a, mem, v)
                twin = CaseMemory(bytes(mem))
                twin.__dict__.update({k: v for k, v in getattr(memory, "__dict__", {}).items()
                                      if k != domain_label.KEY})
                twins.append((type(args)(a), twin))
            for rule, v, setter in bad:
                move = rule[5].get("move") if len(rule) > 5 else None
                if move is None or rule[0] != "arg":
                    continue
                import wave49_callbacks as w49
                g, off, stride = move
                po = w49.LAYOUT[g][1]
                ptr = int.from_bytes(bytes(memory[po:po + 4]), "little") - arena + off
                src = ptr + stride * (v if v < 0x80000000 else v - (1 << 32))
                for t in sorted(rule[2]):
                    dst = ptr + stride * t
                    if not (0 <= src and src + stride <= len(memory) and 0 <= dst and dst + stride <= len(memory)):
                        continue
                    others = []   # the other bad fields at their nearest, smallest and largest admitted values
                    for pick in (_w49_nearest, lambda adm, v: min(adm), lambda adm, v: max(adm)):
                        o = [(s2, pick(r2[2], v2)) for r2, v2, s2 in bad if r2 is not rule]
                        if o not in others:
                            others.append(o)
                    for o in others:
                        mem = bytearray(memory)
                        mem[dst:dst + stride] = bytes(memory[src:src + stride])
                        a = setter(list(args), mem, t)
                        for s2, v2 in o:
                            a = s2(a, mem, v2)
                        twin = CaseMemory(bytes(mem))
                        twin.__dict__.update({k: x for k, x in getattr(memory, "__dict__", {}).items()
                                              if k != domain_label.KEY})
                        twins.append((type(args)(a), twin))
        rule, v, _ = bad[0]
        return args, domain_label.label(memory, f"{rule[4]} (value {v:#x}; audit A-1222-full)")
    screen.twins = twins
    return screen


def w49_mode_cases(name, base, arena):
    """esp_smartconfig_start_local with each Wi-Fi mode esp_wifi_get_mode can report besides STA
    (NULL, AP, APSTA): the app's configuration, in domain (wave49_callbacks.MODE_* opt-in)."""
    import wave49_callbacks as w49
    if name != "esp_smartconfig_start_local" or not base:
        return
    # From the first in-domain base case that reaches esp_wifi_get_mode's ESP_OK path: a config (a
    # NULL config returns first), get_mode returning 0, and every tabled stub result in its table.
    def usable(c):
        mem = c[1]
        ok = lambda cb: int.from_bytes(bytes(mem[w49.RET_MAP[cb] - arena:w49.RET_MAP[cb] - arena + 4]), "little")
        return (c[0] and c[0][0] and ok("esp_wifi_get_mode") == 0
                and all(ok(cb) in w49.STUB_RETURNS[cb] for cb in w49.STUB_RETURNS))
    found = next((c for c in base if usable(c)), None)
    if found is None:
        return
    args, memory = found
    for mode in (0, 2, 3):
        mem = bytearray(memory)
        mem[w49.MODE_OFF:w49.MODE_OFF + 8] = w49.MODE_MAGIC + mode.to_bytes(4, "little")
        yield args, CaseMemory(bytes(mem))


def w49_alloc_fail_cases(name, base, arena):
    """Allocation failure with a fault outcome (verify.FAULT_TARGETS; coordinator approval
    2026-12-18, review 27 requirement): the body stores through a NULL _wifi_calloc result before it
    re-checks the global, which faults on the C3. Entry state is the real one before any start:
    the globals the body allocates are NULL.
    - sc_init_sniffer_glob: pAPListHead NULL, _wifi_calloc fails: stores 88(NULL) at +0x2e.
    - TOUCH_Init_guide_glob: pETGuideGlob and pCHListHead NULL; the first allocation (92 bytes)
      succeeds and the second (16) fails (wave49_callbacks.ALLOC_FAIL_* mask 0b10): stores 12(NULL)
      at +0x5e. Both globals are set and cleared only together (TOUCH_Init/Free_guide_glob), so
      both NULL is the only real entry state.
    - sc_wifi_scan_done (no fault; ordinary allocation failure): searched case 0 with the run's
      second allocation failing (mask 0b10) reaches 0x268's NULL arm. That is the second
      _wifi_calloc(92, 1) on the .L180 path (0x264): the body logs and returns (.L182) without
      using the NULL. Which allocation is the n-th depends on the static state the earlier cases
      leave (the body's own .bss flags), so the bit was found by replaying the verifier's case
      list in order up to this case and trying each bit. Re-derive it if the cases before it
      change."""
    import wave49_callbacks as w49
    if name == "sc_wifi_scan_done" and base:
        searched = list(searched_cases("sc_cases", name, base))
        if searched:
            args, memory = searched[0]
            mem = bytearray(memory)
            o = w49.ALLOC_FAIL_OFF
            mem[o:o + 8] = w49.ALLOC_FAIL_MAGIC + (0b10).to_bytes(4, "little")
            yield args, CaseMemory(bytes(mem))
        return
    if name not in ("sc_init_sniffer_glob", "TOUCH_Init_guide_glob") or not base:
        return
    args, memory = base[0]
    mem = bytearray(memory)
    calloc = w49.RET_MAP["osi_slot_368"] - arena
    if name == "sc_init_sniffer_glob":
        off = w49.LAYOUT["pAPListHead"][1]
        mem[off:off + 4] = bytes(4)
        mem[calloc:calloc + 4] = bytes(4)
    else:
        for sym in ("pETGuideGlob", "pCHListHead"):
            off = w49.LAYOUT[sym][1]
            mem[off:off + 4] = bytes(4)
        mem[calloc:calloc + 4] = (1).to_bytes(4, "little")
        o = w49.ALLOC_FAIL_OFF
        mem[o:o + 8] = w49.ALLOC_FAIL_MAGIC + (0b10).to_bytes(4, "little")
    yield args, CaseMemory(bytes(mem))


def w49_ht40_ctrl_cases(name, base):
    """sc_recv_callback_ht40_ctrl in state 5 (C3 snowball 07; coordinator RSSI ruling 2026-12-19:
    any int8 RSSI is in domain, since the C3 TRM bounds wifi_pkt_rx_ctrl_t's rssi nowhere).
    In state 5, ht40_scanning_sync_frame returns -1 at once (it reads ht40_state first), so every
    packet goes to .L94. That tests ht40_rssi_high <= rssi <= ht40_rssi_low (0x1b0, 0x1bc); the
    fall-through then tests the log byte SnifGlob+24 (0x1ca). The bounds come only from
    - ht40_init (0, 0), kept when the matching packet's ht40_lock_channel fails (it returns 0 on
      a first sighting), so 0x1da skips the writes while sc_ht40_get_qos_auth_group_info still
      sets state 5: route (a), with a packet RSSI of 0;
    - a locked scan at RSSI x: high = x+15 if negative else -1, low = x-15 (>= -128). For x >= 14
      that is [-1, x-15]: route (b), with x = 20 (bounds -1/5) and a packet RSSI of 2.
    SnifGlob+24 is the start config's enable_log byte (esp_smartconfig_start_local 0x166), so 0
    and 1 are both in domain; base case 24 with 0 takes 0x382's taken arm.
    Built from base cases 18 (state 5, bounds -35/-65 from a scan at -50) and 24 (reaches 0x382);
    the assertions stop a changed base list from silently building other cases."""
    import wave49_callbacks as w49
    if name != "sc_recv_callback_ht40_ctrl" or len(base) < 25:
        return
    L = w49.LAYOUT

    def put(mem, sym, val, n, add=0):
        o = L[sym][1] + add
        mem[o:o + n] = (val & ((1 << 8 * n) - 1)).to_bytes(n, "little")

    def get(mem, sym, n, add=0):
        o = L[sym][1] + add
        return int.from_bytes(bytes(mem[o:o + n]), "little", signed=True)

    for k in (18, 24):
        m = base[k][1]
        assert get(m, "ht40_state", 1) == 5 and (get(m, "ht40_rssi_high", 2), get(m, "ht40_rssi_low", 2)) == (-35, -65), k
    args24, mem24 = base[24]
    mem = bytearray(mem24)
    put(mem, "SnifGlob", 0, 1, 24)
    yield args24, CaseMemory(bytes(mem))
    args18, mem18 = base[18]
    for hi, lo, rssi, log in ((0, 0, 0, 1), (0, 0, 0, 0), (-1, 5, 2, 1)):
        mem = bytearray(mem18)
        put(mem, "ht40_rssi_high", hi, 2)
        put(mem, "ht40_rssi_low", lo, 2)
        put(mem, "SnifGlob", log, 1, 24)
        args = list(args18)
        args[1] = rssi & 0xFFFFFFFF
        yield tuple(args), CaseMemory(bytes(mem))


def w49_received_table_cases(name, base, arena):
    """sc_get_ssid_passwd over a decode table whose slots have all been received (C3 snowball 07).
    The body's sc_decode_data is the retail body (wave49_callbacks.KEEP_REAL): it fails a group when
    any of its slots has count 0 (slot entry +42). The fixture fills the table like other memory, so
    most base cases hold count-0 slots and every decode on them fails, leaving the success arms
    unreached. Each case here is a base case (excluded ones skipped) with every count-0 slot of the
    argument's table, the 312 entries at g_config_data's table + 40 + 1248 * a0 (a0 in {0, 1}),
    set to 1; data words and every other field are the base's. 1 is a count real transitions
    write: sc_recv_completed sets a group's eight counts to 101 (0x51c..0x53c), and the in-place
    halving loops (sc_recv_completed 0x19e, 0x3a2, 0x7aa, 0x998; sc_get_ssid_passwd 0x858, 0x9ba)
    take it through 50, 25, 12, 6, 3 and 1. Seeds g_config_data's table directly (counts only).
    g_change_ap is cleared, as in domain (PROOF-g_change_ap.md)."""
    import wave49_callbacks as w49
    if name != "sc_get_ssid_passwd":
        return
    held = _W49_HELD.get(name, ())
    flag = w49.LAYOUT["g_change_ap"][1]
    for k, (args, memory) in enumerate(base):
        if k in held or (args[0] & 0xffffffff) not in (0, 1):
            continue
        mem = bytearray(memory)
        tab = int.from_bytes(mem[w49.LAYOUT["g_config_data"][1]:][:4], "little") - arena
        first = tab + 42 + 4 * 312 * args[0]
        assert first + 4 * 312 <= tab + 0xa3b, "entries overlap the table's scalar fields"
        changed = False
        for o in range(first, first + 4 * 312, 4):
            if mem[o] == 0:
                mem[o] = 1
                changed = True
        if not changed:
            continue
        mem[flag] = 0
        yield args, CaseMemory(bytes(mem))


_W49_COUNTS = frozenset({0, 1, 3, 6, 12, 25, 50, 101})   # 101 and its in-place halvings


def w49_received_header_cases(name, base, arena):
    """sc_get_ssid_passwd over a received table whose header is band word 1 or 2 (C3 snowball 07).
    Each received-table case (w49_received_table_cases) gives four cases. The header fields are
    the ones sc_recv_completed writes together from the five received header bytes b40..b44
    (0x262..0x2d6; again at 0x862..0x8d6): table+0xa3f/0xa40 = b40 & 0x7f / b40 >> 7,
    +0xa3b/0xa3c = b41 & 0x7f / b41 >> 7, +0xa41/0xa42 = b42 & 0x7f / b42 >> 7, +0xa3a = b44,
    +0xaf4 = (b44 >> 1) & 3; for band word 1 or 2, +0xa38 = 0xa3f + 0xa3b + 0xa41 (+16 for 2)
    and +0xa3d = (0xa3b + 0xa41 + 16) & 0xf0. The case keeps the base's b40..b42 fields (masked
    to their ranges) and b44's other bits and recomputes the rest for the band word. In the
    argument's 312 entries each data word is set to 0x40 | (base word & 0x3f), a received length
    sc_data_frame accepts (sc_pkg_save stores it: sc_recv_callback_broadcast 0x35e/0x4e0,
    sc_recv_callback_ht40_ctrl 0x496); sc_decode_data reads only bits 0..5. Each count outside
    101 and its halvings is set to 1.
      1. band word 1, every group received;
      2. band word 2, every group received;
      3. band word 2, group n = (0xa3d + 4) // 5 + 2 (the first group the band-2 loop decodes,
         sc_get_ssid_passwd 0x202/0x8c6) not received: its eight counts are 0 (a halving of 1);
      4. band word 2, group n received with a wrong value: bit 0 of its first data word flipped.
    Seeds g_config_data's table directly (header fields, data words and counts)."""
    if name != "sc_get_ssid_passwd":
        return
    for args, memory in w49_received_table_cases(name, base, arena):
        a0 = args[0] & 0xffffffff
        for band, change in ((1, None), (2, None), (2, "lost"), (2, "wrong")):
            mem = bytearray(memory)
            tab = int.from_bytes(mem[8400:8404], "little") - arena
            f = lambda o: mem[tab + o]  # noqa: E731
            for o in (0xa3b, 0xa3f, 0xa41):
                mem[tab + o] &= 0x7f
            for o in (0xa3c, 0xa40, 0xa42):
                mem[tab + o] &= 1
            mem[tab + 0xa3a] = (f(0xa3a) & 0xf9) | band << 1
            mem[tab + 0xaf4] = band
            mem[tab + 0xa38] = (f(0xa3f) + f(0xa3b) + f(0xa41) + (16 if band == 2 else 0)) & 0xff
            mem[tab + 0xa3d] = (f(0xa3b) + f(0xa41) + 16) & 0xf0
            first = tab + 40 + 1248 * a0
            for e in range(first, first + 1248, 4):
                mem[e:e + 2] = (0x40 | mem[e] & 0x3f).to_bytes(2, "little")
                if mem[e + 2] not in _W49_COUNTS:
                    mem[e + 2] = 1
            n = (f(0xa3d) + 4) // 5 + 2
            group = [first + 4 * k for k in range(8 * n - 7, 8 * n + 1)]
            assert group[-1] < first + 1248
            if change == "lost":
                for e in group:
                    mem[e + 2] = 0
            elif change == "wrong":
                mem[group[0]] ^= 1
            yield args, CaseMemory(bytes(mem))


def _w49_header_bytes(mem, tab, a0):
    """The six header bytes b40..b45 sc_decode_data.part.0 (a1 = 1, a3 = 0) assembles from group
    1 of the argument's table: bit j of byte i is bit 5 - i of entry j + 1's data word."""
    out = [0] * 6
    for j in range(8):
        o = tab + 40 + 4 * (312 * a0 + 1 + j)
        word = int.from_bytes(mem[o:o + 2], "little")
        for i in range(6):
            out[i] |= ((word >> (5 - i)) & 1) << j
    return bytes(out)


def _w49_put_header(mem, tab, a0, head):
    for j in range(8):
        o = tab + 40 + 4 * (312 * a0 + 1 + j)
        word = int.from_bytes(mem[o:o + 2], "little") & ~0x3f
        for i in range(6):
            word |= ((head[i] >> j) & 1) << (5 - i)
        mem[o:o + 2] = word.to_bytes(2, "little")


def _w49_cmp_candidate(mem, tab, arena, crc):
    """Selection only: a scan node whose BSSID CRC-8 is `crc` and whose +49 (group cipher type) is
    the table's +0xaed, so the real sc_cmp_bssid_crc can return a node for this header."""
    import wave49_callbacks as w49
    off = w49.LAYOUT["pAPListHead"][1]
    head = int.from_bytes(mem[off:off + 4], "little") - arena
    node = int.from_bytes(mem[head + 88:head + 92], "little") if 0 <= head < len(mem) - 92 else 0
    for _ in range(32):
        o = node - arena
        if not node or not 0 <= o < len(mem) - 92:
            return False
        if w49._crc8_maxim(bytes(mem[o:o + 6])) == crc and mem[o + 49] == mem[tab + 0xaed]:
            return True
        node = int.from_bytes(mem[o + 88:o + 92], "little")
    return False


def w49_recv_header_bases(name, base, arena, per_kind=2):
    """Indices of the stored chain cases w49_recv_header_cases uses as bases (sc_pipeline.py
    mark-header-bases writes "header_base" on them, and prune keeps them): stored cases whose header
    is still to be decoded (cfg+0xa38 = 0) and whose group 1 is complete (eight non-zero counts,
    the +0x56 loop), up to `per_kind` for each stored-BSSID kind (zero or not) and log flag
    (SnifGlob+24 is 1 or not); a zero-BSSID base also needs a scan node sc_cmp_bssid_crc can match
    (_w49_cmp_candidate)."""
    import wave49_callbacks as w49
    cd = w49.LAYOUT["g_config_data"][1]
    log = w49.LAYOUT["SnifGlob"][1] + 24
    taken, out = {}, []
    for i, (args, memory) in enumerate(sc_chain_cases(name, base, arena)):
        a0 = args[0] & 0xffffffff
        mem = bytes(memory)
        tab = int.from_bytes(mem[cd:cd + 4], "little") - arena
        if a0 not in (0, 1) or mem[tab + 0xa38] != 0:
            continue
        if any(mem[tab + 42 + 4 * (312 * a0 + k)] == 0 for k in range(1, 9)):
            continue
        zero = mem[tab + 0xaee:tab + 0xaf4] == bytes(6)
        if zero and not _w49_cmp_candidate(mem, tab, arena, _w49_header_bytes(mem, tab, a0)[3]):
            continue
        kind = (zero, mem[log] == 1)
        if taken.get(kind, 0) >= per_kind:
            continue
        taken[kind] = taken.get(kind, 0) + 1
        out.append(i)
    return out


def w49_recv_header_cases(name, base, arena):
    """sc_recv_completed over a received header the phone did not send as the sender would (C3
    snowball 07, coordinator 2026-12-19). The header bytes are received bytes, in domain at every
    value. Bases are the body's stored chain cases marked "header_base" (w49_recv_header_bases;
    sc_chain_cases: real chains, the scan list and lock state as retail built them; a zero stored
    BSSID there comes from a peer beaconing as 00:00:00:00:00:00, sc_pipeline.cmp_bssid_records).
    Each base gives these cases, rewriting only the low six bits of group 1's eight data words
    (sc_decode_data.part.0 reads only those; bit 6 stays, as sc_data_frame requires), with b43
    (the BSSID CRC sc_cmp_bssid_crc is called with) unchanged:
      1. b45 is not the CRC-8 of b40..b44 (bit 0 flipped);
      2. band field (b44 >> 1) & 3 = 2, CRC correct;
      3. band field 3, CRC correct;
      4. b41 & 0x7f = 65 (> 64), CRC correct;
      5. b42 & 0x7f = 65, CRC correct;
      6. b40 & 0x7f = 0 (outside 1..32), CRC correct."""
    import wave49_callbacks as w49
    if name != "sc_recv_completed":
        return
    cd = w49.LAYOUT["g_config_data"][1]
    for args, memory in sc_chain_cases(name, base, arena, only=lambda c: c.get("header_base")):
        a0 = args[0] & 0xffffffff
        mem = bytearray(memory)
        tab = int.from_bytes(mem[cd:cd + 4], "little") - arena
        head = _w49_header_bytes(mem, tab, a0)
        crc = lambda h: h[:5] + bytes([w49._crc8_maxim(h[:5])])
        variants = [head[:5] + bytes([w49._crc8_maxim(head[:5]) ^ 1]),
                    crc(head[:4] + bytes([(head[4] & 0xf9) | 2 << 1])),
                    crc(head[:4] + bytes([(head[4] & 0xf9) | 3 << 1])),
                    crc(head[:1] + bytes([(head[1] & 0x80) | 65]) + head[2:5]),
                    crc(head[:2] + bytes([(head[2] & 0x80) | 65]) + head[3:5]),
                    crc(bytes([head[0] & 0x80]) + head[1:5])]
        for h in variants:
            out = bytearray(mem)
            _w49_put_header(out, tab, a0, h)
            assert _w49_header_bytes(out, tab, a0) == h
            yield args, CaseMemory(bytes(out))


def _family_cases(fam, *args):
    import importlib
    return (yield from importlib.import_module(f"case_families.{fam}").cases(*args))


FUZZ_CASES = "fuzz_cases"  # standing fuzzer-found cases (oracle/rv32/fuzz_cases.py)


DOMAIN_OVERRIDES = "domain_overrides.json"  # per-case beyond-domain labels (hook value audit)


def case_digest(args, memory):
    """The key a domain_overrides.json label checks: the SHA-256 of the case's arguments, its memory
    and any extra case attributes (overlays, ret_by_cb, ...), so a label cannot follow its memory to
    a sibling case with other arguments."""
    import hashlib
    h = hashlib.sha256()
    h.update(repr(tuple(args)).encode())
    h.update(b"\0")
    h.update(bytes(memory))
    extra = {k: v for k, v in getattr(memory, "__dict__", {}).items() if k != SC_CHAIN_TAG}
    if extra:
        h.update(b"\0")
        h.update(repr(sorted(extra.items())).encode())
    return h.hexdigest()


BTDM_STUB_RETURNS = "btdm_stub_returns.json"
BTDM_STUB_CALLERS = "btdm_stub_callers.json"
BTDM_STUB_COUPLING = "btdm_stub_coupling.json"
BTDM_TWINS_MAX = 3


def btdm_stub_screen(name):
    """BT domain screen (i) (bt-audit; coordinator ruling 2026-12-21 "BT hook/value audit" (1)), as
    (conditions, twinnable): one label_realize "stub" condition per callee with an exact retail result
    set (btdm_stub_returns.json, tools/bt_stub_returns.py) that this body's retail runs call
    (btdm_stub_callers.json, tools/bt_stub_callers.py). A case realizes one when the stub delivers a
    value outside the set and the body uses it (label_realize.py); it is then labelled beyond domain.
    twinnable: those callees that may take an in-domain twin: the (body, callee) pair is uncoupled in
    the bt-slots ROM read/write-set census (btdm_stub_coupling.json, tools/bt_stub_coupling.py) and the
    callee is called at most once in any run. ([], {}) for any other body."""
    import json
    from pathlib import Path
    if name not in TARGETS or TARGETS[name][3] not in BTDM_SEARCH_FAMILIES:
        return [], {}
    here = Path(__file__).resolve().parent
    callers = json.loads((here / BTDM_STUB_CALLERS).read_text()).get(name, {})
    if not callers:
        return [], {}
    exact = json.loads((here / BTDM_STUB_RETURNS).read_text())["exact"]
    # Pair-level coupling (coordinator ruling 2026-12-22, item 2): the bt-slots ROM read/write-set census.
    twin_ok = {cb for body, cb in json.loads((here / BTDM_STUB_COUPLING).read_text())["uncoupled_pairs"] if body == name}
    conds = [{"kind": "stub", "cb": cb, "real": sorted(exact[cb])} for cb in sorted(callers) if cb in exact]
    twinnable = {cb: sorted(exact[cb]) for cb, calls in callers.items() if cb in exact and cb in twin_ok and calls <= 1}
    return conds, twinnable


def btdm_stub_conditions(name):
    return btdm_stub_screen(name)[0]


BTDM_CALLER_ARGS = "btdm_caller_args.json"
BTDM_GLOBAL_WRITERS = "btdm_global_writers.json"
BTDM_ARG_TWINS_MAX = 32
BTDM_GLOBAL_TWIN_BASES = 4   # base cases per body that take screen (iii) twins
# Values that stand for an address a real caller passes ("addr" in btdm_caller_args.json): the case's arena,
# the image and stub area, and the oracle's stack (the fixture relocates every real address)
BTDM_ADDR_RANGES = ((0x10000, 0x40000), (0x700000, 0x900000))
# A private run (held bodies included) may point these at the full tables in local/embargo
BTDM_SCREEN_ENV = "BTDM_SCREEN2_DIR"


def _btdm_screen2_table(file):
    import json
    import os
    from pathlib import Path
    d = os.environ.get(BTDM_SCREEN_ENV)
    path = (Path(d) if d else Path(__file__).resolve().parent) / file
    return json.loads(path.read_text())


def btdm_screen2(name):
    """BT domain screens (ii) and (iii) (bt-screen2; coordinator ruling 2026-12-21 "BT hook/value audit" (1)),
    as (sites, gconds).

    sites: the distinct argument vectors of the body's real call sites (btdm_caller_args.json, from
    evidence/c3-snowball-08/libbtdm_app/screen-2/btscreen2.py: flash calls, ROM rev3/rev101 jal and funcs
    slot calls), each a0..a7 a list of constants ("addr" = an address) or None (not constant); [] when the
    census leaves the body unconstrained (public or ESP-IDF-named, address taken outside the funcs tables,
    slot hazards, no call site) or a site passes no constant at all.
    gconds: one label_realize "global" condition per field of a ROM-bound object the body loads directly
    whose writer set is exact (btdm_global_writers.json: every store in ROM rev3/rev101 and libbtdm_app.a
    covering it writes a constant at the same offset and width, the object's address never escapes, and
    A-BTIFINIT gives its initial value), placed at the object's arena offset in the family LAYOUT.
    ([], []) for any other body."""
    if name not in TARGETS or TARGETS[name][3] not in BTDM_SEARCH_FAMILIES:
        return [], []
    import importlib
    args = _btdm_screen2_table(BTDM_CALLER_ARGS)["bodies"].get(name)
    sites = []
    if args and not args["unconstrained"] and args["sites"]:
        sites = [[None if v is None else set(v) for v in site] for site in args["sites"]]
        if any(all(v is None for v in site) for site in sites):
            sites = []
    gw = _btdm_screen2_table(BTDM_GLOBAL_WRITERS)
    module = importlib.import_module(f"{TARGETS[name][3]}_callbacks")
    gconds = []
    for obj, off, width in gw["loads"].get(name, ()):
        row = gw["objects"].get(obj)
        field = (row or {}).get("fields", {}).get(f"{off}:{width}", {})
        if "values" not in field:
            continue
        for n in row["names"]:
            lay = module.LAYOUT.get(n)
            if lay is not None and not lay[0] and off + width <= lay[2]:
                gconds.append({"kind": "global", "name": n, "off": off, "at": lay[1] + off, "width": width,
                               "values": sorted(field["values"])})
                break
    return sites, gconds


BTDM_PTR_FIELDS = "btdm_ptr_fields.json"


def btdm_ptr_rows(name):
    """{argument index: row} of NAME's BT pointer-field screen (bt-ptrscreen, 2026-12-22;
    evidence/c3-snowball-08/libbtdm_app/ptrscreen): btdm_ptr_fields.json lists, per body and address register,
    the bytes behind the pointer whose entry value every real call site fixes (the callers' stack objects at
    the call in flash and ROM rev3/rev101), {offset: [byte values]}, and the span of the body's loads.
    {} for any other body."""
    if name not in TARGETS or TARGETS[name][3] not in BTDM_SEARCH_FAMILIES:
        return {}
    import json
    import os
    from pathlib import Path
    # a private run (BTDM_SCREEN2_DIR) may carry its own table; without one there, the tracked table applies
    d = os.environ.get(BTDM_SCREEN_ENV)
    path = Path(d) / BTDM_PTR_FIELDS if d and (Path(d) / BTDM_PTR_FIELDS).is_file() else \
        Path(__file__).resolve().parent / BTDM_PTR_FIELDS
    rows = json.loads(path.read_text())["bodies"].get(name, {})
    return {int(reg[1:]): row for reg, row in rows.items()}


def _btdm_ptr_conditions(name, rows, args):
    """The label_realize "ptrfield" conditions of a case with register arguments ARGS (one per screened
    register the case sets; the fixture's fill in an unset register is screen (ii)'s business)."""
    return [{"kind": "ptrfield", "name": name, "reg": 10 + k, "base": args[k] & 0xFFFFFFFF, "span": row["span"],
             "offsets": row["offsets"], "why": "no real call site's object holds it at entry (btdm_ptr_fields.json)"}
            for k, row in sorted(rows.items()) if k < len(args)]


def _btdm_ptr_fixes(conds, arena, memory):
    """[(arena offset, value)]: the case's own pointed-to bytes that are out of set, each set to the smallest
    in-set value (the in-domain twin)."""
    fixes = []
    for c in conds:
        for o, vals in sorted(c["offsets"].items(), key=lambda x: int(x[0])):
            off = c["base"] - arena + int(o)
            if 0 <= off < len(memory) and memory[off] not in vals:
                fixes.append((off, min(vals)))
    return fixes


def btdm_screen_active(name):
    """True when any BT screen attaches conditions to this body's cases (verify.py installs the realizer)."""
    sites, gconds = btdm_screen2(name)
    return bool(btdm_stub_conditions(name) or sites or gconds or btdm_ptr_rows(name))


def _btdm_admits(real, v, arena, size):
    """A real call site's register value set REAL admits the case's value V (screen (ii))."""
    return v in real or ("addr" in real and (arena <= v < arena + size
                                             or any(lo <= v < hi for lo, hi in BTDM_ADDR_RANGES)))


def _btdm_arg_condition(sites, args, arena, size):
    """The screen (ii) condition of a case with register arguments ARGS, or None when a site matches."""
    vals = [(a & 0xffffffff) for a in args] + [0] * (8 - len(args))
    wrong = [[10 + k for k in range(8) if site[k] is not None and not _btdm_admits(site[k], vals[k], arena, size)]
             for site in sites]
    if not all(wrong):
        return None
    return {"kind": "arg", "wrong": wrong, "values": {str(r): vals[r - 10] for w in wrong for r in w}}


def _btdm_arg_fix(sites, args, arena, size):
    """The arguments of the site needing the fewest register changes, each changed register set to that
    site's smallest constant; None when every closest site needs an address the emulator cannot supply."""
    vals = [(a & 0xffffffff) for a in args] + [0] * (8 - len(args))
    best = None
    for site in sites:
        wrong = [k for k in range(8) if site[k] is not None and not _btdm_admits(site[k], vals[k], arena, size)]
        if not all(any(x != "addr" for x in site[k]) for k in wrong):
            continue
        if best is None or len(wrong) < len(best[1]):
            best = (site, wrong)
    if best is None:
        return None
    site, wrong = best
    fixed = list(vals)
    for k in wrong:
        fixed[k] = min(x for x in site[k] if x != "addr")
    return type(args)(fixed[:max(len(args), max(wrong) + 1)])


def _btdm_delivered(name, memory, cb):
    """The words the family stub of CB delivers in a case whose memory is MEMORY, before any fixture
    effect: the case's ret_by_cb script, else the family's fallback word (wave53: the callee's RET_MAP
    slot; wave54..57: the shared RET_SLOT word)."""
    import importlib
    script = (getattr(memory, "ret_by_cb", None) or {})
    if cb in script:
        v = script[cb]
        return [(x[0] if isinstance(x, (list, tuple)) else x) & 0xffffffff for x in (v if isinstance(v, list) else [v])
                if isinstance(x[0] if isinstance(x, (list, tuple)) else x, int)]
    module = importlib.import_module(f"{TARGETS[name][3]}_callbacks")
    address = module.RET_MAP[cb] if TARGETS[name][3] == "wave53" else module.RET_SLOT
    off = address - 0x400000
    return [int.from_bytes(bytes(memory[off:off + 4]), "little")] if 0 <= off <= len(memory) - 4 else []


def override_entries(name, table):
    """The domain_overrides.json entries of name that apply to this tree.

    An entry may name the untracked searched-case pool its case comes from ("pool": a directory
    under oracle/rv32/, e.g. "espnow_cases"). Such a case exists only while <pool>/<name>.json is
    present (tier 3 data, oracle/README.md); without the file the case is not in the stream at all,
    so its label is skipped. With the file present the entry is enforced like any other: its index
    must exist and its case digest must match (fail closed)."""
    from pathlib import Path
    here = Path(__file__).resolve().parent
    return {index: entry for index, entry in table.items()
            if "pool" not in entry or (here / entry["pool"] / f"{name}.json").is_file()}


def _override_twins(name, index, entry, arena, size):
    """The in-domain twins a domain_overrides.json entry asks for, as {"set": [(offset, length, value)],
    "args": list or None}:
    - "twin_zero": [[address, length], ...]: one twin with those words cleared;
    - "twins": [{"set": [[address, length, value], ...], "args": [...] (optional), "why": "..."}, ...]:
      one twin per item, with those words set (little-endian) and, if given, the arguments replaced.
      Each item names why its values are in domain (audit A-1222-full: a twin's values must be ones
      real writers, callers or callees produce).
    An entry with "label": false keeps its case in domain and only adds the twins (its "reason" then says
    why the twins are wanted)."""
    def word(address, length, value):
        off = address - arena
        if not (0 <= off and length > 0 and off + length <= size):
            raise ValueError(f"{DOMAIN_OVERRIDES}: {name} case {index} twin word "
                             f"[{address:#x}, {length}] is outside the case memory")
        if not 0 <= value < 1 << (8 * length):
            raise ValueError(f"{DOMAIN_OVERRIDES}: {name} case {index} twin value {value:#x} does not fit "
                             f"{length} bytes")
        return off, length, value
    out = []
    if entry.get("twin_zero"):
        out.append({"set": [word(a, n, 0) for a, n in entry["twin_zero"]], "args": None})
    for item in entry.get("twins", ()):
        if not item.get("why"):
            raise ValueError(f"{DOMAIN_OVERRIDES}: {name} case {index}: a twin needs a 'why'")
        args = item.get("args")
        out.append({"set": [word(a, n, v) for a, n, v in item.get("set", ())],
                    "args": [a & 0xFFFFFFFF for a in args] if args is not None else None})
    return out


def cases(name, arena, nvs, ic, case, mesh_base_only=False, base_only=False):
    """Every fixture case of name (_cases_overridden), and for libbtdm_app bodies the BT screen (i)
    conditions (btdm_stub_screen) attached to every case not already labelled. They are attached after
    the domain-override check, so they never change a case's digest.

    Twins (the libmesh rule, targets._w5x_stub_domain): a case whose static stub words include one
    outside a checked callee's set gets in-domain twins after every other case, when every such callee
    is twinnable. Twin j answers each of them through ret_by_cb with the j-th value of its set (cycling),
    j < min(BTDM_TWINS_MAX, the largest set), so both a zero and a non-zero result can appear. A twin
    carries the conditions too: one that realizes is recorded (verify.py twins_realized) and labelled."""
    stream = _cases_caller_domain(name, arena, nvs, ic, case, mesh_base_only, base_only)
    conds, twinnable = ([], {}) if (base_only or mesh_base_only) else btdm_stub_screen(name)
    sites, gconds = ([], []) if (base_only or mesh_base_only) else btdm_screen2(name)
    prows = {} if (base_only or mesh_base_only) else btdm_ptr_rows(name)
    if not conds and not sites and not gconds and not prows:
        yield from stream
        return
    import domain_label
    import hashlib
    real = {c["cb"]: set(c["real"]) for c in conds}
    twins = []
    arg_twins, seen_twins = [], set()
    global_bases = 0

    def case_conds(args, memory):
        out = conds + gconds + _btdm_ptr_conditions(name, prows, args)
        if sites:
            ac = _btdm_arg_condition(sites, args, arena, len(memory))
            if ac:
                out = out + [ac]
        return out

    ptr_twins, seen_ptr = [], set()

    def ptr_twin(args, memory):
        """Pointer-field screen (bt-ptrscreen): a case whose own pointed-to bytes are out of set gets one
        in-domain twin with them set to the smallest in-set value (deduplicated)."""
        fixes = _btdm_ptr_fixes(_btdm_ptr_conditions(name, prows, args), arena, memory)
        if not fixes:
            return
        raw = bytearray(memory)
        for off, v in fixes:
            raw[off] = v
        key = (tuple(args), hashlib.sha256(bytes(raw)).hexdigest(),
               repr(sorted((k, v) for k, v in getattr(memory, "__dict__", {}).items() if k != domain_label.COND_KEY)))
        if key in seen_ptr:
            return
        seen_ptr.add(key)
        twin = CaseMemory(bytes(raw))
        twin.__dict__.update({k: v for k, v in getattr(memory, "__dict__", {}).items()
                              if k not in (domain_label.COND_KEY,)})
        twin.domain_twin = True
        ptr_twins.append((args, domain_label.conditional(twin, case_conds(args, twin))))

    for args, memory in stream:
        if domain_label.reason_of(memory):
            yield args, memory
            continue
        yield args, domain_label.conditional(memory, domain_label.conditions_of(memory) + case_conds(args, memory))
        if getattr(memory, "domain_twin", False):
            continue
        if prows:
            ptr_twin(args, memory)
        # Screen (ii) twin (the libmesh rule, targets._w5x_stub_domain): a case no real call site matches gets
        # one twin with the closest site's arguments (deduplicated; at most BTDM_ARG_TWINS_MAX per body)
        if sites and len(arg_twins) < BTDM_ARG_TWINS_MAX and _btdm_arg_condition(sites, args, arena, len(memory)):
            fixed = _btdm_arg_fix(sites, args, arena, len(memory))
            key = (tuple(fixed), hashlib.sha256(bytes(memory)).hexdigest(),
                   repr(sorted((k, v) for k, v in getattr(memory, "__dict__", {}).items()
                               if k != domain_label.COND_KEY))) if fixed is not None else None
            if key is not None and key not in seen_twins:
                seen_twins.add(key)
                twin = CaseMemory(bytes(memory))
                twin.__dict__.update({k: v for k, v in getattr(memory, "__dict__", {}).items()
                                      if k not in (domain_label.COND_KEY,)})
                twin.domain_twin = True
                arg_twins.append((fixed, domain_label.conditional(twin, case_conds(fixed, twin))))
        # Screen (iii) twins: a screened field whose case value is out of its writer set (or set by the family
        # fill outside the case's bytes) gets twins holding the j-th value of the set, j < min(3, set size), for
        # the first BTDM_GLOBAL_TWIN_BASES cases; a twin carries every condition (one that realizes is labelled)
        if gconds and global_bases < BTDM_GLOBAL_TWIN_BASES:
            out = [c for c in gconds if not (c["at"] + c["width"] <= len(memory) and int.from_bytes(
                bytes(memory[c["at"]:c["at"] + c["width"]]), "little") in c["values"])]
            if out:
                global_bases += 1
                for j in range(min(BTDM_TWINS_MAX, max(len(c["values"]) for c in out))):
                    raw = bytearray(memory)
                    overlay = list(getattr(memory, "overlay", ()) or ())
                    for c in out:
                        v = c["values"][j % len(c["values"])].to_bytes(c["width"], "little")
                        if c["at"] + c["width"] <= len(raw):
                            raw[c["at"]:c["at"] + c["width"]] = v
                        else:
                            overlay.append((arena + c["at"], v))
                    twin = CaseMemory(bytes(raw))
                    twin.__dict__.update({k: v for k, v in getattr(memory, "__dict__", {}).items()
                                          if k not in (domain_label.COND_KEY,)})
                    if overlay:
                        twin.overlay = tuple(overlay)
                    twin.domain_twin = True
                    arg_twins.append((args, domain_label.conditional(twin, case_conds(args, twin))))
        if not conds:
            continue
        bad = [cb for cb in real if any(v not in real[cb] for v in _btdm_delivered(name, memory, cb))]
        if not bad or any(cb not in twinnable for cb in bad):
            continue
        for j in range(min(BTDM_TWINS_MAX, max(len(twinnable[cb]) for cb in bad))):
            twin = CaseMemory(bytes(memory))
            twin.__dict__.update({k: v for k, v in getattr(memory, "__dict__", {}).items()
                                  if k not in (domain_label.COND_KEY,)})
            script = dict(getattr(memory, "ret_by_cb", None) or {})
            for cb in bad:
                script[cb] = twinnable[cb][j % len(twinnable[cb])]
            twin.ret_by_cb = script
            twin.domain_twin = True
            twins.append((args, domain_label.conditional(twin, case_conds(args, twin))))
    yield from twins
    yield from arg_twins
    yield from ptr_twins


def _cases_caller_domain(name, arena, nvs, ic, case, mesh_base_only=False, base_only=False):
    """Every fixture case of name (see _cases_unlabelled), with the per-case beyond-domain labels of
    oracle/rv32/domain_overrides.json applied to the full case list. Each label names the case by
    index and by case_digest (arguments, memory and extras), and a mismatch fails closed: a label
    never moves to another case. A missing table raises for every caller. Labels on searched-pool
    cases name their pool and apply only while it is present (override_entries). Then the per-body
    caller-domain screen (caller_domain.py, audit A-1222-full) labels cases a real caller cannot
    pass and appends its in-domain cases (not for base_only streams)."""
    stream = _cases_overridden(name, arena, nvs, ic, case, mesh_base_only, base_only)
    if base_only or mesh_base_only:
        yield from stream
        return
    import caller_domain
    yield from caller_domain.apply(name, arena, stream)


def _cases_overridden(name, arena, nvs, ic, case, mesh_base_only=False, base_only=False):
    """Every fixture case of name (see _cases_unlabelled), with the per-case beyond-domain labels of
    oracle/rv32/domain_overrides.json applied to the full case list. Each label names the case by
    index and by case_digest (arguments, memory and extras), and a mismatch fails closed: a label
    never moves to another case. A missing table raises for every caller. Labels on searched-pool
    cases name their pool and apply only while it is present (override_entries).

    An entry with "match": "digest" (its key is then only a name, e.g. "hand:0") labels the case(s) whose
    case_digest equals its sha256, wherever they sit in the stream. Use it for cases after an untracked
    searched pool (libbtdm_app hand fixtures follow btdm_cases/), whose index moves when the pool is absent.
    It fails closed too: an entry that matches no case raises."""
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parent / DOMAIN_OVERRIDES
    if not path.is_file():
        raise FileNotFoundError(f"{path}: the domain-override table is missing")
    stream = _cases_unlabelled(name, arena, nvs, ic, case, mesh_base_only, base_only)
    if base_only or mesh_base_only:
        yield from stream
        return
    table = override_entries(name, json.loads(path.read_text()).get(name, {}))
    if not table:
        yield from stream
        return
    import domain_label
    seen = set()
    twins = []
    by_digest = {e["sha256"]: k for k, e in table.items() if e.get("match") == "digest"}
    for index, (args, memory) in enumerate(stream):
        key = str(index)
        entry = table.get(key)
        if entry is not None and entry.get("match") == "digest":
            entry = None   # a digest entry's key is a name, not an index
        if by_digest:
            digest = case_digest(args, memory)
            if digest in by_digest:
                if entry is not None:
                    raise ValueError(f"{DOMAIN_OVERRIDES}: {name} case {index} has an index and a digest label")
                key = by_digest[digest]
                entry = table[key]
        if entry is not None:
            digest = case_digest(args, memory)
            if digest != entry["sha256"]:
                raise ValueError(f"{DOMAIN_OVERRIDES}: {name} case {index} changed ({digest[:12]})")
            for twin_spec in _override_twins(name, index, entry, arena, len(memory)):
                # An in-domain twin: the same case with the out-of-domain word(s) cleared (twin_zero, for
                # example g_ic+628 NULL, as in the default sdkconfig) or set to in-domain values (twins:
                # audit A-1222-full; each twin sets words and, optionally, replaces arguments). Twins run
                # after every other case, so the indices the table names never move.
                raw = bytearray(memory)
                for off, length, value in twin_spec["set"]:
                    raw[off:off + length] = value.to_bytes(length, "little")
                if type(memory) in (bytes, bytearray):
                    twin = bytes(raw)
                else:
                    twin = type(memory)(bytes(raw))
                    twin.__dict__.update(memory.__dict__)  # overlays, ret_by_cb, ...
                    twin.__dict__.pop(domain_label.KEY, None)  # a screen's static label stays on the original
                    if twin_spec["args"] is not None and domain_label.COND_KEY in twin.__dict__:
                        # the original's argument conditions were made for its arguments; the twin's replaced
                        # arguments carry their own "why". Memory conditions (stubs, globals) stay.
                        twin.__dict__[domain_label.COND_KEY] = [
                            c for c in twin.__dict__[domain_label.COND_KEY] if c.get("kind") != "arg"]
                twins.append((type(args)(twin_spec["args"]) if twin_spec["args"] is not None else args, twin))
            if entry.get("label", True):
                memory = domain_label.label(memory, entry["reason"])
            seen.add(key)
        yield args, memory
    missing = sorted(set(table) - seen, key=lambda k: (not k.isdigit(), int(k) if k.isdigit() else 0, k))
    if missing:
        raise ValueError(f"{DOMAIN_OVERRIDES}: {name} has no case {missing[0]}")
    yield from twins


def _cases_unlabelled(name, arena, nvs, ic, case, mesh_base_only=False, base_only=False):
    """Every fixture case of name: its family's cases, then any standing fuzzer-found cases
    (oracle/rv32/fuzz_cases/<name>.json), each a sparse byte diff on one of those cases."""
    if TARGETS[name][3] in ("wave43", "wave44", "wave45", "wave47", "wave48") and not (base_only or mesh_base_only):
        # libphy/libcoexist/libwapi/libespnow stub audits: label out-of-table stub results, then
        # their in-domain twins.
        stub = {"wave43": _phy_stub_domain, "wave44": _phy_stub_domain, "wave45": _w45_stub_domain,
                "wave47": _w47_stub_domain, "wave48": _w48_stub_domain}[TARGETS[name][3]](name, arena)
        yield from map(stub, _cases_with_fuzz(name, arena, nvs, ic, case, mesh_base_only, base_only))
        yield from stub.twins
        if TARGETS[name][3] in ("wave43", "wave44"):
            # libphy in-domain cases (audit A-1222): explicit arguments and stub results that real
            # callers and callees produce, on the first base case (phy_stub_returns.DOMAIN_CASES).
            import importlib
            import phy_stub_returns as phy
            rows = phy.DOMAIN_CASES.get(name, ())
            if rows:
                module = importlib.import_module(f"{TARGETS[name][3]}_callbacks")
                _, first = next(iter(_cases_with_fuzz(name, arena, nvs, ic, case, base_only=True)))
                for row_args, results in rows:
                    mem = bytearray(first)
                    for cb, value in results.items():
                        off = module.RET_MAP[cb] - arena
                        mem[off:off + 4] = (value & 0xFFFFFFFF).to_bytes(4, "little")
                    yield tuple(a & 0xFFFFFFFF for a in row_args), bytes(mem)
        return
    yield from _cases_with_fuzz(name, arena, nvs, ic, case, mesh_base_only, base_only)


def _w47_stub_domain(name, arena):
    """Label a wave47 case beyond domain when its body calls a stub whose result in the case is not
    one the real callee returns (wave47_callbacks.STUB_RETURNS; tools/stub_retsets.py over retail).
    The label names the stub and the value. Bodies' direct stub calls: w47_stub_callers.json
    (relocations of the pinned archive). Each labelled case also gets an in-domain twin with real
    results, yielded after all the body's other cases (label.twins). As _w49_stub_domain."""
    import json
    from pathlib import Path
    import domain_label
    import wave47_callbacks as w47
    called = json.loads((Path(__file__).resolve().parent / "w47_stub_callers.json").read_text()).get(name, [])
    checks = [(cb, w47.RET_MAP[cb] - arena) for cb in called if cb in w47.STUB_RETURNS]
    twins = []

    def label(item):
        args, memory = item
        if not checks or domain_label.reason_of(memory):
            return item
        bad = [(cb, off, int.from_bytes(bytes(memory[off:off + 4]), "little")) for cb, off in checks]
        bad = [b for b in bad if b[2] not in w47.STUB_RETURNS[b[0]]]
        if not bad:
            return item
        # The in-domain twin: each out-of-table result replaced by a real one (0 when the callee can
        # return it, else its smallest result).
        mem = bytearray(memory)
        for cb, off, _ in bad:
            real = 0 if 0 in w47.STUB_RETURNS[cb] else min(w47.STUB_RETURNS[cb])
            mem[off:off + 4] = real.to_bytes(4, "little")
        twin = CaseMemory(bytes(mem))
        twin.__dict__.update(getattr(memory, "__dict__", {}))  # e.g. a fault outcome; never a label here
        twins.append((args, twin))
        cb, _, v = bad[0]
        return args, domain_label.label(memory, f"{cb} result {v:#x} is not one the callee returns")
    label.twins = twins
    return label


def _w48_stub_domain(name, arena):
    """As _w47_stub_domain, for wave48 (libespnow): label a case beyond domain when its body calls a
    stub (w48_stub_callers.json) whose result is not one the real callee returns
    (wave48_callbacks.STUB_RETURNS), naming the stub and the value; a slot holding a sequence-model tag
    (wave48_callbacks.MODEL_TAGS) is the model's and is not checked. Each labelled case gets an
    in-domain twin with real results, yielded after the body's other cases: an impossible non-zero
    result becomes the callee's smallest real non-zero result (an error stays an error), an impossible
    zero its smallest real result."""
    import json
    from pathlib import Path
    import domain_label
    import wave48_callbacks as w48
    called = json.loads((Path(__file__).resolve().parent / "w48_stub_callers.json").read_text()).get(name, [])
    checks = [(cb, w48.RET_MAP[cb] - arena) for cb in called if cb in w48.STUB_RETURNS]
    twins = []

    def returns(cb):
        # A (caller, callee) pair whose call arguments exclude some of the callee's codes.
        return w48.CALL_RETURNS.get((name, cb), w48.STUB_RETURNS[cb])

    def label(item):
        args, memory = item
        if not checks or domain_label.reason_of(memory):
            return item
        bad = [(cb, off, int.from_bytes(bytes(memory[off:off + 4]), "little")) for cb, off in checks]
        bad = [b for b in bad if b[2] >> 16 not in w48.MODEL_TAGS and b[2] not in returns(b[0])]
        if not bad:
            return item
        mem = bytearray(memory)
        for cb, off, v in bad:
            real = returns(cb)
            nonzero = [r for r in real if r]
            pick = min(nonzero) if v and nonzero else min(real)
            mem[off:off + 4] = pick.to_bytes(4, "little")
        twin = CaseMemory(bytes(mem))
        twin.__dict__.update(getattr(memory, "__dict__", {}))  # e.g. a fault outcome; never a label here
        twins.append((args, twin))
        cb, _, v = bad[0]
        return args, domain_label.label(memory, f"{cb} result {v:#x} is not one the callee returns")
    label.twins = twins
    return label


def _phy_stub_domain(name, arena):
    """As _w48_stub_domain, for libphy's wave43/wave44 families: a case whose body calls a stub
    (phy_stub_callers.json) with a result outside phy_stub_returns.STUB_RETURNS is labelled beyond
    domain, naming the stub and the value, and gets an in-domain twin (an impossible non-zero result
    becomes the smallest real non-zero result, an impossible zero the smallest real result). Bodies
    whose stubs use sequence models (SEQUENCE_MODEL_BODIES) are not checked.

    Audit A-1222 (2026-12-22): callees whose result set is a bounded range (phy_stub_returns
    result_ranges: STUB_RANGES generated from the retail markers, HAND_RANGES proven by hand) are
    checked the same way, the twin taking the nearest in-range value; and a body with an argument
    domain (phy_stub_returns.ARG_DOMAIN: every in-domain caller passes a bounded value) has a case
    whose argument lies outside it labelled, the twin taking the nearest in-domain argument.

    Screen (ii), arguments (phy-argscreen, 2026-12-22; the libmesh screen (ii) model): a case is in
    domain only if some default-build call site could pass its arguments. phy_caller_args.json
    (tools/phy_caller_args.py: anchor-aware call-site census over the default-build archives, relational
    constants, pass-through propagation, conservative entry liveness) gives each screened body its
    in-domain tuples over the registers it may read. A case matches a tuple when each register the tuple
    fixes holds that constant, or, for "addr", points into the case memory, the image or the stack; a
    register the case does not set holds the fixture's fill, which matches no constant (fail closed). A
    case matching no tuple is labelled, naming the registers; it gets one twin per tuple (the case with
    the differing registers set, extended to cover them; registers it adds outside the tuple are 0), so
    every in-domain argument combination a labelled case could take is run. An "addr" register in a twin
    points into the caller's frame above the callee's initial sp (PHY_TWIN_FRAME), as the stack-slot
    addresses most callers pass do; the screen admits any address there.

    Pointer fields (phy-ptrscreen, 2026-12-22; evidence/c3-snowball-08/phy-ptrscreen): phy_ptr_fields.json
    lists, per body and address register, the bytes behind the pointer whose entry value every default-build
    call site fixes (writer census of phy_param and chip7_phy_init_ctrl with values, and the callers' frame
    stores before the call). Every case and twin of such a body carries label_realize "ptrfield" conditions
    (path-sensitive: only a body load of an out-of-set entry byte whose value the body uses labels the case,
    on the retail run; a byte stored to, or an object handed to a callee, is no longer checked). A case whose
    own arena bytes there are out of set also gets an in-domain twin with those bytes set to the smallest
    in-set value."""
    import importlib
    import json
    from pathlib import Path
    import domain_label
    import phy_hooks
    import phy_stub_returns as phy
    module = importlib.import_module(f"{TARGETS[name][3]}_callbacks")
    called = json.loads((Path(__file__).resolve().parent / "phy_stub_callers.json").read_text()).get(name, [])
    seq = name in phy.SEQUENCE_MODEL_BODIES
    checks = [] if seq else \
        [(cb, module.RET_MAP[cb] - arena) for cb in called if cb in phy.STUB_RETURNS and cb in module.RET_MAP]
    ranged = [] if seq else \
        [(cb, module.RET_MAP[cb] - arena, phy.result_ranges(cb)) for cb in called
         if cb not in phy.STUB_RETURNS and phy.result_ranges(cb) and cb in module.RET_MAP
         and (name, cb) not in phy.RANGE_UNSCREENED]
    argdom = phy.ARG_DOMAIN.get(name, {})
    argalts = phy_arg_screen(name)
    twins = []

    def admits(real, v, size):
        if v is None:   # the fixture's fill in a register the case does not set
            return False
        if real == "addr":
            return arena <= v < arena + size or 0x10000 <= v < 0x30000 or 0x800000 <= v < 0x804000
        return v == real

    def arg_alts(args, size):
        """None when a default-build tuple admits ARGS, else (the first tuple's wrong registers, the
        twin argument lists: one per tuple whose wrong registers are all constants)."""
        vals = [a & 0xFFFFFFFF for a in args] + [None] * (8 - len(args))
        first, fixes = None, []
        for alt in argalts:
            wrong = [k for k, real in alt if not admits(real, vals[k], size)]
            if not wrong:
                return None
            first = first or wrong
            n = max(len(args), max(wrong) + 1)
            fixed = [0 if v is None else v for v in vals[:n]]
            for k, real in alt:
                if k in wrong:
                    # an address: a slot of the caller's frame, above the callee's initial sp (the kind of
                    # address real callers pass; its contents are the fixture's stack fill)
                    fixed[k] = PHY_TWIN_FRAME + 0x40 * k if real == "addr" else real
            if fixed not in fixes:
                fixes.append(fixed)
        return first, fixes

    def label(item):
        args, memory = item
        if not (checks or ranged or argdom or argalts) or domain_label.reason_of(memory):
            return item
        # The words the stub really hands back: its RET_MAP slot, or a phy_hooks RET/RUNS sequence.
        hook = phy_hooks.HOOK_OFFSET   # memory is the arena from its base
        bad = [(cb, off, v) for cb, slot in checks
               for off, v in (phy.delivered(memory, hook, module.CALLBACKS, cb, slot) or ())]
        bad = [b for b in bad if b[2] not in phy.STUB_RETURNS[b[0]]]
        bad_r = [(cb, off, v, rg) for cb, slot, rg in ranged
                 for off, v in (phy.delivered(memory, hook, module.CALLBACKS, cb, slot) or ())]
        bad_r = [b for b in bad_r if not phy.in_ranges(b[2], b[3])]
        bad_a = [(i, args[i], rg) for i, rg in sorted(argdom.items())
                 if i < len(args) and not phy.in_ranges(args[i], rg)]
        bad_s = arg_alts(args, len(memory)) if argalts else None
        if not (bad or bad_r or bad_a or bad_s):
            return item
        mem = bytearray(memory)
        for cb, off, v in bad:
            real = phy.STUB_RETURNS[cb]
            nonzero = [r for r in real if r]
            mem[off:off + 4] = (min(nonzero) if v and nonzero else min(real)).to_bytes(4, "little")
        for cb, off, v, rg in bad_r:
            mem[off:off + 4] = phy.twin_value(v, rg).to_bytes(4, "little")
        for twin_args in (bad_s[1] if bad_s else [list(args)]):
            twin_args = list(twin_args)
            for i, v, rg in bad_a:
                twin_args[i] = phy.nearest(v, rg)
            twin = CaseMemory(bytes(mem))
            twin.__dict__.update(getattr(memory, "__dict__", {}))  # e.g. a fault outcome; never a label here
            twins.append((type(args)(twin_args) if isinstance(args, tuple) else twin_args, twin))
        if bad_s:
            vals = [a & 0xFFFFFFFF for a in args]
            why = ("arguments " + ", ".join(f"a{k} = " + (f"{vals[k]:#x}" if k < len(vals) else "fill")
                                            for k in bad_s[0])
                   + " match no default-build call site (phy_caller_args.json)")
        elif bad:
            cb, _, v = bad[0]
            why = f"{cb} result {v:#x} is not one the callee returns"
        elif bad_r:
            cb, _, v, rg = bad_r[0]
            why = f"{cb} result {phy.signed32(v)} is outside the callee's range {list(rg)}"
        else:
            i, v, rg = bad_a[0]
            why = f"argument a{i} = {phy.signed32(v)} is outside what in-domain callers pass {list(rg)}"
        return args, domain_label.label(memory, why)

    ptrf = phy_ptr_rows(name)

    def with_fields(args, memory):
        """Pointer-field screen (phy-ptrscreen): ARGS/MEMORY with label_realize 'ptrfield' conditions
        attached, and the arena byte fixes [(offset, value)] that make every checked byte in set."""
        conds, fixes = [], []
        for k, row in sorted(ptrf.items()):
            if k >= len(args):
                continue     # the fixture's fill: screen (ii) labels it
            p = args[k] & 0xFFFFFFFF
            conds.append({"kind": "ptrfield", "name": name, "reg": 10 + k, "base": p, "span": row["span"],
                          "offsets": row["offsets"], "why": "no default-build call site's object holds it at entry "
                          "(phy_ptr_fields.json)"})
            for o, vals in sorted(row["offsets"].items(), key=lambda x: int(x[0])):
                off = p - arena + int(o)
                if 0 <= off < len(memory) and memory[off] not in vals:
                    fixes.append((off, min(vals)))
        kept = [c for c in domain_label.conditions_of(memory) if c.get("kind") != "ptrfield"]
        return (domain_label.conditional(memory, kept + conds) if conds else memory), fixes

    def fixed(args, memory, fixes):
        raw = bytearray(memory)
        for off, v in fixes:
            raw[off] = v
        twin = CaseMemory(bytes(raw))
        twin.__dict__.update(getattr(memory, "__dict__", {}))
        twin.domain_twin = True
        return with_fields(args, twin)[0]

    def label_fields(item):
        """screen (ii)/(i) as above; then the pointer-field conditions on the case and on every twin it
        added, and, when the case's own pointed-to bytes are out of set, an in-domain twin with them set."""
        n = len(twins)
        args, memory = label(item)
        for t in range(n, len(twins)):
            targs, tmem = twins[t]
            mem, tfix = with_fields(targs, tmem)
            twins[t] = (targs, fixed(targs, tmem, tfix) if tfix else mem)
        if domain_label.reason_of(memory):
            return args, memory
        memory, fixes = with_fields(args, memory)
        if fixes:
            twins.append((args, fixed(args, memory, fixes)))
        return args, memory

    label_fields.twins = label.twins = twins
    return label_fields if ptrf else label


_PHY_PTR_ROWS = None


def phy_ptr_rows(name):
    """{argument index: row} of NAME's libphy pointer-field screen (phy_ptr_fields.json; phy-ptrscreen,
    2026-12-22): the byte offsets from the pointer whose entry value every default-build call site fixes."""
    global _PHY_PTR_ROWS
    if _PHY_PTR_ROWS is None:
        import json
        from pathlib import Path
        _PHY_PTR_ROWS = json.loads((Path(__file__).resolve().parent / "phy_ptr_fields.json").read_text())["bodies"]
    return {int(reg[1:]): row for reg, row in _PHY_PTR_ROWS.get(name, {}).items()}


_PHY_ARGS = None
# Twin addresses for "addr" registers: caller-frame slots above the initial sp (tools/leaf-campaign
# verify.py INITIAL_SP = STACK + 0x3000; incoming stack arguments use its first words)
PHY_TWIN_FRAME = 0x803100


def phy_arg_screen(name):
    """libphy screen (ii): the body's in-domain argument tuples ([(register, int | "addr")] each) from
    phy_caller_args.json, or [] when the body is unconstrained or not screened."""
    global _PHY_ARGS
    if _PHY_ARGS is None:
        import json
        from pathlib import Path
        _PHY_ARGS = json.loads((Path(__file__).resolve().parent / "phy_caller_args.json").read_text())["bodies"]
    row = _PHY_ARGS.get(name)
    if not row or row["unconstrained"] or not row.get("screen"):
        return []
    return [tuple((int(k), v) for k, v in alt) for alt in row["screen"]]


def _w5x_stub_domain(name, arena, family):
    """libmesh domain screens (i)-(iii), path-sensitive since review 45 (R1; coordinator approval
    2026-12-20): the checks below no longer label a case. They attach conditions
    (domain_label.conditional; label_realize.py), and the retail run decides which happen: a checked
    stub's delivered a0 out of set (R4: scripts and feeds included), a screened global field read with an
    out-of-set value, arguments no real call site passes that the body uses (R5: log-only uses do not
    count; image addresses count as addresses). Only a realized condition labels the case. Twins are
    still made from the static checks, as before.

    Screen (i) (C3 snowball 08, coordinator approval 2026-12-19). A case whose
    stub result is not one the real callee returns is labelled beyond domain, naming callee and
    value. That holds for the RET_MAP slot, and for each scripted ret_by_cb value. The check applies
    to the callees the body calls directly and whose result it reads after a call site
    (w5x_stub_callers.json, tools/mesh_stub_callers.py), and that have an exact result set
    (w5x_stub_returns.json "exact", tools/mesh_stub_returns.py from tools/stub_retsets.py). A callee
    whose set has markers is unconstrained: not checked, and reported as such, never counted as
    screened. Each labelled case gets an in-domain twin after all other cases: the out-of-set slot
    is set to the smallest real result (0, success, for most callees), and the scripted values are
    dropped.

    Screen (ii), arguments (2026-12-19): a case is in domain only if one real call site could pass
    its arguments. w5x_caller_args.json (tools/mesh_caller_args.py) lists, per call site of the
    body in the pinned archives, each argument register's constants or null for a non-constant. A
    case matches a site when every register the body reads (mesh_live_args.json) is null at that
    site or holds one of its constants; "addr" there (a symbol's or stack slot's address) admits
    a value pointing into the case's memory. A body that is public, named in ESP-IDF source,
    address-taken or without a direct caller is unconstrained, as is any body not in
    mesh_live_args.json. A case that matches no site is labelled. Its twin takes the arguments of
    the site that needs the fewest register changes, each changed register set to that site's
    smallest constant; a site whose changed register takes only an address gives no twin, as
    the emulator cannot reproduce the caller's address. A twin must pass both screens: when the stub results are also out of
    set, the twin fixes both, and an untwinnable stub (above) means no twin."""
    import json
    from pathlib import Path
    import importlib
    import domain_label
    module = importlib.import_module("wave50_callbacks" if family == "wave50" else "wave51_callbacks")
    here = Path(__file__).resolve().parent
    callers = json.loads((here / "w5x_stub_callers.json").read_text()).get(name, {})
    exact = json.loads((here / "w5x_stub_returns.json").read_text())["exact"]
    checked = {cb: set(exact[cb]) for cb, used in callers.items() if used and cb in exact and cb in module.RET_MAP}
    # Audit A-1222-full (w5x_result_sets.json): closed result sets for callees whose generated set is open, and
    # OS-adapter slot results for the bodies its census lists. They are screened like screen (i)'s exact sets: a
    # path-sensitive stub condition, and a twin with the smallest result.
    rsets = json.loads((here / "w5x_result_sets.json").read_text())
    for cb, row in rsets["callees"].items():
        if callers.get(cb) and cb in module.RET_MAP and cb not in checked:
            checked[cb] = set(row["values"])
    for cb in rsets["osi_bodies"].get(name, ()):
        if cb in module.RET_MAP:
            checked[cb] = set(rsets["osi_slots"][cb]["values"])
    # Twin rules (coordinator 2026-12-19): a twin that sets only a callee's return is a real callee
    # outcome only when the callee has no side effect coupled to it (no store through an argument
    # pointer or into a global, transitively) and the body does not call it in a loop (an iterator's
    # per-call sequence matters). Out-of-set results are labelled either way; a case whose labelled
    # callees are not all twinnable gets no twin (w5x_stub_coupling.json).
    coupling = json.loads((here / "w5x_stub_coupling.json").read_text())
    untwinnable = set(coupling["coupled"]) | set(coupling["in_loop"].get(name, []))
    callsites = json.loads((here / "w5x_caller_args.json").read_text()).get(name)
    # review 49 (6): screen (ii) asks which registers the body may read: the conservative table (an
    # unknown call reads a0..a7, a return reads a0), so a register it may read is never left unchecked
    live = json.loads((here / "mesh_live_args_conservative.json").read_text()).get(name)
    sites = []
    if callsites and not callsites["unconstrained"] and live is not None:
        regs = [k for k in live if k < 8]
        sites = [{k: set(site["a"][k]) for k in regs if site["a"][k] is not None} for site in callsites["sites"]]
        if any(not site for site in sites):  # a site passing only non-constants admits every case
            sites = []
    # Screen (iii), globals (2026-12-19): each field the body loads from a .bss object at a fixed
    # arena offset (the family's LAYOUT, by symbol or section) must hold a value some in-domain
    # writer stores: zero or a constant of a store covering exactly that field
    # (w5x_global_writers.json, tools/mesh_global_writers.py). Escaping objects, non-constant or
    # mixed-width writers, initialized data and floating objects are unconstrained. No twins:
    # writers set fields together, so changing one could make a state no writer produces.
    gw = json.loads((here / "w5x_global_writers.json").read_text())
    gfields = []
    for gid, off, width in gw["loads"].get(name, ()):
        row = gw["objects"].get(gid)
        field = (row or {}).get("fields", {}).get(f"{off}:{width}", {})
        if "values" not in field:
            continue
        base = module.LAYOUT.get(row["name"])
        if base is None:
            base = next((v for v in module.LAYOUT.values() if row["section"] in v[0]), None)
        if base is not None:
            gfields.append((row["name"], off, width, base[1] + off, set(field["values"])))
    # Audit A-1222 (coordinator rulings 2026-12-22). (a) Value sets from a hand census for fields the
    # writer census leaves unconstrained (w5x_global_overrides.json: g_log_level, g_mesh_self_organized,
    # g_mesh_ext_cfg+189). (b) The OS adapter: g_osi_funcs_p is NULL only before esp_wifi_init, and
    # esp_mesh_init fails until then (review 40, item 5), so a NULL adapter is in domain only for a body
    # an app can call directly (w5x_caller_args "public"); every other body reads the installed table.
    # (c) Fields of argument memory that real callers fix (w5x_msg_fields.json). Each carries the reason it
    # labels with; (a) is twinnable: an out-of-set value becomes the set's largest member when it is above
    # it, else the smallest (a clamped log level, a C bool's 1). (b) is not: installing the adapter opens
    # paths (log calls) the case's other state was never built for, and the label is path-sensitive, so
    # a case that never reads the adapter keeps its credit anyway.
    overrides = json.loads((here / "w5x_global_overrides.json").read_text())
    gwhy, gtwin = {}, set()
    # (d) a1222-fix ruling 2026-12-22: a field whose writers run only inside esp_wifi_init holds a narrower set once
    # the adapter is installed ("installed_values", used when the case's g_osi_funcs_p is non-NULL: g_log_level is 3
    # after init in a default build, 0 or 3 before); "twin" is the value a twin takes
    gjoint, gpick = {}, {}
    have = {(g[0], g[1]) for g in gfields}
    for gid, off, width in gw["loads"].get(name, ()):
        gname = (gw["objects"].get(gid) or {}).get("name", gid)
        rule = overrides["fields"].get(gname, {}).get(f"{off}:{width}")
        base = module.LAYOUT.get(gname)
        if rule and base is not None and (gname, off) not in have:
            gfields.append((gname, off, width, base[1] + off, set(rule["values"])))
            gwhy[(gname, off)] = rule["why"]
            gtwin.add((gname, off))
            have.add((gname, off))
            if "installed_values" in rule:
                gjoint[(gname, off)] = (set(rule["installed_values"]), rule.get("installed_why", rule["why"]))
            if "twin" in rule:
                gpick[(gname, off)] = rule["twin"]

    # review 74: a few internal bodies are reached before init through an ungated public wrapper (the checked
    # frontier, w5x_global_overrides.json "pre_init_bodies"); for them a NULL adapter and level 0 stay in domain
    pre_init = name in overrides.get("pre_init_bodies", {})
    post_init = callsites is not None and "public" not in callsites.get("unconstrained", ()) and not pre_init

    def admitted(gname, off, values, memory):
        """VALUES, or the field's installed-adapter set when the body runs only after esp_wifi_init (not public:
        review 70, {3} for g_log_level whatever the case's adapter word holds, since a NULL adapter there is
        itself out of domain and labels only when read) or the case's g_osi_funcs_p is non-NULL."""
        joint = gjoint.get((gname, off))
        if joint is not None and (post_init or (0x844 <= len(memory)
                                                and int.from_bytes(bytes(memory[0x840:0x844]), "little"))):
            return joint[0]
        return values
    if callsites is not None and "public" not in callsites.get("unconstrained", ()) and not pre_init:
        osi_tbl = arena + (0x2500 if family == "wave50" else 0x2600)
        gfields.append(("g_osi_funcs_p", 0, 4, 0x840, {osi_tbl}))
        gwhy[("g_osi_funcs_p", 0)] = overrides["osi_why"]
    msg_fields = json.loads((here / "w5x_msg_fields.json").read_text())["bodies"].get(name, ())
    twins = []

    def global_bad(memory, twinnable=False):
        for gname, off, width, at, values in gfields:
            if twinnable and (gname, off) not in gtwin:
                continue
            if at + width <= len(memory):
                v = int.from_bytes(bytes(memory[at:at + width]), "little")
                if v not in admitted(gname, off, values, memory):
                    why = gwhy.get((gname, off), "no in-domain writer stores it")
                    if (gname, off) in gjoint and v in values:
                        why = gjoint[(gname, off)][1]
                    return f"global {gname}+{off} = {v:#x}: " + why
        return None

    def global_fix(mem):
        for gname, off, width, at, values in gfields:
            if (gname, off) in gtwin and at + width <= len(mem):
                v = int.from_bytes(bytes(mem[at:at + width]), "little")
                adm = admitted(gname, off, values, mem)
                if v not in adm:
                    pick = gpick[(gname, off)] if gpick.get((gname, off)) in adm else (
                        max(adm) if v > max(adm) else min(adm))
                    mem[at:at + width] = pick.to_bytes(width, "little")

    def msg_conds(args, size):
        out = []
        for f in msg_fields:
            if f.get("nonnull"):
                if f["arg"] < len(args) and not args[f["arg"]] & 0xffffffff:
                    out.append({"kind": "arg", "wrong": [[10 + f["arg"]]], "values": {str(10 + f["arg"]): 0},
                                "why": f["why"]})
                continue
            if "mask" in f:
                # A-1222-full: an argument every real call site passes with one of MASK's bits set
                if f["arg"] < len(args) and not args[f["arg"]] & f["mask"]:
                    out.append({"kind": "arg", "wrong": [[10 + f["arg"]]],
                                "values": {str(10 + f["arg"]): args[f["arg"]] & 0xffffffff}, "why": f["why"]})
                continue
            ptr = (args[f["arg"]] & 0xffffffff) - arena if f["arg"] < len(args) else -1
            if 0 <= ptr and ptr + f["off"] + f["width"] <= size:
                cond = {"kind": "global", "name": f"a{f['arg']}", "off": f["off"], "at": ptr + f["off"],
                        "width": f["width"], "values": sorted(f.get("values", ())), "why": f["why"]}
                if f.get("nonzero"):
                    # A-1222-full: a field every real producer leaves nonzero (label_realize.global_realized)
                    cond["exclude"] = [0]
                out.append(cond)
        return out

    def msg_bad(args, memory):
        for c in msg_conds(args, len(memory)):
            if c["kind"] == "arg":
                return c
            v = int.from_bytes(bytes(memory[c["at"]:c["at"] + c["width"]]), "little")
            if (v in c["exclude"]) if "exclude" in c else (v not in c["values"]):
                return c
        return None

    def admits(real, v, size):
        # "addr": the caller passes a symbol's or stack slot's address there. The case's value must
        # point into the case's memory (a real address is never NULL and never unmapped, so 0x24
        # does not stand in for one); it is still counted unconstrained in the report.
        # review 45 R5: real callers also pass the address of a .rodata or function symbol (__func__), so an
        # image address counts as an address too
        return v in real or ("addr" in real and (arena <= v < arena + size or 0x10000 <= v < 0x30000))

    def arg_fix(args, size):
        """None when a real call site matches ARGS, else (register, value, fixed args or None).
        The twin takes the site needing the fewest changes among those whose changed registers
        all have a constant to take; a register that only takes an address cannot be fixed (the
        emulator cannot reproduce the caller's address), so such a site gives no twin."""
        vals = [(a & 0xffffffff) for a in args] + [0] * (8 - len(args))
        first, best = None, None
        for site in sites:
            wrong = [k for k, real in sorted(site.items()) if not admits(real, vals[k], size)]
            if not wrong:
                return None
            first = first or wrong
            fixable = all(any(x != "addr" for x in site[k]) for k in wrong)
            if fixable and (best is None or len(wrong) < len(best[1])):
                best = (site, wrong)
        if best is None:
            return first[0], vals[first[0]], None
        site, wrong = best
        fixed = list(vals)
        for k in wrong:
            fixed[k] = min(x for x in site[k] if x != "addr")
        fixed = type(args)(fixed[:max(len(args), max(wrong) + 1)])
        return wrong[0], vals[wrong[0]], fixed

    def conditions(args, memory):
        """Review 45 R1: the candidate labels, as conditions the retail run realizes or not
        (label_realize.py): every checked stub (its delivered a0, R4), every screened global field, and,
        when no real call site matches the arguments, the registers in which the case differs from each
        site (R5: log-only uses do not count)."""
        conds = [{"kind": "stub", "cb": cb, "real": sorted(real)} for cb, real in sorted(checked.items())]
        conds += [dict({"kind": "global", "name": g, "off": off, "at": at, "width": w,
                        "values": sorted(admitted(g, off, values, memory))},
                       **({"why": gjoint[(g, off)][1] if (g, off) in gjoint and admitted(g, off, values, memory)
                           is gjoint[(g, off)][0] else gwhy[(g, off)]} if (g, off) in gwhy else {}))
                  for g, off, w, at, values in gfields]
        conds += msg_conds(args, len(memory))
        if sites:
            vals = [(a & 0xffffffff) for a in args] + [0] * (8 - len(args))
            # register numbers (a0 = x10), as label_realize.Realizer tracks them
            wrong = [[10 + k for k, real in sorted(site.items()) if not admits(real, vals[k], len(memory))]
                     for site in sites]
            if all(wrong):
                conds.append({"kind": "arg", "wrong": wrong,
                              "values": {str(r): vals[r - 10] for w in wrong for r in w}})
        return conds

    def label(item):
        args, memory = item
        if (not checked and not sites and not gfields and not msg_fields) or domain_label.reason_of(memory):
            return item
        afix = arg_fix(args, len(memory)) if sites else None
        # a field outside its set without a twin rule (writer-census fields, argument-memory fields) blocks the
        # twin; the A-1222 rule fields are fixed in it
        gbad = (global_bad(memory) if gfields else None) if msg_bad(args, memory) is None else "message field"
        gfix = global_bad(memory, twinnable=True) if gfields else None
        if gbad is not None and gfix is not None:
            probe = bytearray(memory)
            global_fix(probe)
            gbad = global_bad(probe) if msg_bad(args, probe) is None else "message field"
        bad = []
        for cb, real in sorted(checked.items()):
            off = module.RET_MAP[cb] - arena
            v = int.from_bytes(bytes(memory[off:off + 4]), "little")
            if v not in real:
                bad.append((cb, off, v))
        script = getattr(memory, "ret_by_cb", None) or {}
        for cb, vals in sorted(script.items()):
            if cb in checked:
                for v in (vals if isinstance(vals, (list, tuple)) else [vals]):
                    v = v[0] if isinstance(v, (list, tuple)) else v
                    if isinstance(v, int) and (v & 0xffffffff) not in checked[cb]:
                        bad.append((cb, None, v & 0xffffffff))
                        break
        if not bad and afix is None and gbad is None and gfix is None:
            return args, domain_label.conditional(memory, conditions(args, memory))
        if gbad is None and not any(cb in untwinnable for cb, _, _ in bad) and not (afix and afix[2] is None) \
                and (bad or afix or gfix):
            mem = bytearray(memory)
            global_fix(mem)
            for cb, off, v in bad:
                if off is not None:
                    mem[off:off + 4] = min(checked[cb]).to_bytes(4, "little")
            twin = CaseMemory(bytes(mem))
            keep = {k: v for k, v in getattr(memory, "__dict__", {}).items() if not (bad and k == "ret_by_cb")}
            twin.__dict__.update(keep)
            twin.domain_twin = True
            targs = afix[2] if afix else args
            # review 47 R-E: a twin carries its own conditions too, so a twin that realizes one is labelled
            # (and recorded: verify.py twins_realized) rather than assumed in domain
            twins.append((targs, domain_label.conditional(twin, conditions(targs, twin))))
        return args, domain_label.conditional(memory, conditions(args, memory))
    label.twins = twins
    return label


def _w45_stub_domain(name, arena):
    """As _w48_stub_domain, for wave45 (libcoexist). A result outside wave45_callbacks.STUB_RETURNS
    (retail) or ADAPTER_RETURNS (ESP-IDF's semaphore wrappers) labels the case beyond domain, naming
    callee and value; a callee the case sequences (SEQ mode) is checked on every sequenced value
    instead of its slot. OUTP mode: woken = pdTRUE from _semphr_take/give_from_isr with a result other
    than pdTRUE is labelled too (FreeRTOS sets *pxHigherPriorityTaskWoken only on success). Each
    labelled case gets an in-domain twin with real results (as _w48_stub_domain; OUTP: result pdTRUE)."""
    import json
    import struct
    from pathlib import Path
    import domain_label
    import wave45_callbacks as w45
    tables = {**w45.STUB_RETURNS, **w45.ADAPTER_RETURNS}
    called = json.loads((Path(__file__).resolve().parent / "w45_stub_callers.json").read_text()).get(name, [])
    checks = [cb for cb in called if cb in tables]
    seq_base = w45.SEQ_OFFSET
    twins = []

    def real_for(cb, v):
        real = tables[cb]
        nonzero = [r for r in real if r]
        return min(nonzero) if v and nonzero else min(real)

    def label(item):
        args, memory = item
        if not checks or domain_label.reason_of(memory):
            return item
        mem = bytearray(memory)
        word = lambda off: struct.unpack_from("<I", mem, off)[0]
        sequenced = {}
        if word(seq_base) == w45.SEQ_MAGIC:
            for slot in range(w45.SEQ_SLOTS):
                entry = seq_base + 4 + slot * w45.SEQ_ENTRY
                index, count = word(entry), word(entry + 8)
                if index < len(w45.CALLBACKS) and count:
                    sequenced[w45.CALLBACKS[index]] = [entry + 12 + 4 * i for i in range(min(count, w45.SEQ_VALUES))]
        bad = []
        for cb in checks:
            offs = sequenced.get(cb) or [w45.RET_MAP[cb] - arena]
            bad += [(cb, off, word(off)) for off in offs if word(off) not in tables[cb]]
        outp = []
        if word(w45.OUT_OFFSET) == w45.OUT_MAGIC:
            for slot in range(w45.OUT_SLOTS):
                index, woken = struct.unpack_from("<II", mem, w45.OUT_OFFSET + 4 + slot * 8)
                cb = w45.CALLBACKS[index] if index < len(w45.CALLBACKS) else None
                if cb in w45.OUT_PARAM and cb in checks and woken == 1:
                    offs = sequenced.get(cb) or [w45.RET_MAP[cb] - arena]
                    outp += [(cb, off, word(off)) for off in offs if word(off) != 1]
        if not bad and not outp:
            return item
        for cb, off, v in bad:
            mem[off:off + 4] = real_for(cb, v).to_bytes(4, "little")
        for cb, off, _ in outp:
            mem[off:off + 4] = (1).to_bytes(4, "little")
        twin = CaseMemory(bytes(mem))
        twin.__dict__.update(getattr(memory, "__dict__", {}))  # e.g. a fault outcome; never a label here
        twins.append((args, twin))
        if bad:
            cb, _, v = bad[0]
            return args, domain_label.label(memory, f"{cb} result {v:#x} is not one the callee returns")
        cb, _, v = outp[0]
        return args, domain_label.label(memory, f"{cb} woken=pdTRUE with result {v:#x}: FreeRTOS sets woken only on success")
    label.twins = twins
    return label


def _cases_with_fuzz(name, arena, nvs, ic, case, mesh_base_only=False, base_only=False):
    from pathlib import Path
    family_cases = _cases(name, arena, nvs, ic, case, mesh_base_only, base_only)
    if base_only or not (Path(__file__).resolve().parent / FUZZ_CASES / f"{name}.json").is_file():
        yield from family_cases
        return
    base = list(family_cases)
    yield from base
    yield from searched_cases(FUZZ_CASES, name, base)


def _cases(name, arena, nvs, ic, case, mesh_base_only=False, base_only=False):
    _, _, params, family, _ = TARGETS[name]
    base_only = base_only or mesh_base_only
    if family == "leaf":
        result = yield from _family_cases("leaf", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family in BTDM_SEARCH_FAMILIES and not base_only:
        # libbtdm_app: the generic cases, then the searched cases in btdm_cases/<name>.json
        # (case_search.py), replayed in their search order.
        base = list(cases(name, arena, nvs, ic, case, base_only=True))
        yield from base
        yield from searched_cases("btdm_cases", name, base)
        if family == "wave53":
            # libbttestmode hand cases (bttm_cases/<name>.py), appended last.
            import bttm_cases
            yield from bttm_cases.cases(name, base)
        # Hand fixtures (btdm_app_fixtures/<name>.py), after every stored case.
        import btdm_app_fixtures
        yield from btdm_app_fixtures.cases(name, base)
        # BLE controller world-model cases (btdm_world.py), appended last.
        from btdm_world import iram_cases
        yield from iram_cases(name, family)
        return
    if family in PHY_SEARCH_DIRS and not base_only:
        # libphy / librftest / libpp / libcoexist: the generic cases, then the searched
        # cases in PHY_SEARCH_DIRS[family]/<name>.json (case_search.py), in search order.
        base = list(cases(name, arena, nvs, ic, case, base_only=True))
        yield from base
        domain = PP_SEARCH_DOMAIN.get(name)
        searched = searched_cases(PHY_SEARCH_DIRS[family], name, base)
        yield from (map(domain, searched) if domain else searched)
        return
    if family in ("wave49", "wave50", "wave51") and not base_only:
        # libsmartconfig: searched cases in sc_cases/<name>.json (sc_cases.py).
        # libmesh: the twelve generic cases, then the searched cases in mesh_cases/<name>.json
        # (sparse diffs against a base case; see mesh_cases.py), replayed in their search order.
        base = list(cases(name, arena, nvs, ic, case, base_only=True))
        if family == "wave49":
            stub0 = _w49_stub_domain(name, arena)
            argscreen = _w49_arg_domain(name, arena)

            def stub(item):
                return argscreen(stub0(item))
            # Base cases kept out of grading (they stay in `base`: searched cases diff against
            # base indexes).
            held = _W49_HELD.get(name, ())
            yield from map(stub, (c for k, c in enumerate(base) if k not in held))
            yield from map(stub, map(_w49_domain, sc_extra_cases(name, base)))
            yield from map(stub, w49_pre_init_cases(name, base))
            yield from map(stub, w49_alloc_fail_cases(name, base, arena))
            yield from map(stub, w49_mode_cases(name, base, arena))
            yield from map(stub, w49_ht40_ctrl_cases(name, base))
            yield from map(stub, w49_received_table_cases(name, base, arena))
            yield from map(stub, w49_received_header_cases(name, base, arena))
            yield from map(stub, w49_recv_header_cases(name, base, arena))
            yield from map(stub, sc_chain_cases(name, base, arena))
            yield from map(argscreen, stub0.twins)   # in-domain twins of the out-of-table cases above
            yield from argscreen.twins   # audit A-1222-full: twins with real arguments / argument fields
        else:
            # libmesh domain screen (i): stub results (_w5x_stub_domain); labelled cases run, their
            # outcomes roll back, and each gets an in-domain twin after all other cases.
            stub = _w5x_stub_domain(name, arena, family)
            yield from map(stub, base)
            yield from map(stub, mesh_extra_cases(name, base))
            # Topology, root and PS state in domain for the bodies that read it (mesh_state_cases.py).
            import mesh_state_cases
            yield from map(stub, mesh_state_cases.cases(name, family, base, arena))
            yield from map(stub, mesh_board_cases(name, base))
            yield from map(stub, mesh_ret_cases(name, base))
            yield from stub.twins
        return
    if family == "scan_beacon":
        result = yield from _family_cases("scan_beacon", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "country":
        result = yield from _family_cases("country", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "regdomain":
        result = yield from _family_cases("regdomain", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "regdomain_tail":
        result = yield from _family_cases("regdomain_tail", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "rate_tail":
        result = yield from _family_cases("rate_tail", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "phy":
        result = yield from _family_cases("phy", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "regdomain_cb":
        result = yield from _family_cases("regdomain_cb", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "chm_cb":
        result = yield from _family_cases("chm_cb", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave5":
        result = yield from _family_cases("wave5", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave6":
        result = yield from _family_cases("wave6", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave7":
        result = yield from _family_cases("wave7", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave8":
        result = yield from _family_cases("wave8", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave9":
        result = yield from _family_cases("wave9", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave10":
        result = yield from _family_cases("wave10", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave11":
        result = yield from _family_cases("wave11", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave12":
        result = yield from _family_cases("wave12", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave13":
        result = yield from _family_cases("wave13", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave14":
        result = yield from _family_cases("wave14", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave15":
        result = yield from _family_cases("wave15", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave16":
        result = yield from _family_cases("wave16", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave17":
        result = yield from _family_cases("wave17", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave18":
        result = yield from _family_cases("wave18", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "scan_lock":
        result = yield from _family_cases("scan_lock", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "nvs":
        result = yield from _family_cases("nvs", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave19":
        result = yield from _family_cases("wave19", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave20":
        result = yield from _family_cases("wave20", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave21":
        result = yield from _family_cases("wave21", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave22":
        result = yield from _family_cases("wave22", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave26":
        result = yield from _family_cases("wave26", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave27":
        result = yield from _family_cases("wave27", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave28":
        result = yield from _family_cases("wave28", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave25":
        result = yield from _family_cases("wave25", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave24":
        result = yield from _family_cases("wave24", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave23":
        result = yield from _family_cases("wave23", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "ic":
        result = yield from _family_cases("ic", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "ht":
        result = yield from _family_cases("ht", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave29":
        result = yield from _family_cases("wave29", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave30":
        result = yield from _family_cases("wave30", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave31":
        result = yield from _family_cases("wave31", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave39":
        result = yield from _family_cases("wave39", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave40":
        result = yield from _family_cases("wave40", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave41":
        result = yield from _family_cases("wave41", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave42":
        result = yield from _family_cases("wave42", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family in ("wave43", "wave44"):
        if family == "wave44":
            import wave44_callbacks as w43
        else:
            import wave43_callbacks as w43
        phy_param = arena + 0x2000
        g_phyfuns_ptr = arena + 0x2400
        phyfuns_tbl = arena + 0x2800
        bufs = phy_bufs(family, arena)
        pf_writes = [(g_phyfuns_ptr, pack("<I", phyfuns_tbl))]
        for slot in range(0, 560, 4):
            pf_writes.append((phyfuns_tbl + slot, pack("<I", w43.ADDR_MAP[f"phyfun_slot_{slot}"])))
        phy_base = [
            *pf_writes,
            (phy_param, b"\x00" * 844),
            (arena + 0x2410, pack("<I", phy_param)),       # phy_param_rom
            (arena + 0x2414, pack("<HH", 0x009b, 0x0163)), # wifi_ht20, wifi_ht40
            (arena + 0x2420, b"\x00" * 40),                # phy_version_str
            (arena + 0x2460, b"\x01" * 42),                # chip7_phy_init_ctrl
            *[(b, b"\x00" * 0x180) for b in bufs],
        ]
        ptr_map = {
            "phy_ftm_delay_cal": (0,),
            "gen_rx_gain_table": (0, 2, 3, 4),
            "get_iq_value": (0,),
            "get_dc_value": (0,),
            "bt_chan_pwr_interp": (0,),
            "wr_rx_gain_mem": (2, 3, 4, 7, 5),
            "rom_set_tx_gain_mem": (2, 3, 4, 5),
            # a0 is the channel (rom1_get_chan_target_power passes its own a0, the 1..14
            # loop index; the body compares it and adds it to the table): an integer.
            "rom1_get_rate_fcc_index": (1, 2, 3),
            "rom1_get_chan_target_power": (2, 3, 5, 6),
            "rom2_get_tx_gain_value1": (1, 2, 3, 4, 5, 6),
            "rom1_bt_get_tx_gain_new": (0, 6, 7, 3, 4, 5),
            "rom1_wifi_get_tx_gain": (2, 5, 8, 9, 10, 11, 1, 6, 7),
            "rxiq_get_mis": (1,),
            "rxiq_cover_mg_mp": (1, 2),
            "rfcal_rxiq": (3,),
            "pbus_rx_dco_cal": (1,),
            "rxdc_est_min_new": (2,),
            "pbus_rx_dco_cal_1step_new": (3, 4, 5),
            "set_rx_gain_cal_iq": (2,),
            "rx_chan_dc_sort": (0, 1),
            "set_rx_gain_cal_dc": (3, 4, 5, 6),
            "txdc_cal_v70": (0,),
            "txiq_get_mis_pwr": (3, 4),
            "txiq_cover": (2,),
            "rfcal_txiq": (2, 1),
            "rfcal_txcap": (3,),
            "rfcal_pwrctrl": (1, 4),
            "tx_pwctrl_init_cal": (1, 2, 3),
            "bt_txpwr_freq": (0,),
            "write_rfpll_sdm": (0,),
            # a2 is the frequency offset added to freq_mhz * 1000 (0 from get_rf_freq_init,
            # phy_set_freq / set_rf_freq_offset pass their own via set_rfpll_freq): an integer.
            "rfpll_set_freq": (3,),
            "correct_rfpll_offset": (2,),
            "get_sar_sig_ref": (1, 2),
            "rom1_wifi_tx_dig_gain": (0,),
            "phy_get_txpwr_param": (1, 3),
            "freq_get_i2c_data": (0, 1, 2, 3, 4, 5, 6, 8),
            "freq_i2c_write_set": (0, 1, 2, 3, 4, 5, 6, 8),
            "get_rf_freq_cap": (3, 2),
            "phy_get_cca_cnt": (0,),
            "phy_get_mac_addr": (0,),
            "phy_rfcal_data_check": (1,),
            "phy_rfcal_data_check_value": (1,),
            # a1 is the caller's zero/nonzero copy mode, not another data pointer.
            "phy_rfcal_data_sub": (0,),
            "phy_set_mac_data": (0,),
            "phy_txpwr_backoff": (0,),
            # register_chipv7_phy(init_data, cal_data, cal_mode): both pointers
            # (NULL init_data is phy_hook_cases/register_chipv7_phy.py).
            "register_chipv7_phy": (0, 1),
            "register_chipv7_phy_init_param": (0,),
            "rf_cal_data_recovery": (0,),
            "rom_bt_tx_dig_gain": (0,),
            "rom_phy_dig_reg_backup": (1,),
            "rom_phy_freq_mem_backup": (1,),
            "rom_set_txcap_reg": (0,),
            "wr_rf_freq_mem": (1,),
            # arity-crossarchive-01 (phy lane): pointer parameters retail reads and its callers
            # pass addresses for (phy/prototype-changes.json). Indices added to an existing
            # entry go last, so the earlier pointers keep their buffers.
            "phy_freq_mem_backup": (1,),
            "phy_dig_reg_backup": (1,),
            "rf_cal_data_backup": (0,),
            "get_fm_sar_dout": (0, 1),
            "set_rfpll_freq": (3,),
            "rom_phy_param_addr": (0,),
            "set_rx_gain_param": (2,),
        }
        ptrs = ptr_map.get(name, ())
        nargs = 0 if params == "void" else len(params.split(","))
        for idx_c, (v0, v1, v2, v3, mmio_seed, p_fill, ret_v) in enumerate((
            (0, 0, 0, 0, 0x00000000, 0x00, 0),
            (1, 1, 1, 1, 0x00000001, 0x01, 1),
            (2, 2, 0, 0, 0xffffffff, 0x02, 2),
            (3, 0, 1, 1, 0x00010001, 0x03, 0),
            (4, 1, 2, 0, 0x55555555, 0x04, 1),
            (5, 3, 4, 2, 0xaaaaaaaa, 0x10, 0xffffffff),
            (10, 2, 1, 0, 0x80000000, 0x7f, 10),
            (0xffffffff, 0, 0, 0, 0x000000ff, 0xff, 0),
            (0, 1, 0, 1, 0x12345678, 0x00, 1),
            (1, 0, 1, 0, 0x00031000, 0xff, 0),
            (6, 6, 6, 0, 0x0000000f, 0x05, 3),
            (14, 1, 0, 0, 0x0000ffff, 0x0a, 5),
            (0xfffffffe, 0xffffffff, 0xfffffff0, 0, 0x7fffffff, 0x80, 0xfffffffe),
            (0xffffffe0, 0xffffffc0, 0xffffff80, 1, 0x00ff00ff, 0x20, 0xffffff00),
            (20, 32, 64, 128, 0x0f0f0f0f, 0x40, 200),
            (50, 100, 200, 255, 0xf0f0f0f0, 0xc0, 500),
            (8, 12, 16, 24, 0x00080008, 0x15, 0x1000),
            (7, 9, 11, 13, 0x07000000, 0x33, 0xfffffc00),
            (15, 31, 63, 127, 0x01000000, 0x55, 0x00000040),
            (0x80, 0x40, 0x20, 0x10, 0x00100000, 0xaa, 0xffffff80),
            (11, 16, 17, 120, 0x00010400, 0x11, 0xfffffe78),
            (0xfffffff1, 0xffffffe1, 0xfffffe78, 0xfffffe81, 0x00050000, 0x10, 25),
            (0, 1, 2, 3, 0x00010000, 0x00, 125),
            (1, 2, 3, 4, 0x00050000, 0x01, 0xffffffe0),
            (2, 0, 0, 1, 0x00000400, 0x11, 0x00000002),
            (3, 1, 2, 0, 0x00000002, 0x22, 0xfffffe00),
            (16, 17, 18, 19, 0x80010000, 0x33, 0x00000100),
            (0xffffffc0, 0x40, 0xffffff90, 0x70, 0x00070000, 0x77, 0xffffff90),
            (32, 64, 96, 128, 0x00045000, 0x88, 0x00000080),
            (255, 254, 128, 127, 0x00020000, 0x99, 0xfffffff0),
            (64, 0x400, 0, 1, 0x00000002, 0x11, 200),
            (21, 0, 0, 0, 0x00000000, 0x00, 0xffffff80),
            (100, 0, 0, 0, 0x00000002, 0x01, 0x00000001),
            (0, 1, 0, 0, 0x00000400, 0x11, 0xffffff00),
            (0, 0xffffffff, 0, 0, 0x00000000, 0x10, 0x00000200),
            (22, 23, 17, 16, 0x00000002, 0x11, 0xfffffe70),
            (0, 0, 0, 0, 0x00000002, 17, 0x00000011),
            (70, 0, 0, 0, 0x00000000, 0x11, 0x00000040),
            (85, 0, 0, 0, 0x00000002, 0x11, 0xffffffc0),
            (0xff, 0xff, 0xff, 0xff, 0xffffffff, 0x01, 0x00000000),
        )):
            if name == "get_tone_sar_dout":
                v0 = v0 & 7
            if name in ("rfcal_pwrctrl", "rom_set_tx_gain_mem", "set_rx_gain_cal_dc", "wr_rx_gain_mem"):
                v0, v1, v2, v3 = v0 & 3, v1 & 3, v2 & 3, v3 & 3
            if name == "rom_set_tx_gain_mem":
                ret_v = ret_v & 3
            if name in ("tsens_dac_cal1", "rom2_tsens_read_init1"):
                v1 = v1 & 3
            if name == "ram_iq_est_enable":
                v0 = v0 & 15
                if idx_c < 20:
                    mmio_seed = (mmio_seed & ~(0x7f << 12)) | ((idx_c % 4) << 12)
            raw_list = [v0, v1, v2, v3, idx_c & 7, (idx_c + 1) & 7, (idx_c + 2) & 7, (idx_c + 3) & 7, idx_c & 1, 0, 0, 0, idx_c & 3]
            if name == "set_rx_gain_cal_dc":
                raw_list[7] = idx_c & 3
            for bi, p_idx in enumerate(ptrs):
                if p_idx < len(raw_list):
                    raw_list[p_idx] = bufs[bi % len(bufs)] + 0x20
            w56_ptr_all = ['ble_txpwr_lvl_range_get', 'bt_controller_txpwr_index_2_level', 'bt_controller_txpwr_level_2_index', 'btdm_hli_funcs_register', 'lld_le_pkt_err_get', 'lld_priv_rpa_res', 'llm_adv_is_in_duplicate_scan_duplicate_exceptional_list', 'r_bt_rf_coex_cfg_set', 'r_bt_rtp_apply_rule_cs_fmt', 'r_bt_rtp_deregister_rule_cs_fmt', 'r_bt_rtp_register_rule_cs_fmt', 'r_flash_identify', 'r_flash_read', 'r_flash_write', 'r_lld_aa_gen', 'r_lld_cca_con_evt_start_handle', 'r_lld_ch_map_set', 'r_lld_con_activity_act_offset_compute', 'r_lld_con_enc_key_load', 'r_lld_con_evt_canceled_cbk_eco', 'r_lld_con_evt_canceled_cbk_hack', 'r_lld_con_evt_sd_evt_time_get', 'r_lld_con_rx_channel_assess_hack', 'r_lld_con_rx_link_info_check', 'r_lld_con_rx_llcp_check', 'r_lld_con_start_hook', 'r_lld_core_init', 'r_lld_ext_scan_dynamic_pti_process', 'r_lld_ext_scan_dynamic_pti_process_eco', 'r_lld_per_adv_list_add', 'r_lld_res_list_add', 'r_lld_rpa_renew_evt_start_cbk', 'r_lld_scan_evt_start_cbk_eco', 'r_lld_scan_params_update', 'r_lld_scan_process_pkt_rx_adv_rep_hack', 'r_lld_scan_process_pkt_rx_aux_adv_ind', 'r_lld_scan_process_pkt_rx_aux_chain_ind', 'r_lld_scan_process_pkt_rx_aux_scan_rsp', 'r_lld_scan_process_pkt_rx_legacy_adv', 'r_lld_scan_sync_info_unpack', 'r_lld_white_list_add', 'r_llm_init', 'r_llm_le_features_get_hack', 'r_llm_update_duplicate_scan_exceptional_list', 'r_rwip_aes_encrypt', 'r_rwip_driver_init', 'r_sch_prog_rx_isr', 'r_sch_prog_tx_isr', 'r_sdk_config_set_opts', 'rtp_pwr_tbl_desc_init', 'rwip_aes_encrypt_sync', 'sdk_config_set_opts_ext']
            if name in w56_ptr_all:
                raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
            raw_args = tuple(raw_list[:nargs])
            if idx_c < 14 or name in ("wr_rx_gain_mem", "rom_set_tx_gain_mem"):
                pp_bytes = bytearray([p_fill] * 844)
                buf_bytes = [bytes([p_fill]) * 0x180 for _ in bufs]
                ret_writes = [(w43.RET_MAP[cb], pack("<I", ret_v)) for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
            else:
                pp_bytes = bytearray(((i * 37 + idx_c * 53 + p_fill) & 0xff) for i in range(844))
                buf_bytes = [bytes(((i * 29 + idx_c * 41 + bi * 17 + p_fill) & 0xff) for i in range(0x180)) for bi in range(len(bufs))]
                ret_writes = [
                    (w43.RET_MAP[cb], pack("<I", (ret_v + (ci * 13 if (idx_c & 1) else -ci * 7)) & 0xffffffff))
                    for ci, cb in enumerate(w43.CALLBACKS)
                    if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))
                ]
            if name == "set_rx_gain_param":
                pp_bytes[288:292] = pack("<I", 0x400 if (idx_c & 1) else 0)
            if name == "set_rx_gain_table":
                pp_bytes[162] = 17 if (idx_c & 1) else 0
            if name == "rom1_txpwr_cal_track":
                pp_bytes[516] = (1, 16, 0)[idx_c % 3]
            if name == "phy_param_track_tot":
                pp_bytes[156] = 1 if (idx_c & 1) else 0
                pp_bytes[157] = 1 if (idx_c & 2) else 0
                pp_bytes[534] = 1 if (idx_c & 4) else 0
            if name == "ram2_rfpll_cap_track":
                pp_bytes[797] = 1 if (idx_c & 1) else 0
                pp_bytes[159] = 1 if (idx_c & 2) else 0
            if name == "rxdc_est_min_new":
                pp_bytes[838:840] = pack("<H", 1 if (idx_c & 1) else 0)
                pp_bytes[840] = 1 if (idx_c & 2) else 0
            if name == "pbus_rx_dco_cal":
                ret_writes = [
                    (addr, pack("<I", ((idx_c % 6) << 6) | (idx_c & 0x3f)) if addr == w43.RET_MAP["phyfun_slot_464"] else val)
                    for addr, val in ret_writes
                ]
            yield case(raw_args, [
                *phy_base,
                (arena + 0x890, pack("<I", mmio_seed)),
                (phy_param, bytes(pp_bytes)),
                *[(b, bb) for b, bb in zip(bufs, buf_bytes)],
                *ret_writes,
            ])
        if name == "wr_rx_gain_mem":
            # The generic cases pass limit = (idx_c + 2) & 7 and a small
            # integer as alternate_words, so the generate path (which starts
            # at entry 48, the sum of the first five group widths) and the
            # alternate-table read (bank 0, entry >= 48) never run.  These
            # cases follow the two retail callers instead:
            #   chip_v7_set_chan_misc: (0, 1, gain8, pp+744, pp+776, pp+540,
            #                           pp[502] + 1, 0)
            #   set_rx_gain_table:     (bank, 0, gain, pp+708 or pp+744,
            #                           pp+776, pp+540, pp[501|502] + 1, table)
            # with limits around the group boundaries (48..57 and past the
            # last group), phy_param[498] in 3..10 so the alternate index
            # 3 * pp[498] - 8 + group stays inside phy_param, varied trim
            # halfwords at 336/338, and packed tables whose high bytes follow
            # the gain table with runs and mismatches.  Every g_phyFuns slot-44
            # write (word0, word1, index) is recorded.
            gain8 = bytes((0xa0, 0x84, 0x8e, 0xe6, 0xee, 0xd0, 0xd4, 0xf2))
            limits = (0, 1, 2, 20, 47, 48, 49, 50, 53, 54, 55, 56, 57, 58, 60, 64, 72, 80)
            for k in range(40):
                generate = 1 if k < 22 else 0
                bank = 0 if generate or (k & 1) else 1
                limit = limits[k % len(limits)] if generate else limits[(k * 5) % len(limits)]
                pp_bytes = bytearray(((i * 73 + k * 31 + (i >> 3) * 5) ^ (k * 0x45)) & 0xff for i in range(844))
                pp_bytes[498] = 3 + (k % 8)
                pp_bytes[336:340] = pack("<HH", (0x1234 * (k + 1)) & 0xffff, (0xfedc ^ (k * 0x0f1f)) & 0xffff)
                gains = bytearray(gain8 if (generate and k % 3) else
                                  bytes(((0x31 * (k + j) + j * 0x47) & 0xff) | 0x01 for j in range(8)))
                gains += bytes(((0x5b * j + k) & 0xff) for j in range(24))
                # packed halfwords: runs of gains[g] in the high byte with
                # varied low bytes (bits 3..8 popcounts 0..6), and an
                # occasional mismatch that advances the group early.
                hw, g, run = [], 0, 0
                for e in range(96):
                    run_len = 2 + ((k + g * 3) % 9)
                    if run >= run_len:
                        g, run = g + 1, 0
                    hi = gains[min(g, 31)]
                    if (e * 7 + k) % 23 == 0:
                        hi ^= 0x40
                    lo = (e * 0x3b + k * 0x11 + (0xf8 if e % 5 == 0 else 0)) & 0xff
                    hw.append((hi << 8) | lo)
                    run += 1
                table = b"".join(pack("<H", h) for h in hw)
                gain_ptr = bufs[0] + 0x20
                packed_ptr = 0 if generate else bufs[1] + 0x20
                primary_ptr = phy_param + (744 if (bank == 0) else 708)
                if k % 4 == 3:
                    primary_ptr = bufs[2] + 0x20
                args = (bank, generate, gain_ptr, primary_ptr, phy_param + 776,
                        phy_param + 540, limit, packed_ptr)
                rets = [(w43.RET_MAP[cb], pack("<I", (0x9e3779b1 * (k + 1) + ci) & 0xffffffff))
                        for ci, cb in enumerate(w43.CALLBACKS)
                        if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                yield case(args, [
                    *phy_base,
                    (arena + 0x890, pack("<I", 0x13579bdf * (k + 1) & 0xffffffff)),
                    (phy_param, bytes(pp_bytes)),
                    (bufs[0] + 0x20, bytes(gains)),
                    (bufs[1] + 0x20, table),
                    (bufs[2] + 0x20, bytes(((j * 0x6d + k * 0x29) & 0xff) for j in range(0x100))),
                    *rets,
                ])
            # Long generate runs.  After entry 57 the body stays in group 7
            # and step keeps rising, so code_bytes[2 * (step / 6)] walks on
            # past local.codes into local.widths and local.starts (even
            # offsets only, up to 42 of the 44-byte struct for limit 179;
            # limit is phy_param[502] + 1, any byte value is ABI-reachable).
            for k, limit in enumerate((90, 124, 130, 179)):
                pp_bytes = bytearray(((i * 59 + k * 17) ^ 0x5a) & 0xff for i in range(844))
                pp_bytes[498] = 4 + k
                rets = [(w43.RET_MAP[cb], pack("<I", (0x7f4a7c15 * (k + 3) + ci) & 0xffffffff))
                        for ci, cb in enumerate(w43.CALLBACKS)
                        if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                yield case((0, 1, bufs[0] + 0x20, phy_param + 744, phy_param + 776,
                            phy_param + 540, limit, 0), [
                    *phy_base,
                    (phy_param, bytes(pp_bytes)),
                    (bufs[0] + 0x20, gain8),
                    *rets,
                ])
        if name == "set_rx_gain_table":
            # phy_param[241] = scratch[11 + (u8)(8 - gain_arg)]: gain_arg picks
            # one byte of the stack tables (the two constant words, the
            # nine-byte gain1 copy and the four 15-byte gain_data copies), so
            # each table byte becomes observable in phy_param.  Only indices
            # that land on initialised scratch bytes are used.  Bit 0x200 of
            # phy_param[288] selects the table-generation path (clear) or the
            # register-only path (set).  Further cases drive the
            # phy_param[836] window [0x80, 0xfa) for gen_rx_gain_table's
            # length, the gen_rx_gain_table clamp at 79, the phy_param[502]
            # clamp at 76 in 0x6001c13c, and the phy_param[840] test with
            # neighbouring bytes of the opposite value.
            def srgt_case(gain_arg, pp_set=(), gen_ret=0x10, seed=0x12345678, freq=0x985):
                pp = bytearray(844)
                for off, val in pp_set:
                    pp[off] = val
                rets = [(w43.RET_MAP[cb], pack("<I", (gen_ret if cb == "gen_rx_gain_table" else 0x21) & 0xffffffff))
                        for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                return case((freq, gain_arg & 0xffffffff), [
                    *phy_base,
                    (arena + 0x890, pack("<I", seed)),
                    (phy_param, bytes(pp)),
                    *rets,
                ])
            indices = [*range(1, 18), *range(21, 36), *range(37, 52), *range(53, 68), *range(69, 84)]
            for k, idx in enumerate(indices):
                skip = 0x02 if (k & 1) else 0x00
                yield srgt_case(8 - idx, ((289, skip), (536, 2 if (k & 2) else 0)), gen_ret=k)
            for k, adj in enumerate((0x00, 0x7f, 0x80, 0x81, 0xf9, 0xfa, 0xfb, 0xff)):
                yield srgt_case(k & 7, ((836, adj), (536, 2 if (k & 1) else 0)), gen_ret=0x20 + k)
            for k, ret in enumerate((0, 1, 77, 78, 79, 80, 81, 0xff, 0x100, 0xffffffff)):
                yield srgt_case(k & 7, ((836, 0x90 if (k & 1) else 0x10), (840, 1)), gen_ret=ret,
                                freq=(2412, 2437, 2484)[k % 3])
            for k, cnt in enumerate((0, 1, 74, 75, 76, 77, 78, 0x7f, 0x80, 0xff)):
                yield srgt_case(k & 7, ((289, 0x02), (501, (cnt * 7 + 3) & 0xff), (502, cnt), (840, k & 1)),
                                seed=(0x00000000, 0xffffffff, 0x5a5aa5a5)[k % 3])
            for k, (b839, b840, b841) in enumerate(((1, 0, 1), (0, 1, 0), (0xff, 0, 0xff), (0, 0x80, 0))):
                yield srgt_case(3, ((289, 0x02 if (k & 1) else 0), (501, 0x31), (502, 0x47),
                                    (839, b839), (840, b840), (841, b841)), gen_ret=0x2a)
        if name == "get_max_power":
            # Signed max over phy_param[244..257].  Each case plants a unique
            # maximum at one position (including the first element, 244, and
            # the last, 257) or a larger decoy just outside the window (242,
            # 243, 258, 259), over uniform negative, zero or positive window
            # backgrounds.
            for k, (pos, top, bg) in enumerate((
                (244, 0x40, 0x10), (244, 0x05, 0xf0), (244, 0x81, 0x80),
                (245, 0x7f, 0x00), (250, 0x01, 0xff), (257, 0x7f, 0x80),
                (243, 0x7f, 0x10), (243, 0x7f, 0xf0), (258, 0x7f, 0x10),
                (258, 0x7f, 0xf0), (242, 0x7f, 0x81), (259, 0x7f, 0xc0),
            )):
                pp_bytes = bytearray(((i * 11 + k * 7) & 0x0f) ^ bg for i in range(844))
                pp_bytes[244:258] = bytes([bg]) * 14
                pp_bytes[pos] = top
                yield case((), [*phy_base, (phy_param, bytes(pp_bytes))])
        if name == "rx_chan_dc_sort":
            # Three interleaved lanes of 14 tag bytes (stride 3) and 14 x 3
            # sample words.  Tags mix 0, 1 and 2 so each lane has slots to
            # skip (tag 1), candidates (tag 1 or 2, depending on whether any
            # tag 1 has been seen so far) and ties at equal distance, which
            # the |dst - src| model of slot 256 (ROM abs, wave43_callbacks)
            # makes observable.
            samples, tags = bufs[0] + 0x20, bufs[1] + 0x20
            for k in range(24):
                tag_bytes = bytes(((i * 7 + k * 5 + (i * i + k) // 3) % 3) if (k % 6) else (2 if (i + k) % 4 else 0)
                                  for i in range(42))
                if k % 8 == 7:
                    tag_bytes = bytes(1 if i % 3 == 0 else b for i, b in enumerate(tag_bytes))
                sample_words = b"".join(pack("<I", (0x9e3779b1 * (i + 1) + k * 0x01234567) & 0xffffffff) for i in range(42))
                rets = [(w43.RET_MAP[cb], pack("<I", k)) for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                yield case((samples, tags), [
                    *phy_base,
                    *rets,
                    (samples, sample_words),
                    (tags, tag_bytes),
                ])
        if name == "ram2_rfpll_cap_correct":
            # PLL status is bits 3:2 of the slot-428 read.  Sequences drive the
            # initial status and each trial: 1->0 (+2), 0->2 (-6), 2->0 (-4),
            # no transition within ten attempts (restore), a late transition,
            # and the post-correction status read both zero and non-zero.
            # Retail cap reads are chosen so the correction is positive,
            # negative (16-bit wrap) or zero.  g_phyFuns slot 40 is the ROM
            # clamp (wave43_callbacks.slot40_clamp); these cases set no
            # slot-40 return (review 84; family audit phy-clamp).
            seqs = (
                (1, 0, 0), (1, 0, 1), (0, 2, 0), (0, 2, 3), (2, 0, 0),
                (2, 0, 2), (1, 1, 1), (0, 0, 0), (2, 2, 2), (3, 3, 3),
                (1, 1, 1, 0, 0), (0, 0, 0, 0, 0, 0, 2, 0), (2, 3, 1, 0, 0),
                (2, 2, 2, 2, 2, 2, 2, 2, 2, 0, 0), (1, 3, 0, 0), (0, 1, 2, 0),
            )
            caps = (0x100, 0x10, 0x1ff, 0x8001)
            for si, seq in enumerate(seqs):
                for ci, cap_raw in enumerate(caps[: 3 + (si & 1)]):
                    log_enabled = (si + ci) & 1
                    use_saved = 1 if ci == 1 else 0
                    pp_bytes = bytearray(844)
                    pp_bytes[801] = 1 if (si & 2) else 0
                    pp_bytes[802:804] = pack("<H", 0x1234 + si)
                    rets = {cb: 0 for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))}
                    rets["rom2_read_pll_cap"] = cap_raw
                    rets["phyfun_slot_428"] = (seq[0] << 2) | 0x3
                    yield case((log_enabled, use_saved), [
                        *phy_base,
                        (phy_param, bytes(pp_bytes)),
                        *[(w43.RET_MAP[cb], pack("<I", v & 0xffffffff)) for cb, v in rets.items()],
                        (w43.STATUS_SEQ, pack("<II", 0, len(seq))
                         + b"".join(pack("<I", (st << 2) | (0x3 if k & 1 else 0x30)) for k, st in enumerate(seq))),
                    ])
        if name == "pbus_rx_dco_cal_1step_new":
            # (mode, path, est_arg, codes, samples, status).  g_phyFuns slot
            # 464 (pbus read) supplies both the channel mask (low six bits,
            # whose popcount sets the single-path threshold and shift) and
            # the saved register compared with 436.  Slot 256 (the magnitude
            # helper) was given the constant `mag` for every call, to put that
            # magnitude on one side of the threshold, the 49 and 9 cut-offs;
            # since phy-clamp slot 256 is the ROM abs of its argument (and slot
            # 464 a 9-bit field) for every target, so `mag` no longer reaches
            # the body.  rxdc_est_min_new is a recording stub: on the single
            # path (path == 1) the samples buffer (I, Q, quality) is constant
            # over the iterations, and on the dual path the stack estimates
            # stay zero.  Cases put I/Q signs and sizes against the shift,
            # quality at 45/46, codes near and outside [0, 511] (the final
            # clamp after an immediate convergence), masks of every popcount
            # including bit 5, and saved at 436/437.
            codes_p, samples_p, status_p = bufs[0] + 0x20, bufs[1] + 0x20, bufs[2] + 0x20

            def dco_case(mode, path, mask, mag, ci, cq, s0, s1, s2):
                rets = {cb: 0 for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))}
                rets["phyfun_slot_464"] = mask
                rets["phyfun_slot_256"] = mag
                rets["phyfun_slot_460"] = 0x5a0 + (mask & 0xff)
                return case((mode, path, 0x77, codes_p, samples_p, status_p), [
                    *phy_base,
                    *[(w43.RET_MAP[cb], pack("<I", v & 0xffffffff)) for cb, v in rets.items()],
                    (codes_p, pack("<hh", ci, cq)),
                    (samples_p, pack("<III", s0 & 0xffffffff, s1 & 0xffffffff, s2 & 0xffffffff)),
                    (status_p, b"\xa5"),
                ])

            # Masks with popcount 0..6, bit 5 alone, bits 6-7 only (ignored)
            # and a value above 8 bits.
            for mask in (0x00, 0x01, 0x03, 0x07, 0x0f, 0x3e, 0x3f, 0x20, 0xc0, 0x1e5, 0x2a, 0x30):
                cnt = bin(mask & 0x3f).count("1")
                th = cnt - 1 if cnt > 2 else 1
                for k, (mag, s0, s1, s2) in enumerate((
                    (th, 13, -7, 45), (th - 1, 13, -7, 45), (th + 1, -200, 150, 46),
                    (th, 37, -37, 30), (th + 1, 37, 5, 44), (th - 1, -1, 1, 46),
                    (th, 0, 0, 45), (th + 1, 0x101, -0x99, 0x80000000),
                    (49, 3, -3, 45), (50, 3, -3, 45), (th - 1, 0, -5, 10), (th, -255, 255, 46),
                    (th + 1, -37, 5, 46), (th + 1, 5, -37, 46),
                )):
                    ci, cq = ((256, 100), (3, 508), (510, 1), (0, 511), (40, 300), (200, 200))[(k + cnt) % 6]
                    yield dco_case(k % 3, 1, mask, mag, ci, cq, s0, s1, s2)
            # Immediate convergence leaves the incoming codes for the final
            # clamp: below zero, at 0/511, just above 511, and large.
            for mode, path in ((0, 1), (1, 1), (0, 0), (1, 0), (2, 2), (0, 0xffffffff)):
                for ci, cq in ((-1, 512), (512, -1), (0, 511), (511, 0), (-32768, 32767), (600, -300), (1, 510)):
                    yield dco_case(mode, path, 0x07, 0, ci, cq, 0, 0, 45)
            # Dual path: saved register around 436 (gating the slot-40 step
            # limit) and magnitudes around the mode threshold (1 or 6) and
            # the 9 and 49 cut-offs.  Above the threshold with saved > 436
            # the limited step (slot 40, the ROM clamp: slot40_clamp) moves the codes.
            for saved in (435, 436, 437, 438, 0x1ff, 0x101b4, 0xffffffff):
                for mode, mag in ((0, 0), (1, 5), (3, 6), (1, 7), (0, 1), (0, 2), (1, 9), (0, 10), (2, 50)):
                    yield dco_case(mode, 0, saved, mag, 100 + mode, 400 - mode, 0, 0, 0)
        if name == "rom_i2c_sar2_init_code":
            # Retail consumes the incoming a0 (the SAR2 initial code) despite
            # the void declaration: g_phyFuns slot 444 (i2c_write_mask) gets
            # code >> 8 in a5 and slot 436 (i2c_write) gets code & 0xff in a3.
            # wave44_callbacks records all six and four argument registers of
            # those calls for this target only (TARGET_ARITY), so both writes
            # are observed.  Codes
            # cover zero, single bits around the 8-bit split, all-ones and
            # values whose high part exceeds 8 bits (retail does not mask it).
            for ci, code in enumerate((
                0x00000000, 0x00000001, 0x00000080, 0x000000ff, 0x00000100,
                0x00000155, 0x000002aa, 0x000003ff, 0x00001234, 0x0000fe01,
                0x00012345, 0x80000000, 0xffffffff, 0xdeadbeef, 0x7f7f7f7f,
                0x00000c3a,
            )):
                rets = [(w43.RET_MAP[cb], pack("<I", (0x1000 + ci * 0x11) & 0xffffffff))
                        for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                yield case((code,), [*phy_base, *rets])
        if name == "rom_noise_check_loop":
            # raw = MMIO 0x6001c050 & 1023 (the plain seed, MMIO_SEED_REGS)
            # against the [621, 683] window and the [-392, -352] clamp of
            # raw - 1024; phy_param[504] (previous) below, equal to and
            # above the target, around the previous - 16 step and with odd
            # values for the signed /4 rounding; phy_param[356] (old
            # setting) within +-3/4/5 of the new setting, phy_param[171]
            # (adjust) on and off around new >= -383, and mode 255 / apply
            # on and off.  g_phyFuns slot 140 (set_noise_floor) returns a
            # per-case value so the returned result is observable.
            def _rncl_model(raw, prev):
                target = min(max(raw - 1024, -392), -352)
                if prev < target:
                    return int((target + 3 * prev - 2) / 4)
                if prev > target:
                    return prev - 12 if target < prev - 16 else int((3 * target + prev - 2) / 4)
                return prev
            def _rncl_case(k, raw, prev, old, adjust, mode, apply):
                pp_bytes = bytearray(((i * 23 + k * 13) & 0xff) for i in range(844))
                pp_bytes[504:506] = pack("<h", prev)
                pp_bytes[356:358] = pack("<h", old)
                pp_bytes[171] = adjust
                rets = [(w43.RET_MAP[cb], pack("<I", (0x5000 + k * 7) & 0xffffffff))
                        for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                seed = (0x12345000 + k * 0x400) & ~1023 | raw
                return case((mode, apply), [
                    *phy_base,
                    *rets,
                    (arena + 0x890, pack("<I", seed & 0xffffffff)),
                    (phy_param, bytes(pp_bytes)),
                ])
            k = 0
            raws = (620, 621, 622, 631, 632, 633, 650, 671, 672, 673, 682, 683, 684, 100, 1023)
            deltas = (-100, -17, -16, -15, -5, -2, -1, 0, 1, 2, 3, 5, 15, 16, 17, 18, 100)
            olds = (-5, -4, -3, 0, 3, 4, 5)
            for raw in raws:
                target = min(max(raw - 1024, -392), -352)
                for delta in deltas:
                    prev = target + delta
                    new = _rncl_model(raw, prev)
                    adjust = (0, 0, 1, 0, 0, 7)[k % 6]
                    eff = (new - 384) // 2 if (adjust and new >= -383) else new
                    mode = 255 if k % 4 == 1 else (0, 254, 256, 1)[k % 4]
                    apply = 0 if k % 5 == 3 else 1
                    yield _rncl_case(k, raw, prev, eff + olds[k % 7], adjust, mode, apply)
                    k += 1
            # adjust on with the new setting at -385..-381 (around >= -383,
            # and odd for the (new - 384) / 2 rounding), previous == target
            # so phy_param[504] is unchanged.
            for new in (-385, -384, -383, -382, -381):
                for adjust, old, mode in ((1, new, 255), (1, new + 40, 0), (0, new, 255), (0, new + 5, 0)):
                    yield _rncl_case(k, new + 1024, new, old, adjust, mode, 1)
                    k += 1
        if name == "phy_ftm_delay_cal":
            # The tone power is the third word phyfun_slot_268 stores
            # (wave43_callbacks.FTM_SEQ_TARGETS); retail compares it, signed,
            # with 48 and 41 on each of two passes: > 48 resets bb (pass 0) or
            # raises atten to 48 (pass 1), 42..48 ends the loop, <= 41 sets
            # atten 12 (pass 0) or bb 48 (pass 1).  Sequences sit on both
            # sides of each boundary.  The four phy_delay_cal_phase returns
            # (80 and 64 MHz, for bb 0 and 32) are binary32 pairs with
            # phase80 below (+2*pi) and above phase64, chosen so a one-ulp
            # change of any of the four float constants changes a cycle.
            powers = (
                (49, 49), (48,), (42,), (41, 41), (49, 48), (41, 42),
                (41, 49), (49, 41), (100, 0), (0xfffffffb, 0x80000000),
                (0x7fffffff, 42), (49, 42),
            )
            phases = (
                (0x3fb85ccf, 0x409702a1, 0xbb74bc8c, 0x3ee1aa72),
                (0x40dc46c1, 0x4048a903, 0x405683b3, 0x3fc9a7d7),
                (0xbbfa4cf7, 0x40a7632d, 0x40490fdb, 0x40490fdb),
            )
            for k, pw in enumerate(powers):
                for debug in (0, 1):
                    ph = phases[(k + debug) % len(phases)]
                    rets = [(w43.RET_MAP[cb], pack("<I", (0x2000 + k * 0x35 + debug) & 0xffffffff))
                            for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                    yield case((bufs[0] + 0x20, debug), [
                        *phy_base,
                        (arena + 0x890, pack("<I", (0x12345678 * (k + 1)) & 0xffffffff)),
                        *rets,
                        (w43.FTM_SEQ, pack("<II", 0, len(pw)) + b"".join(pack("<I", v) for v in pw)),
                        (w43.FTM_SEQ + 0x40, pack("<II", 0, len(ph)) + b"".join(pack("<I", v) for v in ph)),
                    ])
        if name == "rf_cal_level_check":
            # The shared cases never plant phy_param[162] in {16, 17}: 16 takes
            # the 163/164 stores only, 17 also writes the 344..352, 744..788
            # and 540..704 tables and ORs 0x001c4400 into word 288.  Levels
            # either side (15, 18), zero and 0xff take the early return.
            # Backgrounds: zeros, all-ones and an index pattern, so a store
            # one byte or word outside a table, or a wrong OR mask, shows.
            for k, (level, bg) in enumerate((
                (16, 0), (17, 0), (16, 1), (17, 1), (17, 2), (16, 2),
                (15, 2), (18, 2), (0, 1), (0xff, 2), (17, 3), (16, 3),
            )):
                if bg == 0:
                    pp_bytes = bytearray(844)
                elif bg == 1:
                    pp_bytes = bytearray(b"\xff" * 844)
                else:
                    pp_bytes = bytearray(((i * 37 + k * 53 + 0x5a) & 0xff) for i in range(844))
                if bg == 3:
                    pp_bytes[288:292] = pack("<I", 0xffe3bbff)
                pp_bytes[162] = level
                yield case((0x1000 + k, k, 2, 3, 4, 5, 6), [*phy_base, (phy_param, bytes(pp_bytes))])
        if name == "freq_i2c_write_set":
            # (nibbles, pair_lo, pair_hi, selector_b, data_b, selector_a,
            # data_a, count, enables): eight byte arrays and a count.  The only
            # caller, freq_i2c_data_write, passes count 10; the shared cases
            # stop at 7.  Every loop runs while (uint8_t)i < count, so the ABI
            # domain is count 0..255 (256 and above never terminate in
            # retail).  Counts reach the second and third nibble/selector
            # groups (i >> 3 == 1, >= 2), every pair register (i >> 1 in 0..8
            # and the default past 8), enable bits past 31 (i & 31) and the
            # 5-bit count field in 0x6000e0c4 (count >= 32).  Arrays are eight
            # distinct regions; selector bytes mix values 0..15 (groups 0..3
            # of the byte-write switch, both bit-4 states via the rest) with
            # full bytes, enables mix 1 with 0, 3, 0x81 and 0xff, and the
            # MMIO seeds include the uniform 0 / ~0 fills.
            regions = [bufs[k] + 0x20 for k in range(6)] + [bufs[0] + 0xc0, bufs[1] + 0xc0]
            counts = (0, 1, 2, 7, 8, 9, 10, 10, 15, 16, 17, 18, 19, 20, 24, 31, 32, 33, 40, 63, 64, 100, 200, 255)
            seeds = (0x00000000, 0xffffffff, 0x12345678, 0xa5a5a5a5, 0x0f0f0f0f, 0x80000001)
            for ci, count in enumerate(counts):
                st = (ci * 0x9e3779b1 + 0x7f4a7c15) & 0xffffffff
                def rnd():
                    nonlocal st
                    st = (st * 1103515245 + 12345) & 0xffffffff
                    return st >> 16
                arrays = []
                for k in range(8):
                    if k in (3, 5):    # selectors
                        data = bytes((rnd() & 15) if rnd() & 3 else (rnd() & 0xff) for _ in range(0xa0))
                    elif k == 7:       # enables
                        data = bytes((1, 0, 1, 3, 0x81, 1, 0xff, 1)[rnd() & 7] for _ in range(0xa0))
                    else:
                        data = bytes(rnd() & 0xff for _ in range(0xa0))
                    arrays.append(data)
                # enables is argument 8 (stack); count is argument 7.
                args = (*regions[:7], count, regions[7])
                yield case(args, [
                    *phy_base,
                    (arena + 0x890, pack("<I", seeds[ci % len(seeds)])),
                    *[(r, d) for r, d in zip(regions, arrays)],
                ])
        if name == "rfpll_set_freq":
            # rfpll_set_freq(freq_mhz, xtal_sel, offset, out[3]).  Retail callers:
            # get_rf_freq_init passes 2400 + k for its sweep with offset 0;
            # set_rfpll_freq (from get_rf_freq_cap, get_rf_freq_init with
            # 2400/2437/2464, phy_set_freq and set_rf_freq_offset) passes
            # phy_param[243] as xtal_sel and its caller's signed offset.  The
            # shared cases pass small integers as the frequency, so only the
            # sub-MHz quotients were exercised.  Here: Wi-Fi/BT channel centres
            # and the sweep ends, every xtal_sel byte that hits the 3-entry
            # table (1..3) or the default 40 (0, 4, 0xff), and signed offsets
            # (0, +/-1, +/-50, +/-127/128, +/-1000, +/-32767) that move each
            # output byte's quotient and remainder.
            out = bufs[0] + 0x20
            freqs = (2400, 2402, 2412, 2417, 2437, 2442, 2462, 2472, 2480, 2484, 2463, 2485)
            xtals = (1, 2, 3, 0, 4, 0xff)
            offsets = (0, 1, -1, 50, -50, 127, -128, 1000, -1000, 32767, -32768, 0)
            for k, freq in enumerate(freqs):
                for xi, xtal in enumerate(xtals):
                    off = offsets[(k + xi * 5) % len(offsets)]
                    yield case((freq, xtal, off & 0xffffffff, out), [
                        *phy_base,
                        (out, bytes(((k * 0x35 + xi * 0x1b + j) & 0xff) for j in range(4))),
                    ])
        if name == "rom1_get_rate_fcc_index":
            # rom1_get_rate_fcc_index(rate, out, table, extra) reads only
            # memory: table[rate - 1], table[rate + 13], table[rate + 27] and
            # extra[rate - 3] when (u8)(rate - 3) <= 8, else extra[0] for
            # rate <= 2 and extra[8] otherwise; each byte is clamped to 82 and
            # stored to out[0..3].  The shared cases pass buffer addresses as
            # the rate, so only the extra[8] path was reached.  Rates cover
            # 0..14 (both ends of each range), u8 wrap (259, 0x102) and huge
            # values; table and extra bytes are distinct per offset (so a wrong
            # offset reads a different value), and planted bytes 81/82/83/0xff
            # at the read positions (83 at every one in some case) probe the clamp.
            out, extra, table = bufs[0] + 0x20, bufs[1] + 0x10, bufs[3] + 0x10
            rates = (0, 1, 2, 3, 4, 5, 8, 10, 11, 12, 13, 14, 20, 255, 258, 259, 0x102, 267, 268, 0xffffffff)
            for k, rate in enumerate(rates):
                for variant in range(4):
                    data = [bytearray(((i * 7 + bi * 23 + k + variant * 11) % 80) for i in range(0x180))
                            for bi in range(len(bufs))]
                    if variant:
                        plant = ((81, 82, 83, 0xff), (83, 0xff, 81, 82), (82, 83, 0xff, 83))[variant - 1]
                        t = table - bufs[3]
                        for off, val in zip((-1, 13, 27), plant):
                            pos = (t + rate + off) & 0xffffffff
                            if pos < 0x180:
                                data[3][pos] = val
                        if ((rate - 3) & 0xff) <= 8:
                            epos = extra - bufs[1] + rate - 3  # full rate, not the u8 test value
                        else:
                            epos = extra - bufs[1] + (0 if rate <= 2 else 8)
                        data[1][epos] = plant[3]
                    yield case((rate, out, table, extra), [
                        *phy_base,
                        *[(b, bytes(bb)) for b, bb in zip(bufs, data)],
                    ])
        if name == "rfcal_pwrctrl":
            # Closed-loop cases.  Each attempt averages two get_power_db reads,
            # measured = (sext16(p1 + p2) + 4) >> 3, error = measured - target
            # (clamped to +/-24).  The shared cases return one constant, so
            # the error never changes between attempts; here get_power_db
            # follows a per-call sequence (wave43_callbacks.SEQ_CALLEE_TARGETS)
            # built from a list of desired errors (count 1, so every pair
            # belongs to the one target).  The errors walk through: zero on
            # the first and a later attempt, -1 after +1, the +/-2 and +/-3
            # step band, the +/-24 clamps and +/-25, ten attempts without
            # convergence, and the attenuation limits 0 and 100 (raw exactly
            # 0/100, below 0 and above 100, with errors of both signs).
            # Multi-entry cases exercise the target-difference correction
            # (step 20/21, byte wrap), the result clamp at -24/-25 and the
            # byte-wrapped entry count.
            tgts, results = bufs[0] + 0x20, bufs[1] + 0x20
            scenarios = (
                # (count, targets, att_base, attenuation, debug, errors)
                (1, (40,), 0, 50, 0, (0, 0)),
                (1, (40,), 0, 50, 1, (0, 5, 0)),
                (1, (40,), 0, 50, 0, (3, 1, -1, 7)),
                (1, (40,), 10, 50, 1, (1, -1, 7)),
                (1, (40,), 10, 50, 0, (-1, 1, -1, 9)),
                (1, (40,), 10, 50, 0, (1, 0, 9)),
                (1, (60,), 0, 50, 1, (2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2)),
                (1, (60,), 0, 50, 0, (-2, -2, -2, -2, -2, -2, -2, -2, -2, -2)),
                (1, (60,), 0, 50, 0, (3, 3, 3, 3, 3, 3, 3, 3, 3, 3)),
                (1, (60,), 0, 50, 1, (-3, -3, -3, -3, -3, -3, -3, -3, -3, -3)),
                (1, (60,), 0, 50, 0, (5, 6, 7, 4, 5, 6, 7, 4, 5, 6)),
                (1, (100,), 0, 50, 1, (24, 3, 0, 0)),
                (1, (100,), 0, 50, 0, (25, 30, 5, 0, 0)),
                (1, (100,), 0, 50, 0, (-24, -3, 0, 0)),
                (1, (100,), 0, 50, 1, (-25, -40, -5, 0, 0)),
                (1, (100,), 0, 50, 0, (23, -23, 4, -4, 0, 0)),
                (1, (30,), 0, 0, 0, (-5, -5)),
                (1, (30,), 0, 0, 1, (5, -5, -5)),
                (1, (30,), 0, 1, 0, (-4, -4, -4)),
                (1, (30,), 0, 2, 0, (-8, -8, -8)),
                (1, (30,), 0, 100, 0, (5, 5)),
                (1, (30,), 0, 100, 1, (-5, 5, 5)),
                (1, (30,), 0, 99, 0, (4, 4, 4)),
                (1, (30,), 0, 98, 0, (8, 8, 8)),
                (1, (30,), 0, 150, 0, (6, 6)),
                (1, (30,), 0, 0xfffffff6, 0, (-6, -6)),
                (1, (30,), 0, 0x10032, 0, (1, 0, 0)),
                (1, (30,), 0, 0, 0, (0, 0, 0)),
                (1, (30,), 0, 100, 0, (0, 0, 0)),
                (1, (30,), 0, 0, 0, (2, 0, 0)),
                (1, (30,), 0, 100, 0, (-2, 0, 0)),
                (1, (30,), 74, 50, 0, (0, 0)),
                (1, (30,), 75, 50, 0, (0, 0)),
                (1, (30,), 76, 50, 1, (0, 0)),
                (1, (30,), 0xff, 50, 0, (0, 0)),
                (2, (30, 51), 0, 50, 0, (0, 0, 0, 0)),
                (2, (30, 50), 0, 50, 1, (0, 0, 0, 0)),
                (2, (30, 52), 0, 50, 0, (0, 0, 0, 0)),
                (2, (51, 30), 0, 50, 0, (0, 0, 0, 0)),
                (2, (230, 30), 0, 50, 0, (0, 0, 0, 0)),
                (2, (30, 230), 0, 50, 0, (0, 0, 0, 0)),
                (3, (40, 41, 39), 20, 50, 1, (3, -1, 1, 0, 2, -2, -3, 0, 0)),
                (3, (10, 200, 90), 60, 20, 0, (6, -6, 0, 0, 24, -24, 0, 0)),
                (0x101, (40, 60), 0, 50, 0, (0, 0, 0, 0)),
                (0x80000001, (40, 60), 0, 50, 0, (0, 0, 0, 0)),
                (0x81, (40,), 0, 50, 0, (0, 0)),
                (0, (40,), 0, 50, 0, (0, 0)),
                (1, (100,), 0, 50, 1, (23, -23, 4, -4, 0, 0)),
                (1, (30,), 0, 100, 0, (1, 0, 0)),
                (1, (30,), 0, 100, 1, (1, 1, 0)),
                (1, (30,), 0, 0, 0, (-1, 0, 0)),
                (2, (30, 49), 0, 50, 1, ((0, 0), (0, 0))),
                (2, (30, 50), 0, 50, 0, ((0, 0), (0, 0))),
                (2, (30, 51), 0, 50, 1, ((0, 0), (0, 0))),
                (2, (30, 52), 0, 60, 0, ((0, 0), (0, 0))),
                (2, (60, 40), 0, 50, 0, ((0, 0), (0, 0))),
                (2, (30, 250), 0, 50, 1, ((0, 0), (0, 0))),
                (3, (40, 41, 39), 20, 50, 1, ((3, -1, 1, 0), (2, -2, 0), (-3, 1, -1))),
                (3, (10, 200, 90), 60, 20, 0, ((6, -6, 0), (24, -24, 0), (25, 3, 0))),
            )
            def _sx8(v):
                return ((v & 0xff) ^ 0x80) - 0x80

            def _sx16(v):
                return ((v & 0xffff) ^ 0x8000) - 0x8000

            def _pairs(count, tv, att, errors):
                # Desired (pre-clamp) errors per entry, entries taken from the
                # last index down as retail does; a model of the attempt loop
                # says how many reads each entry consumes, so each entry's
                # reads are relative to its own target.
                out = []
                last = (count - 1) & 0xffffffff
                corr = 0
                i = _sx8(last)
                while i >= 0 and len(out) < 64:
                    t = tv[i] if i < len(tv) else (((i * 13) % 3) + tv[-1])
                    if last <= 0x7fffffff and i < last:
                        corr = t - (tv[i + 1] if i + 1 < len(tv) else (((i + 1) * 13) % 3) + tv[-1])
                    errs = errors[min(i, len(errors) - 1)]
                    prev = 2
                    for k in range(10):
                        e = errs[min(k, len(errs) - 1)]
                        out.append(t + e)
                        step = min(_sx8(-corr), 20)
                        raw = _sx16(att - step)
                        att = 0 if raw < 0 else 100 if raw > 100 else raw
                        e = max(-24, min(24, e))
                        if (e == 0 and k) or (e == -1 and prev == 1) or prev == 0:
                            break
                        if raw <= 0 and e < 0:
                            att = 0; break
                        if raw >= 100 and e > 0:
                            att = 100; break
                        corr = (1 if e > 0 else -1) if -2 <= e <= 2 else e - (e // 4)
                        prev = e
                    i -= 1
                return out[:32]

            for si, (count, tv, att_base, att, debug, errors) in enumerate(scenarios):
                if not isinstance(errors[0], tuple):
                    errors = (errors,)
                seq = []
                for k, m in enumerate(_pairs(count, tv, att, errors)):
                    total = 8 * m - 4 + ((si + 3 * k) % 8)
                    first = (total * (k + 2)) // (k + 5) - 0x30 * (k & 1)
                    seq += [first & 0xffffffff, (total - first) & 0xffffffff]
                tbytes = bytes(tv) + bytes(((i * 13 + si) % 3) + tv[-1] for i in range(140 - len(tv)))
                rets = [(w43.RET_MAP[cb], pack("<I", (0x40 + si * 3 + ci) & 0xffffffff))
                        for ci, cb in enumerate(w43.CALLBACKS) if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))]
                yield case((si & 3, tgts, count, att_base, results, 5 + si, att, debug), [
                    *phy_base,
                    *rets,
                    (tgts, tbytes),
                    (w43.STATUS_SEQ, pack("<II", 0, len(seq)) + b"".join(pack("<I", v) for v in seq)),
                ])
        # Cases that use the opt-in per-call hooks (phy_hooks.py), one module per
        # function in phy_hook_cases/; appended last so earlier case indices (the
        # base indices of searched cases) are unchanged.
        import phy_hook_cases
        yield from phy_hook_cases.cases(name, dict(
            w43=w43, case=case, arena=arena, phy_param=phy_param, bufs=bufs, phy_base=phy_base,
            params=params))
        return
    if family == "wave45":
        result = yield from _family_cases("wave45", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave58":
        result = yield from _family_cases("wave58", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave57":
        result = yield from _family_cases("wave57", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave56":
        result = yield from _family_cases("wave56", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave55":
        result = yield from _family_cases("wave55", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave54":
        result = yield from _family_cases("wave54", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave53":
        result = yield from _family_cases("wave53", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave52":
        result = yield from _family_cases("wave52", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave51":
        result = yield from _family_cases("wave51", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave50":
        result = yield from _family_cases("wave50", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave49":
        result = yield from _relabel(_family_cases("wave49", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only),
                                     _w49_domain)
        if result is not FALLTHROUGH:
            return
    if family == "wave48":
        result = yield from _family_cases("wave48", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave47":
        result = yield from _family_cases("wave47", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "wave46":
        result = yield from _family_cases("wave46", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    if family == "scan_timing":
        result = yield from _family_cases("scan_timing", name, arena, nvs, ic, case, params, family, base_only, mesh_base_only)
        if result is not FALLTHROUGH:
            return
    slot = arena + (0x824 if family == "scan" else 0x828)
    widths = {"void": (), "uint8_t": (BYTES,), "uint32_t": (WORDS,),
              "uint32_t, uint32_t": (WORDS, WORDS)}
    for offset, initial, args in product((0x1000, 0x1800), WORDS, tuple(product(*widths[params]))):
        obj = arena + offset
        yield case(args, [(slot, pack("<I", obj)), (obj, pack("<I", initial))])


# libsmartconfig.a (wave49) branch fixtures. The shared wave49 cases keep every
# pointer global non-NULL and every allocator successful, so the NULL-global,
# allocation-failure, missing-OSI and missing-log-hook edges, and the value
# ranges of the small getters, need their own states. Each scenario is a dict:
# "null" names globals forced to NULL, "fail" makes the OSI allocators return
# NULL, "osi" 1 clears g_osi_funcs_p and 2 clears its log hook (slot 332).
# Scenarios cycle over the twelve shared cases. Every case that leaves the adapter or
# its log slot NULL (the "osi" states here and in the tuples below) is labelled
# beyond_domain: "NULL OSI adapter / log slot: esp_wifi_init installs both" by
# _w49_domain, so it runs and compares but its branch outcomes do not count.
_W49_ALLOC_SCENARIOS = {
    **{n: ({}, {"null": (g,)}, {"null": (g,), "fail": 1}, {"osi": 2},
           {"null": (g,), "fail": 1, "osi": 2}, {"osi": 1})
       for n, g in (("KISS_Init_guide_glob", "pAKGuideGlob"), ("KISS_Init_Glob_Trans", "pAkTrans"),
                    ("KISS_Init_Glob_Diret", "pAkDiret"), ("TOUCH_Init_glob", "pTouchGlob"))},
    **{n: ({}, {"null": (g,)}, {"null": (g,), "osi": 1})
       for n, g in (("KISS_Free_guide_glob", "pAKGuideGlob"), ("KISS_Free_Glob_Trans", "pAkTrans"),
                    ("KISS_Free_Glob_Diret", "pAkDiret"), ("TOUCH_Free_glob", "pTouchGlob"))},
    # A failed second allocation with pETGuideGlob set dereferences NULL in
    # retail (sw zero,12(a0)), so that state is left out.
    "TOUCH_Init_guide_glob": ({}, {"null": ("pETGuideGlob",)}, {"null": ("pCHListHead",)},
                              {"null": ("pETGuideGlob", "pCHListHead")},
                              {"null": ("pETGuideGlob",), "fail": 1},
                              {"null": ("pETGuideGlob", "pCHListHead"), "fail": 1}),
    "TOUCH_v2_init_glob": ({}, {"null": ("psni_info",)}, {"null": ("g_config_data",)},
                           {"null": ("psni_info", "g_config_data")}, {"null": ("psni_info",), "fail": 1},
                           {"null": ("g_config_data",), "fail": 1},
                           {"null": ("psni_info", "g_config_data"), "fail": 1},
                           {"null": ("g_config_data",), "fail": 1, "osi": 2},
                           {"null": ("psni_info",), "fail": 1, "osi": 2}),
    "TOUCH_v2_free_glob": ({}, {"null": ("psni_info",)}, {"null": ("g_config_data",)},
                           {"null": ("psni_info", "g_config_data")},
                           {"null": ("psni_info", "g_config_data"), "osi": 1}),
}

# sc_get_data_score(first, second, unused, upper, lower, index), entry at
# g_config_data + 20 * index: (first, second, upper, lower, index, entry u16
# reference at +12, entry base byte at +7). Covers delta 0 and > 999, the
# reference delta 0 and > 999, lower >= upper, every score_level step and both
# outcomes of penalty >= base.
_W49_DATA_SCORE = (
    (7, 7, 10, 2, 0, 3, 50),            # delta 0
    (0, 1000, 10, 2, 1, 3, 50),         # delta 1000
    (10, 20, 10, 2, 2, 20, 50),         # reference delta 0
    (2010, 2020, 10, 2, 3, 20, 50),     # reference delta 2000
    (10, 20, 5, 5, 0, 15, 50),          # lower == upper
    (10, 20, 5, 9, 1, 15, 50),          # lower > upper
    (19, 20, 3, 2, 2, 15, 5),           # adjusted 0 -> penalty 0
    (19, 20, 4, 2, 3, 15, 5),           # adjusted 1 -> penalty 2
    (18, 20, 5, 2, 0, 15, 8),           # adjusted 3 -> penalty 8 >= base 8
    (10, 20, 2, 0, 1, 15, 100),         # adjusted 10 -> penalty 30
    (15, 20, 5, 2, 2, 15, 100),         # adjusted 6 -> penalty 16
    (0, 30, 3, 1, 3, 15, 40),           # adjusted 30 -> penalty 40 >= base 40
    (0, 41, 3, 2, 0, 15, 200),          # adjusted 40 -> penalty 40
    (0, 42, 3, 2, 1, 15, 200),          # adjusted 41 -> penalty 100
    (0, 900, 0x10003, 2, 2, 15, 50),    # 16-bit wrap of upper - lower
    (0x7000, 0x7100, 9, 1, 3, 0x7050, 120),
    (0xfff0, 0x10005, 7, 1, 0, 1, 255),
)
_W49_DATA_LEN = (0, 1, 8, 311, 312, 1000, 0xffffffff, 303, 0, 50, 312, 311)
# sc_get_encode_len config bytes at +0xa37, a38, a39, a3b, a3c, a3d, a3f,
# a40, a41, a42, af4 of g_config_data: cached length, the no-config fallback,
# the af4 (1, 2) shortcut and each zero/non-zero choice of a3c, a42, a40.
_W49_ENCODE_LEN = (
    (0, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    (5, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1),
    (0, 1, 0, 0, 0, 13, 7, 0, 0, 0, 1),
    (0, 1, 0, 0, 0, 13, 7, 1, 0, 0, 2),
    (0, 1, 0, 11, 1, 0, 20, 1, 30, 1, 0),
    (0, 1, 0, 11, 1, 0, 20, 0, 30, 0, 0),
    (0, 1, 0, 11, 0, 0, 20, 1, 30, 0, 0),
    (0, 1, 0, 11, 0, 0, 20, 0, 30, 1, 0),
    (0, 1, 0, 255, 1, 0, 255, 1, 255, 1, 0),
    (0, 1, 0, 255, 0, 255, 255, 0, 255, 0, 3),
    (0, 2, 0, 32, 1, 64, 33, 1, 1, 0, 0),
    (0, 0xff, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    (0x80, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    (0, 1, 0x40, 0, 0, 0, 0, 0, 0, 0, 0),
    (0, 1, 0, 3, 0, 200, 4, 0, 5, 1, 2),
)
_W49_CHANNEL_CB = (
    (0, 0, 0, 0, 1, 6, 1, 6, 6), (1, 3, 1, 0, 1, 6, 1, 6, 6), (1, 3, 0, 0xffffffff, 1, 6, 1, 6, 6),
    (1, 0, 0, 0, 1, 6, 1, 6, 6), (1, 0, 0, 0, 0, 6, 1, 6, 6), (1, 0, 0, 0, 1, 5, 1, 6, 6),
    (1, 1, 0, 0, 1, 6, 1, 6, 6), (1, 1, 0, 0, 1, 6, 0, 6, 6), (1, 1, 0, 0, 1, 6, 1, 7, 6),
    (1, 2, 0, 0, 1, 6, 1, 6, 6), (1, 2, 0, 0, 1, 5, 1, 6, 6), (1, 2, 0, 0, 0, 6, 1, 6, 6),
    (1, 2, 0, 0, 0, 6, 0, 6, 6), (1, 2, 0, 0, 0, 6, 1, 3, 6), (1, 4, 0, 0, 1, 6, 1, 6, 6),
    (1, 3, 0, 0, 1, 6, 1, 6, 6), (2, 1, 9, 5, 1, 11, 1, 11, 11),
)
_W49_PACK_CB = (
    (1, 0, 0, 0, 2, 0), (0, 3, 0, 0, 2, 0), (0, 0, 1, 0, 2, 0), (0, 0, 1, 1, 2, 0), (0, 0, 1, 2, 2, 0),
    (0, 0, 0, 0, 3, 1), (0, 2, 0, 0, 3, 0), (0, 1, 0, 0, 3, 1), (0, 1, 0, 0, 2, 0), (0, 2, 0, 0, 2, 0),
    (0, 0, 0, 0, 2, 0), (0, 4, 0, 0, 2, 0), (0, 0, 0, 0, 1, 0), (0, 0, 0, 0, 3, 0), (0, 5, 1, 0xffffffff, 3, 1),
)
# smartconfig_get_status: (SnifGlob word 20 type, bytes 17, 18, 25,
# pTouchGlob words 0 and 4, pAKGuideGlob bytes 31 and 32, pAkDiret byte 0,
# pAkTrans word 0), covering each ESP-Touch and AirKiss outcome.
_W49_SC_STATUS = (
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0), (0, 1, 1, 0, 0, 0, 0, 0, 0, 0), (0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
    (0, 1, 0, 1, 0, 0, 0, 0, 0, 0), (0, 1, 0, 1, 1, 0, 0, 0, 0, 0), (0, 1, 0, 1, 0, 2, 0, 0, 0, 0),
    (0, 1, 0, 1, 5, 3, 0, 0, 0, 0), (0, 1, 0, 1, 0x100, 0x1ff, 0, 0, 0, 0), (0, 1, 0, 1, 0x200, 0x100, 0, 0, 0, 0),
    (1, 0, 0, 0, 0, 0, 0, 0, 0, 0), (1, 1, 1, 0, 0, 0, 0, 0, 0, 0), (1, 1, 0, 0, 0, 0, 0, 0, 0, 0),
    (1, 1, 0, 1, 0, 0, 1, 0, 0, 0), (1, 1, 0, 1, 0, 0, 1, 0, 3, 0), (1, 1, 0, 1, 0, 0, 0, 1, 0, 4),
    (1, 1, 0, 1, 0, 0, 1, 1, 2, 1), (1, 1, 0, 1, 0, 0, 1, 0, 6, 0), (1, 1, 0, 1, 0, 0, 1, 0, 7, 0),
    (1, 1, 0, 1, 0, 0, 0, 1, 0, 0x105), (1, 1, 0, 1, 0, 0, 2, 2, 9, 9), (2, 1, 0, 1, 0, 0, 0, 0, 0, 0),
    (0xffffffff, 1, 0, 1, 0, 0, 0, 0, 0, 0), (1, 1, 0, 1, 0, 0, 1, 1, 1, 6), (0, 2, 2, 1, 2, 1, 0, 0, 0, 0),
)


def _w49_branch_overrides(name, idx_c, arena, w49, bufs, osi_ptr, osi_tbl, raw_args):
    """Yield (args, extra memory writes) variants of one shared wave49 case."""
    if name in _W49_ALLOC_SCENARIOS:
        scen = _W49_ALLOC_SCENARIOS[name]
        sc = scen[idx_c % len(scen)]
        writes = [(arena + w49.LAYOUT[g][1], pack("<I", 0)) for g in sc.get("null", ())]
        if sc.get("fail"):
            writes += [(w49.RET_MAP[s], pack("<I", 0)) for s in ("osi_slot_360", "osi_slot_368", "osi_slot_372")]
        if sc.get("osi") == 1:
            writes.append((osi_ptr, pack("<I", 0)))
        elif sc.get("osi") == 2:
            writes.append((osi_tbl + 332, pack("<I", 0)))
        yield raw_args, writes
    elif name == "sc_get_data_score":
        for first, second, upper, lower, index, ref, base in _W49_DATA_SCORE[idx_c::12]:
            entry = bufs[4] + 20 * index
            yield ((first, second, 0x5a5a0000 | idx_c, upper, lower, index),
                   [(entry + 7, bytes([base])), (entry + 12, pack("<H", ref))])
    elif name == "sc_get_data_len":
        yield raw_args, [(w49.RET_MAP["sc_get_encode_len"], pack("<I", _W49_DATA_LEN[idx_c]))]
    elif name == "sc_get_apinfo":
        # Sentinel head bufs[4] -> bufs[5] -> bufs[3] -> NULL; key in bufs[0].
        key = bytes([0x24, 0x0a, 0xc4, idx_c, 0x10, 0x20])
        other = bytes([0x24, 0x0a, 0xc4, idx_c, 0x10, 0x21])
        shape = idx_c % 4  # 0 empty, 1 no match, 2 match second, 3 match first
        yield raw_args, [
            (bufs[0], key),
            (bufs[4] + 88, pack("<I", bufs[5] if shape else 0)),
            (bufs[5], key if shape == 3 else other), (bufs[5] + 88, pack("<I", bufs[3])),
            (bufs[3], key if shape == 2 else other[:5] + b"\x22"), (bufs[3] + 88, pack("<I", 0)),
        ]
    elif name == "sc_get_apinfo_by_ssid":
        # Same list shape as sc_get_apinfo; strcmp(entry + 51, ssid).
        ssid = b"ssid-%d\0" % idx_c
        shape = idx_c % 4
        yield raw_args, [
            (bufs[0], ssid),
            (bufs[4] + 88, pack("<I", bufs[5] if shape else 0)),
            (bufs[5] + 51, ssid if shape == 3 else b"other\0"), (bufs[5] + 88, pack("<I", bufs[3])),
            (bufs[3] + 51, ssid if shape == 2 else ssid[:-2] + b"\0"), (bufs[3] + 88, pack("<I", 0)),
        ]
    elif name == "sc_data_frame":
        # Bit 6 selects a data frame, then (len >> 6) < 16.
        values = (0, 0x40, 0x3c0, 0x440, 0x80, 0x7c0, 0xffffffff, 0x3ff, 0x400, 0x43f, 0x1040, 0x3f)
        yield (values[idx_c],), []
    elif name == "sc_zero_ssid":
        # 33 bytes: all zero, or the first non-zero byte at 0, 16 or 32.
        nz = (None, 0, 16, 32)[idx_c % 4]
        ssid = bytearray(33)
        if nz is not None:
            ssid[nz] = 0x41 + idx_c
        yield raw_args, [(raw_args[0], bytes(ssid))]
    elif name == "sc_os_get_time_ms":
        base = arena + w49.LAYOUT["sc_v2_fixed_delta"][1]
        yield raw_args, [(base, pack("<I", 0))] if idx_c % 2 == 0 else []
    elif name == "esp_esptouch_set_timeout_local":
        values = (0, 14, 15, 16, 255, 0xffffffff, 1, 15, 100, 14, 0x80000000, 16)
        yield (values[idx_c],), []
    elif name == "TOUCH_Free_guide_glob":
        yield raw_args, [(arena + w49.LAYOUT["pETGuideGlob"][1], pack("<I", 0))] if idx_c % 2 else []
    elif name == "KISS_Find_channel":
        # The group BSSID at frame + 52 (trans), else at frame + 64 (direct).
        bssid = bytes([0x24, 0x0a, 0xc4, 0x00, idx_c, 0x5a])
        shape = idx_c % 3  # 0 neither, 1 at +52, 2 at +64
        writes = [(arena + w49.LAYOUT["AK_Group_bssid"][1], bssid)]
        writes.append((raw_args[0] + 52, bssid if shape == 1 else bssid[:5] + b"\x00"))
        writes.append((raw_args[0] + 64, bssid if shape == 2 else bssid[:5] + b"\x01"))
        yield raw_args, writes
    elif name == "sc_get_status":
        flags = ((0, 0), (1, 0), (1, 1), (0, 1), (1, 2), (2, 1))[idx_c % 6]
        yield raw_args, [(arena + w49.LAYOUT["SnifGlob"][1] + 17, bytes(flags))]
    elif name == "KISS_Deal_with":
        # KISS_Deal_with(frame, type): RSSI frame[0] >= -84, type 2, then the
        # group BSSID at frame + 52 picks pAkTrans, else pAkDiret.
        rssi, kind, match = ((-84, 2, 1), (-85, 2, 1), (0, 2, 0), (-20, 1, 1), (-84, 2, 0), (127, 3, 0),
                             (-128, 2, 1), (-50, 2, 1), (-1, 0, 1), (10, 2, 0), (-84, 0xffffffff, 1), (-60, 2, 1))[idx_c]
        bssid = bytes([0x24, 0x0a, 0xc4, 0x01, idx_c, 0x5a])
        yield (raw_args[0], kind), [
            (arena + w49.LAYOUT["AK_Group_bssid"][1], bssid),
            (raw_args[0], pack("<b", rssi)),
            (raw_args[0] + 52, bssid if match else bssid[:5] + b"\x00"),
        ]
    elif name == "ht40_lock_channel":
        # (channel, filter, stored count, stored filter matches)
        channel, filt, count, same = ((0, 3, 0, 0), (15, 3, 0, 0), (1, 3, 0, 0), (14, 4, 1, 1), (7, 5, 1, 0),
                                      (7, 5, 2, 0), (3, 6, 5, 1), (0x101, 2, 1, 1), (9, 0x107, 1, 0),
                                      (13, 1, 0xff, 1), (2, 0, 3, 0), (0xffffffff, 1, 0, 0))[idx_c]
        idx = channel & 0xff if channel < 0x1000 else 0
        yield (channel, filt), [
            (arena + w49.LAYOUT["ht40_channel"][1], bytes(15)),
            (arena + w49.LAYOUT["ht40_channel_filter"][1], bytes(15)),
            (arena + w49.LAYOUT["ht40_channel"][1] + idx, bytes([count])),
            (arena + w49.LAYOUT["ht40_channel_filter"][1] + idx, bytes([filt & 0xff if same else (filt + 1) & 0xff])),
        ]
    elif name in ("sc_ciper_type_transfer", "sc_dec_to_bin"):
        values = (0, 1, 5, 6, 255, 0xffffffff, 3, 2, 7, 0x80000000, 4, 6)
        osi = (0, 0, 0, 0, 1, 2, 0, 0, 2, 1, 0, 0)[idx_c]
        writes = [(osi_ptr, pack("<I", 0))] if osi == 1 else [(osi_tbl + 332, pack("<I", 0))] if osi == 2 else []
        yield (values[idx_c],), writes
    elif name == "sc_smartconfig_restart_local":
        # get_delay_restart_flag() returns the shared ret_v: 0 on even cases.
        osi = {4: 1, 6: 2}.get(idx_c, 0)
        writes = [(osi_ptr, pack("<I", 0))] if osi == 1 else [(osi_tbl + 332, pack("<I", 0))] if osi == 2 else []
        yield raw_args, writes
    elif name == "sc_init_sniffer_glob":
        # A failed first allocation faults at sw zero,88(a0) in retail, so
        # only the NULL and non-NULL pAPListHead states are exercised.
        yield raw_args, [(arena + w49.LAYOUT["pAPListHead"][1], pack("<I", 0))] if idx_c % 2 else []
    elif name == "sc_start_frame":
        # sc_start_frame(len) with the config bytes at +0xa37 (start offset)
        # and +0xa39 (encoded length) of g_config_data (bufs[4]).
        length, start, enc = ((1048, 0, 0), (1071 + 5, 5, 0), (1071 + 5, 6, 0), (1073, 0, 0), (1110, 0, 0),
                              (1111, 0, 0), (1072, 0, 0), (1080, 0, 0x40), (1071 + 8, 0, 0x40), (1100, 0, 0x18),
                              (0x10000 + 1080, 0, 0), (0, 0, 0))[idx_c]
        yield (length,), [(bufs[4] + 0xa37, bytes([start, 0, enc]))]
    elif name == "sc_set_key":
        key, length, osi = ((1, 16, 0), (0, 16, 0), (1, 15, 0), (1, 32, 0), (0, 0, 1), (1, 17, 2),
                            (1, 16, 0), (0, 16, 2), (1, 0xffffffff, 0), (1, 0x10, 0), (0, 3, 0), (1, 1, 1))[idx_c]
        writes = [(osi_ptr, pack("<I", 0))] if osi == 1 else [(osi_tbl + 332, pack("<I", 0))] if osi == 2 else []
        yield (raw_args[0] if key else 0, length), writes
    elif name == "sc_pack_handle":
        # SnifGlob[16] == 1 skips; length = word 44 & 0xfff, minus 4 for a
        # protected (word 4 bit 27) type-3 frame, must lie in 127..1200.
        busy, length, prot, kind = ((1, 200, 0, 0), (0, 200, 0, 0), (0, 126, 0, 0), (0, 127, 0, 0),
                                    (0, 1200, 0, 0), (0, 1201, 0, 0), (0, 1204, 1, 3), (0, 1205, 1, 3),
                                    (0, 130, 1, 2), (0, 0xfff, 0, 3), (0, 131, 1, 3), (0, 400, 0, 3))[idx_c]
        frame = raw_args[0]
        yield (frame, kind), [
            (arena + w49.LAYOUT["SnifGlob"][1] + 16, bytes([busy])),
            (frame + 4, pack("<I", (prot << 27) | 0x01230000)),
            (frame + 44, pack("<I", 0xabcde000 | length)),
        ]
    elif name == "sc_add_bss":
        # NULL bss, failed allocation (with and without the log hook),
        # g_SC_Select 3 with auth byte 1 or not, other selectors.
        null, fail, osi, select, auth = ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 1, 2, 0, 0), (0, 0, 0, 3, 1),
                                         (0, 0, 0, 3, 0), (0, 0, 0, 2, 1), (0, 0, 0, 3, 2), (0, 0, 0, 0, 1),
                                         (0, 0, 0, 3, 1), (0, 1, 0, 3, 1), (0, 0, 0, 1, 0), (0, 0, 0, 3, 0))[idx_c]
        writes = [(arena + w49.LAYOUT["g_SC_Select"][1], pack("<I", select)),
                  (raw_args[0] + 43, bytes([(idx_c * 7) % 40])), (raw_args[0] + 46, bytes([auth]))]
        if fail:
            writes += [(w49.RET_MAP[s], pack("<I", 0)) for s in ("osi_slot_360", "osi_slot_368", "osi_slot_372")]
        if osi == 2:
            writes.append((osi_tbl + 332, pack("<I", 0)))
        yield (0 if null else raw_args[0],), writes
    elif name == "sc_system_init_done":
        # SnifGlob[16] == 1 returns at once; the scan calls return ret_v
        # (non-zero on odd cases), where the log hook is then cleared/missing.
        writes = [(arena + w49.LAYOUT["SnifGlob"][1] + 16, bytes([1 if idx_c in (0, 6) else 0]))]
        if idx_c == 3:
            writes.append((osi_ptr, pack("<I", 0)))
        elif idx_c == 5:
            writes.append((osi_tbl + 332, pack("<I", 0)))
        yield raw_args, writes
    elif name == "sc_sniffer_cb":
        # psni_info[0] == 1 enables the lock timer; sc_recv_callback() in
        # 2..5 restarts it, else more than 5000 ms since sc_v2_lock_start
        # switches channel (logging when the hook exists).
        mode, ret, start, now, osi = ((1, 2, 100, 0, 0), (1, 5, 100, 0, 0), (1, 1, 100, 5100, 0),
                                      (1, 6, 100, 5101, 0), (1, 0, 100, 5101, 1), (1, 0, 100, 5101, 2),
                                      (0, 3, 0, 0, 0), (2, 6, 100, 9000, 0), (1, 0xffffffff, 7, 7, 0),
                                      (1, 9, 0xfffff000, 1000, 0), (1, 6, 100, 5100, 0), (1, 4, 0, 0, 0))[idx_c]
        writes = [(bufs[4], bytes([mode])), (w49.RET_MAP["sc_recv_callback"], pack("<I", ret)),
                  (arena + w49.LAYOUT["sc_v2_lock_start"][1], pack("<I", start)),
                  (w49.RET_MAP["sc_os_get_time_ms"], pack("<I", now))]
        if osi == 1:
            writes.append((osi_ptr, pack("<I", 0)))
        elif osi == 2:
            writes.append((osi_tbl + 332, pack("<I", 0)))
        yield raw_args, writes
    elif name == "sc_try_to_replace_same_pos":
        # (group, index, value, data length, {position: u16 entry}): entries
        # at g_config_data + 1248 * group + 40 + 4 * position, scanned from
        # index % 8 in steps of 8 up to the data length.
        group, index, value, length, marks = (
            (1, 3, 7, 40, {3: 5, 11: 5, 19: 7}), (0, 3, 7, 40, {3: 5, 11: 5, 19: 7}),
            (1, 3, 7, 40, {3: 5, 11: 5}), (1, 3, 7, 40, {3: 5, 19: 7}), (0, 3, 7, 40, {3: 5}),
            (1, 5, 7, 4, {5: 7}), (1, 11, 9, 30, {3: 6, 11: 6, 27: 9}), (0, 11, 9, 30, {3: 6, 11: 6, 27: 9}),
            (1, 2, 2, 2, {2: 2}), (1, 0, 4, 48, {0: 4, 8: 4, 16: 4}), (0, 7, 1, 7, {7: 1}),
            (1, 9, 0, 33, {1: 3, 9: 3, 17: 0}))[idx_c]
        base = bufs[4] + 1248 * group + 40
        table = bytearray()
        for pos in range(49):
            table += pack("<HH", marks.get(pos, 1000 + pos), 0)
        yield (group, index, value), [(base, bytes(table)), (w49.RET_MAP["sc_get_data_len"], pack("<I", length))]
    elif name == "sc_get_encode_len":
        # Config bytes of g_config_data (bufs[4]) the length formula reads.
        offs = (0xa37, 0xa38, 0xa39, 0xa3b, 0xa3c, 0xa3d, 0xa3f, 0xa40, 0xa41, 0xa42, 0xaf4)
        for row in _W49_ENCODE_LEN[idx_c::12]:
            yield raw_args, [(bufs[4] + off, bytes([val])) for off, val in zip(offs, row)]
    elif name == "smartconfig_get_status":
        sg = arena + w49.LAYOUT["SnifGlob"][1]
        for kind, b17, b18, b25, t0, t1, g31, g32, d0, tr0 in _W49_SC_STATUS[idx_c::12]:
            yield raw_args, [
                (sg + 17, bytes([b17, b18])), (sg + 20, pack("<I", kind)), (sg + 25, bytes([b25])),
                (arena + w49.LAYOUT["pTouchGlob"][1], pack("<I", bufs[0])), (bufs[0], pack("<II", t0, t1)),
                (arena + w49.LAYOUT["pAKGuideGlob"][1], pack("<I", bufs[1])), (bufs[1] + 31, bytes([g31, g32])),
                (arena + w49.LAYOUT["pAkDiret"][1], pack("<I", bufs[2])), (bufs[2], bytes([d0])),
                (arena + w49.LAYOUT["pAkTrans"][1], pack("<I", bufs[3])), (bufs[3], pack("<I", tr0)),
            ]
    elif name == "sc_listen_next_channel":
        # (next channel, 64-bit channel mask with a bit in 1..14,
        # g_SC_Select, psni_info[0], g_channel_timer_init); the
        # esp_wifi_set_channel stub returns ret_v.
        nxt, mask, select, sni, timer = ((1, 1 << 1, 0, 0, 1), (14, 1 << 14, 3, 1, 1), (15, 1 << 3, 3, 0, 1),
                                         (0, 1 << 5, 3, 0, 0), (7, (1 << 2) | (1 << 9), 1, 1, 1),
                                         (200, 1 << 13, 3, 2, 0), (3, 0xffffffff00007ffe, 0, 0, 0),
                                         (12, (1 << 1) | (1 << 40), 3, 1, 1), (2, 1 << 2, 2, 1, 1),
                                         (9, 1 << 4, 3, 0, 2), (5, 1 << 6, 0, 0, 1), (14, 1 << 1, 3, 1, 0))[idx_c]
        sg = arena + w49.LAYOUT["SnifGlob"][1]
        yield raw_args, [
            (sg, bytes([nxt])), (sg + 8, pack("<Q", mask)),
            (arena + w49.LAYOUT["g_SC_Select"][1], pack("<I", select)),
            (arena + w49.LAYOUT["psni_info"][1], pack("<I", bufs[0])), (bufs[0], bytes([sni])),
            (arena + w49.LAYOUT["g_channel_timer_init"][1], bytes([timer])),
        ]
    elif name == "esp_smartconfig_get_rvd_data":
        # (g_SC_Select, NULL buffer, requested length, stored length at
        # g_config_data + 0xa41, OSI mode); the data is at + 0xaac.
        select, null, length, stored, osi = ((3, 0, 10, 20, 0), (3, 0, 20, 10, 0), (3, 0, 10, 10, 0),
                                             (3, 1, 10, 20, 0), (0, 0, 10, 20, 0), (1, 0, 10, 20, 1),
                                             (2, 0, 10, 20, 2), (3, 0, 5, 30, 1), (3, 0, 5, 30, 2),
                                             (3, 0, 0, 0, 0), (3, 0, 0xffffffff, 64, 0), (3, 0, 1, 0, 0))[idx_c]
        writes = [(arena + w49.LAYOUT["g_SC_Select"][1], pack("<I", select)), (bufs[4] + 0xa41, bytes([stored])),
                  (bufs[4] + 0xaac, bytes((0x30 + i) & 0xff for i in range(65)))]
        if osi == 1:
            writes.append((osi_ptr, pack("<I", 0)))
        elif osi == 2:
            writes.append((osi_tbl + 332, pack("<I", 0)))
        yield (0 if null else bufs[0], length), writes
    elif name == "sc_decode_data.part.0":
        # (block, group, direct_last, position of a cleared valid flag or
        # None); entries at g_config_data + 4 * (312 * block + index) + 40
        # for index group * 8 - 7 .. group * 8.
        block, group, direct, hole = ((0, 1, 0, None), (0, 1, 1, None), (1, 2, 0, None), (1, 2, 1, None),
                                      (0, 3, 0, 20), (0, 3, 1, 17), (0, 0, 0, None), (1, 1, 1, 8),
                                      (0, 2, 1, 9), (1, 3, 0, None), (0, 1, 0, 1), (1, 3, 1, None))[idx_c]
        table = bytearray()
        for index in range(32):
            value = (index * 0x2d + idx_c * 0x13 + 0x15) & 0xffff
            table += pack("<HBB", value, 0 if index == hole else 1 + (index & 3), 0x77)
        yield (block, group, bufs[0], direct), [(bufs[4] + 1248 * block + 40, bytes(table)), (bufs[0], bytes(16))]
    elif name == "sc_channel_timer_cb_local":
        # (g_channel_timer_init, g_SC_Select, psni_info[0],
        # sc_listen_next_channel() result, pETGuideGlob bytes 25 and 24,
        # pAKGuideGlob bytes 28 and 26, SnifGlob[1] current channel).
        sg = arena + w49.LAYOUT["SnifGlob"][1]
        for timer, select, sni, lnc, et25, et24, ak28, ak26, cur in _W49_CHANNEL_CB[idx_c::12]:
            yield raw_args, [
                (arena + w49.LAYOUT["g_channel_timer_init"][1], bytes([timer])),
                (arena + w49.LAYOUT["g_SC_Select"][1], pack("<I", select)),
                (arena + w49.LAYOUT["psni_info"][1], pack("<I", bufs[0])), (bufs[0], bytes([sni])),
                (w49.RET_MAP["sc_listen_next_channel"], pack("<I", lnc)),
                (arena + w49.LAYOUT["pETGuideGlob"][1], pack("<I", bufs[1])), (bufs[1] + 24, bytes([et24, et25])),
                (arena + w49.LAYOUT["pAKGuideGlob"][1], pack("<I", bufs[2])), (bufs[2] + 26, bytes([ak26, 0, ak28])),
                (sg + 1, bytes([cur])),
            ]
    elif name == "sc_PackCallback":
        # (SnifGlob[16] busy, g_SC_Select, SnifGlob[25] locked, SnifGlob word
        # 20 locked type, frame type, protected bit in frame word 4).
        sg = arena + w49.LAYOUT["SnifGlob"][1]
        for busy, select, locked, ltype, kind, prot in _W49_PACK_CB[idx_c::12]:
            frame = bufs[0]
            yield (frame, kind), [
                (sg + 16, bytes([busy])), (sg + 25, bytes([locked])), (sg + 20, pack("<I", ltype)),
                (arena + w49.LAYOUT["g_SC_Select"][1], pack("<I", select)),
                (frame + 4, pack("<I", (prot << 27) | 0x00110000)), (frame + 44, pack("<I", 0x5a5a5000 | (idx_c + 130))),
            ]
    else:
        yield raw_args, []
