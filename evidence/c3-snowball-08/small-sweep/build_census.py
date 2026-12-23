#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build small-sweep/census.json (2026-12-22): every one-way branch site of every `partial` ledger entry of
the small Wi-Fi archives (libmesh.a, libespnow.a, libwapi.a, libcore.a), classified with the 2026-12-22 rulings.
Same method and schema as libpp/sweep2 and libphy/sweep.

    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B build_census.py PC.json RC [HELD.json] > census.json

KEYS: the libmesh.a partial entries at main f3b588a7 without a strength_hold and not held (195; libespnow.a's three
partial entries all carry a strength_hold, libwapi.a and libcore.a have none). HELD.json (untracked; the
claims-audit held-name list) is checked only: no body here may be named in it.

Scope rules, in order:
- bodies with a strength_hold belong to other lanes (pool-screen restore, A-1222 fixes, mt_get_peer_info,
  mt_send_cb) and appear only as counts;
- bodies whose terminal disposition is outside the default domain (tools/c3_dispositions.py) are classed
  per site as domain-excluded, citing the disposition;
- every other one-way site of a body still partial is classed by the tables below or, failing that, as
  analysis debt by its regress class letter. A site in a table that is not one-way, or a table body that
  is not partial, fails the build, as does a receipt whose branch coverage differs from the ledger's."""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import c3_dispositions  # noqa: E402

sys.path.pop(0)
ARCHIVES = ("libmesh.a", "libespnow.a", "libwapi.a", "libcore.a")

REVIEW94 = "infeasible-review-94"
# this lane's reviews whose approved sites stay listed (with their proof class in the note)
REVIEWS = {REVIEW94: "approved (review 94)", "infeasible-review-97": "approved (review 97)"}
VOCAB = {
    "approved (review 94)": "one of this lane's proof sites, approved by infeasible-review-94 (REVIEW-94.md) and now in "
                            "tools/infeasible_sites.json; the note names the proof class",
    "approved (review 97)": "a mesh-cases addendum site (PROOF-mesh-cases.md), approved by infeasible-review-97 "
                            "(REVIEW-97.md) and now in tools/infeasible_sites.json; the note names the proof class",
    "guarded-args (review 78)": "entry NULL test of an argument every call site passes non-NULL under guardnn with "
                                "[P-abort-PMP] (reviews 70/78); PROOF-guarded-args.md, for independent review",
    "constant-args (review 84 class F)": "the tested register holds an argument every call site passes as a "
                                         "constant that fixes the outcome; PROOF-constant-args.md, for independent review",
    "log-slot class B (review 02 rule)": "NULL test of the OS adapter's _log_write slot loaded from g_osi_funcs_p; "
                                         "the approved class-B argument; PROOF-log-slot-B.md, for independent review",
    "constant-args (path lemma)": "the site is reached only under caller constants that all select the arm in-domain "
                                  "cases reach (pathconst.out); PROOF-constant-args.md, for independent review",
    "case debt": "the missing arm looks reachable in domain: a default-build call site passes a constant under which "
                 "pathconst.py's walk reaches it (an over-approximation: a candidate path, not a witness); an in-domain "
                 "case with that value would close it",
    "guarded-args (mesh-cases addendum)": "entry NULL test of an argument every call site passes non-NULL; the non-NULL "
                                          "arm's in-domain witness is a hand case (mesh-cases); PROOF-mesh-cases.md, "
                                          "for independent review",
    "constant-args (path lemma, mesh-cases addendum)": "every call site passes a constant under which pathconst.py "
                                                       "reaches only the arm a hand case witnesses in domain; "
                                                       "PROOF-mesh-cases.md, for independent review",
    "domain-excluded (ruling)": "the body's terminal disposition puts it outside the default domain",
    "analysis debt": "no route with an approved rule or a short lemma in this pass; the note says what is missing",
}

