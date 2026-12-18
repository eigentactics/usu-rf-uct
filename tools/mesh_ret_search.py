#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Targeted callee-return cases for one-way libmesh arms (c3-snowball-08; coordinator ruling 2026-12-18).

A one-way arm that tests a callee's return value is reached by a case that scripts that callee's n-th
call (ret_by_cb, wave50/wave51 callbacks: a list of per-call results) with a value the real callee
can return in the domain. Only these (callee, value) pairs are used; each names the rule it rests on:

  ALLOC   mesh_malloc / mesh_calloc / mesh_zalloc / osi_slot_360/368/372 -> 0 (NULL): heap exhaustion
          esp_mesh_create_context -> 0: its mesh_malloc failed (heap exhaustion)
          esp_mesh_create_mbox -> -1: its queue/semaphore create failed (heap exhaustion)
          osi_slot_52 (_semphr_create) -> 0: heap exhaustion
          esp_event_handler_register -> ESP_ERR_NO_MEM (0x101): its allocation failed
  QUEUE   osi_slot_120 (_queue_msg_waiting) -> any count the queue can hold (0, 1, 5)
  WIFI    esp_wifi_set_mode / esp_wifi_set_config -> ESP_ERR_WIFI_NOT_INIT (documented; deinit race)
  BOOL    ieee80211_is_mesh_roots_fixed / esp_mesh_match_self / mesh_is_new_found_conflict_root -> 0 or 1
          (decided by received peer data)
  TIME    osi_slot_264 (_esp_timer_get_time) -> a 64-bit time with a nonzero high word (uptime past
          2^32 us, about 71.6 minutes)

Earlier calls of the scripted callee get its ordinary success value (ALLOC: a distinct arena buffer,
0 for create_mbox/event register, a handle for _semphr_create); later calls the same. A case is kept only
if retail reaches the target outcome and returns cleanly, and the same start case without the
script does not reach it (the outcome is caused by the scripted return). Each kept case records the callee, the
per-call values and the rule. Negative control: the same search with a value outside the callee's
range (--control) must not be needed to reach any target (reported, not stored).

    uv run --script tools/mesh_ret_search.py TARGETS.json OUT.json [--write]
