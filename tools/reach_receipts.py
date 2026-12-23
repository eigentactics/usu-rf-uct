#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reach receipts: a ledger entry is "whole" only with board evidence that a real caller reached its C.

AGENTS.md defines whole coverage: a real caller reaches the C on a board workload. A static
address reference, a link, or an RV32 oracle pass alone makes a body a candidate. This tool
makes that rule mechanical (ledger-reach-01, 2026-12-05):

  collect   read every committed board observation of a reconstructed body running and attribute
            it to a ledger key. Sources (all under evidence/, nothing else counts):
              coverage   C3_COVERAGE first-caller records (coverage_report.py) in a round whose
                         source image passed (ROUND/coverage.json beside outcome.json/run.json);
              trace      the trace probe's on-board return address, attributed by
                         leaf-campaign/audit.py to a linked call site of the entry's own source
                         object (any link-audit.json with observed_caller);
              override   C3_COVERAGE reach in a ROM-override image (rom_override.REACHED files),
                         for the runs whose image SHA-256 the fixture records (OVERRIDE_RUNS);
              jtag       the same, from a tools/rom-override/jtag_reach.py report (method
                         "jtag-hardware-breakpoints": naked bodies COVER cannot see); only runs
                         the report marks armed count. Also JTAG_PLAIN_RUNS: jtag_reach.py --plain
                         reports for plain linked C bodies COVER cannot instrument (normal image).
            A bare caller address counts only inside the C3 mask ROM (0x40000000-0x4005ffff).
  classify  sort every "whole" entry: (a) reach shown (at least one observation above);
            (b) the evidence says reach was not shown (linked only, ROM-bound, stub, not linked);
            (c) unclear (no observation, and the evidence does not say why). Writes
            evidence/ledger-reach-01/classification.json.
  apply     write one receipt per class (a) entry to tools/reach-receipts/ and point the entry's
            "reach_receipt" at it; demote (b) and (c) to coverage "candidate" (fail closed) with a
            candidate_class, candidate_reason, candidate_evidence and a dated "demoted" note.
            No other field changes; "evidence" is never touched.
  check     the ledger invariant (exit 1 on any violation): every "whole" entry names a
            reach_receipt that exists, matches its body identity, holds at least one complete
            observation, and passes the privacy scan; every receipt belongs to a whole entry.

    python3 -B tools/reach_receipts.py classify
    python3 -B tools/reach_receipts.py apply      # classify, write receipts, demote
    python3 -B tools/reach_receipts.py check [--without-evidence]
    python3 -B tools/reach_receipts.py notes      # date-qualify stale 'reach not shown' notes of whole entries

Receipt schemas (c3-reach-receipt/1, efr32mg21-reach-receipt/1 and esp32s3-reach-receipt/1) omit serial ports, SSIDs,
BSSIDs, MACs, host names, IPs and local paths. check() scans for them:

  {"schema": "c3-reach-receipt/1", "ledger_key": KEY,
   "body": {"archive": NAME, "archive_sha256": HEX64, "member": M, "section": S, "offset": N},
   "observations": [{"method": "coverage|trace|override|jtag|behavioural",
                     "image_sha256": HEX64,        # the flashed application image (.bin)
                     "caller": NAME | "0x4..." ,   # ROM addresses only as bare hex
                     "site": "0x..." | null,       # call site, when the method records one
                     "workload": ID,               # fixture-relative run id
                     "result": "pass" | "reached; run outcome not recorded",
                     "date": "YYYY-MM-DD",
                     "evidence": "evidence/..."}],
   "observations_total": N}
