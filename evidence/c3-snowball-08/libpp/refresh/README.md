<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp: refreshed census of the partial bodies' one-way sites (pp-refresh, 2026-12-21)

**Question.** At main 046e03f5, 14 libpp.a entries are `partial`, with 27 one-way branch sites between
them. libpp strength (`../strength/census.json`, claude/pp-strength) classified them at 5a37421b,
before several 2026-12-21 tools and rulings. Which sites close now, and do the approved ones still
stand on the current tools? This applies the libnet80211 refresh method
(`../../libnet80211/refresh/`) to libpp.

**Inputs used.**
- `tools/regress.py --keys --case-edges` over the 14 bodies on a build host (14/14 accepted; every
  receipt's branch coverage equals the ledger's) and `tools/partial_classes.py` for the class letters
  (a 10, b 10, u 7).
- `tools/infeasible_sites.json`; `libpp/dispositions.json`; `libpp/refscan.py`.
- `slots.py` (this directory): a flow-insensitive `pp_wdev_funcs` slot-reader census, ROM and
  flash. It generalises desk-4's `fnslots.py` to any slot and also scans the flash archives. This
  follows the 2026-12-21 note that window-based slot scans undercount.
- `gpm_stores.py` (this directory) and `proofs2/cg.py`: the writers of `g_pm`+11 and `g_pm`+15 and
  the contexts they run in. `globals/globflow.py` was also started, but did not finish (below).
- A full regrade, `tools/regress.py --archive libpp.a`, on the same host: 920/920 accepted, after
  regenerating the `ppTxFragmentProc` search pool from `oracle/case-manifest.json`. A
  `tools/ledger_sync.py` dry run on that report has nothing to apply. So the 14 bodies are exactly
  libpp's partial set: no strong body grades partial today.
- Rulings through COORDINATOR-NOTES 2026-12-21, including the claims-audit rules for held material.

## Outcome

[census.json](census.json) lists every site, with its regress class letter, the outcomes reached,
any beyond-domain reason, the class and a note. `build_census.py` regenerates it from the regress
receipts. It fails if any site is unclassified.

| Class | Sites | What it means here |
|---|---:|---|
| closed: case | 0 | none (below) |
| approved | 7 | reviewed infeasible (reviews 14, 34, 43, 46). This pass re-checks 5 of them (below). ppTxPkt 0x16c and 0x1b0 rest on `ppMapTxQueue`'s return set (M') and were not re-run. |
| no-c3-caller (body) | 4 | `ppAddTimCount` (3 sites) and `wDev_IndicateAmpdu` (1): terminal dispositions, re-confirmed |
| proof for review / proof candidate | 0 | none |
| debt: heap points-to / debt: global writer census | 0 | none |
| open-caller / open | 0 | none |
| disabled-by-esp-idf | 0 | none |
| withheld | 16 | held (private); see coordinator. Counts only: 1 held body, 7 bodies whose one-way sites are all held, and held sites in other bodies. |

(The counts come from census.json; regenerate it to check.)

**Nothing closes in this pass, and the ledger is unchanged.** Every site that is not held is
either already approved or belongs to a no-c3-caller body, so a new case or proof could only target
a held site. No body can become strong in this pass.

## Re-checks of the approved sites (2026-12-21 tools)

- **Slot readers (ppTxPkt 0x130, ppRxFragmentProc 0x66, pm_coex_tbtt_process 0x7c/0x11e).** The
  slot offsets come from the stores in `wdev_funcs_init`: `ppTxPkt` is at +172, `ppRxFragmentProc` at
  +432, `pm_coex_tbtt_process` at +628, and `ppRxPkt` (the positive control) at +360. Results are in
  [slots.txt](slots.txt).
  - **+172:** in rev0, rev3 and rev101, the only real readers are ROM `ieee80211_output_pending_eb` and
    `ieee80211_output_process`, the two that review 14 names. The other hits, in
    `wDev_ProcessRxSucData` (3 in rev0, 3 in rev3, 1 in rev101), are false positives of the
    flow-insensitive scan: each is a `g_lmac_cnt_ptr` counter increment (`lw` +172, `addi` 1, `sw`
    +172, with the base loaded from `g_lmac_cnt_ptr` just before).
  - **+432:** ROM `ppRxPkt` only, in all three revisions, as in review 34's argument.
  - **+628:** ROM `pm_tbtt_process` only.
  - **Control:** +360 finds ROM `ppTask` and `esf_buf_alloc_dynamic` in each revision.
  - **Flash:** the 17 pinned archives contain no slot read. Their only references to the table
    pointer are the stores in `wdev_funcs_init` and `wdev_funcs_deinit`.
- **Writer sets of g_pm+11 (pm_handle_tbtt_interval 0x24) and g_pm+15 (pm_coex_tbtt_process
  0x11e).** See the next section.
- **Dispositions.** `refscan.py ppAddTimCount wDev_IndicateAmpdu ppTxPkt` finds 0, 0 and 7 outside
  references (`ppTxPkt` is the control).

## g_pm+11 and g_pm+15 writers

