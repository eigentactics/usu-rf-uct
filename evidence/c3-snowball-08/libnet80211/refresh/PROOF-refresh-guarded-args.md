<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-refresh-guarded-args: entry NULL-argument asserts whose callers all pass a guarded pointer

Author: n80-refresh (libnet80211 fan-out), 2026-12-21. **Approved by independent review 66**
(2026-12-21, all 8 sites; text nits T1 and the SoftAP-off note applied). The entries are in
`tools/infeasible_sites.json`. Same method as
PROOF-ht-guarded-args (review 52, approved) and the same tool (`strength-ht/guardnn/`, unmodified).

Archive: `libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`.
Callers searched in all 17 archives of `tools/c3-radio-archives.sha256`.

## Sites

Each site is the body's NULL test of its first parameter `a0`, on the entry value: the instructions
before it are prologue stores (`addi sp`, `sw`, `sb zero,…(sp)`) and loads into other registers
(`lui`/`lw` of a global into `s8`, `s4` or `s9`) only; nothing writes `a0`. The NULL arm calls
`wifi_log` and then `j .` (assert hang).

| Body | Member | Site | Instruction | Before it | Body's other one-way sites |
|---|---|---|---|---|---|
| `chm_set_home_channel` | wl_chm.o | 0x12 | `bnez a0` | `addi sp`, eight `sw` | none |
| `ieee80211_phy_init` | ieee80211_phy.o | 0x1a | `bnez a0` | `lui`/`addi a5,g_ic`, six `sw`, `lw s4,16(a5)` | none |
| `ieee80211_recv_action` | ieee80211_action.o | 0x0 | `bnez a0` | nothing | none |
| `hostap_recv_mgmt` | ieee80211_hostap.o | 0x2c | `beqz a0` | `addi sp`, thirteen `sw` | 0x34, 0x686, 0x68c, and withheld sites (counts in census.json) |
| `cnx_node_join` | wl_cnx.o | 0x1c | `beqz a0` | `addi sp`, nine `sw`, two `sb zero,(sp)` | 0x24 (open) |
| `ieee80211_alloc_proberesp` | ieee80211_output.o | 0x24 | `beqz a0` | `addi sp`, `lui s9`, `lw s8,0(s9)`, `sw` | 0x2c (debt), 0x316 (not attempted) |
| `ieee80211_assoc_req_construct` | ieee80211_output.o | 0x24 | `beqz a0` | `addi sp`, `lui s5`, `lw s4,0(s5)`, `sw` | 0x2c (debt), 0x3a2/0x3a6 (WAPI gate, CANDIDATE-wapi-gate.md), 0x4fe (not attempted) |
| `ieee80211_assoc_resp_construct` | ieee80211_output.o | 0x12 | `beqz a0` | `addi sp`, eight `sw` | 0x18 (debt), 0x35a (not attempted) |

If approved, `chm_set_home_channel`, `ieee80211_phy_init` and `ieee80211_recv_action` have no other
one-way site and become `strong` through `tools/ledger_sync.py`. The other five keep their open
sites and stay `partial`. (The strength-out census had these last three as "proof (not written)";
the method was skipped then because it moved no body.)

## Claim

On every in-domain execution, each body is entered with `a0` non-NULL, so the NULL arm is never
taken.

## Argument

1. **Every entry is a direct call.** `guardnn/callers.py` lists every relocation in the 17 pinned
   archives that names the body, its section symbol, or any other symbol at offset 0 of its
   section, and (since strength-ht2) every reference from another section to a non-zero offset of
   the body (`MID`). For all eight bodies every reference is an `R_RISCV_CALL` from a `.text.<caller>`
   function section; there is no `REF` (address formation or data word) and no `MID` line
   ([guarded-args.txt](guarded-args.txt), "plus" block). So no function-pointer table, flash or ROM,
   holds any of these addresses.
   - None of the eight is named in the C3 ROM linker scripts (`components/esp_rom/esp32c3/ld/*.ld`),
     so retail links the flash body. None of their callers listed below is ROM-bound either.
   - ESP-IDF v6.1.1 source (`grep -rlw` over `components/`, `examples/`, `tools/`, excluding `.a`):
     no hit for `chm_set_home_channel`, `ieee80211_phy_init`, `ieee80211_recv_action`,
     `hostap_recv_mgmt` or `cnx_node_join`. `ieee80211_alloc_proberesp` and
     `ieee80211_assoc_resp_construct` are named only in `components/esp_wifi/src/wifi_init.c`, in the
     `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT` stub block review 52 already examined (it removes
     callers in a non-default build and calls nothing; in that build the stubs replace these weak
     bodies, so there is no flash body at all). The other hits are the ESP32-C2 ROM linker
     script, which a C3 build does not use.
