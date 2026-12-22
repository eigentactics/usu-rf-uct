#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build libphy/sweep/census.json (phy-sweep, 2026-12-22): every one-way branch site of every libphy.a
ledger entry that was `partial` at main 34bc2a2d, classified with the rulings through 2026-12-22.
Same method and schema as libpp/sweep2 and libnet80211/sweep2.

    python3 -B tools/regress.py --keys KEYS --receipts RC0 --case-edges CE0 --report R0.json   # at 34bc2a2d
    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json      # at 69572025
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B build_census.py PC.json RC RC0 > census.json

KEYS is every libphy.a ledger key with evidence_strength partial at 34bc2a2d (15). A site is one-way
when its in-domain outcomes (beyond-domain labelled outcomes do not count) are fewer than two in RC0's
receipt. Each such site must be two-way in RC (closed by a case), approved in
tools/infeasible_sites.json, claimed by PROOF-constant-args.md (PROOF below), or named in CLASSES; the
build fails on any other site, and on any RC receipt whose branch coverage differs from the ledger's.
Held names (the untracked claims-audit list, if present at local/embargo/phy-sweep-held.json) and
strength_hold bodies would appear as counts only: none is a libphy.a body."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]

VOCAB = {
    "closed: case": "two-way in RC's receipt through in-domain cases added by this lane (phy_hook_cases)",
    "approved": "in tools/infeasible_sites.json (independently reviewed)",
    "proof for review": "claimed by PROOF-constant-args.md in this directory, submitted for independent review",
    "case debt": "the missing arm is reachable in domain; an in-domain case via the existing generators would "
                 "close it",
    "guarded-args (review 78)": "entry NULL test whose callers are all non-NULL under guardnn with [P-abort-PMP]",
    "domain-excluded (ruling)": "the missing arm needs an execution an existing ruling puts out of the default "
                                "domain",
    "analysis debt": "no route with an approved rule or a short lemma",
}

# PROOF-constant-args.md: (body, site) -> class (F flag / B bound)
PROOF = {
    ("freq_get_i2c_data", "0xec"): "B",
    ("freq_i2c_write_set", "0xd4"): "B", ("freq_i2c_write_set", "0x152"): "B",
    ("freq_i2c_write_set", "0x300"): "B",
    ("gen_rx_gain_table", "0xd8"): "F", ("gen_rx_gain_table", "0x10c"): "F",
    ("get_power_atten", "0x98"): "F",
    ("get_rfcal_rxiq_data", "0x4a"): "F",
    ("pbus_rx_dco_cal", "0x140"): "F", ("pbus_rx_dco_cal", "0x2f2"): "F",
    ("pbus_rx_dco_cal", "0x314"): "F", ("pbus_rx_dco_cal", "0x330"): "F",
    ("phy_rfcal_data_sub", "0x2c"): "F",
    ("ram2_rfpll_cap_correct", "0x8e"): "F", ("ram2_rfpll_cap_correct", "0x108"): "F",
    ("rfcal_pwrctrl", "0x82"): "B", ("rfcal_pwrctrl", "0x9e"): "B",
    ("rfcal_pwrctrl", "0x12c"): "F", ("rfcal_pwrctrl", "0x1ee"): "F",
    ("rfcal_txcap", "0xa2"): "F", ("rfcal_txcap", "0xf0"): "F",
    ("rxiq_get_mis", "0xfe"): "F",
    ("set_rx_gain_cal_dc", "0x110"): "B", ("set_rx_gain_cal_dc", "0x15e"): "F",
    ("set_rx_gain_cal_iq", "0x50"): "F", ("set_rx_gain_cal_iq", "0x1b6"): "F",
    ("set_rx_gain_cal_iq", "0x264"): "F", ("set_rx_gain_cal_iq", "0x2a4"): "F",
    ("txdc_cal_init", "0x76"): "F",
}
CASES = {
    ("ram2_rfpll_cap_correct", "0xc6"): "oracle/rv32/phy_hook_cases/ram2_rfpll_cap_correct.py: use_saved 1 with "
                                        "phy_param+801 clear and the family's status sequences",
    ("ram2_rfpll_cap_correct", "0xd4"): "as 0xc6",
    ("register_chipv7_phy", "0xa2"): "oracle/rv32/phy_hook_cases/register_chipv7_phy.py: review 65's race "
                                     "schedule (a racing esp_phy_load_cal_and_init sets phy_param+229 during "
                                     "register_chipv7_phy_init_param), modelled with a phy_hooks OUT entry",
}
CLASSES = {}


