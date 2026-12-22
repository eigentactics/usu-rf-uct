<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libbtdm_app: BT function-pointer table slot-reader census (bt-slots)

Lane: bt-slots (Claude fan-out), 2026-12-21/22, from main `046e03f5` plus `claude/bt-strength`
(`1f3e8ce1`, merged here for its `census.json`).

**Question.** bt-strength's census (`../strength/`) put 100 one-way sites in class
`debt-rom-callers`: the tested value depends on the caller, and the body is entered through mask
ROM, an `r_*_funcs_ro` table, or a flash installer. This lane builds the slot-reader census those
sites were waiting for and applies it.

**Result.** The tool, its controls and the census are here. **No site becomes provable; all 100
stay debt**, now with a specific reason each (`census.json`). No PROOF file is written and no ledger
or `infeasible_sites.json` entry changes.

| Residual | Sites | What is missing |
|---|---:|---|
| `not-an-argument` | 80 | Re-derived on the body itself, the tested register is not only an entry argument (a load, a callee return, a constant on another path, or arithmetic on an argument). The callers' NZ facts do not decide it. 42 of these tests are not zero tests either. These sites belong with `debt-heap`/`debt-global` (field or points-to lemmas), not here. 10 mix an entry argument with other values. |
| `reader-passes-possibly-zero` | 8 | The tested value is an argument, but at least one reachable reader passes a value the must-analysis cannot show non-zero (counts in `census.json`, e.g. `r_ke_free` 0x18: 60 of 120 ROM reader calls over the three revisions; `r_co_list_push_back` 0xc: 42 of 57). |
| `handler-table` | 8 | The body has no funcs slot and no direct caller; it is entered through an HCI or LLCP handler table (an `R_RISCV_32` word outside the funcs tables). A handler-table dispatch census is a different job. |
| `escape-closure` | 4 | Every reachable reader passes a non-zero value, but the table pointer escapes (below). |
| **Total** | **100** | |

### The 4 near misses

| Site | Slot | Readers (flash / ROM rev0, rev3, rev101; all reachable) | Tested |
|---|---|---|---|
| `r_co_list_extract_after` 0x10 | `modules+32` | 2 / 2, 2, 2 | `a0` NZ at all 8 |
| `r_co_list_extract_after` 0x2a | `modules+32` | 2 / 2, 2, 2 | `a2` NZ at all 8 |
| `r_co_list_extract_sublist` 0x10 | `modules+36` | 1 / 1, 1, 1 | `a0` NZ at all 4 |
| `r_co_util_read_array_size` 0x8 | `modules+20` | 2 / 2, 2, 2 | `a0` NZ at all 8 (stack addresses in flash) |

