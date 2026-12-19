<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 26: 248 class A/B log-guard sites in libsmartconfig (C3 snowball 07)

Reviewer: an independent Claude subagent, 2026-12-18. I froze my per-site verdicts in
`reviewer/verdicts-before-proofs.txt` (sha256 `04a009a1...86dcaf`) before I opened `proofs/`.

Archive: `libsmartconfig.a`, sha256 `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`, matching the
pin. All 17 pinned archives pass `sha256sum -c`.

## Verdict

| | Sites |
|---|---|
| Claimed | 248 (124 A + 124 B, 24 bodies) |
| Approved | **247** (`approved-sites.txt`) |
| Rejected | **1**: `esp_smartconfig_get_rvd_data` 0x28, class A (`rejected-sites.txt`) |
| Claimed sites my scanner did not find | 0 |
| Class, NULL-arm, or instruction disagreements | 0 |
| A/B sites I found that the claim omits | 98 (49 A + 49 B, 14 bodies; `reviewer/omitted-by-proof.txt`) |

### The rejection depends on the domain wording

`esp_smartconfig_get_rvd_data` is a public API declared in `esp_smartconfig.h` with no documented precondition.
`libsmartconfig` calls it directly. It does not go through `esp_wifi_ipc_internal`, so nothing checks
`wifi_init_completed`.

Its first instruction tests `g_SC_Select` (`sc_sniffer.o`, `.data`). That variable starts at **2**. Its only
writer is `esp_smartconfig_set_type_local`, which runs through IPC, so only after init. Before `esp_wifi_init`
the test therefore always goes to the "not ESPTouch v2" error log at 0x1e:
- 0x1e/0x22 load `g_osi_funcs_p`, which is still 0 because `wifi_osi_funcs_register` writes it only when it is
  NULL.
- 0x28 `beqz a5,56` is then **taken**: the NULL arm. The function returns -1 and logs nothing.

This path is deterministic. It is not the narrow preemption race in review 05's caveat C1.

- **Under the brief's domain** ("a normally booted app calling public APIs"): the NULL arm is reachable, so I
  reject the site.
- **Under the proof's domain sentence**, which adds "the call containing the site was entered after that
  return" (review 05's C1 tightening): the site is one-way. I would approve it there, but the clause carries
  real weight for this site, unlike in libmesh.

Consequences:
- The proof promotes `esp_smartconfig_get_rvd_data` from partial to strong. Any such record should state this
  dependency.
- A C replacement of that body must keep the NULL test. Without it, a pre-init call would crash instead of
  returning -1.
- Its paired B site, 0x2e, is fine: reaching it requires a non-NULL `g_osi_funcs_p`, which happens only after
  registration.

This is the only body with a site that can run before `esp_wifi_init`. Every other public entry point either
contains no site or reaches one only through IPC. Details are in "Pre-init reachability" below.

## Method (step 1, before reading the proofs)

`reviewer/scan.py` is my own scanner. It runs a forward abstract interpretation over each function section of
whole-member `objdump -dr --no-show-raw-insn` output. All 102 functions sit in their own sections at offset 0.

**Lattice.** Each register and each sp-relative stack slot holds a powerset of tags:
- `HI`: `lui` with `R_RISCV_HI20 g_osi_funcs_p`, addend 0;
- `ADDR`: `HI` plus a relocated `addi`/`mv` with `LO12_I g_osi_funcs_p`;
- `G@pc`: `lw rd,0(HI)` with exactly one non-RELAX `LO12_I g_osi_funcs_p` relocation, or an unrelocated
  `lw 0(ADDR)`;
- `S@pc`: an unrelocated `lw rd,332(G)`;
- `SLOT(off)@pc`: any other offset from `G`;
- `O`: anything else.

The join is a union, so the analysis is path-sensitive in the "every path" sense. A site is class A only if the
tested register's set is entirely `G`, and class B only if it is entirely `S`. Anything mixed counts as a
near-miss.

