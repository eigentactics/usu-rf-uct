# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared sch_prog ring states for r_sch_prog_{rx_isr,tx_isr,end_isr_handler} (sch_prog.o).

Not a body module (leading underscore): r_sch_prog_rx_isr.py, r_sch_prog_tx_isr.py and
r_sch_prog_end_isr_handler.py use it for the wave56 (libbtdm_app.a) cases, and
`python3 _sch_prog.py` writes the same states as searched cases for the libbtdm_app_flash.a
copies (btdm_flash_cases/<name>.json), which verify_btdm_flash.py appends after the ten
generic cases.

verifier-audit-02 section-btlld (P1): every earlier case left sch_prog_env zeroed (wave56
zero_41) or filled with one repeated word (flash generic cases), and read index 0, so a
callback loaded from slot 0 instead of the current entry was invisible.

The ring as r_sch_prog_push (sch_prog.o) fills it: 16 entries of 16 bytes, env[256] the
read index, env[257] the write index, env[258] the count. Each push writes entry[w]
(+0xf4..+0x114): +0 the event's callback parameter (params+4), +4 its frame callback
(params+0), +8 params+16 (the CS index), +12 = 1 (valid). The pushing LLD event-start
handlers pass their frame callback from r_ip_funcs_ro, e.g. lld_scan.o
r_lld_scan_evt_start_cbk +0x18a..+0x19c (`lw a5,1008(a4)`: ip_funcs.o 0x3f0 =
r_lld_scan_frm_cbk) and lld_con.o +0x448..+0x454 (`lw a5,856(a4)`: ip_funcs.o 0x358 =
r_lld_con_frm_cbk); +4 of their params is the event's environment pointer, +16 the CS
index byte (`lbu a5,64(s0)`). r_sch_prog_end_isr_handler pops an entry by clearing only
its valid byte (+0xb0), so earlier entries keep their old callback words: a stale entry
with another event's callback is the ordinary state once the ring has turned.
The exchange-table (ET) halfword of entry i at EM + 16 i holds the entry's status in bits
3..5 (r_sch_prog_init +0x56..+0x60 writes 3; rx/tx_isr require bit 4 or 5 set, i.e.
status 2..7; end_isr calls the callback for status 3..5, with a2 = (status == 4)).

Domain: up to 3 pending entries (the push asserts at 14), read index 0, 1, 5 or 15
(wrap), the two frame callbacks above, CS indexes 0..3, statuses 2 (programmed, rx/tx) and
3, 4, 5 (ended, end_isr), one entry still at status 2 and a last entry for end_isr."""
from struct import pack

SCAN_PARAM, CON_PARAM = 0x425840, 0x4258c0   # event environments (callback parameters)


def ring(rd, entries, stale=()):
    """sch_prog_env bytes: entries = [(index, callback, param, cs)], stale likewise (popped)."""
    env = bytearray(260)
    for idx, cb, param, cs in stale:
        env[16 * idx:16 * idx + 12] = pack("<III", param, cb, cs)
    for idx, cb, param, cs in entries:
        env[16 * idx:16 * idx + 16] = pack("<IIII", param, cb, cs, 1)
    env[256] = rd
    env[257] = (rd + len(entries)) & 15
    env[258] = len(entries)
    return bytes(env)


def et(statuses):
    """ET halfwords at EM + 16 i: {index: status}."""
    out = []
    for idx, status in statuses.items():
        out.append((16 * idx, pack("<H", (status & 7) << 3)))
    return out


def states(scan_cb, con_cb, end):
    """(sch_prog_env bytes, [(EM offset, halfword bytes)]) per case."""
    s = lambda i, p=SCAN_PARAM, c=0: (i, scan_cb, p, c)
    k = lambda i, p=CON_PARAM, c=2: (i, con_cb, p, c)
    done = (4, 3, 5) if end else (2, 2, 2)
    return [
        # read index 1: entry 0 popped earlier (stale scan callback), con then scan pending
        (ring(1, [k(1), s(2)], stale=[s(0)]), et({0: 3, 1: done[0], 2: 2})),
        # read index 1, the other way round
        (ring(1, [s(1, c=1), k(2, c=3)], stale=[k(0)]), et({0: 3, 1: done[1], 2: 2})),
        # read index 5, three pending; entries 0..4 popped
        (ring(5, [k(5, c=3), s(6), k(7)], stale=[s(0), k(1), s(2), k(3), s(4)]),
         et({0: 3, 5: done[2], 6: 2, 7: 2})),
        # wrap: entries 15 and 0 pending
        (ring(15, [s(15, c=1), k(0)], stale=[k(14)]), et({15: done[0], 0: 2, 14: 3})),
        # read index 0 (callback in slot 0 is the current one)
        (ring(0, [k(0), s(1)]), et({0: done[1], 1: 2})),
    ] + ([
        # end_isr: the current entry has not ended yet (status 2): no callback, no pop
        (ring(1, [s(1), k(2)], stale=[k(0)]), et({0: 3, 1: 2, 2: 2})),
        # end_isr: the last pending entry ends (count 1 -> 0)
        (ring(3, [k(3, c=1)], stale=[s(0), k(1), s(2)]), et({0: 3, 1: 3, 2: 3, 3: 5})),
    ] if end else [])


def wave56_cases(base, end):
    import wave56_callbacks as w56
    from btdm_app_fixtures import case_memory
    env_addr = 0x400000 + w56.LAYOUT["sch_prog_env"][1]   # 0x413000
    em = 0x3fcb0000                                      # plf_slot_188's default EM base
    args, mem = base[0]
    for env, halfwords in states(w56.ADDR_MAP["r_lld_scan_frm_cbk"], w56.ADDR_MAP["r_lld_con_frm_cbk"], end):
        overlay = [(env_addr, env)] + [(em + off, hw) for off, hw in halfwords]
        yield args, case_memory(bytes(mem), overlay)


FLASH_BASE = 5          # verify_btdm_flash GENERIC[5]: void args, 0x410000.. zeroed
FLASH_ENV = 0x41efd0    # sch_prog_env in the flash retail and candidate images
FLASH_EM = 0x3fcb0000   # returned by r_plf_funcs_p[47] (r_emi_get_mem_addr_by_offset stub)


def flash_json(name, end):
    import wave59_callbacks as w59
    cases = []
    for env, halfwords in states(w59.ADDR_MAP["r_lld_scan_frm_cbk"], w59.ADDR_MAP["r_lld_con_frm_cbk"], end):
        cases.append({"base": FLASH_BASE, "args": [], "seed": 0,
                      "abs": [[FLASH_ENV, env.hex()]] + [[FLASH_EM + off, hw.hex()] for off, hw in halfwords],
                      "ret_by_cb": {"r_emi_get_mem_addr_by_offset": FLASH_EM}})
    return {"function": name, "generator": "btdm_app_fixtures/_sch_prog.py",
            "ledger_key": f"btdm_flash::{name}",
            "domain": "evidence/verifier-audit-02/section-btlld.md",
            "cases": cases}


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    here = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(here))
    for name, end in (("r_sch_prog_rx_isr", False), ("r_sch_prog_tx_isr", False),
                      ("r_sch_prog_end_isr_handler", True)):
        (here / "btdm_flash_cases" / f"{name}.json").write_text(json.dumps(flash_json(name, end), indent=1) + "\n")