GUARD = ("guarded-args (review 78)",
         "every call site passes the tested argument non-NULL (guard-rows.txt, guardnn_pmp.py --callers over the 17 "
         "pinned archives; no REF/MID); the missing arm is the NULL arm and the non-NULL arm has an in-domain witness")
F = ("constant-args (review 84 class F)",
     "the site tests the unmodified argument (argtests.out); every call site passes a constant (callconst.out) that "
     "selects the arm in-domain cases reach (pathconst.out)")
LOGB = ("log-slot class B (review 02 rule)",
        "rd.py (review 05): every reaching definition is lw +332 of a g_osi_funcs_p load (logslot-rd.tsv)")
FP = ("constant-args (path lemma)",
      "every call site passes a constant (callconst.out); under each one pathconst.py reaches the site only on the "
      "in-domain arm or not at all")
FP0 = ("constant-args (path lemma)",
       "every call site passes a0 = 0 (callconst); under it pathconst.py never reaches the site, and no in-domain "
       "case does (broadconst.out)")


GUARD2 = ("guarded-args (mesh-cases addendum)",
          "every call site passes the tested argument non-NULL (guard-rows.txt); the missing arm is the NULL arm; the "
          "non-NULL arm is reached by an in-domain hand case (oracle/rv32/mesh_ret_cases, hand-cases.json)")
FP2 = ("constant-args (path lemma, mesh-cases addendum)",
       "every call site passes a constant (callconst.out); under each one pathconst.py reaches only the arm an in-domain "
       "hand case reaches (pathconst.out, hand-cases.json)")

CLASSES = {
    "esp_mesh_ap_list_update_invalid": {"0x12": GUARD},
    "esp_mesh_best_effort_tx": {"0x8e": GUARD, "0x122": GUARD2, "0x48": LOGB, "0x10e": LOGB},
    "esp_mesh_get_conflict_root_state": {"0x1d4": GUARD},
    "esp_mesh_process_bcast": {"0x6e": GUARD},
    "esp_mesh_process_mcast": {"0x66": GUARD},
    "esp_mesh_push_to_tcpip_queue": {"0x1c": GUARD, "0xc2": LOGB, "0xfe": LOGB, "0x15c": LOGB, "0x24a": LOGB,
                                     "0x2ca": LOGB},
    "ieee80211_init_mesh_assoc_ie": {"0xc": GUARD},
    "mesh_coding_ie_key": {"0x8": GUARD},
    "mesh_process_mgmt_root_switch": {"0x62": GUARD, "0xb8": GUARD},
    "mesh_process_mgmt_root_waive": {"0xb8": GUARD},
    "mesh_process_mgmt_routing_table": {"0x88": GUARD2, "0x264": GUARD2},
    "mesh_select_parent": {"0x16": GUARD, "0x68": GUARD, "0x16c": LOGB},
    "scan_result_print": {"0xe": GUARD, "0xd8": F, "0x196": F, "0xa2": LOGB, "0x1a0": FP0},
    "_mesh_check_window_close_expire": {"0x2": F},
    "esp_mesh_operation_rxseqno": {"0x2c": F},
    "mesh_nwk_check_conflict_roots": {"0x10a": F, "0x114": FP},
    "esp_mesh_delivery_toDS": {"0x6a": GUARD2},
    "esp_mesh_forward_packet": {"0x8e": GUARD2},
    "esp_mesh_recv_xon": {"0x68": GUARD2},
    "esp_mesh_send_mgmt": {"0x90": GUARD2},
    "esp_mesh_send_xon": {"0x90": GUARD2, "0xf0": FP2},
    "mesh_update_route_table": {"0xac": FP},
    "_mesh_roots_process_conflict_table": {"0x6a": FP},
    "esp_mesh_ap_list_find_invalid": {"0x78": FP},
    "esp_mesh_send_root_switch": {"0x7c": FP},
    "mesh_nwk_process_child_event": {"0x1a": FP},
    "mesh_tx_tid_stop": {"0x15e": FP},
}