2. **At every call, `a0` is non-NULL on every path.** The verdicts are guardnn's edge-sensitive
   must-analysis over each caller's CFG (review 05's `rd.py`): the non-NULL arm of a `beqz`/`bnez`,
   `mv` copies, stack addresses, callee-saved registers across calls, intersection at joins.

   | Body | Calls (caller +offset) |
   |---|---|
   | `chm_set_home_channel` | `ftm_start_initiator_local` +0x338; `wifi_softap_start` +0x27e; `ieee80211_update_channel` +0x40c; `wifi_set_channel_process` +0xf2; `wifi_set_home_channel_process` +0x28; `wifi_set_band_process` +0x14c; `chm_init` +0xe0 |
   | `ieee80211_phy_init` | `ieee80211_ifattach` +0xbc, +0xe0; `wifi_create_softap` +0xb6; `wifi_create_sta` +0xb2; `wifi_softap_start` +0x228; `ieee80211_update_channel` +0x17e, +0x1be; `ieee80211_protocol_attach` +0x16 |
   | `ieee80211_recv_action` | `hostap_recv_mgmt` +0x31a; `sta_recv_mgmt` +0xa66 |
   | `hostap_recv_mgmt` | `hostap_input` +0x504 |
   | `cnx_node_join` | `hostap_recv_mgmt` +0x10c4 |
   | `ieee80211_alloc_proberesp` | `ieee80211_send_proberesp` +0x5a |
   | `ieee80211_assoc_req_construct` | `ieee80211_send_mgmt` +0x76 |
   | `ieee80211_assoc_resp_construct` | `ieee80211_send_mgmt` +0x10a |

   All 22 calls are NN.
3. **One call uses the guarded-value-plus-constant rule (ruling 2026-12-18, review 16).** With
   `GUARDNN_NO_PLUS=1` every verdict is unchanged except `wifi_softap_start` +0x27e for
   `chm_set_home_channel` ("noplus" block). There `a0 = s0 + 322` (`addi a0,s0,322` at +0x278).
   `s0` is the SoftAP vap pointer: guardnn finds it non-NULL on every path to +0x278, and the body
   dereferences it on that path (`lbu a4,322(s0)` at +0x196 and +0x20e, `lbu a5,323(s0)` at +0x248,
   `lbu a0,322(s0)` at +0x24e, `sb zero,323(s0)` at +0x262). 322 < 2048, so `s0 + 322` cannot wrap to 0.
   So the argument is the address of the vap's channel byte, a dereferenced pointer plus a small
   constant, as the rule requires.
4. **Callers that are themselves out of the default build** (`ftm_start_initiator_local`: FTM is
   disabled-by-esp-idf, ruling 2026-12-21) are listed anyway; they pass NN too, so nothing depends
   on that ruling.

## Domain points

- **Concurrency, callbacks, log hooks.** The property is about register contents at the call. No
  task, ISR or application callback (including an app log hook run inside `wifi_log`, ruling
  2026-12-21) can change a register; the analysis keeps only `s0`–`s11` across calls (RV32 psABI).
  The guards test the very register that is passed, so no memory value is assumed stable.
- **No faults-first.** The NULL arm is excluded only because no call passes NULL; nothing argues
  that a NULL would fault first.
- **Received frames.** No frame content is involved: every guard is on a node or vap pointer
  register, not on frame bytes. For `ieee80211_recv_action` this is an entry/argument NULL test (ruling
  2026-12-20 on entry NULL tests); nothing here is about frame contents.
- **ROM callers.** None of the bodies is ROM-bound and no address is stored anywhere (step 1), so no
  ROM revision (rev0/3/101) can enter them; none of their callers is ROM-bound.
- **No retail UB window** is needed.

## Evidence and reproduction

[guarded-args.txt](guarded-args.txt) has the verdict lines. Regenerate from this directory with the
riscv32-esp-elf binutils on `PATH`:

    ARS=$(grep -v '^#' ../../../../tools/c3-radio-archives.sha256 | awk '{print "'$HOME'/esp/esp-idf/"$2}')
    ./guarded-args.sh $ARS > guarded-args.txt

The tool's controls are strength-ht's: `strength-ht/guardnn/controls/run.sh` (10 assembled controls,
re-run here: all verdicts as expected) and `run-mid.sh`.
