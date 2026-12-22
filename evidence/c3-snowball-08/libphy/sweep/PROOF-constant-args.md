<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: 29 libphy branch sites on constant arguments are one-way in the default domain

**Status.** Approved by review 84 (independent Claude reviewer, coordinator-run, 2026-12-22;
[`REVIEW-84.md`](REVIEW-84.md)): all 29 sites, classes F and B. The checker fixes the review asked for
are applied (below). The sites are in `tools/infeasible_sites.json`.

**Scope.** The one-way sites that the libphy argument screen (ii) left in 14 `partial` bodies
(`../../phy-argscreen/README.md`, "Regrade") and that no in-domain case can reach: each one tests a
value that is fixed by an argument every default-build caller passes as a constant. This extends the
approved rule of `../../phy-argscreen/PROOF-entry-branches.md` (review 73), which covered branches
on the incoming `a0` before the first backward branch, in two directions:

- **Class F (flag), 22 sites.** The site tests a register that holds a constant argument: either the
  argument register itself, or a callee-saved register the body copies it into once. The site may lie
  inside a loop, and the body may reuse the register on paths that leave it.
- **Class B (bound), 7 sites.** The site tests a loop counter, or a value computed from one, whose range
  a constant argument bounds; one site (`rfcal_pwrctrl` 0x9e) tests a value whose range follows from a
  bound arm the constant argument fixes.

**Domain.** As review 73: ESP-IDF v6.1.1 with the default sdkconfig, so
CONFIG_ESP_PHY_ENABLE_CERT_TEST=n (the `librftest.a`/`libbttestmode.a` callers are excluded) and
CONFIG_ESP32C3_REV_MIN 3 (no `esp32c3.rom.eco7.ld`). Offsets are from each body's first byte in the
pinned `libphy.a` (`sdk/c3-radio-archives.sha256`, sha256 `65d3591a…202f`). Successors are the
offsets the regrade at c4d6a589 records (`../sweep/census.json`).

## Claim

| Body | Site | Class | What the site tests | Argument (in-domain value) | In-domain successor |
|---|---|---|---|---|---|
| `freq_get_i2c_data` | 0xec | B | loop index (byte) above 9 | a7, the entry count (10) | 0xf0 |
| `freq_i2c_write_set` | 0xd4 | B | second loop's index divided by 8, against 1 | a7 (10) | 0x116 |
| `freq_i2c_write_set` | 0x152 | B | third loop's index halved, above 8 | a7 (10) | 0x156 |
| `freq_i2c_write_set` | 0x300 | B | fourth loop's index divided by 8, against 1 | a7 (10) | 0x376 |
| `gen_rx_gain_table` | 0xd8 | F | its copy of a6 zero | a6 (0) | 0x108 |
| `gen_rx_gain_table` | 0x10c | F | its copy of a6 zero | a6 (0) | 0x122 |
| `get_power_atten` | 0x98 | F | its copy of a4 zero | a4 (0) | 0xb6 |
| `get_rfcal_rxiq_data` | 0x4a | F | its copy of a2 zero | a2 (0) | 0x64 |
| `pbus_rx_dco_cal` | 0x140 | F | its copy of a4 zero | a4 (0) | 0x170 |
| `pbus_rx_dco_cal` | 0x2f2 | F | its copy of a3 zero | a3 (0) | 0x314 |
| `pbus_rx_dco_cal` | 0x314 | F | its copy of a4 zero | a4 (0) | 0x328 |
| `pbus_rx_dco_cal` | 0x330 | F | its copy of a3 zero | a3 (0) | 0x344 |
| `phy_rfcal_data_sub` | 0x2c | F | a1 zero (the read-back arm) | a1 (1) | 0x2e |
| `ram2_rfpll_cap_correct` | 0x8e | F | its copy of a1 (use_saved) non-zero | a1 (1) | 0x162 |
| `ram2_rfpll_cap_correct` | 0x108 | F | its copy of a1 zero | a1 (1) | 0x10c |
| `rfcal_pwrctrl` | 0x82 | B | channel index below the last index | a2, the channel count (1) | 0x8e |
| `rfcal_pwrctrl` | 0x9e | B | negated step (byte) above 20 | a2 (1), through the 0x82 arm | 0xa4 |
| `rfcal_pwrctrl` | 0x12c | F | its copy of a7 zero | a7 (0) | 0x15a |
| `rfcal_pwrctrl` | 0x1ee | F | its copy of a7 non-zero | a7 (0) | 0x1f2 |
| `rfcal_txcap` | 0xa2 | F | its copy of a2 zero | a2 (0) | 0xba |
| `rfcal_txcap` | 0xf0 | F | its copy of a2 zero | a2 (0) | 0x106 |
| `rxiq_get_mis` | 0xfe | F | its copy of a2 zero | a2 (0) | 0x136 |
| `set_rx_gain_cal_dc` | 0x110 | B | outer index other than 2 | a1 (0) start, a2 (1 or 3) end | 0x114 |
| `set_rx_gain_cal_dc` | 0x15e | F | its copy of a0 zero; reached only at outer index 2 | a0 with a2 (relational: (a0, a2) is (0, 3) or (1, 1)) | 0x17a |
| `set_rx_gain_cal_iq` | 0x50 | F | a0 zero, at entry | a0 (0) | 0x82 |
| `set_rx_gain_cal_iq` | 0x1b6 | F | its copy of a3 zero | a3 (0) | 0x206 |
| `set_rx_gain_cal_iq` | 0x264 | F | its copy of a3 zero | a3 (0) | 0x286 |
| `set_rx_gain_cal_iq` | 0x2a4 | F | its copy of a0 zero | a0 (0) | 0x2c0 |
| `txdc_cal_init` | 0x76 | F | its copy of a3 zero | a3 (0) | 0x9a |

