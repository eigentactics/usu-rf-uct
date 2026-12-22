<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: no in-domain write of phy_param bytes 230 and 239 (phy-summaries, 2026-12-21)

**Claim.** In the domain (ESP-IDF v6.1.1 default sdkconfig, C3 rev3 or rev101 silicon), no code
writes `phy_param` byte 230 or 239. Both start at 0 (`phy_param` is initialised `.data` in
`phy_init.o` with no relocations), so `chip_v7_set_chan` never calls `chan14_mic_cfg` (gate
+230) or `phy_11p_set` (gate +239). Hence `chan14_mic_cfg` is no-c3-caller and `phy_11p_set`
cert-test-only (its other caller is in `librftest.a`), as snowball-05 had it.

## 1. Every way to reach the bytes is enumerated

A write to byte 230/239 needs an address equal to `&phy_param + 230/239`.
- **Sources of that address.** In the four archives that reference `phy_param` at all (libphy, libbtbb, librftest, libbttestmode;
  relocation grep over all 17 pinned archives), the references are HI20/LO12 code relocations;
  no `R_RISCV_32` (data) relocation and no PC-relative pair names it or its section. The two
  test archives (`librftest.a`, `libbttestmode.a`) are linked only with
  `CONFIG_ESP_PHY_ENABLE_CERT_TEST` (default n). ESP-IDF C never names `phy_param`. ROM reaches it
  only through the word `phy_param_rom` (no ROM instruction is gp/tp-relative, so every ROM
  address is a computed constant); the only stores to that word are `rom_phy_param_addr` (ROM
  and libphy copies), which store their argument, `&phy_param`.
- **Movement of the address.** The tool tracks it through registers, stack slots (including a
  stack address handed to a callee, and outgoing stack arguments), return values and the PHY
  function table. A store of it anywhere else is a `retain` row, an ALU op other than `addi`/`mv`
  makes the offset unknown, and a call it cannot resolve is an `open` row. Each of these counts as
  a hit. In both revisions no reachable context has a retain, open, stack-escape or recursion row
  (`phyparam-summaries-rev{3,101}.out.txt`). So the address never reaches memory where another
  task, ISR or later call could load it. The one exception is the modelled `phy_param_rom`
  channel, whose loads are seeds.
- **Indirect calls.** Their targets come from the table census (README-desk.md, step 1): the ROM
  image plus the 39 `phy_get_romfunc_addr` overrides, with no other writer. The table pointer is
  never offset, combined or stored elsewhere.

## 2. Premises (each named where the tool uses it)

- **ABI.** Callees preserve `sp` and `s0`-`s11` and do not use a callee-saved register's incoming
  value except to save and restore it. GCC-compiled libphy and ROM code do this.
- **Hand summaries for bodies the tool does not analyse.**
  - `memcpy`/`memset`: the C contract.
  - `phy_printf`, `ets_printf`, `ets_vprintf`: console text with no `%n` (pt-arity ruling,
    2026-12-21).
  - ESP-IDF C definitions that replace libphy's weak bodies or fill its undefined names, read
    only through their C declarations (A-PROTO, ruling of 2026-12-21), none with a pointer
    parameter:
    - `esp_phy/src/phy_override.c`: `phy_get_tsens_value(void)`, `phy_set_tsens_power(bool)`,
      `phy_i2c_enter_critical(void)`, `phy_i2c_exit_critical(void)`, `phy_set_pwdet_power(bool)`;
    - `esp_phy/src/phy_init.c`: `phy_enter_critical(void)`, `phy_exit_critical(uint32_t)`.
- **Name binding.** Where a C3 ROM linker script binds a name that libphy also defines, both
  bodies are analysed. Only `esp32c3.rom.eco3.ld` binds such names (29). The other scripts a
  default build links that could matter, `esp32c3.rom.bt_funcs.ld` and
  `esp32c3.rom.eco3_bt_funcs.ld`, bind none of them (review 64), and `esp32c3.rom.eco7.ld` is
  linked only with `CONFIG_ESP32C3_REV_MIN_101` (non-default). These are the reasons those
  scripts are not passed with `--ld`.
- **Returns.** A callee's returned pointer is tracked per register (a0, a1). This holds even
  when the caller passed no pointer: such a callee materialised P itself. The tool lists these
  callees as "p-returner" (13 in rev3, 14 in rev101, all returning a leftover P), and their
  callers become roots. Callers outside the model are ESP-IDF C or other archives, which follow
  the C declarations (A-PROTO: the returners are void or scalar-returning). Review 64 also read
  the two libnet80211 callers, `esp_phy_apply_phy_init_data` and `wifi_set_max_tpw`; both
  overwrite a0. A mid-function ROM entry called with no pointer could return P only by reading
  `phy_param_rom` itself; the run checks that no enclosing function of such an entry does (4
  functions, 0 readers).