`g_pm` is a 584-byte `.bss` object in `pm.o`, so these are global fields, not heap fields.
- **Direct stores.** [gpm_stores.py](gpm_stores.py) is an anchor- and addend-aware direct-store scan
  (`g_pm` from any member, and `pm.o`'s `.LANCHOR0`). Its output is
  [gpm-stores.txt](gpm-stores.txt).
  - **+11:** six stores, `pm_parse_beacon` ×3, `pm_start`, `pm_stop` and `pm_attach`. These are
    exactly the six writers that review 43 lists for 0x24.
  - **+15:** seven stores, in `pm_attach`, `pm_disconnected_start`, `pm_off_channel` ×2,
    `pm_on_channel` ×2 and `pm_start`.
  - It does not follow pointers through memory or calls, so the store lists are lower bounds;
    escapes are what globflow below is for.
- **Contexts of the +15 writers** (`proofs2/cg.py ctx` over the 17 pinned archives). Every root of
  these five functions is an IPC handler, a net80211 slot, an ieee80211 timer or a callback
  registered by Wi-Fi code. The registered callbacks are scan, off-channel, ROC, mesh beacon parse,
  the OBSS-scan esp_timer (reachable only through the esp_private HT2040 ioctl, ruling 2026-12-19),
  and the compiled-out WAPI and FTM paths. No public API is a direct root. ESP-IDF C names
  `pm_start` and `pm_stop` only in `coexist_debug.c`'s address table, under the non-default
  `CONFIG_ESP_COEX_GPIO_DEBUG` (as in the 2026-12-21 pt-channels ruling). This matches review 46's
  premise, "ppTask or the esp_timer task". (The root list names held bodies, so it is not shipped;
  the command is below.)
- **globflow, not finished.** `globals/globflow.py` over libpp.a with the ROM linker-script names,
  targets `g_pm:11-11` and `g_pm:15-15`, ran for 60 minutes on a build host without reaching its
  fixpoint and was stopped. A second run over all 17 archives plus the ROM ELFs ran for 62 minutes
  and was also stopped. The globals lane's all-archive run did not finish either. So this pass
  re-checks the direct writer lists but not the escape rows (addresses of `g_pm` fields passed to
  calls or stored in memory, including `g_pm_ptr`, which `wdev_data_init` sets for ROM).
  Review 43's reviewer ran its own may-dataflow scan, with escapes, seeded callee arguments and ROM
  through `g_pm_ptr`, so the approvals stand as reviewed. A finished globflow run is the remaining
  independent check. Under the 2026-12-21 A-EXT ruling it would also show whether any of those
  escapes reach code outside the model (OS-adapter timer calls on interior `g_pm` timers are
  candidates).

## Notes for the coordinator

- **A stale verifier comment.** `oracle/rv32/case_families/wave41.py` (`ppRxFragmentProc`) says that
  no ROM revision calls through `pp_wdev_funcs`+432, and its NULL-argument label text says "no ROM
  caller of the table slot". In fact ROM `ppRxPkt` reads +432 and calls it (`lw a5,432(a5)`,
  `jalr a5`) in rev0, rev3 and rev101. Review 34's approved argument already covers that ROM
  caller, so the label stands; only its text is wrong. The file is a hashed verifier input, so this
  is left for the next hash-changing batch.
- **The earlier census names held sites.** `../strength/census.json` (pp-strength) names held sites
  next to their bodies. The claims-audit branch already scrubs it, so this lane leaves it alone. This
  census supersedes it for current counts.

## Commands

    # receipts and case edges (KEYS: the base commit's 14 libpp partial keys; build host with
    # ESP-IDF v6.1.1, after tier 2's build and the generated tables of oracle/README.md)
    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    # needs the untracked held list local/embargo/pp-refresh-held.json (from the coordinator)
    python3 -B evidence/c3-snowball-08/libpp/refresh/build_census.py PC.json RC > census.json
    # slot readers (listings are not committed)
    for r in 0 3 101; do riscv32-esp-elf-objdump -d ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev${r}_rom.elf > rom$r.dis
      python3 -I evidence/c3-snowball-08/libpp/refresh/slots.py rom rom$r.dis 172 432 628 360; done
    while read h p; do riscv32-esp-elf-objdump -dr $IDF_PATH/$p; done < sdk/c3-radio-archives.sha256 > flash.dis
    python3 -I evidence/c3-snowball-08/libpp/refresh/slots.py flash flash.dis 172 432 628 360
    # g_pm writers and their contexts
    riscv32-esp-elf-objdump -dr $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a > libpp.dis
    python3 -I evidence/c3-snowball-08/libpp/refresh/gpm_stores.py libpp.dis 11 15
    python3 -B evidence/c3-snowball-08/libnet80211/proofs2/cg.py LSTDIR ctx pm_attach pm_disconnected_start pm_off_channel pm_on_channel pm_start
    python3 -B evidence/c3-snowball-08/libnet80211/globals/globflow.py --lst LST --idf $IDF_PATH \
      --archives $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/*.ld \
      --target g_pm:11-11 --target g_pm:15-15 --json gpm.json    # did not finish in 60 min
    # dispositions
    python3 -B evidence/c3-snowball-08/libpp/refresh/../refscan.py OUT.json ppAddTimCount wDev_IndicateAmpdu ppTxPkt