"""
import argparse
import copy
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
FIXTURES = ROOT / "evidence"
RECEIPTS = ROOT / "tools/reach-receipts"
CLASSIFICATION = ROOT / "evidence/ledger-reach-01/classification.json"
CLASSIFICATION_REL = "evidence/ledger-reach-01/classification.json"
SCHEMA = "c3-reach-receipt/1"
TODAY = "2026-12-05"
MAX_OBSERVATIONS = 3
NET80211_SHA = "ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290"

# Candidate classes this tool assigns (test_candidates_04 accepts them beside candidates-04's).
CLASSES = {
    "linked-reach-unshown": "b",      # an image linked this C; no board run showed a caller reaching it
    "rom-bound": "b",                 # a normal link runs the mask-ROM copy; no override run showed this C reached
    "stub-bound": "b",                # the name is bound to 0: neither C nor ROM runs
    "not-linked-reach-unshown": "b",  # the cited board image did not link this C
    "reach-unclear": "c",             # linkage unknown or unrecorded, and no board observation
}

# JTAG reach of plain linked C bodies (jtag_reach.py --plain): flash bodies C3_COVERAGE cannot
# instrument, breakpointed at their own entry in a normal (not ROM-override) image. Same shape as
# OVERRIDE_RUNS; they give "jtag" observations, counted only for runs the report marks armed.
JTAG_PLAIN_RUNS = {
    "evidence/c3-snowball-08/libpp/jtag7-20261219T104525/reached.json": {
        "jtag7": ("56ef80b3197f2995aa637655d83d8f525c39d7af871569a836086c68f0596c1d",
                  "c3-snowball-08/libpp/jtag7-20261219T104525", "pass"),
    },
    "evidence/c3-snowball-08/libpp/oc-jtag-20261219T141517/reached.json": {
        "oc": ("8fd7680dfdde92737dab1c8814048a1b784c32706895d603ad4a60e3c8736973",
               "c3-snowball-08/libpp/oc-jtag-20261219T141517", "pass"),
    },
    "evidence/c3-snowball-08/libpp/tw1-20261219T121447/reached.json": {
        "tw1": ("fe81bc9f2b5c4aa74fc0522b9c926a72181fadff82185e94e226ea600339068b",
                "c3-snowball-08/libpp/tw1-20261219T121447", "pass"),
    },
    # libpp triage PP1 (scenario pp1, 2026-12-22): naked ic_set_bssid
    "evidence/c3-snowball-08/libpp/pp1-20261222T012248/reached.json": {
        "pp1": ("783a2a7bb087f711e8c43aae03495fcb108cf32304e245dde39463f9fd688308",
                "c3-snowball-08/libpp/pp1-20261222T012248", "pass"),
    },
    # libpp triage PP2 (2026-12-22): the default STA chain (scenario pp1) on a ROM-override image,
    # C3_ROM_OVERRIDE_ONLY=ic_ebuf_recycle_tx;lmacRxDone (tables rom), breakpoints on the linked C (IRAM)
    "evidence/c3-snowball-08/libpp/pp2-20261222T013715/reached.json": {
        "pp2": ("80f607cf44f8721ae9cfdb79ffcc1de20e7a97b7d215b734b09ef1dd8de902e2",
                "c3-snowball-08/libpp/pp2-20261222T013715", "pass"),
    },
    "evidence/c3-snowball-08/libpp/pp2b-20261222T014851/reached.json": {
        "pp2b": ("1d86b9e7e3cc6bc5c68cb09d1eb379dd19caa0628ab11f84f44efa14f18efa5a",
                 "c3-snowball-08/libpp/pp2b-20261222T014851", "pass"),
    },
    # libnet80211 main/ bodies outside C3_COVERAGE (round apjt, 2026-12-20)
    "evidence/c3-snowball-08/libnet80211/apjt-20261220T090422/reached.json": {
        "apjt": ("baebfd9a7dbb1343243ec2984e89a0b1b2d97b174c31f66042f2cb337ed76828",
                 "c3-snowball-08/libnet80211/apjt-20261220T090422", "pass"),
    },
    "evidence/c3-snowball-08/libnet80211/apjt2-20261220T091559/reached.json": {
        "apjt2": ("2055c6c0f0e69375b455214110ed2e11aac7a46f9201efe895e0195092183c3f",
                  "c3-snowball-08/libnet80211/apjt2-20261220T091559", "pass"),
    },
}

# Plain JTAG breakpoints name the linked symbol. A ledger key NAME@member whose body links under a
# renamed symbol (a static the reconstruction renames to keep it apart from another object's static)
# is listed here: linked symbol -> key. jtag_key() accepts the alias only when the entry's own source
# file is named after the linked symbol, so the breakpointed address is that entry's body (fail closed).
JTAG_LINK_NAMES = {
    "lmac_offchan_in_progress": "offchan_in_progress@lmac.o",
}


def jtag_key(symbol, keys, entries):
    """The ledger key a plain JTAG hit on SYMBOL (Wi-Fi family) is evidence for, or None."""
    key = keys.get((symbol, "wifi"))
    if key:
        return key
    alias = JTAG_LINK_NAMES.get(symbol)
    if alias and Path(str(entries.get(alias, {}).get("source", ""))).stem == symbol:
        return alias
    return None


# ROM-override reach files (rom_override.REACHED) and, per run label (the "caller_LABEL" key),
# the flashed image's SHA-256, workload id and outcome as the fixture's README records them.
# A run whose image hash the fixture does not record yields no observation (fail closed):
# romov-board-01/reached-p6-restarts.json is such a file.
OVERRIDE_RUNS = {
    "evidence/rom-override-01/reached.json": {
        "r1": ("821bc25b7f266bbed36f4502bdac56ea9cf204bcf50f22132af424085f39dd9d", "rom-override-01/coverage-2/01.1", "pass"),
        "r2": ("821bc25b7f266bbed36f4502bdac56ea9cf204bcf50f22132af424085f39dd9d", "rom-override-01/coverage-2/02.1", "pass"),
    },
    # libphy A3: JTAG hardware breakpoints on the four naked ROM-bound bodies (jtag_reach.py report;
    # image is the A3 coverage round's, evidence/c3-snowball-08/libphy/a3-cov-20261219T032531).
    "evidence/c3-snowball-08/libphy/a3-jtag-20261219T054435/reached.json": {
        "phyA_jtag": ("5c587f156ab85ba0bf5abbf316ccd6f83c075537db68e2805956672d39a8aa0b",
                      "c3-snowball-08/libphy/a3-jtag-20261219T054435", "pass"),
    },
    # libpp group A2: C3_ROM_OVERRIDE_ONLY the 13 class-A power-save bodies, C3_COVERAGE (romov_reach.py).
    "evidence/c3-snowball-08/libpp/ps-a2-20261219T140518/reached.json": {
        "a2": ("8412b9502d0c587e418a9f117857aa19ffd6eb77f6087b859b68e60455c7d6a4",
               "c3-snowball-08/libpp/ps-a2-20261219T140518", "pass"),
    },
    # libpp group D2: C3_ROM_OVERRIDE_ONLY the 9 group-D bodies with C3_ROM_OVERRIDE_TABLES=c (run.json).
    "evidence/c3-snowball-08/libpp/txop-d2-20261219T152303/reached.json": {
        "d2": ("853f455dd9648c940442f187937c0cce24a1e43703d4e9d9b594a570ae8ee293",
               "c3-snowball-08/libpp/txop-d2-20261219T152303", "pass"),
    },
    # libpp DL2: the downlink image, C3_ROM_OVERRIDE_ONLY the 9 group-D bodies with C3_ROM_OVERRIDE_TABLES=c.
    "evidence/c3-snowball-08/libpp/dl-dl2-20261219T164751/reached.json": {
        "dl2": ("06ffcbb6865c61182084c43ef440861596bfe4244868aa3b1d5099b9cb07888c",
                "c3-snowball-08/libpp/dl-dl2-20261219T164751", "pass"),
    },
    # libpp p1: modem-sleep broadcast probe, C3_ROM_OVERRIDE_ONLY=pm_disable_dream_timer (tables rom).
    "evidence/c3-snowball-08/libpp/pm-p1-20261219T190028/reached.json": {
        "p1": ("57fa7316c66f1198ba5bdf9e4362e6f8f88669e2338460d0dadc14b530568a59",
               "c3-snowball-08/libpp/pm-p1-20261219T190028", "pass"),
    },
    # libpp mesh scenario g: non-root child in mesh PS, C3_ROM_OVERRIDE_ONLY=pm_is_waked (tables rom).
    "evidence/c3-snowball-08/libpp/meshg-gover-20261219T233930/reached.json": {
        "gover": ("e7e69dae2808c129902884670d46798da4898ceea185698de118a2990e9a5a73",
                  "c3-snowball-08/libpp/meshg-gover-20261219T233930", "pass"),
    },
    # libnet80211 round apiz1r (board queue item 2): scenario z1, C3_ROM_OVERRIDE_ONLY the 11 ROM-bound bodies, tables rom.
    "evidence/c3-snowball-08/libnet80211/apiz1r-20261221T154834/reached.json": {
        "z1r": ("1b7ae95fd234d605de0e95dac5cad5268f10397ca3bd6d3bb66b9f1e611488cc",
                "c3-snowball-08/libnet80211/apiz1r-20261221T154834", "pass"),
    },
    # libnet80211 round apiqs3 (QUEUE-2 S3): scenario qs3, C3_ROM_OVERRIDE_ONLY=ieee80211_output_pending_eb, tables c.
    "evidence/c3-snowball-08/libnet80211/apiqs3-20261222T040458/reached.json": {
        "qs3r": ("849f20d2076d8f075c287ee6e8121515be9b5683d39a36fc7bc8c89cd0b60b69",
                 "c3-snowball-08/libnet80211/apiqs3-20261222T040458", "pass"),
    },
    # libnet80211 round apiz7r (n80-triage Q1r): scenario z7, C3_ROM_OVERRIDE_ONLY the three Q1r bodies, tables c.
    "evidence/c3-snowball-08/libnet80211/apiz7r-20261221T214923/reached.json": {
        "z7r": ("3c8d65c7f1d028d070a99b53d51043db993ba8bfa670736dec835412a0f31c59",
                "c3-snowball-08/libnet80211/apiz7r-20261221T214923", "pass"),
    },
    "evidence/romov-cov-01/reached.json": {
        "http-wpa2": ("fcafb7a1286561ab7a5ff7fc983039298c85234f9ac2041b68920f65870b17ed", "romov-cov-01/http1-wpa2", "pass"),
        "http-sae": ("fcafb7a1286561ab7a5ff7fc983039298c85234f9ac2041b68920f65870b17ed", "romov-cov-01/http1-sae", "pass"),
        "ctl-cov-r1": ("fcafb7a1286561ab7a5ff7fc983039298c85234f9ac2041b68920f65870b17ed", "romov-cov-01/control-cov-r1", "pass"),
        "ctl-cov-r2": ("fcafb7a1286561ab7a5ff7fc983039298c85234f9ac2041b68920f65870b17ed", "romov-cov-01/control-cov-r2", "pass"),
        "ctl-covc-r1": ("99ec2d88c18440e641def71e3c11629e616713a096bd04704799c12b4d18fded", "romov-cov-01/control-covc-r1", "pass"),
        "ctl-covc-r2": ("99ec2d88c18440e641def71e3c11629e616713a096bd04704799c12b4d18fded", "romov-cov-01/control-covc-r2", "pass"),
    },
    "evidence/romov-cov-02/reached-bt-healthy.json": {
        "c3s1": ("8910b2b91a47c829995230e804be78fdb64e85e6cc9d289f12753aa08f39aa4e", "romov-cov-02/c3s1-cov1of2", "pass"),
    },
    # snowball 08 BLE VHCI sweep (round 1): the four ROM-override coverage shards (romov_reach.py --bt).
    "evidence/c3-snowball-08/libbtdm_app/vhci-sweep-20261222T062526/reached-bt.json": {
        "c1of4": ("2bdd2540585b65466fe8766de6c094b214623772915ed00a6c89fec55c2783f4",
                   "c3-snowball-08/libbtdm_app/vhci-sweep-20261222T062526", "pass"),
        "c2of4": ("a7700fc1205731f74f79d6895118125da750b44b91ddb14b3853c5b9e300cf59",
                   "c3-snowball-08/libbtdm_app/vhci-sweep-20261222T062526", "pass"),
        "c3of4": ("a9b02f37f42e8f166f3d95a61cf6baf2bb38cb2a5861c189ef3d7771682b40de",
                   "c3-snowball-08/libbtdm_app/vhci-sweep-20261222T062526", "pass"),
        "c4of4": ("47fe4fdef57b32581247b6c504c9a069c3da1c583ab7b235dffc11b0894759d4",
                   "c3-snowball-08/libbtdm_app/vhci-sweep-20261222T062526", "pass"),
    },
    # snowball 08 BLE VHCI DTM (round 2): the four ROM-override coverage shards (romov_reach.py --bt).
    "evidence/c3-snowball-08/libbtdm_app/vhci-dtm-20261222T065718/reached-bt.json": {
        "c1of4": ("2078fb443a1e5f751605266df9bc60ef751a94bf038babaab5b345d787c33974",
                   "c3-snowball-08/libbtdm_app/vhci-dtm-20261222T065718", "pass"),
        "c2of4": ("bc57f037af9c9f0aa5a8182af31a687e333486d7a644045ee558b6d400830dd1",
                   "c3-snowball-08/libbtdm_app/vhci-dtm-20261222T065718", "pass"),
        "c3of4": ("0d79c3aae2d24ab22e70e4dbdcd541b4891582c911a945f3cadeadd3d1ffb33a",
                   "c3-snowball-08/libbtdm_app/vhci-dtm-20261222T065718", "pass"),
        "c4of4": ("551b3d50d02dc90b7af85db09835e08156915ab7adabfd987675dcddaa00968c",
                   "c3-snowball-08/libbtdm_app/vhci-dtm-20261222T065718", "pass"),
    },
    # snowball 08 BLE VHCI extadv (round 3), four C3_ROM_OVERRIDE coverage shards (board-3)
    "evidence/c3-snowball-08/libbtdm_app/vhci-extadv-20261222T074803/reached-bt.json": {
        "c1of4": ("453f59b0f331aff48c5845adc460095238bcc5def90f0caf261519dbfaa8b152",
                   "c3-snowball-08/libbtdm_app/vhci-extadv-20261222T074803", "pass"),
        "c2of4": ("1fc94733fda8d2bd9a2a4d3828d248ffbaca4e44615e9cfe5a6daf52c4ba9b1b",
                   "c3-snowball-08/libbtdm_app/vhci-extadv-20261222T074803", "pass"),
        "c3of4": ("d61669d7d603fb0f173d2c1c6fc947ee534c194c0062c7ab9736deb5dcede24b",
                   "c3-snowball-08/libbtdm_app/vhci-extadv-20261222T074803", "pass"),
        "c4of4": ("63fde1741641f83260472f45b9dde5a0cb6757f3c824a2f792a311b274b75612",
                   "c3-snowball-08/libbtdm_app/vhci-extadv-20261222T074803", "pass"),
    },
    # snowball 08 BLE VHCI connection round, measured central (round 4a), four C3_ROM_OVERRIDE coverage shards (board-3)
    "evidence/c3-snowball-08/libbtdm_app/vhci-conn-central-20261222T081731/reached-bt.json": {
        "c1of4": ("1f10efd3e84d36be91175462e3653d297eba45d51e155d09d07b2ce566476aef",
                   "c3-snowball-08/libbtdm_app/vhci-conn-central-20261222T081731", "pass"),
        "c2of4": ("4b9ae2a36ad410f99dfe38dd9ccb40597e2841800c7b0cc9cb478435a394d9f9",
                   "c3-snowball-08/libbtdm_app/vhci-conn-central-20261222T081731", "pass"),
        "c3of4": ("ac7d6f31b3d8c361e0e199d8a221fb6566e613b7a1539e6a8dbc113b1959ccd7",
                   "c3-snowball-08/libbtdm_app/vhci-conn-central-20261222T081731", "pass"),
        "c4of4": ("48ee90fa90bce441e875a3276a8c3fae19097aee16c07ca429baec81345c1777",
                   "c3-snowball-08/libbtdm_app/vhci-conn-central-20261222T081731", "pass"),
    },
    # snowball 08 BLE VHCI connection round, measured peripheral (round 4b), four C3_ROM_OVERRIDE coverage shards (board-3)
    "evidence/c3-snowball-08/libbtdm_app/vhci-conn-peripheral-20261222T085011/reached-bt.json": {
        "c1of4": ("697c679a7f24a0def6f7c3a74261cb01f2cdeb1db8beff103067ee3d4c7d3629",
                   "c3-snowball-08/libbtdm_app/vhci-conn-peripheral-20261222T085011", "pass"),
        "c2of4": ("343e3062edea5b76c04810429c4292a836bc881e6da479ce3b7053141943e092",
                   "c3-snowball-08/libbtdm_app/vhci-conn-peripheral-20261222T085011", "pass"),
        "c3of4": ("44cef0ea97acae5e98e8ab4c06bbf485c61b67ad123ff5d84ada74c40b807b6c",
                   "c3-snowball-08/libbtdm_app/vhci-conn-peripheral-20261222T085011", "pass"),
        "c4of4": ("71b135a386689286ef2171e24d072f61d9411bf9f234d939ab54db5e9c2c7fb8",
                   "c3-snowball-08/libbtdm_app/vhci-conn-peripheral-20261222T085011", "pass"),
    },
    "evidence/romov-cov-04/reached-bt-union.json": {
        "fixed1of2": ("bee7edf949b8bfefc80c5d741fef38850530a359b0eca2b8b7915267d3d11255", "romov-cov-04/fixed-half-1of2", "pass"),
        "c2of8": ("4ff8095be039d127a9314dd3d90644b556047c6d3529687db8db488997cb16eb", "romov-cov-04/shard-2of8", "pass"),
        "c4of8": ("ade9962e40da278e1f2a6143f9504c5fb6c934c283558ce682f0b0ee5590491d", "romov-cov-04/shard-4of8", "pass"),
        "c6of8": ("8a5259da389f8e8fe25263bda5cc184575b5a9f0891d567664314d0c31abb865", "romov-cov-04/shard-6of8", "pass"),
        "c8of16": ("76870303351fc206ab995505fbafe792ef65c9f8b773a5e3ad87ffd8001e1b21", "romov-cov-04/shard-8of16", "pass"),
        "c16of16": ("af30d60ddfe7e89fb0ccda4de830de7a78b70f1a8aff507a8b2cfaf31ef7f04c", "romov-cov-04/shard-16of16", "pass"),
    },
    "evidence/romov-board-01/reached-k6b-modem-ba.json": {
        "k6br1": ("1fca975bea0358d7c18b94f95623739c0516e559b893a62fb412ff3a1795d27c", "romov-board-01/modem-ba-r1", "pass"),
        "k6br2": ("1fca975bea0358d7c18b94f95623739c0516e559b893a62fb412ff3a1795d27c", "romov-board-01/modem-ba-r2", "pass"),
    },
    "evidence/romov-board-01/reached-k6b-modem-ba-c.json": {
        "k6bcr1": ("7d84e4c5199e0bd1473f997e8f7eb634da2e80bcf2b4c1439c2632f00f1840f8", "romov-board-01/modem-ba-ctables-r1", "pass"),
        "k6bcr2": ("7d84e4c5199e0bd1473f997e8f7eb634da2e80bcf2b4c1439c2632f00f1840f8", "romov-board-01/modem-ba-ctables-r2", "pass"),
    },
    "evidence/romov-board-01/reached-p6-restarts.json": {},  # image hash not recorded
    "evidence/romov-coex-02/reached-p6-coex-rom.json": {
        "coexr1": ("0ec934ca228bdd630dd9c719b949b5eaf6157eefeba005a382400f2034ad39cd", "romov-coex-02/coex-romtables-r1", "pass"),
        "coexr2": ("0ec934ca228bdd630dd9c719b949b5eaf6157eefeba005a382400f2034ad39cd", "romov-coex-02/coex-romtables-r2", "pass"),
    },
    "evidence/c3-snowball-07/reached-romov-libpp.json": {
        "s07romov": ("62ed789740501d08384c9d4db0a2bc053b033127f28ffe3f6a41865152633a9b",
                     "c3-snowball-07/libpp-romov-cov-wpa2-softap-20261218T094708", "pass"),
    },
    "evidence/c3-snowball-07/reached-romov-libpp-feat.json": {
        "s07feat": ("e85bfbf7d867fdca4a837de7647805147c57a5685fa280ba4fd1cde6c2397b42",
                    "c3-snowball-07/libpp-feat-romov-sae-20261218T104917", "pass"),
    },
    "evidence/romov-coex-02/reached-p6-coex-c.json": {
        "coexcr1": ("bec812e1e05200eabb4842e80fa200410b56503bd7e4888dc5987c06e32932fe", "romov-coex-02/coex-ctables-r1", "pass"),
        "coexcr2": ("bec812e1e05200eabb4842e80fa200410b56503bd7e4888dc5987c06e32932fe", "romov-coex-02/coex-ctables-r2", "pass"),
    },
}
# Fail-then-pass on hardware: only a call of this C can change the outcome (rom-override-02, Bug #57).
JTAG_METHOD = "jtag-hardware-breakpoints"
BEHAVIOURAL = {
    "evidence/rom-override-02/bt-reached.json": (
        "88af45293513310fd1f1a4d6fd8d26b017b53580c12b82780af23b1adc59535c", "rom-override-02/ble-board/run-10", "pass"),
}

# Note phrases that say what the evidence established (claims_audit.py, rom_override.py, candidates-04).
LINKED_ONLY = re.compile(r"linked this C \(reach not shown\)|board reach not shown")
NOT_LINKED = re.compile(r"ran an image that does not link this body")

HEX64 = re.compile(r"^[0-9a-f]{64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
METHODS = ("coverage", "trace", "override", "jtag", "behavioural")
OBS_KEYS = {"method", "image_sha256", "caller", "site", "workload", "result", "date", "evidence"}
# Optional observation key: a trace observation attributed by wrap_trace_report.py --tail-chains
# (coordinator ruling 2026-12-17, evidence/c3-snowball-01) says so, so such receipts can be found.
TAIL_HOW = re.compile(r"^tail via [A-Za-z_][A-Za-z0-9_.$]*$")
# Privacy: what a receipt must never carry (MACs, IPv4, serial ids, home or local paths, SSID/BSSID
# fields, host names of the lab's machines).
PRIVATE = [
    ("MAC", re.compile(r"(?<![0-9A-Fa-f:])[0-9A-Fa-f]{2}(?:[:-][0-9A-Fa-f]{2}){5}(?![0-9A-Fa-f:])")),
    ("IP", re.compile(r"(?<![\d.])\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?![\d.])")),
    ("SERIAL", re.compile(r"/dev/|usb-Espressif|by-id")),
    ("PATH", re.compile(r"(?:^|[\s\"'])(?:/|~/)|/home/|/Users/|(?:^|[\s\"'/])local/")),
    ("RADIO", re.compile(r"(?i)\b(?:ssid|bssid|psk|passphrase|wlx[0-9a-f]{6,}|wlp\d|hci\d)\b")),
    ("HOST", re.compile(r"\$(?:RIG_HOST|BUILD_HOST|DEV_HOST|HOST_)\w*|(?i:\btestq\b)")),
]


def rel(path):
    return str(Path(path).resolve().relative_to(ROOT))


def rom_caller(caller):
    return caller.startswith("0x") and 0x40000000 <= int(caller, 16) < 0x40060000


def valid_caller(caller):
    return bool(caller) and (not caller.startswith("0x") or rom_caller(caller))


def source_object(entry):
    return Path(entry["source"]).name + ".obj" if entry.get("source") else None


def archive_of(entry):
    name = entry.get("archive") or "libnet80211.a"
    name = "log_compressed/" + Path(name).name if "log_compressed/" in name else Path(name).name
    return name, entry.get("archive_sha256") or NET80211_SHA


def body_identity(entry):
    name, sha = archive_of(entry)
    return {"archive": name, "archive_sha256": sha, "member": entry["member"],
            "section": entry["section"], "offset": entry["offset"]}


def receipt_name(key):
    return re.sub(r"[^A-Za-z0-9._-]", "_", key.replace("::", "__").replace("@", "_at_")) + ".json"


def added_dates(root=ROOT):
    """{repo path: YYYY-MM-DD the file was first committed} for fixture files."""
    out = {}
    text = subprocess.run(["git", "-C", str(root), "log", "--diff-filter=A", "--name-only", "--format=@%cs",
                           "--", "evidence"], capture_output=True, text=True, check=True).stdout
    date = None
    for line in text.splitlines():
        if line.startswith("@"):
            date = line[1:]
        elif line.strip():
            out[line.strip()] = date  # log is newest first: the last write is the first commit
    return out


def job_date(path, fallback):
    m = re.search(r"(20\d{2})(\d{2})(\d{2})T\d{6}", str(path))
    return f"{m[1]}-{m[2]}-{m[3]}" if m else fallback


def observation(method, image, caller, site, workload, result, date, evidence, how=None):
    obs = {"method": method, "image_sha256": image, "caller": caller, "site": site, "workload": workload,
           "result": result, "date": date, "evidence": evidence}
    if how is not None:
        obs["how"] = how
    return obs


STATIC_DEF = re.compile(r"^static\b[^;{=()]*?\b([A-Za-z_]\w*)\s*\(", re.M)


def ambiguous_keys(entries, root=ROOT):
    """Ledger keys whose symbol name a probe could confuse with another body: a second ledger key of
    the same family and name (NAME and NAME@member), or a static function of that name in another
    source file. coverage_report.py and romov_reach.py attribute by name, so their records for these
    keys do not count (ledger-reach-01 found `timer_stop` (a static in ap_try_sa_query_process.c)
    credited to libbttestmode's timer_stop, and the wl_offchan.o copy's reach credited to
    offchan_in_progress@lmac.o). The trace method checks the source object and is not affected."""
    by_symbol = collections.defaultdict(set)
    for key in entries:
        family = key.split("::")[0] if "::" in key else ""
        by_symbol[(family, key.split("::")[-1].split("@")[0])].add(key)
    out = {key for keys in by_symbol.values() if len(keys) > 1 for key in keys}
    statics = collections.defaultdict(set)
    for path in (Path(root) / "targets/esp32c3/baseline/main").rglob("*.c"):
        for m in STATIC_DEF.finditer(path.read_text(errors="replace")):
            statics[m.group(1)].add(str(path.relative_to(root)))
    for key, entry in entries.items():
        symbol = key.split("::")[-1].split("@")[0]
        if statics.get(symbol, set()) - {entry.get("source")}:
            out.add(key)
    return out


# Coordinator ruling 2026-12-21 (n80-triage P2): when two ledger keys share one C source (a static
# copy of NAME in two members), a coverage row for that symbol is ambiguous by name, but the caller's
# relocation names its own member's static copy, so the caller tells which copy ran. Only the
# (key, caller) pairs below are credited: each was checked against the pinned archive (objdump -r of
# the caller's member shows an R_RISCV_CALL to the member-local 't' symbol; libnet80211.a ce1d11b7...).
# Fail closed for every other ambiguous row.
STATIC_COPY_CALLERS = {
    ("ieee80211_is_action_category_robust@ieee80211_sta.o", "sta_recv_mgmt"),
    ("ieee80211_is_action_category_robust@ieee80211_sta.o", "sta_bip_check"),
    ("ieee80211_is_action_category_robust", "hostap_recv_mgmt"),
    ("ieee80211_is_action_category_robust", "add_mic_ie_bip"),
    # QUEUE-2 P5 (ruling 2026-12-22): recv_action stands for hostap_recv_mgmt (STATIC_HELPER_OF).
    ("ieee80211_is_action_category_robust", "recv_action"),
}

# Coordinator ruling 2026-12-22 (n80 QUEUE-2 P5): a static C helper into which our source splits part
# of a retail ledger body stands for that body as a caller, once a reference scan shows that the
# helper is defined once, in the body's own source file, and is referenced nowhere else than inside
# the body's definition (helper_body checks this on every use; it fails closed).
STATIC_HELPER_OF = {"recv_action": "hostap_recv_mgmt"}
SOURCE_SUFFIXES = (".c", ".h", ".S", ".s", ".cpp", ".inc")
_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)


def _blank_comments(text):
    """text with comments replaced by spaces (newlines kept, so offsets and line numbers hold)."""
    return _COMMENT.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def function_span(text, name):
    """(start, end) offsets of the one top-level definition of NAME in comment-free TEXT, or None."""
    spans = []
    for m in re.finditer(r"^[A-Za-z_][^;{}()]*\b" + re.escape(name) + r"\s*\(", text, re.M):
        depth, i = 0, m.end() - 1
        while i < len(text) and text[i] not in ";{":  # skip the parameter list
            i += 1
        if i >= len(text) or text[i] != "{":
            continue  # a declaration
        while i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            if depth == 0:
                spans.append((m.start(), i + 1))
                break
            i += 1
        else:
            return None
    return spans[0] if len(spans) == 1 else None


def helper_body(entries, helper, root=ROOT):
    """The ledger key HELPER stands for under STATIC_HELPER_OF, or None when the reference scan fails:
    HELPER must be a static defined once, in the body entry's own source file, and every other
    reference to it (in any source under targets/) must lie inside the body's definition there."""
    body = STATIC_HELPER_OF.get(helper)
    entry = entries.get(body) if body else None
    if not entry or not entry.get("source"):
        return None
    root = Path(root)
    source = (root / entry["source"]).resolve()
    word = re.compile(r"\b" + re.escape(helper) + r"\b")
    for path in (root / "targets").rglob("*"):
        if path.suffix not in SOURCE_SUFFIXES or not path.is_file() or path.resolve() == source:
            continue
        if word.search(_blank_comments(path.read_text(errors="replace"))):
            return None  # referenced (or defined) in another file
    if not source.is_file():
        return None
    text = _blank_comments(source.read_text(errors="replace"))
    def is_definition(m):
        ends = [i for i in (text.find(";", m.end()), text.find("{", m.end())) if i >= 0]
        return bool(ends) and text[min(ends)] == "{"
    defs = [m for m in STATIC_DEF.finditer(text) if m.group(1) == helper and is_definition(m)]
    helper_span, body_span = function_span(text, helper), function_span(text, body)
    if len(defs) != 1 or not helper_span or not body_span or helper_span[0] != defs[0].start():
        return None
    refs = [m.start() for m in word.finditer(text) if not helper_span[0] <= m.start() < helper_span[1]]
    prototypes = [m.start() for m in re.finditer(r"^static\b[^;{}]*\b" + re.escape(helper) + r"\s*\([^;{}]*\)\s*;",
                                                text, re.M)]
    refs = [r for r in refs if not any(p <= r < text.index(";", p) for p in prototypes)]
    if not refs or not all(body_span[0] <= r < body_span[1] for r in refs):
        return None
    return body


