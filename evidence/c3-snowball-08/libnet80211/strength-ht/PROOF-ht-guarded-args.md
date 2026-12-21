<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-ht-guarded-args: NULL-argument assert sites in ieee80211_ht.o whose callers all pass a guarded pointer

Author: strength-ht (libnet80211 fan-out), 2026-12-20. Approved by independent review 52
(2026-12-20, all 10 sites; text changes C1 and C2 applied here, together with the optional SoftAP
note). The entries are in `tools/infeasible_sites.json`.

Archive: `libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`,
member `ieee80211_ht.o`. Callers searched in all 17 archives of `tools/c3-radio-archives.sha256`.

## Sites

Each site is the body's NULL test of one pointer parameter, on the entry value: the instructions
before it are prologue stores only (`sw` of saved registers) or nothing. The NULL arm calls `wifi_log`
and then `j .` (assert hang).

| Body | Site | Instruction | Parameter | Body's other one-way sites |
|---|---|---|---|---|
| `ieee80211_setup_basic_htrates` | 0x0 | `bnez a0` | a0 | none |
| `ieee80211_add_htcap` | 0x0 | `bnez a1` | a1 | none |
| `ieee80211_add_htinfo` | 0x0 | `bnez a1` | a1 | none |
| `ieee80211_add_htinfo_vendor` | 0x0 | `bnez a1` | a1 | none |
| `ieee80211_ht_deattach` | 0x4 | `bnez a0` (after `addi sp`, `sw ra`) | a0 | none |
| `ieee80211_ht_node_init` | 0x8 | `bnez a0` (after `addi sp` and three `sw`) | a0 | none |
| `ieee80211_setup_htrates` | 0xe | `beqz a0` (after `addi sp` and six `sw`) | a0 | 0x16, 0xbc (open) |
| `ieee80211_ht_attach` | 0x4c | `bnez s0`; `s0` is set only by `mv s0,a0` at 0x24 | a0 | 0x172 (open) |
| `ieee80211_add_htcap_body` | 0xa | `beqz a1` (after `addi sp` and four `sw`) | a1 | 0x10 (open) |
| `ieee80211_add_htinfo_body` | 0xa | `beqz a1` (after `addi sp` and four `sw`) | a1 | 0x12 (open) |

If approved, the first six bodies have no other one-way site and would become `strong` through
`tools/ledger_sync.py`. The last four stay `partial` until their open sites are settled.

## Claim

On every in-domain execution, each of these bodies is entered with the tested parameter non-NULL, so
the NULL arm is never taken.

## Argument

1. **Every entry is a direct call.** `guardnn/callers.py` lists every relocation in the 17 pinned
   archives that names the body, its section symbol `.text.NAME`, or any other symbol at offset 0 of
   that section. Each one is an `R_RISCV_CALL` on an `auipc` inside a `.text.<caller>` function
   section. There is no `HI20`/`LO12`/`R_RISCV_32` reference and no call from a non-`.text.` section;
   the tool reports either as `REF` and fails. So the address is never stored anywhere, and no
   function-pointer table (flash or ROM) can reach the body.
   - No relocation from any other section points into the body at a non-zero offset, either through a
     mid-body label or through the section symbol plus an addend. Such a reference would be an entry
     with untested registers. Review 52's all-offset census (`census52.py`) found none. Since
     strength-ht2, `callers.py` also reports such references as `MID` and fails on them;
     `controls/run-mid.sh` is its control.
   - None of the bodies is in the C3 ROM linker scripts (`components/esp_rom/esp32c3/ld/*.ld`), so
     retail links the flash body, and the mask ROM has no slot through which to call it.
   - No ESP-IDF v6.1.1 source, header, linker script or linker fragment names any of them
     (`grep -rlw` over `components/`, `examples/` and `tools/`, excluding `.a`).
     `ieee80211_beacon_construct`, a caller in step 3, has one source hit:
     `components/esp_wifi/src/wifi_init.c:663`. That is a stub that only overrides the library body
     when `CONFIG_ESP_WIFI_SOFTAP_SUPPORT` is off (`#ifndef` at line 606), which is not the default.
     It calls nothing, so it removes a caller rather than adding one. The same `#ifndef` block also
     stubs `ieee80211_assoc_resp_construct` and `ieee80211_alloc_proberesp`, which likewise only
     removes callers.