What the excluded arms do does not matter to the proof; most of the zero tests guard `phy_printf`
calls (debug output), and the others select a calibration mode no default-build caller asks for.

## Premises

**P1: no other entry.** As P1 and P2 of the approved entry-branch proof, from the same census
(`oracle/rv32/phy_caller_args.json`, `tools/phy_caller_args.py`, anchor- and addend-aware over the
default-build archives; review 73 re-derived it):
- none of the 14 bodies is `unconstrained` (not public, not named in ESP-IDF source, no address taken
  through any relocation form; `anchor_resolution` is all 0);
- none has a `rom_ld` row, so no C3 ROM linker script binds its name, and ROM reaches flash/IRAM code
  only through stored addresses, of which there are none for these bodies;
- every entry is therefore one of the default-build call sites the census lists for the body. Their
  `non_default_sites` are `librftest.a` callers (CERT_TEST, default n).

| Body | Default-build call sites (caller + call offset) |
|---|---|
| `freq_get_i2c_data`, `freq_i2c_write_set` | `freq_i2c_data_write` +0x1e, +0x3c |
| `gen_rx_gain_table` | `set_rx_gain_table` +0xe4, +0x108 |
| `get_power_atten` | `rfcal_txiq` +0xe6, `tx_cap_init` +0xd4 |
| `get_rfcal_rxiq_data` | `set_rx_gain_cal_iq` +0x292 |
| `pbus_rx_dco_cal` | `phy_ftm_delay_cal` +0xdc, +0x180; `rfrx_sat_cal_init` +0x74; `set_adc_rand` +0x9e; `set_rx_gain_cal_iq` +0x160; `rfrx_sat_check` +0x1a8; `phy_rx_gain_check` +0xc8 |
| `phy_rfcal_data_sub` | `rf_cal_data_backup` +0xa |
| `ram2_rfpll_cap_correct` | `ram2_rfpll_cap_track` +0x70 |
| `rfcal_pwrctrl` | `tx_pwctrl_init_cal` +0xe6, `tx_ict_stg0_cal` +0x6a |
| `rfcal_txcap` | `tx_cap_init` +0xf4 |
| `rxiq_get_mis` | `rxiq_cover_mg_mp` +0x7e |
| `set_rx_gain_cal_dc`, `set_rx_gain_cal_iq` | `set_rx_gain_param` +0xea, +0x17c |
| `txdc_cal_init` | `bb_init` +0x6a, `rfcal_track` +0x6a |