def static_copy_key(entries, row, root=ROOT):
    """The ledger key an ambiguous coverage row credits under STATIC_COPY_CALLERS, or None."""
    key, caller = row.get("key"), row.get("caller") or ""
    if (key, caller) not in STATIC_COPY_CALLERS or key not in entries:
        return None
    if caller in STATIC_HELPER_OF:
        caller = helper_body(entries, caller, root)
        if caller is None:
            return None
    caller_entry = entries.get(caller)
    if not caller_entry or caller_entry["member"] != entries[key]["member"] or row.get("member") != entries[key]["member"]:
        return None
    sharing = [key] + [k for k in row.get("shared_with", []) if k in entries]
    if [k for k in sharing if entries[k]["member"] == caller_entry["member"]] != [key]:
        return None
    return key


def override_runs(report, runs):
    """(method, the OVERRIDE_RUNS runs that count) for one rom_override.REACHED report. A
    jtag_reach.py report gives "jtag" observations, and a run counts only if the report marks it
    armed (its gdb log printed "C3JTAG armed": every breakpoint was set before the board ran)."""
    if report.get("method") != JTAG_METHOD:
        return "override", runs
    marked = report.get("runs") or {}
    return "jtag", {label: run for label, run in runs.items() if (marked.get(label) or {}).get("armed") is True}