def one_way(rc):
    edges, bd = rc["conditional_branch_edges"], rc.get("beyond_domain_sites") or {}
    return {hex(int(s, 16)): v for s, v in edges.items() if len(v) < 2 or s in bd}, edges, bd


def coverage(rc):
    edges, bd = rc["conditional_branch_edges"], rc.get("beyond_domain_sites") or {}
    return f"{sum(1 for k, v in edges.items() if len(v) == 2 and k not in bd)}/{len(edges)}"


def main():
    pc = json.load(open(sys.argv[1]))["bodies"]
    rcdir, rc0dir = Path(sys.argv[2]), Path(sys.argv[3])
    inf = json.load(open(ROOT / "tools/infeasible_sites.json"))["sites"]
    entries = json.load(open(ROOT / "ledger/esp32c3.json"))["entries"]
    heldf = ROOT / "local/embargo/phy-sweep-held.json"
    held = set(json.load(open(heldf))) if heldf.is_file() else set()
    out, counts, missing = {}, collections.Counter(), []
    withheld = collections.Counter(bodies=0, sites=0)
    keys = sorted(p.stem for p in rc0dir.glob("*.json"))
    for body in keys:
        e = entries[body]
        if e.get("archive") != "libphy.a":
            missing.append(f"{body}: not a libphy.a entry")
            continue
        rc0 = json.load(open(rc0dir / f"{body}.json"))
        before, _, _ = one_way(rc0)
        if body in held or e.get("strength_hold"):
            withheld["bodies"] += 1
            withheld["sites"] += len(before)
            continue
        rc = json.load(open(rcdir / f"{body}.json"))
        after, edges, bd = one_way(rc)
        approved = {hex(int(r["site"], 16)): r for r in inf.get(body, []) if r.get("archive") == "libphy.a"}
        rows = {}
        for site in sorted(before, key=lambda s: int(s, 16)):
            reached = edges.get(site, edges.get(f"0x{int(site, 16):x}"))
            if site not in after:
                c = {"class": "closed: case", "note": CASES.get((body, site), "two-way in RC's receipt")}
                if (body, site) not in CASES:
                    missing.append(f"{body} {site}: closed without a named case")
            elif site in approved:
                r = approved[site]
                c = {"class": "approved", "note": f"tools/infeasible_sites.json ({r.get('reviewer')}, "
                                                   f"{r.get('reviewed')})"}
            elif (body, site) in PROOF:
                c = {"class": "proof for review", "proof_class": PROOF[(body, site)],
                     "note": "PROOF-constant-args.md: the tested value is fixed by an argument every default-build "
                             "caller passes as a constant (oracle/rv32/phy_caller_args.json; callsite-args.out.txt)"}
            elif (body, site) in CLASSES:
                c = dict(zip(("class", "note"), CLASSES[(body, site)]))
            else:
                missing.append(f"{body} {site}")
                continue
            row = dict(regress_class=pc.get(body, {}).get("sites", {}).get(site), outcomes_reached=reached, **c)
            if site in bd:
                row["beyond_domain"] = bd[site]["reasons"]
            rows[site] = row
            counts[c["class"]] += 1
        both = sum(1 for k, v in edges.items() if len(v) == 2 and k not in bd)
        if f"{both}/{len(edges)}" != e.get("branch_coverage"):
            missing.append(f"{body}: receipt {both}/{len(edges)} != ledger {e.get('branch_coverage')}")
        out[body] = dict(branch_coverage_before=coverage(rc0), branch_coverage=e.get("branch_coverage"),
                         evidence_strength=e.get("evidence_strength"), sites=rows)
    if missing:
        raise SystemExit("unclassified or inconsistent: " + ", ".join(missing))
    doc = dict(schema="c3-strength-census/1", archive="libphy.a",
               archive_sha256="65d3591af8d982c6497a6b083dafce8a10f7c7beb86dde9735cece4d0a69202f",
               lane="claude/phy-sweep", date="2026-12-22",
               scope=f"every one-way site of every libphy.a entry with evidence_strength partial at main 34bc2a2d "
                     f"({len(keys)} bodies); none held, none with a strength_hold",
               graded_at="before: main 34bc2a2d; after: 69572025, with review 84 applied (tools/regress.py --keys --case-edges on a build "
                         "host; 15/15 passed both times)",
               classes=VOCAB, counts=dict(sorted(counts.items())),
               total=sum(counts.values()) + withheld["sites"],
               held=dict(note="held (private); see coordinator. Counts only.", **withheld),
               bodies=out)
    json.dump(doc, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
