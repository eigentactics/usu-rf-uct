<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-sweep2-pmp-guarded-args: entry NULL asserts whose callers dereference the argument first

Author: n80-sweep2 (libnet80211 fan-out), 2026-12-22. **Approved by independent review 78** (2026-12-22, all 4 sites; [REVIEW-78.md](REVIEW-78.md)). The entries are in
`tools/infeasible_sites.json`.

Method: PROOF-refresh-guarded-args (review 66, approved) and PROOF-ht-guarded-args (review 52,
approved), with one added rule, [P-abort-PMP] (audit-a1222/libespnow/PROOF-P-abort-pmp-null.md,
approved by review 70, 2026-12-22). Archive: `libnet80211.a` sha256
`ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`. Callers searched in all 17
archives of `sdk/c3-radio-archives.sha256`.

## Sites

Each site is the body's NULL test of an entry argument: `a0` for the first three, and `a1` for
`ieee80211_ampdu_reorder`. Only prologue stores (`addi sp`, `sw sN`) come before it. In
`ieee80211_ampdu_reorder`, the test of `a0` (0x18) and a copy `mv s2,a1` also come first. So the
tested value is the entry value. The NULL arm calls `wifi_log` and then `j .` (an assert hang).

| Body | Member | Site | Test | Before it | Body's other one-way sites |
|---|---|---|---|---|---|
| `cnx_node_leave` | wl_cnx.o | 0xe | `a0` NULL | `addi sp`, six `sw` | 0x16, 0x1f8 (node/vap points-to debt) |
| `ieee80211_setup_phy_mode` | ieee80211_input.o | 0xa | `a0` NULL | `addi sp`, four `sw` | 0x12 (node points-to debt) |
| `ieee80211_parse_htcap` | ieee80211_ht.o | 0xc | `a0` NULL | `addi sp`, five `sw` | 0xe (`a1` test, open-caller) |
| `ieee80211_ampdu_reorder` | ieee80211_ht.o | 0x1c | `a1` NULL | `addi sp`, eleven `sw`, the `a0` test at 0x18 (approved, PROOF-ht-open-rom), `mv s2,a1` | none (0x18 is approved) |

If this proof is approved, `ieee80211_ampdu_reorder` has no unapproved one-way site and becomes
`strong` through `tools/ledger_sync.py`. The other three keep the sites listed. In
[census.json](census.json) the four sites are class "proof for review".

## Claim

On every in-domain execution that reaches one of these bodies, the tested argument is non-NULL at
entry, so the NULL arm is never taken.

## The added rule

`guardnn_pmp.py` is guardnn.py (imported unmodified) plus one transfer rule: after a data load or
store `OP x, c(r)` with `0 <= c < 2048` and `r` not `sp`, `r` is NN (and so is every register holding
a plain `mv` copy of it), unless the instruction writes `r` itself.

Why it is sound ([P-abort-PMP], review 70): if `r` were 0, the access address would be `c`, below
0x20000000. ESP-IDF v6.1.1 locks PMP entry 0 over `[0, 0x20000000)` with no permissions in
`esp_cpu_configure_region_protection()` before any application code. That access then raises a
precise load or store access fault, and the execution ends in the panic handler. So every execution
that continues past the instruction has `r != 0`. The obligations the cited proof lists hold here:
1. The address is `0 + c` with `0 <= c < 2048`: negative offsets, which would wrap above
   0x20000000, are refused (control `n_negoff`).
2. The accesses are ordinary loads and stores in libnet80211 flash functions on the application CPU.
   They run after `system_early_init` (these are Wi-Fi task and IPC-handler paths).
3. No graded case needs a fault outcome. The NULL arm is excluded because no execution reaches the
   call with `a0 = 0`. Executions in which the caller's dereference faults end there, so they never
   enter these bodies.

This is not faults-first reasoning in the rejected sense: it uses the approved, cited terminal
outcome, named, as the A-1222 ruling on [P-abort] requires.

Controls ([controls/run.sh](controls/run.sh)):
- 10 assembled functions (the tenth, `r78_copyload`, added at review 78's suggestion: a load through
  a copy that overwrites the argument register), each checked with guardnn_pmp.py and with plain guardnn.py. The three
  positives (`p_load`, `p_store` at offset 2047, `p_copy` through a callee-saved copy across a
  call) are NN only with the rule.
- 7 negatives stay NOT-NN under both tools, including `r78_copyload`: negative offset, a load that redefines its own base, a
  dereference on one path only, a call clobbering `a0` after the dereference, a dereference of
  another register, and an `sp`-based store.
- The 14 original guardnn controls give their recorded verdicts under the new rule.

## Argument