**Transfer rules:**
- Calls (`jalr`, `call`) set `ra`, `a0`–`a7` and `t0`–`t6` to `O`. The s-registers survive, per the psABI.
- An unrelocated `mv` copies the value. A relocated `mv` is an `addi %lo`.
- Spills are tracked by sp offset, with `addi sp` rebasing. A store of any width that overlaps a slot kills it.
- If the function ever takes the address of sp, every non-sp store and every call clears the stack map.
- An unknown mnemonic kills all state. Function entry is all `O`.

**CFG:**
- Branch targets come from the `BRANCH`/`RVC_BRANCH`/`JAL`/`RVC_JUMP` relocation label. I cross-checked them
  against objdump's printed target: 0 mismatches. Assembler-resolved short branches use the printed target.
- `auipc t1`+`jr t1` with `R_RISCV_CALL` is a tail call.
- Any other `jr` jumps to every label of the function's section that a non-text relocation references (jump
  tables).
- `libsmartconfig` has no data-to-text relocations. Its only non-text relocations are two `.LC` string
  pointers, so every `jr` there is an indirect tail call.

**Results.** The scan covers all conditional branches in the 8 members:
- 173 class A and 173 class B sites in 34 bodies.
- Near-misses: **0**. No zero test checks another osi slot, and no tested register mixes a `G`/`S` value with
  any other value. `G` loads that feed other slots, such as +176, +340 and +368, are called without a NULL
  test.
- NULL arm: taken at 166 `beqz` A sites and fallthrough at 7 `bnez` A sites. All 173 B sites are `beqz`, taken.
- Pairing: every B site pairs with the nearest preceding A site that tests the same `g_osi_funcs_p` load.
  - Five loads are each tested twice, through two code paths, in `sc_is_sync_frame` and `TOUCH_Deal_with`.
    `TOUCH_v2_init_glob` 0x30/0x36 merges two loads (0x2c and 0xca), both `G`.
  - Result: 173/173 paired.

## Controls (`reviewer/controls.py`, `reviewer/controls-output.txt`)

Each mutation is applied to a copy of every real site (346 sites):
- Inserted code takes over the site's pc, so branch edges into the site also pass through it.
- A first version did not do this. Seven sites that are branch targets then passed vacuously. I fixed the
  harness and did not change the scanner.

| Mutation | Result |
|---|---|
| Unmutated, still A / still B | 173/173, 173/173 |
| M1: `LO12_I` symbol on the G load changed to `SC_TAG` (different global) | 346/346 rejected |
| M2: G-load displacement 0 changed to 4 | 346/346 rejected |
| M3: call inserted between load and test, caller-saved register | 178/178 rejected |
| M3s: same, callee-saved register (should stay accepted) | 168/168 accepted |
| M4: spill, partial overwrite of the slot (`sb`), reload | 346/346 rejected |
| M4+: spill, clobber the register, reload from the intact slot (should stay accepted) | 346/346 accepted |
| M4c: spill, stack address escapes into a call, reload | 346/346 rejected |
| M5: extra path that skips a redefinition (merge) | 346/346 rejected |
| M6: B slot offset changed from 332 to 336 (wrong slot) | 173/173 rejected |
| M7: B slot load from a different base register | 173/173 rejected |
| M8: A `HI20` symbol changed to another global | 173/173 rejected |

**Known positives (libmesh, `reviewer/libmesh/`).** On libmesh my scanner finds 688 class A and 688 class B
sites. Against review 06's `all-branches.tsv` (4,269 zero tests), it gives 0 site-level disagreements on
APPROVE (A). All 214 bodies have equal counts, for example:
- `_mesh_find_root_competitor`: 5 = 5;
- `print_txupQ_pending`: 4 = 4.

The 688 B sites also match review 06's count of 688 +332 slot loads.

## Single writer and the slot value

All relocations against `g_osi_funcs_p` in the 17 pinned archives (`reviewer/writers/refs.txt`):
- 1,388 `lui` with `HI20`;
- 2,770 `lw rd,0(x)` with `LO12_I`;
- 1 `sw` with `LO12_S`.

There are no `addi`/`mv` address-taken references and no `R_RISCV_32`. The only store is
`wifi_osi_funcs_register` 0x60 in `libnet80211.a` `ieee80211_api.o`, which writes only if:
- the current value is NULL;
- the argument is non-NULL;
- `_version` is 9;
- `_magic` (+476) is `0xdeadbeaf`.