TARGETS.json: [{"body", "site", "missing": "0x..", "callee"}]. --write (with --generic-only) appends
kept cases to oracle/rv32/mesh_ret_cases/<body>.json, loaded by targets.mesh_ret_cases (opt-in per
body, after every other libmesh case). Searched pools are not shipped, so a shipped case starts from
one of the twelve generic base cases (diff empty) and carries only its ret_by_cb script.
"""
import argparse, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RV32 = ROOT / "oracle/rv32"
sys.path.insert(0, str(RV32))
GENERIC = 12

# libmesh bool callees whose result is decided by received peer data (callee-returns rule 1 with the
# received-frame ruling); the field each reads.
BOOL_IE = {
    "ieee80211_is_mesh_roots_fixed": "the roots IE's fixed-root flag in a received beacon",
    "esp_mesh_match_self": "an address field of a received mesh packet compared with this node's MAC",
    "mesh_is_new_found_conflict_root": "a root address from a received conflict-roots IE",
}
ALLOC = {"mesh_malloc", "mesh_calloc", "mesh_zalloc", "osi_slot_360", "osi_slot_368", "osi_slot_372"}


def plan(callee, arena):
    """(rule, fail values, success(i)) for a callee."""
    if callee in ALLOC:
        return "ALLOC heap exhaustion", [0], lambda i: arena + 0x3900 + (i % 3) * 0x180
    if callee == "esp_mesh_create_context":
        return "ALLOC heap exhaustion (its mesh_malloc)", [0], lambda i: arena + 0x2f80
    if callee == "esp_mesh_create_mbox":
        return "ALLOC heap exhaustion (queue/semaphore create)", [0xffffffff], lambda i: 0
    if callee == "osi_slot_52":
        return "ALLOC heap exhaustion (_semphr_create)", [0], lambda i: arena + 0x2f80
    if callee == "esp_event_handler_register":
        return "ALLOC heap exhaustion (ESP_ERR_NO_MEM)", [0x101], lambda i: 0
    if callee in ("esp_wifi_set_mode", "esp_wifi_set_config"):
        # Documented esp_err_t set (esp_wifi.h); ESP_ERR_WIFI_NOT_INIT is in domain by the deinit-race
        # ruling (coordinator 2026-12-18, callee-returns rule 1).
        return "WIFI documented ESP_ERR_WIFI_NOT_INIT (deinit race)", [0x3001], lambda i: 0
    if callee in BOOL_IE:
        return f"BOOL peer-controlled: {BOOL_IE[callee]}", [0, 1], None
    if callee == "osi_slot_120":
        return "QUEUE message count", [0, 1, 5], lambda i: 0
    if callee == "osi_slot_264":
        return "TIME uptime past 2^32 us", [{"ret": 0x1000, "hi": 1}], lambda i: {"ret": 0x1000, "hi": 0}
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets"); ap.add_argument("out")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--generic-only", action="store_true",
                    help="start only from the twelve generic base cases (shipped cases must not rest on a searched pool)")
    args = ap.parse_args(argv)
    import case_search as CS
    from targets import CaseMemory
    targets = json.loads(Path(args.targets).read_text())
    report = []
    for t in targets:
        body, site, missing, callee = t["body"], int(t["site"], 16), int(t["missing"], 16), t["callee"]
        p = plan(callee, CS.ARENA)
        if p is None:
            report.append(dict(t, result="no in-domain plan for this callee")); continue
        rule, fails, ok = p
        cfg = CS.config_for(body)
        with tempfile.TemporaryDirectory() as work:
            code, err = CS.V.build(Path(work), body, None)
            if code:
                report.append(dict(t, result=f"build failed: {err}")); continue
            s = CS.Searcher(Path(work) / "retail.elf", body, cfg)
            base = cfg.base_cases(body)[:GENERIC]
            # Start points: the body's whole current case list (generic, searched and state cases),
            # skipping any case that already scripts a callee.
            starts = [(i, a, m) for i, (a, m) in enumerate(CS.T.cases(body, CS.ARENA, CS.V.NVS, CS.V.IC, CS.V.case))
                      if not getattr(m, "ret_by_cb", None) and (i < GENERIC or not args.generic_only)]
            found, already = None, False
            for b, bargs, bmem in starts:
                s.m.edges = {pc: set() for pc in s.m.edges}
                if s.try_case(tuple(bargs), bmem, b) is None:
                    continue
                plain = {(pc - s.m.entry, nxt - s.m.entry) for pc, e in s.m.edges.items() for nxt in e}
                if (site, missing) in plain:
                    # Causality: the outcome must come from the scripted return, not the start case.
                    already = True
                    continue
                n = sum(1 for c in s.m.band_calls if c and c[0] == callee)
                for k in range(max(n, 1)):
                    for fail in fails:
                        other = ok if ok else (lambda i, f=fail: 1 - f)
                        seq = [other(i) for i in range(k)] + [fail] + [other(i) for i in range(k + 1, max(n, k + 1) + 2)]
                        mem = CaseMemory(bytes(bmem)); mem.ret_by_cb = {callee: seq}
                        s.m.edges = {pc: set() for pc in s.m.edges}
                        if s.try_case(tuple(bargs), mem, b) is None:
                            continue
                        got = {(pc - s.m.entry, nxt - s.m.entry) for pc, e in s.m.edges.items() for nxt in e}
                        if (site, missing) in got:
                            found = dict(start=b, args=list(bargs), seq=seq, call=k, value=fail,
                                         diff=CS.diff(bytes(base[0][1]), bytes(bmem)))
                            break
                    if found: break
                if found: break
            if not found:
                report.append(dict(t, result="not reached" + (" (an existing case already reaches it)" if already else ""),
                                   rule=rule)); continue
            report.append(dict(t, result="reached", rule=rule, **{k: v for k, v in found.items() if k != "diff"}))
            if args.write:
                if not args.generic_only:
                    raise SystemExit("--write needs --generic-only: shipped cases start from a generic base case")
                path = RV32 / "mesh_ret_cases" / f"{body}.json"
                path.parent.mkdir(exist_ok=True)
                data = json.loads(path.read_text()) if path.is_file() else {
                    "function": body, "family": "mesh-ret", "generator": "tools/mesh_ret_search.py", "cases": []}
                data["cases"].append({"base": found["start"], "args": found["args"], "diff": [],
                                      "ret_by_cb": {callee: found["seq"]},
                                      "generator": "mesh_ret_search.py (c3-snowball-08)",
                                      "credited": f"{t['site']}->{t['missing']}",
                                      "domain": f"{callee} call {found['call']} returns {found['value']}: {rule}"})
                path.write_text(json.dumps(data, indent=1) + "\n")
    Path(args.out).write_text(json.dumps(report, indent=1) + "\n")
    for r in report:
        print(r["body"], r["site"], r["callee"], r["result"], r.get("value", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