**P2: the values at the call sites.** [`callsite_args.py`](callsite_args.py) re-derives each argument
independently of the census ([`callsite-args.out.txt`](callsite-args.out.txt)). From each call it
walks back over every path (all predecessors at a join) to the instructions that set the register,
accepts only a load-immediate or a copy it can resolve the same way, lets callee-saved registers
cross calls, and follows a register the caller received unchanged to all of that caller's own call
sites. A labelled instruction in a function with a jump table gets an open predecessor (fails closed;
added after review 84, with a switch-target control). Every row above is a constant, equal to the census:
- `get_rfcal_rxiq_data`'s a2 is `set_rx_gain_cal_iq`'s incoming a3 held in a callee-saved register
  (0 at its only caller); `rxiq_get_mis`'s a2 is passed through `rxiq_cover_mg_mp` from its callers
  (0). The census's caller sets of these pass-through callers are complete by P1 applied to them
  (both are themselves screened, not `unconstrained`).
- `set_rx_gain_param` +0xea is reached from two paths, which set (a0, a1, a2) to (1, 0, 1) and
  (0, 0, 3). The tool shows the two values for a0 and a2; the pairing is the census's relational
  tuple, and can be read off the two blocks that jump to the call (one block sets each tuple).
- Controls in the same run: registers set from non-constants (a pass-through from an unconstrained
  caller, a computed address) come out open, and the join shows both of its values.

**P3: callee-saved registers and frame slots.** Every callee in these windows is compiled code (ROM,
libphy, ESP-IDF C, or an application hook such as a vprintf replacement), so it preserves s0..s11 and
sp (RISC-V psABI); an application callback that broke the ABI or wrote into the caller's frame is
outside the domain (C contract; the W-LOG-HOOK-WRITE ruling, 2026-12-22). Two class-B sites read a
constant from the body's own frame (`freq_get_i2c_data` spills a7, `set_rx_gain_cal_dc` spills a2):
the slot is stored once, at the spill. The bodies' other stores go to other fixed slots, through
argument pointers (`phy_param` fields and caller-frame objects, which lie above the body's frame),
or into a frame array above the slot with non-negative indices (`set_rx_gain_cal_dc`'s array at
sp+100); callees' own frames lie below the body's.

## Class F (22 sites): the register holds the argument at every visit

[`site_regs.py`](site_regs.py) checks each site on the body's control-flow graph
([`site-regs.out.txt`](site-regs.out.txt)):
- **D:** the one copy of the argument into the tested register (none when the register is the
  argument register itself) lies on every path from entry to the site, and (I, added after review 84)
  the argument is intact at the copy: no write of the argument register, a call included, lies on a
  path from entry to the copy, and the copy is on no cycle;
- **K:** no other write of the register reaches the site. Writes are instructions with the register
  as destination and, for an a/t register, every call. The check runs on the graph without the
  site's excluded arm. This is an induction over visits: before the first visit the excluded arm has
  not run; if no write reachable on that graph reaches the site, the register holds the argument at
  that visit, the in-domain arm runs, and the same holds at the next visit;
- **outcome:** the site's test, applied to the constant from P2, selects the in-domain successor
  the regrade recorded.

All 22 pass. The other writes the tool lists are epilogue restores before a return or tail call, the
reuse of the register after the loop (`txdc_cal_init`), and, for argument registers tested directly,
calls and the excluded arm's own spill and reload (`phy_rfcal_data_sub`). An indirect jump other
than a return or a tail call would go to every label (fails closed); a jump through a register after
the frame is released is a tail call. Controls in the same run (each must fail, and does): the outer
loop index of `set_rx_gain_cal_dc` (rewritten in the loop before the site it is tested at), a
real site given the wrong constant, and review 84's mutants M1 (the argument clobbered before its
copy, caught by I) and M2 (the tested register written inside the loop, caught by K).

`set_rx_gain_cal_dc` 0x15e is checked with a0 = 0. That is the value on the only tuple under which
the site runs: it is reached only when the outer index equals 2 (the test just before it), which
needs a2 = 3 (class B, 0x110 below), and the tuple with a2 = 3 has a0 = 0.

## Class B (7 sites)

**`freq_get_i2c_data` 0xec.** The loop index starts at 0 and is changed only by the loop's
increment; the loop test compares its low byte, unsigned, against the count spilled from a7 at entry
(10, P2; the slot is not rewritten, P3) and leaves when the byte reaches the count. At 0xec the byte
is at most 9, and the site's taken arm needs it above 9. (The same bound keeps the switch at 0xf8
within its ten-entry table.)