The only symbol at `0x3fcdf954` in `components/` is `esp32c3.rom.ld:828`. No relocation against the neighbouring
ROM data symbols uses an addend. Nothing ever clears the pointer, including deinit.

The caller is `esp_wifi_init_internal`, which passes `config->osi_funcs`:
- `WIFI_INIT_CONFIG_DEFAULT` sets this to `&g_wifi_osi_funcs` (`esp32c3/esp_adapter.c`). That table sets
  `._log_write = esp_log_write_wrapper`, an unconditional static function.
- I compiled `offsetof` with an empty sdkconfig, which gives the C3 branch of the `#if`s: `_log_write` = 332 and
  `_magic` = 476. The magic offset matches `lw a2,476(a0)` in the register function.
- `esp_wifi_init_internal` sets init state 3, which `wifi_init_completed` checks, only after registration
  succeeds.

Domain caveats, which the proof's sentence ("default, unmodified OS adapter") already excludes:
- the public `esp_wifi_init` accepts any `osi_funcs` table with the right version and magic;
- `g_wifi_osi_funcs` is a non-const exported global;
- `esp_wifi_remote` has a weak zero `g_wifi_osi_funcs`, which does not apply to native C3 Wi-Fi.

## Pre-init reachability

- No other pinned archive references any of the 98 global symbols in `libsmartconfig`.
- In the ESP-IDF sources, only `esp_smartconfig_internal_start` and `esp_smartconfig_internal_stop` are
  referenced, from `smartconfig.c`.
- The public wrappers `esp_esptouch_set_timeout`, `esp_smartconfig_set_type` and `esp_smartconfig_fast_mode`,
  and the internal `sc_smartconfig_restart`, `sc_channel_timer_cb` and `restart_delay_cb`, all forward
  `*_local` through `esp_wifi_ipc_internal`. That function returns an error unless `wifi_init_completed()` holds.
- The other address-taken bodies are registered only by smartconfig bodies that are already running after
  start: `sc_PackCallback`, `sc_wifi_scan_done`, `sc_channel_timer_cb` and the timers.
- `esp_smartconfig_get_version` and `esp_smartconfig_get_type` are direct but contain no site.
- `esp_smartconfig_get_rvd_data` is direct and contains sites. This is the exception above.

## Comparison after step 3 (`proofs/.../logguards/`)

- All 248 sites in `out/sites.tsv` appear in my scan with the same class, NULL arm (244 taken, 4 fallthrough)
  and instruction.
- Their `bslice-sites.tsv` approves exactly the 124 A sites. It rejects the 124 B sites, which is the expected
  output of a class A tool.
- The proof's store scan (`out/stores-g_osi_funcs_p.txt`) finds the same single direct store.
- The only disagreement is the domain point above. I reached it independently.

**Omitted sites.** My extra 98 sites lie outside the proof's candidate pool, which is limited to the oracle's
one-way sites in 29 bodies plus the 38 sites it deliberately set aside. They fall in 14 bodies, for example
`sc_recv_callback_ht40_ctrl` (18), `KISS_Find_channel_direct` (16), `sc_recv_completed` (16) and
`TOUCH_Find_sync_ht40` (10). All 98 are clean A/B sites in post-start bodies. This is not an error in the claim.

**Method notes on the proof:**
- It reuses reviews 05 and 06's tools unchanged, and its libmesh control rerun only shows that those tools
  still work on libmesh.
- Its pre-init statement rests on the domain sentence and not on a reachability argument. That is how the
  `esp_smartconfig_get_rvd_data` path went unnoticed.

## Files

- `reviewer/scan.py`, `reviewer/controls.py`, `reviewer/scan.tsv`, `reviewer/controls-output.txt`
- `reviewer/verdicts-before-proofs.txt`, `reviewer/omitted-by-proof.txt`
- `reviewer/libmesh/scan-libmesh.tsv`, `reviewer/writers/refs.txt` and `reviewer/writers/off.c`

To reproduce, run these in `reviewer/` after `source ~/esp/esp-idf/export.sh`:
```
python3 -I scan.py scan.tsv sc_*.dis
python3 -I controls.py scan.tsv sc_*.dis
```
