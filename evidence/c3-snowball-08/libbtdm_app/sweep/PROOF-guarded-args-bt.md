<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: 14 libbtdm_app entry NULL tests on caller-supplied addresses are one-way in the BT domain

**Status.** Approved by review 91 (independent Claude reviewer, coordinator-run, 2026-12-22;
[REVIEW-91.md](REVIEW-91.md)): all 14 sites. They are in `tools/infeasible_sites.json`. The
non-blocking notes are applied (P1's closure, the claim-table wording, a shipped caller-side mutant
control, a shipped site list).

**Rule.** Review 78's guarded-argument rule (an entry NULL test whose argument every real caller shows
non-NULL), with the 2026-12-18 guarded-value ruling (review 16) for what counts as non-NULL. Here every
real call site passes, in the tested register, either an address in its own stack frame or the address
of a defined object; neither can be 0. The body-side check is the one of
[PROOF-constant-args-bt.md](PROOF-constant-args-bt.md) (review 84's D, I, K), with the outcome taken
over every non-zero value.

**Domain.** As PROOF-constant-args-bt.md: the BT domain of 2026-12-21 (default sdkconfig plus
CONFIG_BT_ENABLED=y; RUN_IN_FLASH_ONLY=n; CONFIG_ESP32C3_REV_MIN 3). Six bodies are ROM-bound
(`runs_from: rom`), with the override-image caller domain of review 79; four (`lld_peer_rpa_to_id`,
`lld_priv_rpa_res`, `lld_wl_rpa_res`, `rw_crypto_aes_encrypt_sync`) are flash-only. Offsets are from each
body's first byte in the pinned `libbtdm_app.a` (sha256 `2c503e2f…08e7`). Retail instructions are
described, not quoted.

## Claim

| Body | Site | Tests | Call sites | What every site passes | In-domain successor |
|---|---|---|---:|---|---|
| `lld_peer_rpa_to_id` | 0x1a | a1 zero | 4 | a caller stack slot | 0x1c |
| `lld_peer_rpa_to_id` | 0x1e | a0 zero | 4 | a caller stack slot | 0x20 |
| `lld_priv_rpa_res` | 0x1c | a2 non-zero | 1 | a caller stack slot | 0x40 |
| `lld_wl_rpa_res` | 0x12 | a1 zero | 1 | a caller stack slot | 0x14 |
| `lld_wl_rpa_res` | 0x16 | a0 zero | 1 | a caller stack slot | 0x18 |
| `r_bt_rf_coex_cfg_set` | 0x10 | a0 zero | 1 | a caller stack slot | 0x12 |
| `r_bt_rtp_apply_rule_cs_idx` | 0x2a | a1 zero | 3 | a caller stack slot | 0x2c |
| `r_co_list_extract_after` | 0x10 | a0 non-zero | 6 | `ecc_env` or `sch_arb_env`+12 (ROM-bound DRAM objects) | 0x2a |
| `r_co_list_extract_sublist` | 0x10 | a0 non-zero | 3 | `sch_arb_env` | 0x2a |
| `r_co_util_read_array_size` | 0x8 | a0 non-zero | 6 | a caller stack slot | 0x22 |
| `r_lld_con_evt_sd_evt_time_get` | 0x40 | its copy of a1 zero | 9 | a caller stack slot | 0x44 |
| `r_lld_con_evt_sd_evt_time_get` | 0x4a | its copy of a2 zero | 9 | a caller stack slot | 0x4c |
| `rw_crypto_aes_encrypt_sync` | 0x26 | a1 zero | 1 | a caller stack slot | 0x28 |
| `rw_crypto_aes_encrypt_sync` | 0x28 | a3 zero | 1 | a caller stack slot | 0x2a |

The excluded arms are the NULL paths (an early return, or for `r_co_list_extract_after` the platform
assert). Every excluded arm was reached in the regrade only by cases screen (ii) labels.

The census's 15th guarded-args site, `llm_util_check_mesh_adv_report_list` 0x1a, is left out: no
in-domain case reaches the site at all, so excluding one arm would not make the other counted (it
needs a case first).

## Premises

**P1: no other entry.** Every body is `constrained` in screen (ii)'s census, with the conditions
listed in PROOF-constant-args-bt.md P1 (not named in ESP-IDF sources; address taken only in a funcs
table or installer; no slot hazard; at least one call site). The call sites are screen (ii)'s: flash
direct and funcs-slot calls in `libbtdm_app.a`, and ROM rev3/rev101 calls. Screen (ii) records "addr"
for the tested register at every one of them. Review 91 re-derived the caller sets independently
(relocations over all 17 archives; full-CFG slot-read analysis in flash and both ROMs; an independent
syntactic cross-check): exactly the proof's 50 (call site, register) pairs.

**Closure: no reference elsewhere, and full load attribution** (as in PROOF-constant-args-bt.md P1,
named after reviews 87 and 91). The census covers flash `libbtdm_app.a` and ROM rev3/rev101. Code outside
it could reach a ROM-bound body only through a table base or slot value it received in a register.
That is excluded by checked facts: nothing outside libbtdm_app (the other 16 archives, ESP-IDF
sources) references the bodies or the `r_ip_funcs`/`r_modules_funcs` tables, apart from the C3 ROM
scripts binding the names; nothing stores a table base or a target slot value to memory; and every load
at a target slot offset, exact or folded, in BT flash and ROM code is attributed (to a table base, or
to a different base). The four flash-only bodies are reached only by their direct calls.

**P2: what each site passes** ([addr_args.py](addr_args.py), [addr-args.out.txt](addr-args.out.txt)).
For each of the 50 (call site, register) pairs, the tool lists the caller (flash: the archive member;
ROM: the ROM ELF, rev3 `19ac22e0…`, rev101 `9495e145…`), builds its control-flow graph, collects every
definition of the register that reaches the call, and resolves each through copies. An indirect jump
that is not a return or tail call goes to every label (flash) or every instruction (ROM, which has no
local labels), which fails closed. It accepts:
- **a stack slot:** the caller's stack pointer plus a small constant (sp is a valid, non-NULL pointer
  into the task stack in DRAM; 41 pairs);