# Case-debt sites closed by hand cases (mesh-cases, 2026-12-22): in-domain cases with a coherent per-body state in
# oracle/rv32/mesh_ret_cases/<body>.json (generic base, no searched pool), each naming the arm it was written for. The
# receipts of these bodies come from the regrade with the hand cases; their ledger branch coverage is left as it was
# (every one of them still depends on the searched pools: README "Hand cases"), so the receipt may count more.
CLOSED = {
    "_mesh_check_window_close_expire": {"0xc2": ["0x19c"]},
    "_mesh_reset_window_open_time": {"0x76": ["0x82"]},
    "candidate_monitor_timer_start": {"0x46": ["0x4a"], "0x4c": ["0x50"], "0x160": ["0x16a"]},
    "esp_mesh_ap_list_find": {"0x26": ["0x28", "0x38"]},
    "esp_mesh_send_xon": {"0x17a": ["0x17e", "0x286"]},
    "mesh_set_self_organized": {"0xf8": ["0xfc"]},
    "mesh_update_route_table": {"0xa2": ["0x352"], "0x1ea": ["0x1ee", "0x26e"]},
}
# The bodies with hand cases (CLOSED plus those whose hand cases only witness one arm of a site, GUARD2/FP2).
HAND = set(CLOSED) | {"esp_mesh_best_effort_tx", "esp_mesh_delivery_toDS", "esp_mesh_forward_packet", "esp_mesh_recv_xon",
                      "esp_mesh_send_mgmt", "mesh_process_mgmt_routing_table"}

LETTER = {
    "b": "the other arm was reached only by labelled (beyond-domain) cases; libmesh census fields get no twins "
         "(targets._w5x_stub_domain: writers set fields together), so an in-domain witness needs coherent-state "
         "cases, or the site needs a proof that the arm requires the labelled condition",
    "n": "no in-domain case executes the site: the block is reached only under conditions no case sets in domain",
    "u": "executed one way only by every case; not analysed site by site in this pass",
    "c": "NULL _log_write test not covered by rd.py class B",
}


def family(reason):
    """A short label-reason family, for counts (the reasons themselves are in the receipt)."""
    m = re.match(r"global (\S+?)\+", reason)
    if m:
        return "global " + m.group(1)
    if reason.startswith("arguments "):
        return "arguments no real call site passes"
    m = re.match(r"(\S+) returned ", reason)
    if m:
        return "callee result outside its set"
    if "image-load" in reason:
        return "image-load screen"
    return reason[:40]