def collect(entries, root=ROOT, dates=None):
    """{ledger key: [observation]} from every committed board observation (see module doc)."""
    fixtures = Path(root) / "evidence"
    dates = added_dates(root) if dates is None else dates
    found = collections.defaultdict(list)
    seen = set()
    ambiguous = ambiguous_keys(entries, root)

    def add(key, obs, attributed=False):
        if obs["method"] in ("coverage", "override") and key in ambiguous and not attributed:
            return
        ident = (key, obs["method"], obs["workload"], obs["caller"])
        if ident not in seen:
            seen.add(ident)
            found[key].append(obs)

    # coverage: ROUND/coverage.json where the source image passed
    for cov in sorted(fixtures.rglob("coverage.json")):
        directory = cov.parent
        outcome, run = directory / "outcome.json", directory / "run.json"
        if not (outcome.is_file() and run.is_file()):
            continue
        # Other targets' rounds (evidence/s3-reach-*) have their own outcome format: not C3 rounds.
        if json.loads(outcome.read_text()).get("scenarios", {}).get("source", {}).get("outcome") != "passed":
            continue
        image = json.loads(run.read_text())["images"]["source"]
        workload = str(directory.relative_to(fixtures)).replace("/rounds/", "/")
        path = str(cov.relative_to(root))
        report = json.loads(cov.read_text())
        # tools/wrap_trace_report.py output: a --wrap trampoline's return address, kept only when the
        # instruction before it calls the body: a caller trace, not a -finstrument-functions record.
        method = "trace" if report.get("schema") == "c3-wrap-trace-coverage/1" else "coverage"
        for row in report.get("reached_bodies", []):
            key, caller = row["key"], row.get("caller") or ""
            if key in entries and entries[key]["member"] == row["member"] and valid_caller(caller):
                how = row.get("how") if method == "trace" and str(row.get("how", "")).startswith("tail") else None
                add(key, observation(method, image, caller, None, workload, "pass",
                                     job_date(directory, dates.get(path)), path, how))
        if method == "coverage":
            for row in report.get("ambiguous", []):
                key = static_copy_key(entries, row, root)
                if key:
                    add(key, observation(method, image, row["caller"], None, workload, "pass",
                                         job_date(directory, dates.get(path)), path),
                        attributed=True)
    # trace: link-audit observed callers on the entry's own source object
    for audit in sorted(fixtures.rglob("link-audit.json")):
        data = json.loads(audit.read_text())
        if not isinstance(data, dict) or not data.get("application_sha256"):
            continue
        directory = audit.parent
        outcome = directory / "outcome.json"
        result = "reached; run outcome not recorded"
        if outcome.is_file():
            if json.loads(outcome.read_text()).get("scenarios", {}).get("source", {}).get("outcome") != "passed":
                continue
            result = "pass"
        path = str(audit.relative_to(root))
        workload = str(directory.relative_to(fixtures)).replace("/rounds/", "/")
        for name, row in (data.get("functions") or {}).items():
            entry = entries.get(name)
            if not entry or entry["member"] != row.get("member"):
                continue
            obj = source_object(entry)
            if not obj or not (row.get("source_object") or "").endswith(f"({obj})"):
                continue
            calls = [row] + list(row.get("observed_callers") or [])
            for call in calls:
                caller = call.get("observed_caller") or ""
                if valid_caller(caller):
                    add(name, observation("trace", data["application_sha256"], caller, call.get("call_address"),
                                          workload, result, job_date(directory, dates.get(path)), path))
    # override: ROM-override coverage runs whose images the fixtures record
    sys.path.insert(0, str(Path(root) / "tools"))
    sys.path.insert(0, str(Path(root) / "tools/rom-override"))
    try:
        import graded_built_audit
        import rom_override
    finally:
        sys.path.pop(0)
        sys.path.pop(0)
    keys = {(symbol, family): key for key, symbol, family, _ in graded_built_audit.ledger_entries(Path(root) / "ledger/esp32c3.json")}
    for path, family in rom_override.REACHED.items():
        if not (Path(root) / path).is_file():
            continue  # the public tree does not carry the private evidence archive
        report = json.loads((Path(root) / path).read_text())
        if path in BEHAVIOURAL:
            image, workload, result = BEHAVIOURAL[path]
            for symbol, row in report.items():
                key = keys.get((symbol, family))
                if key and (symbol, family) not in rom_override.HISTORICAL_REACHED:
                    add(key, observation("behavioural", image, row["caller"], None, workload, result,
                                         dates.get(path), path))
            continue
        # A REACHED file without OVERRIDE_RUNS (snowball-03 D2, snowball-07 coex-6) is board_reached
        # evidence for rom_override.py only: it names no run image, so it gives no receipt.
        method, runs = override_runs(report, OVERRIDE_RUNS.get(path, {}))
        for symbol, row in report.get("reached", report).items():
            key = keys.get((symbol, family))
            if not key or (symbol, family) in rom_override.HISTORICAL_REACHED:
                continue
            for label, caller in row.items():
                if not label.startswith("caller_") or label[len("caller_"):] not in runs:
                    continue
                image, workload, result = runs[label[len("caller_"):]]
                if valid_caller(caller):
                    add(key, observation(method, image, caller, None, workload, result, dates.get(path), path))
    # jtag: plain linked bodies breakpointed at their own entry (JTAG_PLAIN_RUNS)
    for path, registered in JTAG_PLAIN_RUNS.items():
        if not (Path(root) / path).is_file():
            continue
        report = json.loads((Path(root) / path).read_text())
        if report.get("method") != JTAG_METHOD or report.get("listing") != "plain":
            continue
        _, runs = override_runs(report, registered)
        for symbol, row in report.get("reached", {}).items():
            key = jtag_key(symbol, keys, entries)
            if not key:
                continue
            for label, caller in row.items():
                if not label.startswith("caller_") or label[len("caller_"):] not in runs:
                    continue
                image, workload, result = runs[label[len("caller_"):]]
                if valid_caller(caller):
                    add(key, observation("jtag", image, caller, None, workload, result, dates.get(path), path))
    return found


