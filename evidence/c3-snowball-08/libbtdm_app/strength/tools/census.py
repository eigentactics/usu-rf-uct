#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""bt-strength census: classify every verify.py exemption site of the libbtdm_app partial bodies.

usage: census.py FACTS_JSON HELD_JSON DESK1_JSON SLOTS_JSON OUT_JSON

FACTS_JSON is facts.py's output (local, untracked: it holds instruction text). This script writes
no instruction text: each site gets its class, the arm(s) the regrade never took, and a short
description of what the tested value comes from. Held bodies are excluded upstream (the keys
file); a held name that appears as a caller is written "(held)".
"""
import collections
import json
import re
import sys
from pathlib import Path

facts = json.loads(Path(sys.argv[1]).read_text())
held = json.loads(Path(sys.argv[2]).read_text())
desk = json.loads(Path(sys.argv[3]).read_text())["bodies"]
slots = json.loads(Path(sys.argv[4]).read_text())


def is_held(node):
    member, _, name = node.rpartition(":")
    member = member.split(":")[-1]
    return (member in held["members"] or name in held["bodies"] or any(s in name for s in held["substrings"]))


SLOT = re.compile(r"ret\(\*lw (-?\d+)\(lw 0\((?:&|[^)]*\)?\[)?(r_\w+_funcs_p)")
GLOBAL = re.compile(r"&([A-Za-z_][\w.]*)|\[([A-Za-z_][\w.]*)\]")


def describe(prov):
    out = []
    for reg, p in prov.items():
        if "g_bt_plf_log_level" in p:
            out.append("global g_bt_plf_log_level")
        elif p.startswith("ret("):
            m = SLOT.search(p)
            if m:
                out.append(f"callee return ({m.group(2)} slot +{m.group(1)}: {slots.get(f'{m.group(2)}+{m.group(1)}', '?')})")
            else:
                m = re.match(r"ret\((\w+)\)", p)
                out.append(f"callee return ({m.group(1) if m else 'indirect'})")
        elif re.fullmatch(r"arg:a\d", p) or re.search(r"\(arg:a\d\)", p):
            out.append(f"argument {re.search(r'a\d', p.split('arg:')[1]).group(0)}" + (" (field)" if not p.startswith("arg:") else ""))
        elif p.startswith("const"):
            out.append("constant")
        else:
            g = [x for x in GLOBAL.findall(p) for x in x if x and not x.startswith(".L") or x.startswith(".LANCHOR")]
            if g and "ret(" not in p:
                out.append(f"global {g[0]}" + (" (field)" if not re.fullmatch(r"lw 0\(&\S+\)\[\S+\]", p) else ""))
            elif "ret(" in p:
                m = SLOT.search(p)
                out.append("field of a callee-returned object" + (f" ({slots.get(f'{m.group(2)}+{m.group(1)}', '?')})" if m else ""))
            elif "entry:sp" in p or "addi sp" in p:
                out.append("stack slot (local or spilled value)")
            else:
                out.append("heap or computed value")
    return sorted(set(out))


INSTALLER = re.compile(r"_funcs_reset$|_funcs_init$|funcs_list$|_funcs_ro$|_tab(_ro)?$|_desc_tab|^r_ke_task_handler_get_overwrite$")


def table_dispatched(v):
    """Entered only through a function table: a data reference (r_*_funcs_ro, handler and
    descriptor tables) or a flash installer that writes the body into a ROM-read table."""
    secs, edges = v["in_edge_sections"], v["in_edges"]
    return bool(edges) and all((":.text" not in s and ":.iram" not in s) for s in secs if not any(
        INSTALLER.search(e) for e in edges)) and all(INSTALLER.search(e.split(":")[-1]) or
        any(e in s for s in secs if ":.text" not in s and ":.iram" not in s) for e in edges)


def classify(k, v, s, f, desc):
    verdict = desk.get(k, {}).get("verdict")
    if any(is_held(x) for x in v["in_edges"]):
        return "held", "a caller or dispatch table entry is held (private); see coordinator"
    if v["runs_from"] == "stub" or verdict in ("no-c3-caller", "disabled-by-esp-idf"):
        return "no-in-domain-caller", f"terminal disposition ({verdict or 'runs_from stub: the name is bound to 0 in the default configuration'}); strength not pursued"
    if not f["missing"]:
        return "two-way-on-regrade", "both arms reached on the current main regrade; the exemption entry is stale. Promotion waits for the counted-arm domain check (ruling requested)"
    if "global g_bt_plf_log_level" in desc:
        return "debt-global", "g_bt_plf_log_level writer census (writers-g_bt_plf_log_level.json): a value-3 writer exists, and &sdk_cfg_priv_opts escapes in ROM; needs a bounds/points-to lemma"
    if len(f["missing"]) == 2:
        return "never-executed", "neither arm reached: the fixture never gets here; needs cases first (then reclassify)"
    caller_dep = any(d.startswith("argument") or d.startswith("stack slot") for d in desc)
    if caller_dep and (v["runs_from"] == "rom" or table_dispatched(v)):
        return "debt-rom-callers", "the tested value depends on the caller, and the body is entered through mask ROM or a dispatch table that ROM reads: needs the ROM slot-reader census"
    if caller_dep and re.search(r"hci|_cmd_|vhci", k):
        return "case-candidate", "HCI command parameter (VHCI packets are in domain, BT ruling 2026-12-21)"
    if caller_dep:
        return "proof-candidate", "direct flash callers only: guarded-argument proof (not written)"
    if any(d.startswith("callee return") for d in desc) and all(d.startswith(("callee return", "constant")) for d in desc):
        return "case-candidate", "callee return (rule 1, 2026-12-18): in domain if the real callee can return the missing value; case needs the callee check"
    if any(d.startswith("global") for d in desc):
        return "debt-global", "global state: anchor- and addend-aware writer census needed"
    return "debt-heap", "heap or computed state: points-to lemma needed"


out, counts, per_body = {}, collections.Counter(), {}
for k, v in sorted(facts.items()):
    rows = {}
    for s, f in v["sites"].items():
        desc = describe(f.get("prov", {}))
        cls, why = classify(k, v, s, f, desc)
        rows[s] = {"class": cls, "missing_arms": f.get("missing", []), "tested": desc, "why": why}
        counts[cls] += 1
    out[k] = {"member": v["member"], "runs_from": v["runs_from"], "coverage": v["coverage"],
              "branch_coverage": v["branch_coverage"],
              "entered_from": sorted({"(held)" if is_held(x) else x for x in v["in_edges"]}),
              "sites": rows}
    classes = {r["class"] for r in rows.values()}
    per_body[k] = classes
body_counts = collections.Counter("+".join(sorted(c)) if len(c) > 1 else next(iter(c)) for c in per_body.values())
Path(sys.argv[5]).write_text(json.dumps({
    "schema": "c3-strength-census/1",
    "archive": "libbtdm_app.a (both ledger spellings)",
    "archive_sha256": "2c503e2f86294f7284cec7c879abb2ad3d3c76252b27d85d682cb643880f08e7",
    "lane": "claude/bt-strength",
    "scope": "libbtdm_app.a ledger entries with evidence_strength partial, held bodies excluded",
    "counts": {"bodies": len(out), "sites": sum(counts.values()), "by_class": dict(sorted(counts.items()))},
    "bodies_by_class_set": dict(sorted(body_counts.items(), key=lambda t: -t[1])),
    "bodies": out}, indent=1) + "\n")
print(dict(counts))
print(sum(1 for c in per_body.values() if c == {"two-way-on-regrade"}), "bodies fully two-way")
