<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh: the remaining class A/B logging-guard sites (for independent review 40)

Author: C3 snowball 07/08 lane (claude/c3-coex), 2026-12-19. Approved in independent review 40
(`../infeasible-review-40/`): all 136 claimed sites, with the 10 unclaimed decoys rejected. Revision 2
folds in its notes (below). The
classes are the ones reviews 05 and 06 approved for libmesh (`../infeasible-review-0{5,6}/`).
The tools are those reviews' own, run unchanged (`evidence/c3-snowball-07/smartconfig/logguards/tools/`).
Archive: `libmesh.a` as pinned in `sdk/c3-radio-archives.sha256`.

## For the reviewer: blind first

`blind/sites-neutral.json` lists 146 candidate sites (body, offset, the branch instruction), in a
neutral order. Write a verdict for each site before reading `out/`, which holds the author's
classification, pairing and direction tables. Not every listed site is claimed.

## Domain

Review 05's sentence, with review 26's correction:

> After esp_wifi_init() has returned ESP_OK, where every esp_wifi_init() call since the last chip
> reset passed ESP-IDF's default, unmodified OS adapter (WIFI_INIT_CONFIG_DEFAULT: osi_funcs =
> &g_wifi_osi_funcs), and the call containing the site was entered after that return.

A public API called directly before `esp_wifi_init()` is in domain (coordinator ruling,
2026-12-18). Each claim covers only paths entered after `esp_wifi_init()` returned. A public entry
whose guard can run before init needs a pre-init case instead.

## Classes and why the NULL arm is out of domain

- **Class A.** A zero test whose register, on every path, holds a value loaded from
  `g_osi_funcs_p`. The arm taken on NULL needs `g_osi_funcs_p` == NULL.
  - Where the pointer lives: `g_osi_funcs_p` is defined by the C3 ROM linker script
    (`components/esp_rom/esp32c3/ld/esp32c3.rom.ld`: `g_osi_funcs_p = 0x3fcdf954`), not by any
    pinned archive. So no archive has a local alias for it: no `.LANCHOR`, no section symbol. Every
    reference names the symbol, and the anchor-aware reference scan
    (`evidence/c3-snowball-07/anchor-audit/anchorrefs.py g_osi_funcs_p` over the 17 pinned
    archives) is complete by name.
  - Writers: that scan reports exactly one store, `wifi_osi_funcs_register` in `libnet80211.a`
    `ieee80211_api.o` (`sw a0,0(a5)`). Every other reference is an address computation or a load.
    Review 05's store scan agrees (`storescan.py`, `RD_SYM=g_osi_funcs_p`: one `DIRECT-STORE`,
    `wifi_osi_funcs_register` +0x60).
  - In domain, `esp_wifi_init` registers `&g_wifi_osi_funcs` (ESP-IDF
    `components/esp_wifi/esp32c3/esp_adapter.c`; `WIFI_INIT_CONFIG_DEFAULT` sets
    `.osi_funcs = &g_wifi_osi_funcs`), which is non-NULL.
- **Class B.** A zero test whose register, on every path, holds the `+332` slot of a
  `g_osi_funcs_p` load. That slot is `_log_write` in `wifi_osi_funcs_t` (offset computed against the
  v6.1.1 header with `CONFIG_IDF_TARGET_ESP32C3`, as review 33 did). The NULL arm needs a NULL
  `_log_write` in the installed table.
  - In domain the table is `g_wifi_osi_funcs` (`components/esp_wifi/esp32c3/esp_adapter.c`,
    line 581, not `const`), pinned by the domain sentence. Its initializer sets
    `._log_write = esp_log_write_wrapper` (line 665), a non-NULL function address with no
    preprocessor guard around it.
  - In ESP-IDF's C3 sources nothing assigns a field of `g_wifi_osi_funcs`: a grep of `components/`
    finds only the initializer, the `extern` declarations, `WIFI_INIT_CONFIG_DEFAULT` and reads in
    `nan_app.c`. The retail archives reach the table only through `g_osi_funcs_p`. This is the same
    premise reviews 05, 06 and 26 accepted.
- **The log-level guard reads are anchor-aware.** Each guard's register is traced back by
  reaching definitions (review 05's `rd.py`) to a `g_osi_funcs_p` load, or to the `+332` load of
  one. No guard in these bodies reads a log-level variable through a local alias. The only
  pointer the guards read is `g_osi_funcs_p`, which has no aliases (above).

## The claim

The NULL arm of each claimed site is never taken in domain. Which sites are claimed, and their
classes, are in `out/rd-classes.tsv`. Read it only after the blind verdicts.

**Executed or not.** `out/direction.tsv` gives, per claimed site, the outcomes in-domain cases
reach today (`verify.py --case-edges`, beyond-domain cases excluded). Most claimed sites are not
executed by any in-domain case yet: their live arm still needs a case. For those sites an entry
closes only the NULL arm.
- Each such `infeasible_sites` entry carries the note "live arm not yet executed in domain".
- `tools/ledger_sync.py` counts a site toward a body's strength only once it is one-way, i.e.
  executed, so an entry for a never-executed site changes neither strength nor `branch_coverage`
  (`tools/test_ledger_sync.py`, `test_approved_never_executed_site_does_not_count`).
- At every executed claimed site, only the non-NULL arm is observed.

## Author's tool results (`out/`)

- `rd-classes.tsv`: review 05's `rd.py` over all 146 listed sites (body, site, class, register,
  NULL arm).
