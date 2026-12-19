<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

Not shipped, because no retail disassembly or objects are tracked:
- the extracted members (`members/`, `members-other/`) and the mutant objects and archives
  (`controls/M1`..`M4`);
- the listings (`dis-*.txt`);
- the tool outputs that quote instructions: `anchorrefs*.txt` (also `controls/M1`, `controls/M4`),
  `followuse.txt` and `provenance.txt`.

Shipped: `REVIEW.md`, the site lists, `verdicts-before-proofs.txt`, the scripts (`followuse.py`,
`provenance.py`, `controls/make_mutants.py`, `controls/patch.py`), and the outputs that list only
relocations or reaching definitions (`rawscan-*.txt`, `callgraph-refs.txt`, `cfgq-*.txt`).
`controls/make_mutants.py` reads `REVIEW_DIR` (default: this `reviewer/` directory) in place of the
reviewer's scratch path.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p members members-other/net80211 members-other/espnow
    (cd members && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    (cd members-other/net80211 && riscv32-esp-elf-ar x $L/libnet80211.a)
    (cd members-other/espnow && riscv32-esp-elf-ar x $L/libespnow.a)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=NAME MEMBER.o > dis-NAME.txt
    python3 <repo>/evidence/c3-snowball-07/anchor-audit/anchorrefs.py g_change_ap wpa_crypto_funcs \
        --archives <the 17 pinned archives (sdk/c3-radio-archives.sha256)>
    RD=<repo>/evidence/c3-snowball-07/smartconfig/logguards/tools/review-05/rd.py \
        python3 -I followuse.py MEMBER.o FUNC DEF_OFF REG
    RD=... python3 -I provenance.py members-other/net80211/ieee80211_ioctl.o members-other/net80211/ieee80211_api.o
    python3 controls/make_mutants.py      # then rerun anchorrefs/followuse/provenance on each mutant

Tools the proofs cite, all tracked: `tools/pinned_cfg.py`;
`evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py` and `backwalk.py`; review 29's
`evidence/c3-snowball-07/smartconfig/infeasible-review-29/reviewer/tools/nvsscan.py`.