All four bodies are ROM-bound (`runs_from: rom`), have no direct flash caller and no address
formation outside the funcs table, and no installer overwrites their slots. What stops a proof is
that the `r_modules_funcs_p` table pointer reaches callees in argument registers:
- per revision, 5 escapes go into opaque callbacks (the H4 transport's read/write callbacks);
- 14 to 15 go into callees whose live-in set contains the register. This is conservative: passing
  the register on to any call counts as a read.
- In flash, 11 are conservative reads and 6 are unresolved.

The base-agnostic check (below) finds no call of a word loaded at offset 20, 32 or 36 from an
entry-argument (or unknown) base. That holds in any reachable ROM function of all three revisions
(133/133/132 such calls, all through the table pointer, a loaded or returned pointer, or a
constant) and in flash (138). That points towards closure. It does not yet
exclude a slot value read through an escaped pointer, stored, and called later. The next step is an
interprocedural pass-through closure of the live-in sets, plus a decision on the H4 transport's
reachability under VHCI (the default HCI mode). Both are recorded here as analysis debt.

### Pass-through closure of the escapes (2026-12-22, `btrw.py escapes`, `escapes.json`)

The read-set engine (`btrw.py`, below) gives each function a transitive set of argument registers
it dereferences: reads, writes, or calls through. An escape of the `r_modules_funcs_p` pointer into
callee register r is harmless only if both hold:
- the callee's transitive summary never dereferences r;
- its closure has no opaque, unresolved or stateful OS-adapter call that could pass r on unseen.

| | harmless | opaque callee | unresolved | dereferences |
|---|---:|---:|---:|---:|
| rev0 | 90 | 34 | 5 | 0 |
| rev3 | 91 | 34 | 5 | 0 |
| rev101 | 90 | 34 | 5 | 0 |
| flash | 28 | 15 | 6 | 1 |

What is left:
- **Opaque callee.** Mostly the AES callees behind `modules+796`/`+936` and the H4 transport's
  receive handlers, whose closures hold callbacks.
- **Unresolved.** The same 5 H4 transport callbacks in every revision. In flash there is also
  `btdm_funcs_table_destroy` freeing the table through the OS adapter.
- **Dereferences.** One: `btdm_controller_init`'s `memcpy`, which is the copy that fills the
  table.

So the closure removes about 70% of the escapes, but the four near misses stay debt until two
things are settled: whether the H4 transport can be reached under VHCI, and the callbacks inside
the AES and H4 callees.

## Tool (`btslots.py`, `btslots_apply.py`, `btslots_selftest.py`)

**One engine for ROM and flash.** For each function it runs a forward dataflow over the CFG.

May-sets of tags, per register and per sp-relative stack slot:
- constants;
- `&T_p` and `T_p + k` (table pointer plus offset);
- `S(T,k)`, the value of slot k;
- `PI(T)`, the pointer plus a non-constant;
- entry argument, callee return, load, stack address, flash symbol address.

Must-NZ facts:
- from non-zero constants, stack addresses, and the non-zero arm of zero tests;
- propagated to every location holding a copy of the tested value. Copy tokens are killed at each
  redefinition and dropped at joins when they differ.

Calls clobber `ra`, `t*` and `a*` (ABI). objdump `#`/`<sym>` comments are stripped and never read.

**Seeds.**
- ROM: constant tracking (`lui`/`auipc`/`addi`/`add`/`mv`/`li`) to the five pointer addresses
  `0x3fcdff80`..`0x3fcdff90`. Constants that fold within 2 KB of them are counted (`folded_near_table`:
  14 per revision).
- ROM, second run (`lo12`): any `lw rd,LO(rX)` with LO the low 12 bits of a pointer address is a
  table-pointer load, and any `addi rd,rX,LO` gives `&T_p`, whatever rX holds (base-agnostic).
- Flash: the `R_RISCV_HI20`/`LO12` relocations naming `r_*_funcs_p`, and `R_RISCV_CALL` for direct
  calls.

**Indirect jumps.** An indirect jump that is not a return and not a slot call takes its targets from:
- jump-table words (ROM data words; in flash, `R_RISCV_32` words into the section);
- addresses formed in code.

With no target, it is a tail call. A control run (`BTSLOTS_ALLEDGES=1`, every instruction a target)
gave spurious slot reads at negative offsets. That is why the restricted rule is used.
Unreached instruction runs are analysed as unnamed function entries and counted (`UNREACHED`
events). In rev3 these are `__mtvec_base` (vectors), `__umodsi3`, `memset` and `__errno`.

**Events recorded** (no instruction text):
- `SLOT-READ`, `CALL` (with per-argument NZ and tags), `SLOT-WRITE`;
- `SLOT-READ-INDEXED` and `CALL-INDEXED`;
- `ESC-ARG`/`ESC-STORE`/`ESC-RET`, with the callee for `ESC-ARG`;
- `DIRECT`;
- `LWCALL`: any `lw rd,k(base)` whose value reaches a `jalr`/`jr`, with the base's tags. This is the
  base-agnostic cross-check, as review 66 did for `net80211_funcs`.

Live-in sets per function (the `ENTRY-READ` reads of entry argument values) resolve escapes.

**Reachability (ROM, per revision).** A ROM function is reachable if it is the closure of any of:
- roots: every uncommented address assignment in the C3 ROM linker scripts except eco7 (a superset
  of what a default minimum-revision-3 BT image links);
- roots: every function whose start address is a 32-bit word at any byte offset of any ROM section;
- edges: direct `jal`/`j`/branch targets, and addresses formed in code (`lui`/`auipc` + `addi`/`jalr`).

Over-approximating reachability is the safe direction here: a reachable reader must be counted.

Result: 3,512 of 3,712 (rev0), 3,658 of 3,854 (rev3) and 3,735 of 4,041 (rev101) functions are
reachable. So "unreachable ROM copy" rarely helps BT sites: the BT ROM script binds almost every
`r_*` name.

**Slot map.** Slots come from the `R_RISCV_32` words of `r_{plf,modules,ip,cca}_funcs_ro`, plus the
flash installers' `SLOT-WRITE` events (`ble_*_funcs_reset` and two option setters: 119 writes).
`btdm_controller_init` copies the three tables into `malloc` blocks (280, 976 and 2,532 bytes) and
stores the pointers. ESP-IDF's C3 sources name none of the five pointers. Of the 17 pinned
archives, only `libbtdm_app.a` and `libbtdm_app_flash.a` reference them (`readelf -r` count, 8,210
and 665; the other 15 have 0). `libbtdm_app_flash.a` is the alternative to `libbtdm_app.a` and is
excluded from the default caller set.

**Apply (`btslots_apply.py`), per site.**
1. Re-derive the tested value with the same engine on the body. The site is `pure-arg` only if every
   tag is an entry argument.
2. Collect every relocation naming the body in the 16 default archives: direct calls; address
   formation, accepted only inside a slot installer; data words, accepted only in a funcs table.
3. Collect the readers of each slot the body occupies, in flash and in each ROM revision, with
   reachability and NZ for the argument register.
4. Collect the table-wide hazards: indexed reads and writes, ROM slot writes, `lo12`-only calls,
   slot reads whose value is not called, and unresolved escapes.

`provable` needs all four clean.

**Held bodies.** Output passes through a scrub that replaces every held name (held bodies, any
symbol defined in a held member, held substrings; Claude-only list) with `(held)`. Without the list
the tool refuses to write. Load-site tags are dropped.

## Numbers (per revision; `census.json` `inputs`)

| | rev0 | rev3 | rev101 | flash `libbtdm_app.a` |
|---|---:|---:|---:|---:|
| table-pointer loads | 4,086 | 4,066 | 4,386 | 5,753 |
| slot reads | 4,209 | 4,188 | 4,514 | 5,882 |
| slot calls | 4,056 | 4,034 | 4,357 | 5,693 |
| indexed reads | 0 | 0 | 0 | 0 |
| `lo12`-only calls (base-agnostic run, beyond constant tracking) | 0 | 0 | 0 | n/a |
| pointer escapes into argument registers | 415 | 420 | 450 | 157 |

For comparison, objdump's symbol comments mark only 1,602 table-pointer loads in rev3. That is the
review-56 undercount again: most loads go through a base register set earlier.

## Controls

**Synthetic** (`btslots.py selftest`, 17/17 pass):
- constant seed;
- review 56's spilled address-of shape;
- pointer plus constant rebase and tail call;
- a switch through the all-edges and the jump-table rule; empty target set means tail call;
- pointer kept in an s-register across a call;
- NZ through a copy, with a guard-removal mutation;
- loop copies;
- stack, constant and entry NZ;
- the `lo12` seed found only with `lo12` on;
- `LWCALL`;
- escapes, slot writes, and indexed reads;
- a low-12-bit mutation that loses the call;
- live-in, including tail calls through `j`.

**On retail inputs (build host, nothing committed but the outcomes):**
- **Injection, rev3** (`BTSLOTS_INJECT`). A synthetic function appended to the ROM forms
  `&r_modules_funcs_p` with `lui`+`addi`, spills it, reloads it, loads the pointer, and calls slot
  32. The census reports `CALL modules+32` in it, with an `ESC-ARG`, an `LWCALL k=32` and its
  reachability. The main-run total rises by exactly one (4,034 to 4,035).
- **Guard mutation, ROM rev3** (`BTSLOTS_NOP=rom::4002fa40=j`). `r_sch_arb_elt_cancel`'s `bnez s0`
  is made unconditional. The `modules+32` and `+48` reader calls at `0x4002fabc`/`0x4002face`
  flip `a2` from NZ to possibly-zero; no call is lost.
- **Guard mutation, flash** (`sch_arb.o:.text.r_sch_arb_elt_cancel:40=j`). The same guard in flash:
  the calls at +0xbe/+0xd0 flip `a2` from NZ to possibly-zero.
- **Rejected variant.** A plain `nop` mutation left the guarded block unreached, and the
  unnamed-entry rule then lost the table pointer. That is why `=j` is used. It also shows that
  unreached runs inside real functions would hide readers; in the retail ROMs the unreached runs
  are only the vector table and three libc routines.

## Reproduce

```sh
. $IDF_PATH/export.sh   # cross binutils; ROM ELFs esp-rom-elfs/20260528 (rev0 11d565922e0a405b,
                        # rev3 19ac22e08707df92, rev101 9495e1453f36f7ee)
cd evidence/c3-snowball-08/libbtdm_app/slots
python3 -B btslots.py selftest
for r in 0 3 101; do nice python3 -I btslots.py rom $ROMDIR/esp32c3_rev${r}_rom.elf RUN/rom-rev$r.json; done   # ~1-4 min each
nice python3 -I btslots.py flash RUN/flash.json $IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app{,_flash}.a
BTSLOTS_HELD=<held list> python3 -B btslots.py apply ../strength/census.json RUN census.json
# controls
BTSLOTS_INJECT=inject.txt BTSLOTS_NOP=rom::4002fa40=j python3 -I btslots.py rom $ROMDIR/esp32c3_rev3_rom.elf RUN/mut-rev3.json
BTSLOTS_NOP=sch_arb.o:.text.r_sch_arb_elt_cancel:40=j python3 -I btslots.py flash RUN/mut-flash.json .../libbtdm_app.a
```

The per-revision event files (`RUN/`) are several MB each. They hold addresses and tags, not
instructions, but they name held functions, so they stay on the build host.

## Read-set / write-set census for the BT screen's stub callees (`btrw.py`, `coupling.json`; 2026-12-22)

**Question.** COORDINATOR-NOTES "2026-12-22 rulings: BT domain screen" item 2 allows a ROM-table
callee to be treated as uncoupled only when a census shows two things:
- it reads no state the case otherwise determines (other stub results, globals the case sets,
  argument memory);
- it stores through no argument pointer.

The callees are the 172 that the bt-audit-2 screen (i) meets with an exact result set. They come
from `oracle/rv32/btdm_stub_returns.json` and `btdm_stub_callers.json` on `claude/bt-audit-2`
(d2be43e4), which this lane reads but does not edit.

**For the bt-audit agent.** `coupling.json` is the file to consume:
- `pairs["<body> <callee>"]` gives `verdict` (`uncoupled` or `coupled`) and `reasons`.
- `uncoupled_pairs` is the list to accept.
- `callees[cb].callee_only_uncoupled` gives the verdict without a body's state.

Callee keys are the stub names in `btdm_stub_returns.json`. Body names are its caller keys.

**Result** (commit 2 of this section, with the printf ruling applied; below). 253 pairs are
listed; 5 more are held and counted only (held (private); see coordinator).
- **18 pairs are `uncoupled`**; the other 235 stay `coupled`.
- Before the ruling, with the same rules otherwise, 14 were uncoupled. The ruling adds the 4
  `mod_slot_256` pairs (`r_h4tl_init`, `r_hci_tl_init`, `r_ke_task_init`, `r_ke_timer_init`).
- The first version of this census (2e532fbc) listed 17. It did not yet count a callee's writes
  to the body's state (below). That rule moves 3 pairs to coupled; the ruling then adds 4.
- 32 of the 167 callees are uncoupled on their own. 27 pairs with such a callee are still coupled,
  because the callee reads or writes a global that the body's own code touches.

Reasons for coupling (one pair can have several):

| Reason | Pairs |
|---|---:|
| reads state the body's case sets | 157 |
| reads argument memory | 149 |
| writes state the body's case sets | 120 |
| reads memory the census cannot name (pointers from unknown memory) | 111 |
| opaque indirect call (callbacks other than the console output path) | 91 |
| stores through an argument pointer | 83 |
| unresolved call (an empty slot, a high-level-interrupt slot) | 66 |
| OS-adapter call with a result or effect (malloc, free, queue, semaphore, rand, ...) | 48 |
| callee or body not found (hook names the archive does not define) | 13 |
| calls another callee the body stubs | 7 |

### The printf ruling (COORDINATOR-NOTES 2026-12-22)

The ruling: the ROM `ets_printf` output path through ESP-IDF's default putc handlers is state-free
for coupling.

**What a default ESP-IDF v6.1.1 C3 image installs**, checked in the source and the ROM:
- `components/esp_system/port/cpu_start.c:264-266` (default UART console, not
  `CONFIG_ESP_CONSOLE_NONE` and not USB-CDC) calls `esp_rom_install_uart_printf()`.
- In `components/esp_rom/patches/esp_rom_sys.c:82-96` (`ESP_ROM_HAS_ETS_PRINTF_BUG` is 1 on the
  C3), that sets `g_uart_print`/`g_usb_print` and calls the ROM's `ets_install_uart_printf`.
- In every revision, the ROM's `ets_install_uart_printf` stores `ets_write_char_uart` into
  `_putc1`: rev3 0x400486b8 stores 0x400481e2 at 0x3fcdf638.
- Nothing in a default image writes `_putc2`, `ets_printf_lock` or `ets_printf_unlock`, so all
  three stay NULL (ROM `.bss`) and `ets_printf`'s guarded calls through them are not made:
  - in the ROM, the only stores to them are in `ets_install_putc2` and `ets_install_lock`, and
    nothing calls either (no `jal` to the function or its `__call_` entry);
  - no pinned archive names either function or the variables (`nm`);
  - `esp_rom_install_channel_putc` is called only under `CONFIG_ESP_CONSOLE_NONE`, by the USB-CDC
    console, by the bootloader, and by `esp_trace`'s USB-JTAG adapter (with NULL). None of these
    is the default.

**How it is applied** (`btrw.py`, `PUTC_DEFAULTS` and `PRINTF_PATH`):
- An indirect call through `_putc1` resolves to `ets_write_char_uart` and is analysed. A call
  through a NULL pointer above is no call.
- `ets_vprintf`'s character callback is a function pointer argument. It resolves at the caller to
  `ets_write_char`, which dispatches through `_putc1`.
- When a callee reaches `ets_printf`, `ets_vprintf` or `ets_write_char`, the path's opaque calls,
  unknown reads and MMIO are dropped, as the ruling says. Its named global reads and writes still
  count.
- So a printf path that reads or writes the body's case state keeps the pair coupled.
- `BTRW_PUTC_OPAQUE=1` turns the ruling off. That run gives the pre-ruling count of 14.

**Caveat for the coordinator.** `ets_install_putc1` is declared in the C3 `rom/ets_sys.h`, so an
application could install its own console callback. The ruling covers the default handlers only,
as applied here.

Rev3 and rev101 decide the verdict. rev0 disagrees on 3 pairs, all dynamic-PTI callees
(`r_lld_adv_dynamic_pti_process` with `mod_slot_396`/`404`, `r_lld_per_adv_dynamic_pti_process`
with `mod_slot_408`). rev0 is not a default target.

**Method.** The `btslots.py` engine runs with `RWMODE` on. Each load and store is classified by
its base register's tags:
- argument memory: derived from an entry argument, or a pointer loaded from argument memory;
- a global: a DRAM constant or a relocation to a non-constant symbol. `*G` means memory reached
  through a pointer loaded from G;
- the value returned by call site `pc`: resolved later through the callee's return summary;
- MMIO, by 4 KB page;
- not state: constant data (ROM DROM/IROM, flash `.rodata`, indexed ROM tables), the stack, and
  the funcs tables and their pointers;
- unknown: anything else.

Calls are recorded with every argument register's tags. The transitive closure (a fixpoint) maps
each of the following through the call site's argument tags:
- the callee's argument reads and writes;
- reads through returned pointers;
- tail-call returns.

Calls resolve through the slot map and the C3 ROM linker scripts. A name bound to ROM runs that
revision's ROM copy. Names `ble_cca.ld`/`ble_test.ld` bind to 0 are never called. Anything else
runs the flash body.

The OS-adapter slots use `struct osi_funcs_t` in `components/bt/controller/esp32c3/bt.c`:
- these are taken as stateless: interrupt disable/restore (+20/+24), yields (+28/+32) and
  `_assert` (+248);
- every other OS-adapter slot couples.

**The body's state.** This is the transitive read and write set of the body's archive copy, with
its own stubbed calls cut: the state its case sets. A pair is `uncoupled` only if all of these hold
in rev3 and in rev101:
- the callee's transitive summary has no argument read and no argument store;
- it has no unknown read, and no opaque, unresolved or stateful OS-adapter call;
- it reads no global that the body's state contains, and writes none (a write to the case's state
  is a side effect a twin would not reproduce; added in commit 2, as the printf control needs it);
