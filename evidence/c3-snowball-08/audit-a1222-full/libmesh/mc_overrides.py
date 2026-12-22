#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Audit A-1222-full (fork M-C): the oracle/rv32/domain_overrides.json entries for
mesh_nwk_process_nvs_settings and mesh_nwk_process_ie_change, derived from the case stream so they can be
regenerated after a pool or screen change. See README.md in this directory for the rules.

    uv run --script mc_overrides.py REPO            # print the entries (JSON)
    uv run --script mc_overrides.py REPO --write    # merge them into REPO/oracle/rv32/domain_overrides.json
    uv run --script mc_overrides.py REPO --check    # exit 1 unless the table already holds exactly these entries

Needs the generated libmesh pools (oracle/rv32/mesh_cases)."""
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO / "oracle/rv32"))
sys.path.insert(0, str(REPO / "tools/leaf-campaign"))
from cases import case, IC, NVS  # noqa: E402
import targets as T  # noqa: E402
import wave51_callbacks as W  # noqa: E402

A = 0x400000
G = {k: A + v[1] for k, v in W.LAYOUT.items()}
RET = W.RET_MAP
LOG, MAXC, VOTE = G["g_log_level"], G["g_mesh_ext_cfg"] + 189, G["g_mesh_cfg_vote_percent"]
BACKOFF = G["s_history_root_backoff"]
SELF_ORG, TOPO, ROOT = G["g_mesh_self_organized"], G["g_mesh_topology"], G["g_mesh_is_root"]
VOTE_09 = 0x3F666666  # 0.9f, the linked initial value of g_mesh_cfg_vote_percent
ROUTER = A + 0x2E00   # a pointer into case memory for mesh_select_router's record (the pools' own choice)

WHY_LOG = "g_log_level in 0..7 (esp_wifi_internal_set_log_level's bltu 7)"
WHY_MAXC = "max_connection 1..10 (esp_mesh_set_ap_connections); nonzero, so the vote ratio is a real division"
WHY_VOTE = "vote percentage 0.9, g_mesh_cfg_vote_percent's linked initial value (esp_mesh_set_vote_percentage admits (0, 1])"
WHY_ROUTER = "mesh_select_router returns a record pointer (or NULL); the twin points it into case memory"


def u(mem, addr, n=4):
    return int.from_bytes(bytes(mem[addr - A:addr - A + n]), "little")


def nvs_settings(i, args, mem):
    """Entries for mesh_nwk_process_nvs_settings (index -> entry without sha256)."""
    votes, log, maxc = u(mem, RET["esp_mesh_compute_my_votes"]) & 0xFFFF, u(mem, LOG), u(mem, MAXC, 1)
    if args[0] & 0xFFFFFFFF == 0:
        return {"reason": "a0 NULL: approved infeasible site 0x14 (review 08): the only caller, esp_mesh_parent_select, "
                          "tests a0 non-NULL (bnez) before the call"}
    if args[1] & 0xFFFFFFFF == 0:
        return {"reason": "a1 NULL: approved infeasible site 0x1a (review 08)"}
    a0, a1 = args[0] & 0xFFFFFFFF, args[1] & 0xFFFFFFFF
    flags = [(a0 + 2, u(mem, a0 + 2, 1)), (a0 + 3, u(mem, a0 + 3, 1)), (a1 + 1, u(mem, a1 + 1, 1))]
    clamp = [[at, 1, 1] for at, v in flags if v > 1]  # caller flag bytes: snez / bool / a flag byte, so 1
    if u(mem, BACKOFF, 1) > 10:
        return {"label": False, "reason": "in-domain twin: s_history_root_backoff at a value shown reachable",
                "twins": [{"set": [[BACKOFF, 1, 1]] + clamp, "why": "s_history_root_backoff 1: one pass of +0x4a..+0x66 increments the .bss 0 "
                                                              "(review 74 C5: 10 needs a ten-increment path avoiding esp_mesh_parent_select's reset, not shown)"}]}
    good = [[LOG, 4, 3], [MAXC, 1, 1], [VOTE, 4, VOTE_09], [RET["mesh_select_router"], 4, ROUTER]] + clamp
    why = "; ".join((WHY_LOG, WHY_MAXC, WHY_VOTE, WHY_ROUTER))
    if u(mem, A + 0x840) == 0:
        return None  # NULL adapter in a non-public body: labelled by the A-1222 screen, never twinned
    if log > 7 and votes:
        return {"label": False, "reason": "in-domain twins of a case the g_log_level screen labels",
                "twins": [{"set": good, "why": why + ": ratio 1/1 >= 0.9, log 3"},
                          {"set": [[LOG, 4, 1]] + good[1:], "why": why + ": ratio 1/1 >= 0.9, log 1"},
                          {"set": [good[0], [MAXC, 1, 10]] + good[2:], "why": why + ": ratio 1/10 < 0.9, log 3"}]}
    if log > 7 and not votes:
        return {"label": False, "reason": "in-domain twin of a case the g_log_level screen labels (no votes)",
                "twins": [{"set": good, "why": why}]}
    if i in DIV_ZERO_CASES and maxc == 0 and votes:
        return {"reason": "max_connection 0 at the vote-ratio division (+0x146): the fixture's __divsf3 model returns "
                          "0.0 for x/0 where libgcc returns +inf, so the +0x160 outcome is not retail's",
                "twins": [{"set": [[MAXC, 1, 10], [VOTE, 4, VOTE_09]] + clamp,
                           "why": WHY_MAXC + "; " + WHY_VOTE + ": ratio 1/10 < 0.9"}]}
    if clamp:
        return {"label": False, "reason": "in-domain twin: the caller's flag bytes at 1",
                "twins": [{"set": clamp, "why": WHY_FLAGS}]}
    return None


WHY_FLAGS = ("caller flag bytes at 1: a0+2 is snez of the nwk message word (mesh_nwk_task_main +0xcd8), a0+3 "
             "g_is_root_fixed or a mask bit (+0x80, +0x13ae; +0x334e/+0x338a store s6, not traced), a1+1 "
             "esp_mesh_scan_done's flag byte (+0x5c0, tested with beqz; set not traced)")


# Searched cases whose retail run passes mesh_select_router's check (+0x128 -> +0x12c, a1222-fix case-edges) and so
# divides by max_connection at +0x146; the digest pins each one.
DIV_ZERO_CASES = {19, 28}


IE_MASKS = (0x34, 0x0B)  # esp_mesh_monitor_parent_ie's two posts; 64 alone from _mesh_set_flag_roots_found
IE_W = {a | b | c for a in (0, 4) for b in (0, 16) for c in (0, 32)} | {a | b | c for a in (0, 1) for b in (0, 2) for c in (0, 8)} | {64}
IE_W.discard(0)


def ie_change(i, args, mem):
    """Entries for mesh_nwk_process_ie_change: twins of cases whose MIE_CHANGE payload fields (mask, byte 19) no
    sender produces, with the mask split into what each sender can post. The case itself is labelled by the
    w5x_msg_fields.json condition; the twin also takes in-set values for the screened globals."""
    p = args[0] & 0xFFFFFFFF
    if not (A <= p < A + len(mem)):
        return None
    mask, flag = u(mem, p), u(mem, p + 19, 1)
    if mask in IE_W and flag <= 1 and (mask != 64 or flag == 0):
        return None
    if u(mem, A + 0x840) == 0:
        return None  # a NULL adapter in a non-public body: labelled, never twinned (A-1222 screen)
    masks = [mask & m for m in IE_MASKS if mask & m] + ([64] if mask & 64 else [])
    if not masks:
        masks = [64]
    fix = []
    if u(mem, LOG) > 7:
        fix.append([LOG, 4, 3])
    if u(mem, SELF_ORG, 1) > 1:
        fix.append([SELF_ORG, 1, 1])
    if u(mem, TOPO) > 1:
        fix.append([TOPO, 4, 1])
    if u(mem, ROOT, 1) > 1:
        fix.append([ROOT, 1, 1])
    twins = []
    why = ("(PROOF-mesh_nwk_process_ie_change-senders.md); globals in their screened sets "
           "(g_mesh_self_organized and g_mesh_is_root are C bools, g_mesh_topology 0/1, log 0..7)")
    for m in dict.fromkeys(masks):
        f = 0 if m == 64 else min(flag, 1)
        twins.append({"set": [[p, 4, m], [p + 19, 1, f]] + fix,
                      "why": f"MIE_CHANGE mask {m:#x} and byte 19 = {f}, as a sender posts them " + why})
        cur = u(mem, G["g_mesh_ie"] + 57, 1)
        if m & 2 and u(mem, p + 18, 1) == cur:
            # bit 1 (value 2) is posted when the parent's IE byte 57 differs from the stored one, and the
            # payload carries the new byte at +18: a twin where it differs from g_mesh_ie+57 (+0xc0)
            twins.append({"set": [[p, 4, m], [p + 19, 1, f], [p + 18, 1, cur ^ 1]] + fix,
                          "why": f"MIE_CHANGE mask {m:#x}, byte 19 = {f}, byte 18 (the parent IE's byte, any value) "
                                 "differing from g_mesh_ie+57 " + why})
    return {"label": False, "reason": "in-domain twins of a case whose MIE_CHANGE payload no sender produces",
            "twins": twins}


BODIES = {"mesh_nwk_process_nvs_settings": nvs_settings, "mesh_nwk_process_ie_change": ie_change}


def entries():
    out = {}
    for name, rule in BODIES.items():
        rows = {}
        for i, (args, mem) in enumerate(T._cases_unlabelled(name, A, NVS, IC, case)):
            if getattr(mem, "domain_twin", False):
                continue  # only original cases: twin indices move when a screen changes
            e = rule(i, args, mem)
            if e:
                rows[str(i)] = dict({"sha256": T.case_digest(args, mem)}, **e)
        out[name] = rows
    return out


def main():
    new = entries()
    path = REPO / "oracle/rv32/domain_overrides.json"
    table = json.loads(path.read_text())
    if "--check" in sys.argv:
        bad = [n for n in new if table.get(n, {}) != new[n]]
        print("ok" if not bad else f"differs: {bad}")
        sys.exit(1 if bad else 0)
    if "--write" in sys.argv:
        table.update(new)
        path.write_text(json.dumps(table, indent=1) + "\n")
    print(json.dumps(new, indent=1))


if __name__ == "__main__":
    main()