2. **At every call, the argument register is non-NULL on every path.** `guardnn/guardnn.py` runs an
   edge-sensitive forward must-analysis over the caller's CFG, built from review 05's `rd.py`
   (an unmodified copy). It tracks which registers are known non-NULL:
   - the non-NULL arm of a `beqz`/`bnez` on that register;
   - `mv` from such a register;
   - stack addresses;
   - a register named by `--nn-entry`.

   A call drops the caller-saved registers, any other definition drops its destination, and joins
   intersect. No site here needs the guarded-value-plus-constant rule. With `GUARDNN_NO_PLUS=1`,
   which refuses `addi rd,rs,c` for `c > 0`, every verdict is unchanged.
3. **One chained parameter.** `ieee80211_beacon_construct` passes its own `a3` (saved in `s7` at
   0x2c) as `a1` to `ieee80211_add_htcap` (`mv a1,s7` at 0x1d2, call at 0x1d6) and
   `ieee80211_add_htinfo` (`mv a1,s7` at 0x1e0, call at 0x1e2). Its only entry
   is one direct call, from `ieee80211_beacon_alloc` at 0x1b8, with `a3` NN; the same tool and the
   same no-`REF` check apply. The verdicts for those two callers use
   `--nn-entry ieee80211_beacon_construct=a3`. For `ieee80211_add_htcap_body`, the caller
   `ieee80211_add_htcap_vendor` passes its own `a1`. Its two callers
   (`ieee80211_assoc_req_construct` 0x41a and `ieee80211_assoc_resp_construct` 0x27a) are NN, with no
   `REF`, so the verdict uses `--nn-entry ieee80211_add_htcap_vendor=a1`.
4. **Several callers guard by asserting.** For example, `sta_recv_assoc` tests `a0` at 0x22 and its
   loaded `[a0]` at 0x2a; the NULL arm is `wifi_log` then `j .`. The self-loop has no CFG edge to the
   call, so the argument is non-NULL wherever the call is reached. That holds whether or not the
   caller's own assert arm is reachable; settling that arm is a separate site of the caller.

## Domain points

- **Concurrency and callbacks.** The property is about register contents at the call. A register
  can't be changed by another task, an ISR or an application callback. Every callee between the
  guard and the call (including `wifi_log`, which can reach an app `vprintf` hook) preserves
  `s0`–`s11` under the RV32 psABI. The analysis keeps only callee-saved registers across calls.
  Values loaded from memory are not assumed stable: the guard tests the register that is passed.
- **No faults-first.** Nothing here argues that a NULL would fault before the site. The NULL arm is
  excluded only because no call passes NULL.
- **ROM callers.** None of the bodies is ROM-bound, none has a pointer stored anywhere (step 1), so
  no ROM revision (rev0/3/101) can enter them.
- **No retail UB.** The argument needs no exclusion.

## Evidence and reproduction

`guardnn/results.txt` has the verdict lines. Regenerate them from this directory with the
riscv32-esp-elf binutils on `PATH`:

    ARS=$(grep -v '^#' ../../../../tools/c3-radio-archives.sha256 | awk '{print "'$HOME'/esp/esp-idf/"$2}')
    cd guardnn && ./results.sh $ARS

`guardnn/controls/run.sh` assembles 10 controls (4 NN, 6 NOT-NN: the NULL arm reaching the call, a
reload after the guard, an intervening call clobbering `a0`, a guard on another register, an
unguarded join, and a +2048 offset) and checks each verdict.

Known limits of the tools, for the reviewer:
- Relocation coverage is by symbol name, section symbol and offset-0 aliases in the defining member,
  plus (since strength-ht2) any reference from another section to a non-zero offset of the body.
  ADD32/SUB32 relative jump tables are not modelled; no listed caller has one, or `rd.py` would have
  refused the caller as unanalysable.
- `callers.py` treats a section-symbol reference with a non-zero addend from inside the body itself
  as intra-function, and anything else as `REF`.