def main():
    pc = json.load(open(sys.argv[1]))["bodies"]
    rcdir = Path(sys.argv[2])
    held = set(json.load(open(sys.argv[3]))) if len(sys.argv) > 3 else set()
    inf = json.load(open(ROOT / "tools/infeasible_sites.json"))["sites"]
    ledger = json.load(open(ROOT / "ledger/esp32c3.json"))
    entries = ledger["entries"]
    tab = c3_dispositions.load()
    not_default = c3_dispositions.not_default_keys(ledger)
    other, promoted, synced = collections.Counter(), [], []
    out, counts, bodies_by, missing = {}, collections.Counter(), collections.Counter(), []
    fam = collections.Counter()
    partial = sorted(k for k, e in entries.items()
                     if e.get("archive") in ARCHIVES and e.get("evidence_strength") == "partial")
    for k in partial:
        if k in held:
            missing.append(f"{k}: held name in scope")
        if entries[k].get("strength_hold"):
            other[entries[k]["archive"]] += 1
    for body in sorted(pc):
        e = entries[body]
        if e.get("archive") not in ARCHIVES:
            missing.append(f"{body}: not a small-archive entry")
            continue
        if e.get("evidence_strength") != "partial":
            synced.append(body)
            continue
        rc = json.load(open(rcdir / f"{body}.json"))
        edges = rc["conditional_branch_edges"]
        bd = rc.get("beyond_domain_sites") or {}
        approved = {hex(int(r["site"], 16)): r for r in inf.get(body, []) if r.get("archive") == e["archive"]}
        table = CLASSES.get(body, {})
        rows = {}
        for site, letter in sorted(pc[body]["sites"].items(), key=lambda kv: int(kv[0], 16)):
            h = hex(int(site, 16))
            rev = next((v for k, v in REVIEWS.items() if h in approved and k in approved[h].get("reviewer", "")), None)
            if h in approved and rev is None:
                continue
            reached = edges.get(site, edges.get(h, []))
            if h in approved:
                c = {"class": rev,
                     "note": (table[h][0] + ": " + table[h][1]) if h in table else "tools/infeasible_sites.json"}
            elif body in not_default:
                c = {"class": "domain-excluded (ruling)",
                     "note": f"terminal {c3_dispositions.terminal(body, e, tab)} disposition "
                             "(evidence/c3-snowball-08/dispositions.json); README 'Not in the default domain' column"}
            elif h in table:
                c = {"class": table[h][0], "note": table[h][1]}
            else:
                c = {"class": "analysis debt", "note": LETTER[letter]}
            row = dict(regress_class=letter, outcomes_reached=reached, **c)
            if h in bd:
                row["beyond_domain_outcomes"] = bd[h]["outcomes"]
                row["label_families"] = sorted({family(r) for r in bd[h]["reasons"]})
                for f in row["label_families"]:
                    fam[f] += 1
            rows[h] = row
            counts[c["class"]] += 1
        closed = CLOSED.get(body, {})
        for h, arms in closed.items():
            if h in rows or h in table or not set(arms) <= set(edges.get(h, [])) or len(edges.get(h, [])) != 2 or h in bd:
                missing.append(f"{body} {h}: closed site is not two-way in domain")
        for h in table:
            if h not in rows:
                missing.append(f"{body} {h}: table site is not an unapproved one-way site")
        col = "not in the default domain" if body in not_default else "in-domain caller"
        if not rows:
            # every one-way site two-way in domain or approved: partial only through verify.py's stale
            # exemption sites, and the counted arms rest on the searched pools (README)
            promoted.append(body)
            continue
        bodies_by[col] += 1
        both = sum(1 for k, v in edges.items() if len(v) == 2 and k not in bd)
        led = e.get("branch_coverage")
        if body in HAND:
            if both < int(led.split("/")[0]) or str(len(edges)) != led.split("/")[1]:
                missing.append(f"{body}: receipt {both}/{len(edges)} below ledger {led}")
        elif f"{both}/{len(edges)}" != led:
            missing.append(f"{body}: receipt {both}/{len(edges)} != ledger {led}")
        out[body] = dict(readme_column=col, branch_coverage=led,
                         classes=sorted({r["class"] for r in rows.values()}), sites=rows)
        if body in HAND:
            out[body]["regraded_branch_coverage"] = f"{both}/{len(edges)}"
            if closed:
                out[body]["closed_by_hand_cases"] = {h: dict(arms=a, cases=f"oracle/rv32/mesh_ret_cases/{body}.json")
                                                     for h, a in sorted(closed.items(), key=lambda kv: int(kv[0], 16))}
    for b in HAND:
        if b not in out:
            missing.append(f"{b}: hand-case body not partial in scope")
    for b in CLASSES:
        if b not in out and b not in synced:
            missing.append(f"{b}: table body not partial in scope")
    if missing:
        raise SystemExit("unclassified or inconsistent: " + ", ".join(missing))
    per_body = collections.Counter()
    for b, r in out.items():
        for c in r["classes"]:
            per_body[c] += 1
    doc = dict(schema="c3-strength-census/1", archives=list(ARCHIVES),
               archive_sha256={"libmesh.a": entries[next(iter(out))]["archive_sha256"]},
               lane="claude/small-sweep", date="2026-12-22",
               scope=("every unapproved one-way site of the 195 graded libmesh.a partial entries (165 have one); "
                      "strength_hold bodies (other lanes, and this lane's pool holds) as counts; "
                      "libespnow.a's 3 partial entries all carry a strength_hold; libwapi.a and libcore.a have none"),
               graded_at=("eca53889 (tools/regress.py --keys --case-edges on a build host; 195/195 accepted; the edges "
                          "equal those at f3b588a7 except the two review-94 F2 bodies); the 13 bodies with hand cases "
                          "(CLOSED, hand_cases) regraded at 49a53809 with the searched pools (13/13 accepted)"),
               promoted_by_ledger_sync=sorted(synced),
               no_unapproved_site=dict(
                   note=("every one-way site is two-way through in-domain cases or approved, but the body grades "
                         "partial: verify.py's assert_hangs still lists sites the review-49 regrade made two-way, and "
                         "without the searched mesh pools every one of these bodies loses counted arms (two-tree "
                         "regress, README). Not promoted: the 2026-12-19 pool ruling (restore after pool pinning "
                         "plus the libmesh domain screen) applies to them as to the 181 held bodies."),
                   bodies=sorted(promoted)),
               hand_cases=dict(
                   note=("in-domain hand cases with a coherent per-body state (oracle/rv32/mesh_ret_cases/<body>.json, "
                         "generic base, no searched pool) for the 19 case-debt sites of the small-sweep census (13 bodies). "
                         "closed: sites now two-way in domain (closed_by_hand_cases per body); witnessed: one-way sites whose "
                         "in-domain arm now has a witness, the other arm excluded by the classes above (PROOF-mesh-cases.md, "
                         "approved by review 97). Ledger: branch coverage raised only where the body grades the same without the "
                         "searched pools (esp_mesh_ap_list_find 4/11 -> 5/11); the others depend on the pools (README)."),
                   closed=sum(len(v) for v in CLOSED.values()),
                   witnessed=sum(1 for b in out.values() for r in b["sites"].values()
                                 if r["class"] == "approved (review 97)")),
               pool_notes={"_mesh_check_window_close_expire": (
                   "0x70 and 0x7c are two-way with the searched pools only through their 0x166 arm, which needs "
                   "_esp_timer_get_time to read earlier than the stored (earlier) reading; the clock is monotonic, so "
                   "those pool cases are out of domain and the arms do not count (coordinator ruling 2026-12-22, "
                   "mesh-cases); the body stays under the pool hold (strength_hold)")},
               clock_notes={"esp_mesh_ie_monitor": (
                   "oracle/rv32/mesh_ret_cases/esp_mesh_ie_monitor.json (tools/mesh_ret_search.py, not a hand case) scripts "
                   "_esp_timer_get_time as 2^32 + 4096 us, then 4096 us: the clock runs backwards after the first read, "
                   "so by the 2026-12-22 clock ruling nothing it reaches after its second read counts (review 97). Its "
                   "credited arm 0xbc->0xc2 is decided on the first read and stands. Check (mesh-cases regrade at the "
                   "review-97 commit, with the pools): the case reaches only 0x34->0x98, 0xb8->0xbc and 0xbc->0xc2 and "
                   "records no branch outcome after that; without the case the body fails (0xbc one-way), with it 3/6 as in "
                   "the ledger, so no counted arm rests on the backwards read")},
               strength_hold_counts=dict(sorted(other.items())),
               bodies_by_readme_column=dict(sorted(bodies_by.items())),
               classes=VOCAB, counts=dict(sorted(counts.items())), bodies_with_class=dict(sorted(per_body.items())),
               total=sum(counts.values()), label_family_counts=dict(fam.most_common()),
               bodies=out)
    json.dump(doc, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
