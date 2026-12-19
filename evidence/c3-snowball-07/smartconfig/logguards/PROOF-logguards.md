<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libsmartconfig: 248 class A/B logging-guard sites (247 approved by review 26)

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. This applies the
classes that reviews 05 and 06 approved for libmesh
(`evidence/c3-snowball-08/infeasible-review-0{5,6}/`) to `libsmartconfig.a` (sha256
`ed4b637c1cbeb216…`, as pinned in `sdk/c3-radio-archives.sha256`), using those reviews' own tools.

## Domain

The review 05–08 sentence:

> After esp_wifi_init() has returned ESP_OK, where every esp_wifi_init() call since the last chip
> reset passed ESP-IDF's default, unmodified OS adapter (WIFI_INIT_CONFIG_DEFAULT: osi_funcs =
> &g_wifi_osi_funcs), and the call containing the site was entered after that return.

**Correction (review 26).** That last clause does not exclude a public API called directly before
`esp_wifi_init()`: such calls are in domain (coordinator ruling, 2026-12-18). Each site here is
proved only for paths reached after `esp_wifi_init()` returned. A public entry that can run its guard
before init needs a pre-init case instead. One site was such an entry, `esp_smartconfig_get_rvd_data`
0x28: review 26 rejected it, and it now has an in-domain pre-init case (`targets.w49_pre_init_cases`).

## The classes

- **Class A:** a zero test (`beqz`/`bnez`) whose register, on every path, holds a value loaded from
  `g_osi_funcs_p`. The arm taken on NULL needs `g_osi_funcs_p` == NULL.
- **Class B:** a zero test whose register, on every path, holds the `+332` slot (`_log_write`) of a
  `g_osi_funcs_p` load. The NULL arm needs a NULL `_log_write` in the installed adapter.

In the domain neither can be NULL:
- `g_osi_funcs_p` has exactly one writer in the 17 pinned C3 archives: `wifi_osi_funcs_register`
  (`libnet80211.a` `ieee80211_api.o`, `sw a0,0(a5)`). Review 05's multi-pass store scan, re-run here
  over all 17 archives, gives `out/stores-g_osi_funcs_p.txt`.
- `esp_wifi_init` registers `&g_wifi_osi_funcs`, whose `_log_write` is ESP-IDF's non-NULL wrapper.

## The sites (`out/sites.tsv`)

248 sites in 24 bodies (124 class A, 124 class B):

| Body | Sites | Body | Sites |
|---|---|---|---|
| `TOUCH_Deal_with` | 54 | `KISS_Get_sequ_data` | 6 |
| `sc_get_ssid_passwd` | 34 | `esp_smartconfig_start_local` | 6 |
| `TOUCH_Find_sync_ht20` | 22 | `sc_wifi_scan_done` | 4 |
| `sc_recv_completed` | 22 | `KISS_Init_Glob_Trans` | 4 |
| `KISS_Deal_with_ht20` | 22 | `esp_smartconfig_get_rvd_data` | 4 |
| `TOUCH_Find_sync_ht20_end.constprop.0` | 14 | `TOUCH_v2_init_glob` | 2 |
| `KISS_Find_channel_end` | 14 | `sc_system_init_done` | 2 |
| `sc_recv_callback_broadcast` | 8 | `sc_sniffer_cb` | 2 |
| `sc_is_sync_frame` | 8 | `sc_smartconfig_restart_local` | 2 |
| `KISS_Find_channel_trans` | 8 | `sc_set_key`, `sc_dec_to_bin` | 2 each |
| | | `sc_ciper_type_transfer`, `sc_add_bss`, `KISS_Init_guide_glob` | 2 each |

Each site is one-way in today's oracle: either in the verifier's exemption table, or a site whose
other outcome only the wave49 "NULL OSI adapter / log slot" beyond-domain cases reach.

## Method

**Candidates.** 459 sites: every one-way site of the 29 whole+partial libsmartconfig bodies
(`tools/regress.py` report), plus every beyond-domain site from the receipts.