1. **Every entry.** `callers.py` (strength-ht, unmodified, driven through guardnn_pmp.py) lists every
   relocation in the 17 archives that names the body, its section symbol, or another symbol at
   offset 0 of its section. It also lists every reference to a non-zero offset of the body (`MID`).
   The verdict lines are in [pmp-guarded-args.txt](pmp-guarded-args.txt).
   - For the first three bodies every reference is an `R_RISCV_CALL` from a `.text.<caller>`
     section. There is no `REF` and no `MID` line. None of the three names is in the C3 ROM linker
     scripts (`components/esp_rom/esp32c3/ld/*.ld`), so retail links the flash bodies and no ROM
     revision can enter them.
   - `ieee80211_ampdu_reorder` has two direct calls and two `REF` lines: `net80211_funcs_init`
     +0x140/+0x144 form its address, which is stored into slot 92 of the `net80211_funcs` table. It has
     no `MID` line. Its `esp32c3.rom.ld:890` line is commented out, so the flash body is linked.
     - Slot 92 is the entry PROOF-ht-open-rom (review 56, approved) already counted for this body's
       0x18 site. No flash code reads slot 92: `taint56.py flash` finds only slots 132 and 192–212.
       The only ROM reads are in the ROM copy of `sta_input`, which review 56 F2 showed cannot run in
       any image.
     - Both results were re-run here with review 56's tools, unmodified ([rom-slots.txt](rom-slots.txt)):
       one slot-92 read per revision (rev0, rev3, rev101), with comments and comment-stripped, all in
       ROM `sta_input`.
     - That entry argument covers `a1` as well as `a0`: no execution enters the flash body through
       the slot.
   - ESP-IDF v6.1.1 source (`grep -rlw` over `components/`, `examples/`, `tools/`):
     - `ieee80211_parse_htcap`: no hit.
     - `ieee80211_setup_phy_mode`: only the ESP32-C2 ROM script.
     - `ieee80211_ampdu_reorder`: only the C3 script line above, and other chips' ROM scripts.
     - `cnx_node_leave`: only `components/esp_wifi/src/wifi_init.c:658`, an empty stub inside
       `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT` (lines 606–702). That is a non-default build in which
       the stub replaces the weak body; review 52 examined this block.
2. **At every call, the argument is non-NULL on every path** (guardnn's edge-sensitive
   must-analysis plus the rule above).

   | Body (register) | Calls | NN without the rule | Needs the rule (the dereference) |
   |---|---|---|---|
   | `cnx_node_leave` (a0) | 14 (13 named in the txt; 1 held caller, printed as "held (private); see coordinator", NN in both modes) | 13 | `ap_sa_query_timeout_process` +0xb2: `s0` is the entry `a0`; a word load at `s0`+768 (+0x54) and a store to `s0`+768 (+0x74) come before `a0` is set from `s0` |
   | `ieee80211_setup_phy_mode` (a0) | 3 | 2 | `cnx_update_bss_more` +0x36c: `s0` is the entry `a0` (+0x1e); a word store to `s0`+680 (+0x348) comes before `a0` is set from `s0` (+0x36a). `s0` is callee-saved across the calls in between |
   | `ieee80211_parse_htcap` (a0) | 2 | 1 | `ieee80211_ht_updatehtcap` +0x1e: a word load at entry `a0`+0 (+0xa); `s0` is a copy (+0xc) and `a0` is set from it at +0x1c |
   | `ieee80211_ampdu_reorder` (a1) | 2 | 0 | `hostap_input` +0x5de and `sta_input` +0x510: both pass the callee-saved `s0` in `a1`. In each caller, `s0` is dereferenced at a non-negative offset below 2048 on every path to the call, after its last definition (guardnn_pmp verdict; the "plain" block shows NOT-NN without the rule) |

   No verdict uses the guarded-value-plus-constant rule. In each "needs the rule" caller, the
   dereferenced register is the one copied into the argument register, with no redefinition in
   between.

## Domain points

- **Concurrency, callbacks, log hooks.** The property concerns register contents at the call. No
  task, ISR or application callback can change a register, and the analysis keeps only `s0`–`s11`
  across calls (RV32 psABI). The dereference tests the register that is passed, so no memory value
  is assumed stable. W-ISR-API and the log-hook windows are not needed.
- **Received frames.** No frame bytes are involved. Every argument is a node pointer (`cnx_node_leave`,
  `ieee80211_setup_phy_mode`), the node pointer `ieee80211_ht_updatehtcap` dereferences
  (`ieee80211_parse_htcap`), or a pointer the two receive functions hold in `s0` and dereference (`ieee80211_ampdu_reorder`). The
  claim is only that this pointer is non-NULL; no frame contents are involved.
- **ROM.** None of the bodies or the rule-dependent callers is ROM-bound. Three of the bodies have no
  stored address; `ieee80211_ampdu_reorder`'s one stored address (slot 92) is read only by unreachable
  ROM code (step 1).
- **Kconfig.** The PMP entry is programmed unconditionally for the C3 (cited proof §2). The only
  non-default route that could change PMP state, light-sleep CPU power-down, needs CONFIG_PM_ENABLE
  and is out of domain, as that proof notes.
- **No retail UB window** is needed.

## Evidence and reproduction

[pmp-guarded-args.txt](pmp-guarded-args.txt) holds the verdict lines, in "pmp" and "plain" blocks.
Regenerate it from this directory, with riscv32-esp-elf binutils on `PATH`:

    ARS=$(grep -v '^#' ../../../../sdk/c3-radio-archives.sha256 | awk '{print "'$HOME'/esp/esp-idf/"$2}')
    ./pmp-guarded-args.sh $ARS > pmp-guarded-args.txt
    controls/run.sh

The held caller is redacted through the untracked held-names list (script header); without that
file it is printed by name.