**`freq_i2c_write_set` 0xd4, 0x152, 0x300.** The body runs five loops over the same count a7 (10,
never written in the body). Each index starts at 0, is changed only by its loop's increment, and is
compared, as a byte, against a7, so it is at most 9 inside the loop.
- 0xd4 (second loop): the index divided by 8 is 0 or 1; the site is reached only when it is non-zero
  (the test before it), and compares it with 1, which is set before the loop and not written inside
  it: always equal, taken (0x116).
- 0x152 (third loop): the index halved is at most 4; the site tests it above 8 (a register set to 8
  before the loop and not written inside it): never, so not taken (0x156).
- 0x300 (fourth loop): as 0xd4, with the comparand 1 set before the loop: taken (0x376).

**`rfcal_pwrctrl` 0x82.** The channel loop runs an index from a2 - 1 down to 0 (as a signed byte)
and leaves when it goes negative; the site tests the index below a2 - 1 (held in a callee-saved
register from entry, not written in the body). With a2 = 1 at both callers the index is 0 on the only
iteration, equal to a2 - 1, so the site always takes the arm that skips the neighbour-channel
difference (0x8e).

**`rfcal_pwrctrl` 0x9e.** The site tests the negated step (as a signed byte) above 20. The step
register starts at 0 (set at entry) and is written:
- at 0x8a, only on 0x82's excluded arm;
- at 0x1ba and 0x1c0, to 1 and -1;
- at 0x1d6, to e - (e >> 2) (16-bit, arithmetic shift), where e is the measured error, clamped to
  [-24, 24] by the two tests at 0x122/0x128 and their arms, and not written between the clamp and
  0x1d6.
For e in [-24, 24], e - (e >> 2) lies in [-18, 18] (e = 24 gives 18, e = -24 gives -18, the map is
monotone), so the negated step is at most 18 and the site is always taken (0xa4). The step register
is callee-saved and has no other writer in the body.

**`set_rx_gain_cal_dc` 0x110.** The outer index starts at a1 (0; one copy at entry), is changed only
by its increment at the loop's end, and the loop runs while the index is below a2 (spilled at entry,
not rewritten, P3), so the index takes 0 .. a2 - 1 with a2 = 1 or 3: at most 2. The site is reached
only when the index is neither 1 nor 0 (the two tests before it), so it is 2 there, and the site
tests it against 2: not taken (0x114). (This also gives the "outer index 2 needs a2 = 3" fact used
for 0x15e.)

## Conclusion

By P1 every in-domain entry is a listed call site; by P2 the argument values are the listed
constants (for `set_rx_gain_cal_dc`, the two tuples); by P3 the registers and slots carrying them
survive the calls in between. Class F then follows from D, K and the outcome check, and class B from
the bounds above. Each of the 29 sites takes only its listed successor in the default domain.

## How the screen witnesses it

Cases with other values in these arguments are labelled by screen (ii) and twinned at the callers'
values; the regrade at c4d6a589 shows all 29 sites one-way (`census.json`). If approved, the sites go
into `tools/infeasible_sites.json` and `tools/ledger_sync.py` returns 12 bodies to strong:
`freq_get_i2c_data`, `freq_i2c_write_set`, `gen_rx_gain_table`, `get_power_atten`,
`get_rfcal_rxiq_data`, `pbus_rx_dco_cal`, `phy_rfcal_data_sub`, `rfcal_pwrctrl`, `rfcal_txcap`,
`rxiq_get_mis`, `set_rx_gain_cal_dc`, `txdc_cal_init`; `set_rx_gain_cal_iq` also needs its approved
0x23e (review 65), and `ram2_rfpll_cap_correct`'s other sites (0xc6, 0xd4) are two-way since this
lane's cases, so both would be strong as well (14 bodies).

## Re-check

    export PATH=<riscv32-esp-elf toolchain>/bin:$PATH
    L=$IDF_PATH/components/esp_phy/lib/esp32c3/libphy.a
    python3 -B callsite_args.py $L     # P2: every row a constant, controls pass
    python3 -B site_regs.py $L         # class F: D, K, outcome; controls fail as expected
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=<body> <member>   # class B by hand