- **a symbol (flash):** a relocated address of a symbol that is strongly defined in the pinned archive,
  or a member-local anchor, or, for a name the archive leaves undefined, one that `esp32c3.rom.ld`
  assigns an internal-memory address. That script is always linked for the C3 (`esp_rom/CMakeLists.txt`),
  so the linker cannot resolve the name to 0 or leave it undefined. Here: `ecc_env` = 0x3fcdff0c and
  `sch_arb_env` = 0x3fcdfbac (3 pairs);
- **a constant address (ROM):** formed from immediates, inside C3 internal DRAM or ROM: 0x3fcdff0c,
  0x3fcdfbb8 (= `sch_arb_env`+12) and 0x3fcdfbac (6 pairs).

Anything else (a load, a call result, the caller's own incoming argument, a computed value) is OPEN and
fails. All 50 pairs resolve, none open. One caller of `r_co_list_extract_after` (flash and both ROM
copies) is held (private; see coordinator); the output writes "(held)" for its name. Its value is one
of the rows above.

Controls (each refused): a register set by a load, a weakly defined symbol, an address constant outside
internal memory, the caller's incoming argument, and an undefined name with no `esp32c3.rom.ld`
assignment (k1–k5, on the classifier). Two caller-side mutants run through the whole definition
collection on a patched copy of a real caller's listing (after review 91's m1): m1 loads the address-type
byte from the stack slot instead of passing its address (refused: a load result), and m2 sets the
object base register to 0 instead of the symbol's upper part (refused: not an internal-memory address).

**P3: callee-saved registers.** As PROOF-constant-args-bt.md P3: every callee before a site is compiled
code. Twelve of the 14 sites test the argument register before any call. The two
`r_lld_con_evt_sd_evt_time_get` sites test callee-saved copies.

## The body-side check

[site_regs_bt.py](site_regs_bt.py) (`GUARDED`), output in [site-regs-bt.out.txt](site-regs-bt.out.txt):
D/I for the two copies, K (no other write of the tested register reaches the site; for an argument
register every call counts), and O. O requires that every screen (ii) site has "addr" in the register,
that the site is a zero test, and that a non-zero value selects the listed successor. All 14 pass.
New controls (each fails): g1 the excluded successor, g2 the argument register clobbered at entry (K),
g3 a planted call site that does not pass an address (O).

## Conclusion

By P1 the listed call sites are every entry. By P2 each passes a stack slot or the address of a
defined object, which is non-zero (review 16: C3 memory lies far from 0). By P3 and D, I and K the tested
register still holds it at the site, and by O a non-zero value selects the in-domain successor. Each of
the 14 sites takes only its listed successor in the BT domain.

After review 91 these bodies have no other unproven one-way site and are `strong` (`ledger_sync`):
`r_bt_rf_coex_cfg_set`, `r_bt_rtp_apply_rule_cs_idx`, `r_co_util_read_array_size` and
`r_lld_con_evt_sd_evt_time_get` (4). The other six keep other one-way sites (census.json).
`rw_crypto_aes_encrypt_sync` would need its 0x20 too, which is outside both proofs.

## Reproduce

    export PATH=$HOME/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
    S=evidence/c3-snowball-08/libbtdm_app/sweep; A=$IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a
    R=~/.espressif/tools/esp-rom-elfs/20260528
    python3 -B $S/site_regs_bt.py $A
    # guarded-sites.json: the 10 bodies' site lists from screen (ii)'s full census, without the held
    # caller's 3 sites (held_sites_omitted); the complete list stays in local/embargo (coordinator)
    python3 -B $S/addr_args.py $A $R/esp32c3_rev3_rom.elf $R/esp32c3_rev101_rom.elf $S/guarded-sites.json \
        $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.ld
