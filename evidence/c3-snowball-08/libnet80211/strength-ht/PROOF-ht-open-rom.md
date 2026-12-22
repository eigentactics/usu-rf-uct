<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-ht-open-rom: guarded-argument sites of the "open-ROM" bodies, with their ROM callers counted

Author: strength-ht2 (libnet80211 fan-out), 2026-12-20. Approved by independent review 56
(2026-12-20, all 6 sites; changes C1–C4 applied here: the true ROM read sets, the ROM `sta_input`
and `ieee80211_encap_esfbuf` copies, a comment-free CFG `romslots.py`, the complete flash list).
The entries are in `tools/infeasible_sites.json`.

Archive: `libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`,
member `ieee80211_ht.o`. ROM ELFs: C3 rev0, rev3 and rev101 from esp-rom-elfs (first 16 hex digits of
each sha256 are in `romslots/results.txt`). The method is the same as review 52's
PROOF-ht-guarded-args (`guardnn/`, approved). What is new here is the ROM side.

## Sites

| Body | Site | Instruction | ROM-bound (`esp32c3.rom.ld`) | Other one-way sites |
|---|---|---|---|---|
| `ampdu_dispatch_as_many_as_possible` | 0xa | `beqz a0` (after `addi sp` and four `sw`) | yes, 0x4000182c | 0x12 (below) |
| `ampdu_dispatch_as_many_as_possible` | 0x12 | `bnez a1` (`a1` only read, by `mv s2,a1`, at 0xe) | yes | none |
| `ampdu_dispatch_all` | 0xa | `beqz a0` (after `addi sp` and four `sw`) | yes, 0x40001828 | 0x12 (below) |
| `ampdu_dispatch_all` | 0x12 | `bnez a1` (`a1` only read, by `mv s0,a1`, at 0xe) | yes | none |
| `ieee80211_ampdu_request` | 0x16 | `bnez a0` (before it: `lui`/`lw` of a5, `addi sp`, `sw`) | no | none |
| `ieee80211_ampdu_reorder` | 0x18 | `beqz a0` (after `addi sp` and eleven `sw`) | no (the line is commented out) | 0x1c (open) |

If approved:
- `ampdu_dispatch_as_many_as_possible`, `ampdu_dispatch_all` and `ieee80211_ampdu_request` become
  `strong`.
- `ieee80211_ampdu_reorder` gains a reviewed site but stays `partial`.

## Claim

In every in-domain execution, each body is entered with the tested parameter non-NULL.

## Argument

1. **Flash callers.** These come from `guardnn/callers.py` over all 17 pinned archives, listed in
   `guardnn/results.txt` under "PROOF-ht-open-rom.md".
   - `ampdu_dispatch_as_many_as_possible`: one call, from `ieee80211_ampdu_reorder`
     (`.wifirxiram.46` +0x162). Both `a0` and `a1` are NN.
   - `ampdu_dispatch_all`: two calls, from `ieee80211_ampdu_reorder` +0x1f4 and +0x256. `a0` and `a1`
     are NN at both.
   - `ieee80211_ampdu_request`: three calls, all with `a0` NN:
     - `ieee80211_encap_esfbuf` (`.wifi0iram.20` +0x502);
     - `esp_test_sta_create_addba` +0x38;
     - `esp_test_ap_create_addba` +0x80.
   - `ieee80211_ampdu_reorder`: two calls, `hostap_input` +0x5de and `sta_input` (`.wifirxiram.55`
     +0x510). `a0` is NN at both.

   For each body, the only other relocations are `net80211_funcs_init`'s HI20/LO12 address
   formation. It stores the address into the heap table that `net80211_funcs` points to, at:
   - +76 for `ampdu_request`;
   - +92 for `ampdu_reorder`;
   - +136 for `ampdu_dispatch_as_many_as_possible`;
   - +144 for `ampdu_dispatch_all`.

   There are no `MID` references, meaning none from another section into any body at a non-zero
   offset (the review-52 C2 extension).
