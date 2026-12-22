<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-sweep2-pmp-guarded-args: entry NULL asserts whose callers dereference the argument first

Author: n80-sweep2 (libnet80211 fan-out), 2026-12-22. **For independent review.** Not in
`tools/infeasible_sites.json`; no ledger change rests on it yet.

Method: PROOF-refresh-guarded-args (review 66, approved) and PROOF-ht-guarded-args (review 52,
approved), with one added rule, [P-abort-PMP] (audit-a1222/libespnow/PROOF-P-abort-pmp-null.md,
approved by review 70, 2026-12-22). Archive: `libnet80211.a` sha256
`ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`. Callers searched in all 17
archives of `sdk/c3-radio-archives.sha256`.

## Sites

Each site is the body's NULL test of its entry `a0`. Only prologue stores (`addi sp`, `sw sN`) come
before it, so the tested value is the entry value. The NULL arm calls `wifi_log` and then `j .` (an
assert hang). Each body's next instruction on the non-NULL arm loads `0(a0)`.

| Body | Member | Site | Instruction | Before it | Body's other one-way sites |
|---|---|---|---|---|---|
| `cnx_node_leave` | wl_cnx.o | 0xe | `beqz a0` | `addi sp`, six `sw` | 0x16, 0x1f8 (node/vap points-to debt) |
| `ieee80211_setup_phy_mode` | ieee80211_phy.o | 0xa | `beqz a0` | `addi sp`, four `sw` | 0x12 (node points-to debt) |
| `ieee80211_parse_htcap` | ieee80211_ht.o | 0xc | `beqz a0` | `addi sp`, five `sw` | 0xe (`a1` test, open-caller) |

No body becomes `strong` through this proof alone: each keeps the other sites listed. In
[census.json](census.json) the three sites are class "proof for review".

## Claim

On every in-domain execution that reaches one of these bodies, `a0` is non-NULL at entry, so the
NULL arm is never taken.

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
- 9 assembled functions, each checked with guardnn_pmp.py and with plain guardnn.py. The three
  positives (`p_load`, `p_store` at offset 2047, `p_copy` through a callee-saved copy across a
  call) are NN only with the rule.
- 6 negatives stay NOT-NN under both tools: negative offset, a load that redefines its own base, a
  dereference on one path only, a call clobbering `a0` after the dereference, a dereference of
  another register, and an `sp`-based store.
- The 14 original guardnn controls give their recorded verdicts under the new rule.

## Argument

1. **Every entry is a direct call.** `callers.py` (strength-ht, unmodified, driven through
   guardnn_pmp.py) lists every relocation in the 17 archives that names the body, its section
   symbol, or another symbol at offset 0 of its section, plus every reference to a non-zero offset
   of the body (`MID`).
   - For the three bodies every reference is an `R_RISCV_CALL` from a `.text.<caller>` section, with
     no `REF` and no `MID` line ([pmp-guarded-args.txt](pmp-guarded-args.txt)).
   - None of the three names is in the C3 ROM linker scripts (`components/esp_rom/esp32c3/ld/*.ld`),
     so retail links the flash bodies and no ROM revision can enter them.
   - ESP-IDF v6.1.1 source (`grep -rlw` over `components/`, `examples/`, `tools/`):
     - `ieee80211_parse_htcap`: no hit.
     - `ieee80211_setup_phy_mode`: only the ESP32-C2 ROM script.
     - `cnx_node_leave`: only `components/esp_wifi/src/wifi_init.c:658`, an empty stub inside
       `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT` (lines 606–702). That is a non-default build in
       which the stub replaces the weak body; review 52 examined this block.
2. **At every call, `a0` is non-NULL on every path** (guardnn's edge-sensitive must-analysis plus the
   rule above).

   | Body | Calls | NN without the rule | Needs the rule (the dereference) |
   |---|---|---|---|
   | `cnx_node_leave` | 14 (13 named in the txt, 1 held: printed as "held (private); see coordinator", NN in both modes) | 13 | `ap_sa_query_timeout_process` +0xb2: `s0` = entry `a0`, then `lw a4,768(s0)` at +0x54 and `sw zero,768(s0)` at +0x74 before `mv a0,s0` |
   | `ieee80211_setup_phy_mode` | 3 | 2 | `cnx_update_bss_more` +0x36c: `s0` = entry `a0` (+0x1e), `sw a5,680(s0)` at +0x348, `mv a0,s0` at +0x36a. `s0` is callee-saved across the intervening calls |
   | `ieee80211_parse_htcap` | 2 | 1 | `ieee80211_ht_updatehtcap` +0x1e: `lw s1,0(a0)` at +0xa, `mv s0,a0` at +0xc, `mv a0,s0` at +0x1c |

   No verdict uses the guarded-value-plus-constant rule. In each "needs the rule" caller the
   dereferenced register is the one later copied into `a0`, with no redefinition in between.

## Domain points

- **Concurrency, callbacks, log hooks.** The property concerns register contents at the call. No
  task, ISR or application callback can change a register, and the analysis keeps only `s0`–`s11`
  across calls (RV32 psABI). The dereference tests the register that is passed, so no memory value
  is assumed stable. W-ISR-API and the log-hook windows are not needed.
- **Received frames.** No frame bytes are involved. Every argument is a node pointer (`cnx_node_leave`,
  `ieee80211_setup_phy_mode`) or the node pointer `ieee80211_ht_updatehtcap` dereferences
  (`ieee80211_parse_htcap`).
- **ROM.** None of the bodies or the three rule-dependent callers is ROM-bound, and no address of
  them is stored anywhere (step 1).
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