def text_of(entry):
    return entry.get("notes", "") + " || " + entry.get("contract", "")


def classify_entry(entry, observations):
    """('a', None) | ('b'|'c', candidate_class, reason)."""
    if observations:
        return "a", None, None
    text = text_of(entry)
    if entry.get("runs_from") == "rom":
        return "b", "rom-bound", ("a normal link runs the mask-ROM copy, and no ROM-override board run with a "
                                  "recorded image hash showed this C reached from a real caller")
    if entry.get("runs_from") == "stub":
        return "b", "stub-bound", "the name is bound to 0 in this configuration: neither this C nor ROM runs"
    if LINKED_ONLY.search(text):
        return "b", "linked-reach-unshown", ("an image linked this C, but no committed board observation "
                                             "(coverage, trace probe or override run) shows a caller reaching it")
    if NOT_LINKED.search(text):
        return "b", "not-linked-reach-unshown", ("the cited board run ran an image that does not link this body, "
                                                 "and no committed board observation shows it reached")
    return "c", "reach-unclear", ("no committed board observation shows a caller reaching this C, and the "
                                  "evidence does not establish linkage (failed closed)")


def classify(ledger, found):
    rows = {}
    for key, entry in ledger["entries"].items():
        if entry["coverage"] != "whole":
            continue
        klass, cclass, reason = classify_entry(entry, found.get(key))
        rows[key] = {"class": klass, "candidate_class": cclass, "reason": reason,
                     "evidence": entry.get("evidence"),
                     "observations": len(found.get(key, ())),
                     "methods": sorted({o["method"] for o in found.get(key, ())})}
    return rows