2. **No flash code reads those slots.** `romslots/romslots.py flash` runs over every member of the
   17 pinned archives (`romslots/results.txt`, "flash" block). It seeds on the 20
   `R_RISCV_LO12_I net80211_funcs` pointer loads and follows them over each function's CFG.
   - The slot reads are 132, 192, 196, 200, 204, 208 and 212, in these functions:
     - `ampdu_dispatch`, `ap_rx_cb` and `wifi_nvs_cfg_init` (132);
     - `wifi_mode_set` (192, 196);
     - `wifi_stop_process` (196);
     - `_do_wifi_start` and `ieee80211_hostapd_beacon_txcb` (200);
     - `_do_wifi_stop` and `wifi_restart_process` (204);
     - `wifi_disable_pmf_config_process` (200 and 204, two loads);
     - `wifi_softap_set_config` (200, 204);
     - `wifi_set_config_process` (208);
     - `esp_wifi_get_config` (212).
   - The only other escape of the pointer is `net80211_funcs_deinit` passing it to `free`.
   - `net80211_softap_funcs_init` writes slots 132 and 184–212. `net80211_funcs_init` stores the
     table pointer (LO12_S).
   - No flash code reads 76, 92, 136 or 144. This agrees with review 56 (F4).
3. **ROM reads of the slots.** `romslots/romslots.py rom` is a may-dataflow over each ROM function's
   CFG, using no objdump comments. It finds the table address 0x3fcdf86c by constant tracking
   (lui/auipc/addi/mv), so both forms are covered: `lw rX,-1940(rB)` and `addi rA,rB,-1940`
   followed by `lw rX,0(rA)`. It follows the pointer through registers, stack spills and loops.
   With `--lo12seed`, any `lw ...,-1940(·)` or `addi ...,-1940` is also seeded, whatever its base;
   that run finds the same reads of these slots. The reads, identical to review 56's F1, are:

   | Slot (body) | rev0 | rev3 | rev101 | ROM reader (copy) |
   |---|---|---|---|---|
   | 76 (`ieee80211_ampdu_request`) | 0x40044170 | 0x4004495e | 0x400468fe | `ieee80211_encap_esfbuf` |
   | 92 (`ieee80211_ampdu_reorder`) | 0x4004479c | 0x40044fca | 0x40046e7a | `sta_input` |
   | 136 (`ampdu_dispatch_as_many_as_possible`) | 0x40044f2c | 0x40045758 | 0x400472a8 | `ieee80211_ampdu_reorder` |
   | 144 (`ampdu_dispatch_all`) | 0x40044e02, 0x40044eb8 | 0x4004562e, 0x400456e4 | 0x40047364, 0x400473c2 | `ieee80211_ampdu_reorder` |

   Each read is followed by a `CALL-THROUGH` of the loaded value. So every one of the four bodies has
   ROM callers *in code*. The argument therefore rests on step 4: none of those ROM readers can run.

   The tool also reports where the pointer escapes into argument registers at calls. In every case
   the escaping register is the base of a slot load just before an indirect call. Review 56 (F1)
   checked the flash callees for those registers and found none that reads them as a value. No other
   tool here repeats that check, and it does not affect the conclusion, because every reader in the
   table is unreachable.