- `pairing.txt`: review 05's `pairing.py`. Every claimed class B site pairs with a claimed class A
  site whose `+332` base comes from the same `g_osi_funcs_p` load.
- `bslice-summary.txt`: review 06's `run_all.py` (per-site backward slice over every libmesh zero
  test). It approves exactly the claimed class A sites (`APPROVE, True`), and finds no test-text
  mismatch.
- `direction.tsv`: as above.

## Revision 2: review 40's notes

1. **Every `lui` partner followed.** All 1,388 `R_RISCV_HI20 g_osi_funcs_p` sit on `lui`, and
   every `LO12` partner is an `lw` (2,770 `LO12_I`), apart from the one `LO12_S` store
   (`wifi_osi_funcs_register` +0x60). No `addi`/LO12 address of the symbol is formed, and no data
   relocation names it. So no reference forms an address that a later instruction could store
   through.
2. **Stores into the `_log_write` slot through the table pointer.** The reviewer's `osiflow.py
   writers` scanned every store in every code section of the 17 archives. No store goes through a
   value loaded from `g_osi_funcs_p` plus an offset in [329, 336), and no such value is ever stored
   to memory. Each of the 20 stores with a literal offset of 332 has an unrelated base: 15 stack
   frames, `phy_get_romfunc_addr` +0xf6, and the ic/HT struct in `ieee80211_ht_attach` /
   `_deattach`. No call passes the table pointer in a0.
   **ROM.** The C3 rev0, rev3 and rev101 ROM images (esp-rom-elfs) only load `g_osi_funcs_p`
   (`romconst.py`, a constant-propagation scan of every load and store address). The pointer is
   written once, non-NULL, by `wifi_osi_funcs_register`.
3. **Assumption: callees preserve s0–s11 (RISC-V psABI).** Both classifiers (`rd.py` and the
   reviewer's `osiflow.py`) assume it. For 90 of the 136 sites, the `%hi(g_osi_funcs_p)` base is
   held in a callee-saved register across calls, including indirect calls through the OSI table
   into ESP-IDF code. Without the assumption (`RD_NO_PSABI=1`), 46 sites stay class A/B. This is
   standard compiled-code ABI compliance, and the claim depends on it.
4. **Tool limitation (recorded, and fixed in `anchorrefs.py`).** The anchor-aware reference scan
   dropped a `LO12` relocation against a section alias when the alias's addend fell outside the
   object and a later memory offset reached the object (review 40's control: `addi %lo(.LANCHOR0)`,
   then `lw 8(a4)`). It did not matter here, because no archive defines `g_osi_funcs_p`.
   `anchorrefs.py` now lists such address computations as `addr-alias` lines to be followed
   (`tools/test_anchor_audit.py`, `test_anchorrefs_lists_alias_address_outside_the_object`).

## Fences

None of the claimed sites is in `mesh_add_invalid_rc`, `esp_mesh_ap_list_clear`,
`esp_mesh_ap_enqueue` or `mesh_is_last_rc_existing`.

## Scope

Retail code only; no memory corruption; the domain sentence above.

## Regenerating

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    T=evidence/c3-snowball-07/smartconfig/logguards/tools
    mkdir -p m/ar m/run m/blind && (cd m/ar && riscv32-esp-elf-ar x $L/libmesh.a)
    cp evidence/c3-snowball-08/logguards-2/blind/sites-neutral.json m/blind/
    python3 $T/review-05/rd.py m/ar m/blind/sites-neutral.json m/rd-out.tsv
    python3 $T/review-05/pairing.py m/ar CLAIMED.json CLAIMED-rd.tsv
    for o in m/ar/*.o; do riscv32-esp-elf-readelf -sW $o | awk -v O=$PWD/$o '$4=="FUNC" && $7!="UND" {print $8"\t"O}'; done > m/run/fn2obj.txt
    (cd m/run && uv run --no-project --with pyelftools python ../../$T/review-06/run_all.py ../../$T/review-06)
    A=$(awk -v r="$IDF_PATH" '{print r"/"$2}' sdk/c3-radio-archives.sha256)
    python3 evidence/c3-snowball-07/anchor-audit/anchorrefs.py g_osi_funcs_p --archives $A