# A whole entry's notes must not still say what was true before its reach was attributed.
STALE_REACH_NOTE = re.compile(r"(?i)\b(?:board )?reach (?:was )?not shown\b")


def reconcile_notes(ledger, receipts_root=ROOT, today=TODAY):
    """Date-qualify a stale "board reach not shown" in each whole entry's notes and say what showed reach.

    Only entries that are whole with a reach receipt are touched; the old sentence is kept, qualified with
    the date of the evidence it came from (the first date in the note's fixture), and the receipt's first
    observation is named. Returns the keys changed."""
    changed = []
    for key, entry in ledger["entries"].items():
        notes = entry.get("notes") or ""
        if entry["coverage"] != "whole" or not entry.get("reach_receipt") or not STALE_REACH_NOTE.search(notes):
            continue
        receipt = json.loads((Path(receipts_root) / entry["reach_receipt"]).read_text())
        obs = receipt["observations"][0]
        source = re.match(r"\s*([\w.-]+):", notes)
        since = fixture_date(source.group(1)) if source else None
        when = (f"as of {source.group(1)}" + (f" ({since})" if since else "")) if source else "at the time"
        notes = STALE_REACH_NOTE.sub(f"board reach was not yet shown {when}", notes)
        entry["notes"] = (notes.rstrip() + f" {today} ledger-reach-01: the {obs['method']} observation already recorded in "
                          f"{obs['workload']} ({obs['date']}, caller {obs['caller']}) was attributed to this entry; "
                          f"whole with reach receipt {entry['reach_receipt']}.")
        changed.append(key)
    return changed