4. **The ROM readers never run.** In each revision, `romslots/results.txt` covers the ROM copies of
   `sta_input`, `ieee80211_encap_esfbuf`, `ieee80211_ampdu_reorder`, `ampdu_dispatch`,
   `ampdu_dispatch_all`, `ampdu_dispatch_as_many_as_possible`, `ampdu_dispatch_upto` and
   `ieee80211_ampdu_start_age_timer`, and their `__call_` stubs:
   - **Instruction references** (`romaddr.py`, ignoring objdump comments): the only direct
     jump/call/branch to any of these addresses is each stub's own `j` to its copy. No `auipc` pair
     resolves to one, and no `lui` could form the high part of one.
   - **Data references** (`romwords.py`): no 32-bit word in any loaded section, at any 2-byte
     alignment, equals any of these addresses.

   So a copy runs only if image code links to its stub address through the C3 ROM linker scripts:
   - `sta_input`:
     - ESP-IDF binds only `rom_sta_input = 0x40001870` (`esp32c3.rom.ld`).
     - `sta_input = rom_sta_input` is commented out in `esp32c3.rom.eco3.ld`, and
       `sta_input = 0x40001870` is commented out in `esp32c3.rom.eco7.ld`.
     - No pinned archive member (`nm` over all 17) and no ESP-IDF source, header or linker file
       (`grep -rlw` outside the C3 ROM scripts) names `rom_sta_input`.
     - `net80211_funcs_init` stores the flash `sta_input` into slot 88, so ROM pp code reaches the
       flash body.
   - `ieee80211_encap_esfbuf` and `ieee80211_ampdu_reorder`: their lines are commented out in
     `esp32c3.rom.ld` (and `ieee80211_encap_esfbuf` also in `esp32c3.rom.eco7.ld`). Every image
     links the flash bodies.
   - `ampdu_dispatch_all` and `ampdu_dispatch_as_many_as_possible` are ROM-bound. The caller set by
     the 2026-12-18 ruling is the `C3_ROM_OVERRIDE` image, where `tools/rom-override/bodies.json`
     binds both names to the image's bodies. Their ROM copies don't read the slots at issue. The
     readers of 136 and 144 are in the ROM copy of `ieee80211_ampdu_reorder`, which no override
     setting binds. So review 56 (F6) found the earlier `ONLY`/`EXCLUDE` caveat unnecessary.

   So none of the ROM readers in step 3 can run in any image:
   - `ieee80211_ampdu_request` and `ieee80211_ampdu_reorder` have no ROM caller that can run;
   - `ampdu_dispatch_as_many_as_possible` and `ampdu_dispatch_all` have none either.

   Step 1 is the whole caller set of each body.
5. **ESP-IDF sources.** `grep -rlwI` over `components/`, `examples/` and `tools/` (excluding `.a`)
   finds the dispatch and reorder names only in ROM linker scripts. For C3 that is
   `esp32c3.rom.ld`, already covered by step 4; S3's script is irrelevant. It finds
   `ieee80211_ampdu_request` nowhere.

## Domain points

- **Register facts only**, as in review 52. The verdicts do not depend on memory contents,
  concurrency, callbacks, faults or retail UB. Copy tracking (strength-ht2) is used once:
  `ampdu_dispatch_as_many_as_possible` passes `s2`, a copy of its guarded `a1`, to
  `ampdu_dispatch`. That call is not claimed here.
- **Embargo.** The `ampdu_dispatch*` and `ieee80211_ampdu_reorder` arguments are reorder-state
  pointers, tested for NULL. No frame field is involved, and the callers here are on the data
  receive path (`sta_input`, `hostap_input`, through `ieee80211_ampdu_reorder`), not the BA/ADDBA/BAR
  action path. `ieee80211_ampdu_request` is the send-side request. Both are covered by the
  coordinator's ruling recorded in `COORDINATOR-NOTES.md` as "2026-12-20 ruling: embargo scope for
  entry NULL tests and data-path sites".

## Not claimed (recorded in README.md)

- `ampdu_dispatch` 0x0: every flash call passes NN `a0`, but one caller is `ampdu_dispatch_upto`,
  which the BAR handler `ieee80211_process_bar_info` also calls. Held for the coordinator. The body
  stays `partial` anyway because of 0x6, a heap-field re-read.
- `ampdu_dispatch_upto` 0x18 and 0x1c: one caller is `ieee80211_process_bar_info`, on the BAR
  receive path (0x18's `a0` is NOT-NN there). Held.
- `ieee80211_ampdu_reorder` 0x1c: `a1` is the entry `a1` of `sta_input` and `hostap_input`, which the
  rx path reaches through `net80211_funcs` slots 88 and 132 from ROM and libpp. Open-caller.
- `ieee80211_ampdu_start_age_timer` 0x18 tests the global byte `g_ic`+584, not an argument. Its
  flash callers (`ieee80211_ampdu_age_all`, `ieee80211_ampdu_reorder`) do not guard it. It is
  analysis debt: it needs an anchor-aware writer census and a deinit race analysis.

## Reproduction

    ARS=$(grep -v '^#' ../../../../tools/c3-radio-archives.sha256 | awk '{print "'$HOME'/esp/esp-idf/"$2}')
    (cd guardnn && ./results.sh $ARS > results.txt)
    ROMDIR=<esp-rom-elfs dir> PY=<ESP-IDF python with pyelftools> romslots/run.sh $ARS > romslots/results.txt