- it calls no other callee the body stubs.

**Controls.**
- **Synthetic** (`btrw.py selftest`, 14/14):
  - a global read; a read through a loaded pointer (`*G`);
  - argument reads and stores; reading through a callee's return;
  - a callee that reads a global the body writes is coupled (ruling control 1);
  - a status reader of its own state is uncoupled, including across a critical-section OS call
    (ruling control 2);
  - an argument read through a sub-callee is coupled;
  - mutation: when the body stops writing the global, the pair turns uncoupled;
  - printf: a call through `_putc1` to a handler that writes only MMIO is uncoupled. The same
    handler writing the body's global is coupled. With the ruling off it is opaque.
- **Retail rev3** (`coupling.json` `controls`):
  - (a) 16 pairs are coupled only by shared state, each naming the global (e.g.
    `ble_txpwr_get`/`adv_itf_version_is_legacy` on `p_llm_env`);
  - (b) mutation: for each of the 10 uncoupled pairs whose callee reads a global, making the body
    write that global turns the pair coupled (10/10);
  - (c) printf control: for each of the 3 uncoupled pairs whose callee reaches the output path,
    making the default handler `ets_write_char_uart` write a global from the body's state turns
    the pair coupled (3/3).

**Limits.**
- The pointer tags track one level of `*` (deeper loads keep the same identity), and argument
  memory is not split by depth.
- A global the body never names, but which a case could reach through memory the body only
  reaches through an unknown pointer, is not counted as case state.
- Outside the ruled printf path, log and assert paths count in full.

Reproduce (build host):

    for r in 0 3 101; do nice python3 -I btrw.py scan-rom $ROMDIR/esp32c3_rev${r}_rom.elf RUN/rom-rw-rev$r.json; done
    nice python3 -I btrw.py scan-flash RUN/flash-rw.json $IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a
    BTSLOTS_HELD=<held list> python3 -B btrw.py verdict <bt-audit-2>/oracle/rv32/btdm_stub_returns.json \
        <bt-audit-2>/oracle/rv32/btdm_stub_callers.json RUN coupling.json   # RUN also needs flash.json