def fixture_date(name):
    """The commit date that added evidence/NAME, or None."""
    out = subprocess.run(["git", "-C", str(ROOT), "log", "--diff-filter=A", "--format=%cs", "--", f"evidence/{name}"],
                         capture_output=True, text=True)
    dates = out.stdout.split()
    return dates[-1] if out.returncode == 0 and dates else None


def make_receipt(key, entry, observations):
    rank = {m: i for i, m in enumerate(METHODS)}
    obs = sorted(observations, key=lambda o: (rank.get(o["method"], len(rank)), o["result"] != "pass",
                                              o["date"] or "", o["workload"], o["caller"]))
    return {"schema": SCHEMA, "ledger_key": key, "body": body_identity(entry),
            "observations": obs[:MAX_OBSERVATIONS], "observations_total": len(obs)}


def apply(ledger, rows, found, receipts=RECEIPTS, today=TODAY, dry_run=False):
    """Write class (a) receipts, demote (b)/(c) in LEDGER (the dict), remove stale receipts. With
    dry_run, count all of it (stale receipts included) and touch no file."""
    receipts = Path(receipts)
    if not dry_run:
        receipts.mkdir(parents=True, exist_ok=True)
    names = {}
    counts = collections.Counter()
    for key, row in rows.items():
        entry = ledger["entries"][key]
        if row["class"] == "a":
            name = receipt_name(key)
            if name in names and names[name] != key:
                raise SystemExit(f"receipt name collision: {key} and {names[name]}")
            names[name] = key
            if not dry_run:
                (receipts / name).write_text(json.dumps(make_receipt(key, entry, found[key]), indent=1) + "\n")
            entry["reach_receipt"] = f"tools/reach-receipts/{name}"
            counts["receipts"] += 1
        else:
            entry["coverage"] = "candidate"
            entry["candidate_class"] = row["candidate_class"]
            entry["candidate_reason"] = row["reason"]
            entry["candidate_evidence"] = CLASSIFICATION_REL
            entry["demoted"] = (f"{today} ledger-reach-01: whole -> candidate (class {row['class']}): "
                                "no reach receipt; whole needs a board run showing a real caller reaching this C")
            entry.pop("reach_receipt", None)
            counts[f"demoted {row['candidate_class']}"] += 1
    # receipts of entries that are no longer whole go away
    for path in receipts.glob("*.json"):
        if path.name not in names and not any(e.get("reach_receipt", "").endswith("/" + path.name)
                                              for e in ledger["entries"].values() if e["coverage"] == "whole"):
            if not dry_run:
                path.unlink()
            counts["stale receipts removed"] += 1
    return counts


def demote(entry, candidate_class, reason, today=None, evidence=CLASSIFICATION_REL, by="ledger-reach-01"):
    """Demote one whole entry that lacks reach evidence (used by claims_audit --apply)."""
    today = today or __import__("datetime").date.today().isoformat()
    entry["coverage"] = "candidate"
    entry["candidate_class"] = candidate_class
    entry["candidate_reason"] = reason
    entry["candidate_evidence"] = evidence
    entry["demoted"] = f"{today} {by}: whole -> candidate: {reason}"
    entry.pop("reach_receipt", None)


# Archives whose entries promote() never changes. Empty since 2026-12-20 (coordinator ruling): the
# libnet80211 fence of 2026-12-06 dated from the Rust lane's ownership; since 2026-12-17 the snowball is
# C3 C only, and libnet80211's C reach receipts are ordinary C-ledger evidence.
PROMOTE_FENCED = set()


def promote(ledger, found, fixture, archives, today, label, receipts=RECEIPTS):
    """candidate -> whole for entries of ARCHIVES that an observation under evidence/FIXTURE reached.

    Only coverage changes from 'candidate' to 'whole', with the receipt (every observation collect()
    found for the entry, the new fixture's among them) and a dated 'promoted' note; the candidate_*
    fields that explained the candidacy are dropped and 'demoted' is kept as history. Grades,
    sources, strength and evidence are never touched. A stale "reach not shown" in notes is
    date-qualified (check() refuses a whole entry whose notes still say it). Returns promoted keys."""
    fenced = set(archives) & PROMOTE_FENCED
    if fenced:
        raise SystemExit(f"promote: {sorted(fenced)} is outside this lane's fence")
    prefix = f"evidence/{fixture.strip('/')}/"
    receipts = Path(receipts)
    promoted = []
    for key, entry in ledger["entries"].items():
        if entry["coverage"] != "candidate" or archive_of(entry)[0] not in archives:
            continue
        observations = [o for o in found.get(key, ()) if o["result"] == "pass"]
        mine = [o for o in observations if o["evidence"].startswith(prefix)]
        if not mine:
            continue
        name = receipt_name(key)
        receipt = make_receipt(key, entry, observations)
        if not any(o["evidence"].startswith(prefix) for o in receipt["observations"]):
            receipt["observations"] = (mine[:1] + receipt["observations"])[:MAX_OBSERVATIONS]
        (receipts / name).write_text(json.dumps(receipt, indent=1) + "\n")
        first = mine[0]
        entry["coverage"] = "whole"
        entry["reach_receipt"] = f"tools/reach-receipts/{name}"
        for field in ("candidate_class", "candidate_reason", "candidate_evidence"):
            entry.pop(field, None)
        entry["promoted"] = (f"{today} {label}: candidate -> whole: {first['method']} observation in "
                             f"{first['workload']} ({first['date']}), caller {first['caller']}")
        notes = entry.get("notes") or ""
        if STALE_REACH_NOTE.search(notes):
            entry["notes"] = STALE_REACH_NOTE.sub(f"board reach was not yet shown before {today}", notes) + \
                f" {today} {label}: reached on a board; see reach_receipt."
        promoted.append(key)
    return promoted


def privacy_findings(text):
    found = [name for name, pattern in PRIVATE if pattern.search(text)]
    import importlib.util  # public tree: lab host names are checked by digest (tools/privacy_rules.py)
    spec = importlib.util.spec_from_file_location("privacy_rules", Path(__file__).resolve().parent / "privacy_rules.py")
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    if "HOST" not in found and any(rules.deny_hits(line) for line in text.splitlines()):
        found.append("HOST")
    return found


def receipt_problems(key, entry, receipt, root=ROOT, evidence_files=True, schema=SCHEMA):
    problems = []
    if receipt.get("schema") != schema:
        problems.append("schema")
    if receipt.get("ledger_key") != key:
        problems.append(f"ledger_key {receipt.get('ledger_key')!r}")
    if receipt.get("body") != body_identity(entry):
        problems.append("body identity differs from the ledger entry")
    observations = receipt.get("observations") or []
    if not observations:
        problems.append("no observation")
    for i, obs in enumerate(observations):
        if set(obs) - {"how"} != OBS_KEYS:
            problems.append(f"observation {i}: keys {sorted((set(obs) - {'how'}) ^ OBS_KEYS)}")
            continue
        if "how" in obs and not (obs["method"] == "trace" and TAIL_HOW.match(str(obs["how"]))):
            problems.append(f"observation {i}: how {obs['how']!r} (only a trace's 'tail via G')")
        if obs["method"] not in METHODS:
            problems.append(f"observation {i}: method {obs['method']!r}")
        if not HEX64.match(obs["image_sha256"] or ""):
            problems.append(f"observation {i}: image_sha256")
        if not valid_caller(obs["caller"] or ""):
            problems.append(f"observation {i}: caller")
        if not obs["workload"] or not obs["result"]:
            problems.append(f"observation {i}: workload/result")
        if not DATE.match(obs["date"] or ""):
            problems.append(f"observation {i}: date")
        if not (obs["evidence"] or "").startswith("evidence/") or \
                evidence_files and not (Path(root) / obs["evidence"]).is_file():
            problems.append(f"observation {i}: evidence {obs['evidence']!r}")
    problems += [f"privacy: {p}" for p in privacy_findings(json.dumps(receipt))]
    return problems