- **A-MASK.** It is no longer used. Review 64's single A-MASK row (ROM `0x4003928c`, rev3) came
  from the earlier tool merging a returned a1 into a0. `rom_tsens_index_to_dac` returns a byte in
  a0 and leaves a1 = P+170, so the masked value was never a pointer. It only fed an I2C command
  word whose high bits are constants, not P's bits.
- **phy_param holds no pointer.** `.data.phy_param` has no relocations. A pointer (P, a stack
  address or the table pointer) stored into phy_param is reported as a retain row; there are
  none in either revision. So loads from phy_param are plain values.
- **Index arithmetic (strict).** P + i keeps the floor only when i is a non-negative value below
  2^31: a zero-extending load, `andi`/`srli`/`srai`/`zext`, a bounded `mul`/`slli`, a bounded
  sum, or a constant set. An unbounded non-negative value is never incremented or summed. phy_param
  lies in DRAM below 0x40000000, so P + i < 2^32 and nothing wraps. Constant sets are only ever
  cut by branch refinement on exact constant comparands.
- **Starting state.** The table's starting content is the ROM `.data_phyrom` image: the ROM
  boot code initialises it, and the region is ROM-reserved under `ets_rom_layout`.
- **Values.** The analysis never depends on a loaded value. Loaded values are "non-negative
  byte/halfword" or unknown, so malformed stored calibration or NVS data (in domain under the
  2026-12-18 PHY-namespace ruling) is covered. The bounds read by hand in §3 do not depend on
  data either.

## 3. Hand-reviewed rows (`desk/phyparam_reviewed.json`)

- The setters, `phy_set_rate`/`_xiaomi`, `phy_rfcal_data_sub` and `txcal_gain_check`: see
  README-desk.md, "RAM writers". These are the earlier desk's readings, unchanged.
- **`rfcal_pwrctrl` +0x190 and +0x1e6 (libphy `phy_tx_cal.o`).**
  - The stored address is `lw a4,16(sp)` (+0x17e) plus `s11` (+0x18a).
  - `16(sp)` is written only at +0x32, from the `a4` argument.
  - `s11` is written only at four places:
    - +0x14/+0x38: `slli 24` then `srai 24` of `s5 = a2 - 1`, so the sign extension of a byte,
      in [-128, 127];
    - +0x194: `addi s11,s11,-1` on each loop iteration;
    - +0x64: the epilogue restore on the exit path.
  - The loop head (+0x42..+0x48) continues only if the sign-extended low byte of `s11` is ≥ 0.
  - `s11` starts at most 127 and only decreases, so it equals its sign-extended byte until it
    first reaches -1, where the loop exits. At both stores `s11` is in [0, 127]: the bytes written
    are `a4 + [0, 127]`.
  - In every context the tool applies the entry to, `a4` is `P+370`, `P+374`, `P >= 370` or
    `P >= 374`; the `ctx_floor {"a4": 370}` check enforces this. The bytes written are therefore
    ≥ 370.
  - A callee that writes a non-P value into this frame can only make the address not-P, never P
    (P reaches memory only through rows the tool reports).

## 4. Controls

- `desk/check_summaries.sh`: seven channels with their expected verdicts, a pointer stored into
  phy_param (retain), a pointer returned by a callee passed none, plus two mutations that each
  flip a verdict.
- `--prior`: every call-site escape row of the earlier censuses is a summarised site.
- The reviewed setter rows: a missing match fails the run as stale.

## 5. Review 64

The independent review (`REVIEW-64-phyparam-summaries.md`, APPROVE-WITH-CHANGES) reproduced both
runs. It re-derived 24 call sites by hand, and its binary and review-file mutations were caught.
Its changes are applied:
- **C1:** the hand-summary list in §2 is complete, with the overrides added to the tool.
- **C2:** returns are tracked per register, including from callees passed no pointer, and the
  A-MASK origin is explained.
- **C3:** the phy_param-holds-no-pointer premise is stated and checked.
- **C4:** the strict index bound.
- **C5/C6:** the wording on linker scripts, starting state and values.

After the changes:
- rev3: 130 sites (127 write neither byte, 3 reviewed);
- rev101: 140 sites (137 and 3);
- no unreviewed hits in either revision.