**Class A by two independent tools:**
- review 05's `rd.py` (reaching definitions; jump-table edges from `.rela.rodata`; `auipc t1` +
  `jr t1` tail calls) classifies 143 candidates as class A;
- review 06's `bslice.py`, a per-site backward slice run by `run_all.py` over every one of the
  archive's 703 zero tests, approves the same 143 candidates, site for site;
- 124 of them are in this package (see Direction).

**Class B.** `rd.py` classifies 143 candidates as class B. Review 05's `pairing.py` pairs every
packaged class A site with a packaged class B site whose +332 base comes from the same
`g_osi_funcs_p` load (`out/pairing.txt`: 124 paired, 0 unpaired).

**Direction**, checked against the oracle's per-case edges (`regress.py --case-edges`, in-domain
cases only):
- at every packaged site the non-NULL arm is observed and the NULL arm never is;
- 38 further A/B sites are left out because no in-domain case reaches them yet. Their live arm needs
  a case first, so they stay with the case work.

**Tool checks on a new archive.** The tools were reviewed on libmesh only, so:
- review 06's `controls.py` was re-run on libmesh: 348 sites, each asserted APPROVE (the
  known-positive check), and 8 synthetic mutations per site, all rejected. Its output
  (`out/controls-libmesh-rerun.txt`) is identical to the shipped `controls-output.txt`.
- The libmesh and libsmartconfig members were re-extracted from the pinned archives (hashes match
  the pins), and `fn2obj` was regenerated (`out/fn2obj-libsmartconfig.txt`).

## Effect if approved

With these sites, 15 bodies have no unproven one-way site left and go partial → strong:
- `KISS_Get_sequ_data`, `KISS_Init_guide_glob`, `KISS_Init_Glob_Trans`, `KISS_Find_channel_end`;
- `sc_is_sync_frame`, `sc_set_key`, `sc_dec_to_bin`, `sc_ciper_type_transfer`, `sc_sniffer_cb`,
  `sc_smartconfig_restart_local`, `sc_add_bss`, `sc_system_init_done`;
- `TOUCH_Find_sync_ht20_end.constprop.0`, `TOUCH_v2_init_glob`, `esp_smartconfig_get_rvd_data`.

The other 14 keep non-guard one-way sites, which are the case work.

## Scope

Retail code only; no memory corruption; the domain sentence above.

## Tools and regeneration

- `tools/review-05/` (`rd.py`, `storescan.py`, `pairing.py`) and `tools/review-06/` (`bslice.py`,
  `run_all.py`, `controls.py`) are shipped unchanged, apart from the SPDX header and the
  "written by" line. `tools/SHA256SUMS` holds the hashes of the copies lane 1 handed over.
- `bslice.py` needs pyelftools (`uv run --with pyelftools`) and the ESP-IDF toolchain on PATH.
- `run_all.py` and `controls.py` read `fn2obj.txt` (one `function<TAB>member.o` line per defined
  FUNC symbol) and `../blind/sites-neutral.json` (`[{body, site, test}]`) from the working directory.

The commands:

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p sc/ar sc/run sc/blind && (cd sc/ar && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    for o in sc/ar/*.o; do riscv32-esp-elf-readelf -sW $o | awk -v O=$o '$4=="FUNC" && $7!="UND" {print $8"\t"O}'; done > sc/run/fn2obj.txt
    # sc/blind/sites-neutral.json: the candidate sites (regress one-way sites + receipts' beyond_domain_sites)
    (cd sc/run && uv run --with pyelftools python ../../tools/review-06/run_all.py ../../tools/review-06)
    python3 tools/review-05/rd.py sc/ar sc/blind/sites-neutral.json sc/rd-out.tsv
    python3 tools/review-05/pairing.py sc/ar ok-sites.json ok-rd.tsv
    RD_SYM=g_osi_funcs_p python3 tools/review-05/storescan.py storescan $(the 17 pinned archives)