def check(ledger, root=ROOT, evidence_files=True, *, target="esp32c3"):
    """[(key, problem)]: the whole-needs-a-reach-receipt invariant over a parsed ledger.

    evidence_files=False (check --without-evidence) is for trees that do not carry the evidence
    archive (the public tree): each observation's evidence path must still have the right form,
    but the file itself is not required. Everything else is checked the same way."""
    violations = []
    referenced = set()
    directory = Path("tools/reach-receipts")
    schema = SCHEMA
    if target in ("efr32mg21", "esp32s3"):
        directory /= target
        schema = f"{target}-reach-receipt/1"
    receipts = Path(root) / directory
    for key, entry in ledger["entries"].items():
        if entry["coverage"] != "whole":
            if entry.get("reach_receipt"):
                if entry["coverage"] == "unverified" and entry.get("prior_coverage") == "whole":
                    referenced.add(Path(entry["reach_receipt"]).name)  # kept for its restore
                else:
                    violations.append((key, f"coverage {entry['coverage']} but names a reach_receipt"))
            continue
        if STALE_REACH_NOTE.search(entry.get("notes") or ""):
            violations.append((key, "whole, but its notes still say reach was not shown (reach_receipts.py notes)"))
        path = entry.get("reach_receipt")
        if not path:
            violations.append((key, "whole without reach_receipt"))
            continue
        file = Path(root) / path
        if Path(path).parent != directory or not file.is_file():
            violations.append((key, f"reach_receipt {path} missing"))
            continue
        referenced.add(file.name)
        try:
            receipt = json.loads(file.read_text())
        except ValueError:
            violations.append((key, f"{path}: not JSON"))
            continue
        violations += [(key, f"{path}: {p}") for p in receipt_problems(key, entry, receipt, root, evidence_files, schema)]
    if receipts.is_dir():
        for file in receipts.glob("*.json"):
            if file.name not in referenced:
                violations.append((file.name, "receipt not referenced by any whole entry"))
    return violations


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("classify", "apply", "check", "notes", "promote"))
    parser.add_argument("--without-evidence", action="store_true",
                        help="check: the evidence archive is absent; check evidence paths by form only")
    parser.add_argument("--fixture", help="promote: the evidence/ fixture whose rounds show the reach")
    parser.add_argument("--archive", action="append", default=[], help="promote: an archive to promote in")
    parser.add_argument("--date", help="promote: the date for the promoted note (YYYY-MM-DD)")
    parser.add_argument("--label", help="promote: the lane label for the promoted note")
    parser.add_argument("--dry-run", action="store_true",
                        help="promote, apply, notes: report what would change, write nothing")
    args = parser.parse_args(argv)
    ledger = json.loads(LEDGER.read_text())
    if args.command == "promote":
        if not (args.fixture and args.archive and args.date and DATE.match(args.date) and args.label):
            parser.error("promote needs --fixture, --archive, --date YYYY-MM-DD and --label")
        found = collect(ledger["entries"])
        if args.dry_run:
            import tempfile
            with tempfile.TemporaryDirectory() as scratch:
                keys = promote(ledger, found, args.fixture, set(args.archive), args.date, args.label, scratch)
        else:
            keys = promote(ledger, found, args.fixture, set(args.archive), args.date, args.label)
            LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
        by_archive = collections.Counter(archive_of(ledger["entries"][k])[0] for k in keys)
        print(f"promoted{' (dry run)' if args.dry_run else ''}: {len(keys)}", dict(sorted(by_archive.items())))
        return 0
    if args.command == "check":
        violations = check(ledger, evidence_files=not args.without_evidence)
        rail = json.loads((ROOT / "ledger/efr32mg21.json").read_text())
        violations.extend(check(rail, evidence_files=not args.without_evidence, target="efr32mg21"))
        rail_whole = sum(e["coverage"] == "whole" for e in rail["entries"].values())
        s3 = json.loads((ROOT / "ledger/esp32s3.json").read_text())
        violations.extend(check(s3, evidence_files=not args.without_evidence, target="esp32s3"))
        s3_whole = sum(e["coverage"] == "whole" for e in s3["entries"].values())
        for key, problem in violations[:40]:
            print(f"  {key}: {problem}")
        counts = collections.Counter(e["coverage"] for e in ledger["entries"].values())
        print(f"reach invariant: {len(violations)} violation(s); C3 coverage " +
              ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + f"; EFR32MG21 whole {rail_whole}; ESP32-S3 whole {s3_whole}")
        return 1 if violations else 0
    if args.command == "notes":
        changed = reconcile_notes(ledger, receipts_root=ROOT)
        if changed and not args.dry_run:
            LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
        print(f"notes reconciled{' (dry run)' if args.dry_run else ''}: {len(changed)}", *changed)
        return 0
    found = collect(ledger["entries"])
    rows = classify(ledger, found)
    summary = collections.Counter(r["class"] for r in rows.values())
    by_class = collections.Counter((r["class"], r["candidate_class"]) for r in rows.values())
    print("whole entries:", len(rows), dict(sorted(summary.items())))
    for (k, c), n in sorted(by_class.items(), key=lambda t: (t[0][0], str(t[0][1]))):
        print(f"  ({k}) {c or 'reach shown'}: {n}")
    if args.command == "classify":
        return 0
    if args.dry_run:
        # Everything apply would do, counted on a copy of the ledger: no ledger, receipt or
        # classification file is written or removed.
        counts = apply(copy.deepcopy(ledger), rows, found, receipts=RECEIPTS, dry_run=True)
        print("applied (dry run):", dict(counts))
        return 0
    CLASSIFICATION.parent.mkdir(parents=True, exist_ok=True)
    # A later run classifies only what is whole then; earlier demotions keep their rows.
    merged = json.loads(CLASSIFICATION.read_text())["entries"] if CLASSIFICATION.is_file() else {}
    merged.update(rows)
    total = collections.Counter(r["class"] for r in merged.values())
    by_merged = collections.Counter(str(r["candidate_class"] or "reach shown") for r in merged.values())
    CLASSIFICATION.write_text(json.dumps({
        "_doc": "ledger-reach-01 (2026-12-05): every entry that was coverage 'whole' at main 92109d57c, sorted by "
                "the board reach its committed evidence shows (tools/reach_receipts.py classify). Class a keeps "
                "'whole' with a reach receipt; b and c were demoted to 'candidate'.",
        "summary": {"a": total["a"], "b": total["b"], "c": total["c"]},
        "by_candidate_class": dict(sorted(by_merged.items())),
        "entries": merged}, indent=1, sort_keys=True) + "\n")
    counts = apply(ledger, rows, found, receipts=RECEIPTS)
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
    print("applied:", dict(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
