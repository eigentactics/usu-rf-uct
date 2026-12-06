<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# A function-level differential oracle for ESP32-S3 (Xtensa LX7) bodies

Research memo, 2026-12-03. Read-only with respect to the repo; everything here lives in this
scratch directory. Nothing was installed and no board was touched.

## Recommendation

Build the S3 oracle on **our own small Xtensa interpreter** with the same hook interface the RV32
harness gets from Unicorn, and anchor its instruction semantics to **real silicon** (one short S3
board run of a conformance suite), with Espressif's prebuilt QEMU as an optional second reference.
Use the C3 work as an accelerator (reuse the proven C and the fixture families for same-named
bodies), with every S3 body still graded by the S3 oracle.

Why this and not an existing emulator:

- No existing emulator can be the harness substrate without a comparable amount of work. Unicorn
  has no Xtensa target. Ghidra's SLEIGH model (and so pypcode/angr) shuffles registers one call
  level deep for the decompiler and has no WindowBase/WindowStart. radare2's ESIL assumes the
  call0 ABI. Espressif's prebuilt QEMU has no plugin support, and its `esp32s3` machine answers
  unmodelled MMIO reads with 0 and discards writes, so per-case register values and read models
  would have to be forced through gdbstub watchpoints.
- The instruction subset is small: S3 libphy + libcoexist use **85 mnemonics** in 17,810
  instructions, all integer. No FP, MAC16, boolean, special-register or S3 "PIE" instructions.
- The prototype already works (below), in about 600 lines of Python with no dependencies.

### What the prototype showed (all measured here, on $DEV_HOST)

| Check | Result |
| --- | --- |
| Decoder against `xtensa-esp32s3-elf-objdump` | 415,930 instructions identical, 0 mismatches, across S3 libphy, libcoexist, libbtbb, librftest, libbttestmode, libpp, libnet80211, libmesh, libbtdm_app, the whole S3 mask ROM and three GCC builds. The 1,026 lines it does not model are FP, system/vector code and literal-pool bytes that a linear sweep prints as instructions. |
| Semantics against GCC 15.2 | A C torture file (SHA-256, CRC, 32/64-bit division through libgcc, multiplies, shifts, bitfields, min/max/clamp, recursion 90 deep, function pointers, jump tables, varargs, VLAs) built at -O2, -Os and -O0 for esp32s3 gives the host build's digests on 9 of 9 runs. About 5.4 M instructions executed; 179 to 326 window spills and fills per run. |
| Mnemonic coverage | 80 of the 85 target mnemonics executed by the torture; `bany` and `bbsi` by the retail bodies below. `movltz`, `movgez` (6 static uses) and `ill` not executed yet. |
| Differential runs on retail S3 libphy bodies | `wait_freq_set_busy`, `ram_i2c_master_reset`, `phy_check_rx_sat`: my C accepted on 14/45/14 cases with both edges of every retail conditional branch taken; the retail opcode mutation caught in all three; **16 of 16 wrong-C mutants rejected**. |
| Speed | 1.2 to 1.5 M instructions/s. Build 0.04 s per body; three machines over 14 to 45 cases in 0.2 to 0.5 s. The whole demo (3 bodies, 19 builds) runs in 1.8 s. |

Mutants the oracle rejected include an off-by-one timeout, a timer read moved ahead of the busy
flag (load order), a store moved across `phy_i2c_exit_critical` (call ordinal), a pulse with the
same final value, a wrong register (`0x6000e008` for `0x6000e004`), 99 polls for 100, a wrong
stack table handed to a g_phyFuns slot, and a naked `ret` for `retw`. The last is the bug class
the S3 port found on hardware as `InstrFetchProhibited`; here it faults at `0x803ffff0` on case 0.

What the prototype does **not** establish: agreement with silicon. The semantic evidence so far is
agreement with GCC's own code generation plus three retail bodies. That is why the plan has a
conformance phase before any S3 ledger credit.

## Ranked comparison

| # | Option | Fidelity | Callees and MMIO | Speed, determinism | Effort | Availability | Main risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Own interpreter + silicon conformance** (recommended) | Real WindowBase/WindowStart, spills as the vector handlers do them, zero-overhead loops. Semantics are ours, so they must be anchored. | Python hooks, as in Unicorn: code hook per callee address, load/store hooks on the peripheral window. | Deterministic. ~1.3 M insn/s, sub-second per body. | 1 to 2 weeks to production parity (prototype exists). | Nothing to install. | A semantic error in our model. Mitigated by decode check at grade time, the silicon suite, optional QEMU cross-check. |
| 2 | **Cross-ISA reuse of the C3 work** (use with 1, not alone) | As an oracle: weak. Same name does not mean same body, and RV32-vs-Xtensa structure matching is heuristic. | n/a | n/a | Days, on top of 1. | Present. | Treating similarity as proof. |
| 3 | **Espressif QEMU, prebuilt** (reference, not substrate) | Mature TCG Xtensa with the real esp32s3 core and ROM. | gdbstub breakpoints for callees. MMIO: catch-all returns 0, writes dropped, some peripherals are live device models; no plugins in release builds. | Fast CPU, but a round trip per stop; arena snapshots over gdb are slow. | 1 to 2 weeks as a harness; 1 to 2 days as a per-instruction reference. | 15.6 MB download, owner approval. | Unsupported by Espressif; MMIO control is awkward. |
| 4 | **On-target differential on an S3** (truth anchor, not substrate) | Exact CPU. | Callees: literal/table redirection to thunks works. MMIO: no trap (2 data watchpoints only); shadow RAM by literal rewriting loses store order, pulses and scripted reads. | Board time, RF and timer state; cases cannot force branches that depend on register values. | 1.5 to 3 weeks for a RAM-loaded body runner. | Boards exist; boardq. | Weaker than emulation exactly where PHY code lives (MMIO). |
| 5 | Self-built QEMU (upstream + `import_core.sh` from the esp32s3 overlay, or the fork with plugins or a custom device) | As 3. | Full control through a plugin or device written in C. | Fast. | 2 to 3 weeks plus a build on every host. | Source build, owner approval. | Maintenance of a private QEMU. |
| 6 | Ghidra p-code / pypcode / angr | Window model is a one-level shuffle with no-op rotate; overflow, underflow absent. | Would need our own window and loop handling around it. | Slow (Java or Python p-code). | 1 to 2 weeks and we still own the hard parts. | Not installed (Ghidra ~0.5 GB + JDK 21; pypcode wheel). | Decompiler-grade semantics. |
| 7 | Unicorn port, radare2 ESIL, Triton, Cadence ISS | Unicorn/Triton: no Xtensa. r2: call0 only. Cadence `xt-run`: proprietary, no public ESP32-S3 core. | | | Unicorn port 3+ weeks. | | Not viable. |

Notes on option 4: it is the right tool for two narrower jobs. First, the conformance suite
(per-instruction vectors plus the torture file, run on the chip, digests compared with the
interpreter). Second, capturing what PHY registers really read during calibration, to justify
fixture read models. Both are short board sessions.

Notes on option 2: the useful form is dynamic. Once the S3 machine exposes the RV32 machine's
interface, the 223 same-named bodies can be tried with the proven C3 C compiled for Xtensa and the
C3 case families ported (both ILP32 little-endian; the S3 port already found struct layout
unchanged). Bodies that pass are done. Bodies that fail go to reconstruction with a precise first
difference. The other worker's symbol mapping feeds this.

## What the oracle must model

Counts from `objdump -d` of the pinned v6.1.1 archives (libphy.a sha256 038ac2bc…, libcoexist.a
4e41ca6e…). libphy has 289 bodies in 22 members; libcoexist 97 in 11.

| Feature | libphy | libcoexist | Note |
| --- | ---: | ---: | --- |
| Instructions (excluding padding bytes) | 15,653 | 2,157 | 33% and 36% are 16-bit density forms |
| `entry` | 289 | 97 | frames 32 to 544 bytes; always `a1` |
| `retw.n` | 310 | 97 | no `ret`, no `retw` (3-byte) |
| `callx8` | 1,112 | 160 | 681 + 126 through `a8` after `l32r` (long calls); 431 + 34 through other registers (g_phyFuns slots, function pointers) |
| `call8` (direct, to a body in the same section) | 3 | 0 | the callee is real code in the retail image |
| `call4`/`call12`/`call0`/`movsp`/`rotw` | 0 | 0 | `movsp` appears in librftest, libpp (12 in all S3 radio archives) |
| `l32r` | 1,792 | 384 | literals sit in the text sections |
| Loads and stores | 4,192 | 390 | unaligned access must fault |
| `memw` | 805 | 54 | no effect in emulation |
| `loop` | 35 (25 bodies) | 0 | LBEG/LEND/LCOUNT; loop-back only on sequential arrival at LEND |
| `jx` | 3 | 2 | jump tables in `.rodata` |
| SAR shifts (`ssl` `ssr` `sll` `srl` `sra`) | 142 | 0 | |
| `extui`/`sext`/immediate shifts | 1,244 | 63 | |
| Multiply (`mull` `mulsh` `muluh` `mul16u/s`) | 46 | 2 | |
| Divide (`quos` `quou`) | 15 | 0 | divide by zero must fault |
| `min` `max` `minu` `maxu` | 53 | 0 | |
| Conditional moves | 68 | 21 | |
| Compare branches | 593 | 157 | |
| Bit-test branches (`bbci` `bbsi` `bany` `bnone`) | 28 | 100 | |
| FP, MAC16, booleans, `rsr`/`wsr`, `rsil`, `s32c1i`, PIE (`ee.*`) | 0 | 0 | the core has them (FPU, MAC16, cop_ai) but these archives do not use them |
| Undefined symbols | 141 | 47 | 13 and 19 are bound to ROM by `esp32s3.rom*.ld` |
| MMIO literals | 393 sites, 180 addresses | 11 sites, 7 addresses | libphy: 0x60006xxx 151, 0x6001cxxx 123, 0x6000exxx 73, 0x60008xxx 13, 0x6001dxxx 11, others 22 |

For the rest of the S3 radio archives the union is 135 mnemonics over 504,489 instructions. Beyond
the libphy set that adds single-precision FP in libpp, libmesh and ble_mesh (`lsi ssi wfr rfr
float.s ufloat.s mul.s add.s sub.s madd.s olt.s ole.s oeq.s bt bf mov.s trunc.s utrunc.s`, about
340 uses), and `nsau salt saltu src bbc bbs remu rems abs subx4 ssai ball bnall movsp break`. The
prototype already models the integer ones. GCC 15.2 emits `salt`/`saltu`, `src`, `nsau` and `movsp`
for our C even where retail does not use them, so the candidate side needs the wider set anyway.

ABI points the harness has to get right:

- Arguments in the caller's `a10..a15` (six, not RV32's eight), then the stack; 64-bit values in
  aligned pairs; return in `a10` (`a11` for the high word).
- "Preserved registers" becomes: on return WindowBase and WindowStart are back to the entry state
  and the caller's `a0..a7` are intact. A body that returns with `ret` or was reached with the
  wrong call size faults.
- Window overflow and underflow never occur in a two-frame run from a clean WindowStart. To be as
  strong as hardware, add a second pass per case with older frames live and a forced spill at each
  callee, which is what a context switch does. That catches code that keeps data in the 16 bytes
  below its stack pointer.

## Stubbing and observation (as prototyped)

- **Build.** `ar p` the pinned member, link it and the candidate with the same script:
  `ld --no-relax --gc-sections -e TARGET`, text at one base, each external bound to a fixed stub
  address or arena address. `--no-relax` keeps retail bytes at their archive offsets, so byte
  mutations address the pinned body. Bind a name only in the image that does not define it.
  Weak undefined symbols (`phy_i2c_enter_critical`) need binding too.
- **Callees.** A code hook at the callee's address in each image, before its `entry`. It records
  the name, the arguments by per-callee kind (integer, C string text, N bytes behind a pointer with
  stack pointers shown as "SP"), and an arena hash; sets `a10`; poisons `a8`, `a9`, `a11..a15`;
  and returns to the address in `a8`. Callees defined in the retail member, including the three
  direct `call8` targets, are hooked at their linked address the same way. g_phyFuns is a table in
  the arena whose slots point at per-slot stub addresses, as on C3.
- **MMIO.** `0x60000000..0x600d0fff` mapped as RAM with a per-case fill. A load hook applies the
  case's read model (a value sequence here; the C3 `phy_hooks` kinds MMIO, TICK, BITS, BUSY key on
  addresses and port directly) and records (call ordinal, address, size, value). A store hook
  records the same tuple. Final register state is in the compared memory.
- **ROM.** Stub by default, with Python models where a body needs a reacting callee (soft-float
  `__divdf3`, `__subdf3`, `__floatsidf`, `__fixdfsi`, `__divdi3`, as wave43 does). An opt-in
  ROM-real pass can map `esp32s3_rev0_rom.elf`, which is already under
  `~/.espressif/tools/esp-rom-elfs/`; the decoder matches objdump on all 124,433 ROM instructions
  it models. That pass needs `rsil`, a few special registers and the ROM data init that
  `rom_image.py` does for C3.
- **Compared per case.** Return value, arena, ordered calls, MMIO stores, MMIO loads, caller
  window, instruction bound, faults. Preflight: both edges of each retail conditional branch and a
  retail byte mutation the cases must catch.
- **Decode gate.** At grade time, require the interpreter's decode of every instruction in both
  linked images to equal objdump's. It costs milliseconds and keeps binutils as the decode
  authority for whatever the compiler emits.

Not covered, as on C3: timing, interrupt effects, analog behaviour. Those stay with board runs.

## Effort and phases

| Phase | Work | Estimate |
| --- | --- | --- |
| 0 | Prototype: interpreter, decode check, torture, three retail bodies with mutants | done (this session) |
| 1 | Harden the interpreter: per-instruction unit vectors for all 135 mnemonics, single-precision FP and booleans for libpp/libmesh, `rsil` and the special registers ROM needs, the dirty-window pass, exhaustive decode check against objdump on a build host | 1 to 2 days |
| 2 | Conformance: generate a firmware that runs the vectors and the torture on an S3 and prints digests; compare with the interpreter; keep the receipt. Optionally the same vectors against QEMU over gdbstub | 1 to 2 days, one short board session |
| 3 | Harness integration in a coordinator worktree: S3 catalog and ledger (archive hash, member, section, offset), Xtensa `build()`, a machine with the RV32 machine's `run(args, memory, index)` contract, packet generation, mmiow/mmio-load/callmem equivalents, the libphy family (S3 g_phyFuns slot map, arity for six register arguments) | 3 to 5 days |
| 4 | First slice: the same-named bodies with C3-proven C, then S3-only bodies; libcoexist (97 small bodies) is a good pilot | campaign |

Total to first graded S3 bodies: about one to two weeks of worker time, no installs.

## Needs the owner's approval

- **Nothing** for the recommended path. Toolchain, ROM ELF and Python are already on $DEV_HOST and
  the build hosts.
- **Optional, recommended as a second reference:** Espressif QEMU, prebuilt.
  `python3 $IDF_PATH/tools/idf_tools.py install qemu-xtensa` fetches
  `qemu-xtensa-softmmu-esp_develop_9.2.2_20260417-x86_64-linux-gnu.tar.xz` (15,619,396 bytes,
  sha256 0eecb2a3…47e35, from github.com/espressif/qemu releases, GPLv2) into
  `~/.espressif/tools/qemu-xtensa/`. $DEV_HOST and $BUILD_HOST_2 have its runtime libraries; $BUILD_HOST and
  $RIG_HOST lack `libslirp0`. No host has QEMU, Ghidra, angr or Unicorn installed today.
- **A board slot** for the phase 2 conformance run (boardq, any S3, radio off).
- Not requested: Ghidra, pypcode/angr, a QEMU source build.

## Confidence and open points

- Measured here: every number in the prototype table and the feature table.
- From documentation and source read over the web today, not from a binary: QEMU's machine layout,
  its catch-all MMIO behaviour, and the release build flags (`--without-default-features`, so no
  plugins). Confirm with `-plugin help` and `-trace help` if it is installed.
- From memory, to be confirmed in phase 2: loop-back does not happen when a taken branch lands on
  LEND; `entry` checks only the quadrant it rotates into; unaligned loads fault on the S3.
- The task brief says 281 libphy functions; I count 289 `STT_FUNC` bodies (289 `entry`
  instructions). The difference is probably local or aliased names; the mapping worker will know.

## Phase 1 hardening: FP coprocessor, booleans, special registers (2026-12-03)

`xtemu.py` now decodes and executes what the S3 radio archives use and what GCC 15.2 emits for
float C at -O0, -Os and -O2 with `-mlongcalls`. This section supersedes the FP and special-register
gaps listed above.

| Group | Instructions (objdump names) |
| --- | --- |
| Loads, stores, moves | `lsi ssi lsip ssip lsx ssx lsxp ssxp wfr rfr mov.s abs.s neg.s` |
| Arithmetic | `add.s sub.s mul.s`, and `madd.s msub.s` fused (one rounding) |
| Conversions | `float.s ufloat.s trunc.s utrunc.s round.s floor.s ceil.s`, scale immediate 0 to 15 |
| Comparisons, branches | `oeq.s olt.s ole.s ueq.s ult.s ule.s un.s bt bf` |
| Conditional moves | `moveqz.s movnez.s movltz.s movgez.s movt.s movf.s movt movf` |
| Booleans | `any4 all4 any8 all8 andb andbc orb orbc xorb`; BR is real state, 16 bits, not windowed |
| Registers | `rur`/`wur` `fcr fsr`; `rsr`/`wsr`/`xsr` `br ps ccount scompare1 windowbase windowstart`; `rsil` |
| Divide, square root | `const.s div0.s sqrt0.s nexp01.s mkdadj.s mksadj.s maddn.s addexp.s addexpm.s divn.s`, as sequences (below) |

Three points where the pinned toolchain differs from the phase 1 brief:

- The S3 core has no `lsiu ssiu lsxu ssxu` (its assembler rejects them). It has the post-increment
  `lsip ssip lsxp ssxp`: access at `AR[s]`, then advance `AR[s]`.
- There is no `any`; the boolean reductions are `any4 all4 any8 all8`.
- GCC 15.2 never emits the divide and square-root helpers. `a / b` is a call to libgcc `__divsf3`;
  `sqrtf` reaches libgcc `__ieee754_sqrtf` through newlib. Those two routines use the helpers, and
  so does the ROM's `__divsf3`, which is the same 89 bytes. libgcc's `__recipsf2` and `__rsqrtsf2`
  (`recip0.s`, `rsqrt0.s`) are never called by compiled C, so `decode()` does not know them.

What compiled C reaches (torture_fp at the three levels): `abs.s add.s sub.s mul.s madd.s msub.s
neg.s mov.s movt.s float.s ufloat.s trunc.s utrunc.s oeq.s olt.s ole.s ueq.s ult.s ule.s un.s bt bf
movt movf lsi ssi wfr rfr`, plus the helper sequences inside libgcc. GCC mostly selects between
floats with integer conditional moves on the bit patterns; it used `movt.s` in two torture
functions, and `movltz.s` for `c < 0 ? a : b` in a separate compile. It uses `float.s`/`trunc.s`
with a scale for a multiplication by a power of two. The rest of the table is reached only by the
assembly vectors.

### Semantics

- Arithmetic is exact binary32 on Python integers (`f32_round` and friends), one rounding per
  operation in the FCR rounding mode. Flags accumulate in FSR bits 7 to 11 (I U O Z V); each
  instruction can raise only the flags its iclass in the core description lists.
- `SILICON_QUESTIONS` in `xtemu.py` is the one list of behaviours that only silicon can settle.
  Each entry has the chosen answer, the alternatives that are implemented, what QEMU 5.0.1 and
  Espressif QEMU 9.2.2 do, and a probe for the phase 2 board run. `MODEL` holds the answers;
  an `Xt` instance copies it to `xt.model`, and `xt.use(answers)` changes several at once.
  `QEMU_5_0_1` is the set of answers that reproduces the Unicorn build. The unaligned-access
  answer stays the older attribute `xt.unaligned`; FP loads and stores go through the same path
  as the integer ones, so they follow whatever policy it holds.
- The divide and square-root helpers have no public bit-level definition. They run symbolically:
  an FP register then holds the expression that produced it. `divn.s` accepts its operands only
  if they are exactly the libgcc `__divsf3` or `__ieee754_sqrtf` dataflow (any register
  allocation, so ESP-IDF's `test_fp.c` copy passes too) and then gives the correctly rounded
  IEEE result, with V/Z raised at `mkdadj.s`/`mksadj.s` and O/U/I at `divn.s`. Reading a helper
  result any other way is a fault. That the silicon sequence is correctly rounded is itself on
  the list for phase 2.
- PS is a register (`rsil`, `rsr`/`wsr`/`xsr`); INTLEVEL only reads back. With WOE clear or EXCM
  set there are no window overflow checks and no loop-back, and `entry`/`retw` fault. CCOUNT
  advances by one per executed instruction, a convention of the model. BR, FR, FCR, FSR start
  as 0. CPENABLE is not modelled.

### Checks

| Check | Result |
| --- | --- |
| `check_decode.py dis/*.dis` | 426,926 instructions identical, 0 mismatches. FP and boolean lines not modelled: libpp 149 to 0, libmesh 58 to 0, librftest 2 to 0, ROM 308 to 0 (and its 16 `rsil` and 11 `rsr.ccount`). The ROM's remaining 367 are PIE (168) and exception, interrupt, debug, MAC16 and `l32e`/`s32e` code (199). |
| Exhaustive decode (`exhaustive_decode.py` from agent/s3-oracle, 8,421,376 encodings) | same 5,537,566 (was 5,106,862); different 0; xtemu decodes an illegal encoding 0; size disagreement 0; decoded without a handler 0 |
| `run_torture_fp.py` (host reference, 12 digests per run) | 9 of 9 at -O2/-Os/-O0, three seeds; 24 of 24 with the random loops run 20 times over eight seeds (results/torture_fp.txt) |
| `fp_vectors.py`, host FPU reference | 182,770 of 182,770 vectors: result bits, FSR flags and BR, four rounding modes |
| `fp_vectors.py`, exact reference (fractions and logic) | 23,105 of 23,105 |
| Fault vectors | 21 of 21 raise the named fault |
| ROM `__divsf3` (retail bytes) on the divide vectors | 19,456 of 19,456 |
| Unicorn (QEMU 5.0.1) against xtemu with the `QEMU_5_0_1` answers | 154,469 of 154,469 vectors identical in 113 families; torture_fp sections it can run: 9 of 9 light, 12 of 12 at scale 20 |
| `fp_mutants.py` | 51 of 51 wrong readings of an instruction caught by the vectors; 28 also change a torture_fp digest |

The mutants are the hidden-check evidence. Examples: ties rounded away from zero fail 16
families and eight torture digests; underflow detected before rounding fails `mul.s`, `madd.s`,
`msub.s` and the flags digest; `lsip` pre-incrementing fails only its own family, because GCC
never emits it.

### Where QEMU and xtemu differ

Measured against the Unicorn build (QEMU 5.0.1 translators), per output column of the vectors:

- NaN operands: QEMU 5.0.1 returns the first NaN operand and has no signaling NaNs; xtemu returns
  the last one, quieted, and raises V. About 5% of the arithmetic vectors differ in the result.
- FSR: QEMU 5.0.1 never raises a flag. Every vector that raises one differs in FSR.
- FCR/FSR read-back: QEMU 5.0.1 keeps `FCR & 0xfffff07f` and `FSR & 0xffffff80`; xtemu keeps all bits.
- Unaligned `lsi`: QEMU ignores the low address bits; xtemu faults under its default `xt.unaligned`.
- QEMU 5.0.1 has no `const.s`, no `div0.s` family and no `lsip ssip lsxp ssxp` (illegal instruction).
- CCOUNT is clock-driven there and was not compared.

With those answers switched (`QEMU_5_0_1`) the two agree on every vector, so nothing else differs.

From reading Espressif QEMU 9.2.2's source (no binary here): it computes the quotient in
`mkdadj.s` and the root in `mksadj.s` and makes the other helpers no-ops, `maddn.s` included, so
only the exact libgcc sequence works there and a helper used alone is silently wrong; `const.s`
takes its immediate modulo 4; `trunc.s` with a scale can raise O and I from an intermediate
`scalbn`; `utrunc.s` of a negative value overwrites FSR with V alone; FCR and FSR keep only
`0x7f` and `0xf80`. xtemu follows its NaN order, signaling NaNs, flag accumulation and
after-rounding tininess, and none of the points in this paragraph. That tree has `target/xtensa`
but not QEMU's `fpu/`, so two details are from memory of its softfloat and not from a file read
here: the three-operand NaN order for `madd.s` (addend first) and invalid for `0 * inf + NaN`.

### Not modelled

- `recip0.s`, `rsqrt0.s`: not reachable from compiled C.
- The helpers outside the two libgcc sequences, and their individual results. They fault.
- FP exception traps (the FCR enable bits are stored and ignored), CPENABLE and lazy coprocessor
  state, a true unaligned access.
- The alternatives `nan_propagation="default"`, `tininess="before"`, `madd_rounding="separate"`
  and `fcr_fsr_fields="qemu-9.2.2"` are implemented and shown to be distinguishable (each is a
  mutant), but no engine here checks them as models in their own right.
- The ROM's exception, interrupt, debug and MAC16 code, and PIE.

## Unicorn as the second engine on the measured model (2026-12-04)

The Unicorn fork (`~/code/local/unicorn-xtensa`, branch `xtensa`, README-XTENSA.md there) now
models the ESP32-S3 as measured, not QEMU 5.0.1's Xtensa target. `unicorn/` here is everything
this repository holds of it: the adapter that gives the engine the `xtemu.Xt` interface, the script
that builds the engine at a pinned commit, and the cross-checks. The engine source is GPLv2 and
third-party and is never copied here.

This section supersedes what the FP section above says about "the Unicorn build": that was the
spike, QEMU 5.0.1's translators unchanged. `QEMU_5_0_1` is still the set of answers that
reproduces stock QEMU 5.0.1, and both engines still implement it, as an alternative.

```sh
unicorn/build_unicorn.sh FORK_DIR_OR_BUNDLE [WORK] [--unit-tests]   # the pinned commit, into unicorn/work
source ~/esp/esp-idf/export.sh; ./build.sh
unicorn/run_acceptance.sh ../../../local/s3-silicon [--idf-app ELF] [--harness CHECKOUT] [--controls]
PYTHONPATH=unicorn python3 run_vectors.py --engine unicorn         # any single check
```

On a fresh checkout `build.sh` stops in `silicon_fp/gen_fpv.py`, which needs `torture/fp_ref_host`
before the script has built it; build that one binary first (the `gcc -O1 ... fp_ref.c` line of
`build.sh`). Not changed here.

What the engine does now where the spike did not. The engine's own reset state is the chip
(unaligned access by region); the adapter starts from xtemu's defaults instead (`unaligned =
"fault"`), so a script behaves the same on both:

- Unaligned 16/32-bit loads and stores, FP ones included, follow `xt.unaligned` exactly as xtemu:
  `silicon` accesses the bytes at the address inside internal DRAM and raises LoadStoreAlignment
  elsewhere. The instruction-bus RAM rules are the same as xtemu's.
- `movsp` with the caller spilled takes the Alloca exception into `unicorn/vectors.S`:
  `_UserExceptionVector`, the head of `_xt_user_exc`, `_xt_alloca_exc` and the underflow handlers,
  the bytes ESP-IDF v6.1.1 links (compared with a built IDF image and with the mask ROM).
- The FPU is xtemu's default model: last NaN quieted, signaling NaNs, FSR flags per instruction
  class, all FCR/FSR bits, tininess after rounding, fused `madd.s`/`msub.s`, the measured
  `utrunc.s` and divide/square-root NaN rules.
- `const.s`, the post-increment loads and stores, and the `div0.s` family. The helpers run
  symbolically, as in xtemu: `divn.s` gives the IEEE result only at the end of the libgcc
  `__divsf3` / `__ieee754_sqrtf` dataflow, and reading a helper result any other way is a fault.
  The two engines fault on the same inputs; they represent the expression differently (a
  structural hash there, a tree here).
- A code hook is called once per executed instruction and what it writes to the window is in
  effect at once; `mem_write` reaches code that has already run; a fault is worded as xtemu's.

Checks ($BUILD_HOST, engine 03093ea2 built from a bundle by `build_unicorn.sh`; output in
`results/unicorn/`):

| Check | Result on Unicorn |
| --- | --- |
| `run_vectors.py --engine unicorn` | 5,903 of 5,903 equal the reference, same output sha256 as xtemu and silicon; 9 of 9 fault vectors raise the named fault |
| `fp_vectors.py --unicorn` | Unicorn == xtemu's default model on 125 of 125 compared families, 205,841 vectors; the same under the `QEMU_5_0_1` answers; 21 of 21 fault vectors raise the fault xtemu raises. Not compared: the CCOUNT family (42 vectors), a convention of xtemu's |
| `run_torture.py --engine unicorn` | 9 of 9 digest sets equal the host; instruction, overflow and underflow counts equal xtemu's |
| `run_torture_fp.py --engine unicorn` | 9 of 9 at scale 1 and 24 of 24 at scale 20 over eight seeds: all twelve digests equal the host, division and square root included |
| `run_si_probes.py s2-run4-iram.log --engines xtemu,xtemu-noscratch,unicorn` | window probe: stack region IDENTICAL to silicon (1,020 words); alloca probe: IDENTICAL (it was a fault before) |
| `heldout.py reproduce results/silicon/heldout-predictions.json unicorn` | 9,360 of 9,360 committed predictions, 28 of 28 families |
| `unicorn/silicon_direct.py` | against the board directly: 122 of 126 fp_vectors families (205,775 vectors) in both captures, the other four for the reasons xtemu has (PS and window at the call, the clock, the scratch page not being DRAM here); held-out capture 9,360 of 9,360 |
| `unicorn/test_regions.py` | 2,856 instruction accesses and 216 harness accesses identical on both engines over three policies; the board's 14 unaligned and IRAM stages reproduced by both |
| `unicorn/test_handlers.py` | handler bytes equal the ROM's (174) and an IDF image's (219, with `_xt_alloca_exc`); alloca for a call4, call8 and call12 caller identical to xtemu |
| `unicorn/test_alternatives.py` | each of the 9 alternative answers and the `QEMU_5_0_1` set: Unicorn == xtemu on 125 of 125 families, and at least one family tells it from the measured behaviour |
| `unicorn/test_faults.py` | 24 fault conditions: the same fault class on both engines for 23, and the machine usable afterwards for all; `s32c1i` differs by design |
| `unicorn/test_engine.py` | model registers, context, instances, read hooks, a spill from a hook before each of 266 instructions in turn, one hook call per instruction (370,792), code patched after a run, late hooks, the unaligned log |
| `unicorn/test_oracle_demo.py` (and `--fast`, `--exact`) | the three retail libphy bodies, three window passes, three images: records identical; 18 of 18 wrong-C mutants rejected by both at the same place |
| `unicorn/harness_xcheck.py` on agent/s3-harness at 4136e6eb | 37 bodies: 4,226 of 4,226 observation digests identical; 596 retail byte mutations, 573 caught by each engine, the same 23 survivors; 19 smoke sources accepted by both |
| `unicorn/test_threads.py` | 40 processes x 16 threads making their first instance together; 16 threads emulating at once: every digest set equal the host |
| Unicorn's unit tests, xtensa+riscv build | `test_xtensa` 13 of 13, `test_riscv` 28 of 28 |

`unicorn/negative_controls.py` switches one behaviour off at a time through the engine's model
register and requires that the listed checks fail and no others (`results/unicorn/
negative_controls.txt`). `fp_mutants.py` and `vector_mutants.py` remain the controls for xtemu.

Known differences between the engines (`unicorn/test_differences.py`, `test_faults.py`):

- CCOUNT: one per instruction on xtemu, constant on Unicorn; neither is the chip's clock.
- PS.OWB: Unicorn sets it at each window exception, as the chip does; xtemu's spills are not
  exceptions and leave PS as written. A body that exposes a PS value read after an overflow or
  underflow differs. None of the 37 pilot bodies reads PS.
- Instructions xtemu has no model for (MAC16, `s32c1i`, the exception registers) run, or fault
  differently, on Unicorn. PIE and `recip0.s`/`rsqrt0.s` fault on both with the same class.
- `spills`/`fills` after a fault inside a window handler: Unicorn counts the handler entry, xtemu
  the completed spill or fill.
- `seen`, `icount` and range hooks need `trace_all=True` on Unicorn (the default).

## Files here

| File | What |
| --- | --- |
| `xtemu.py` | the interpreter (decoder, windowed registers, loops, hooks) |
| `xtelf.py` | minimal ELF reader |
| `check_decode.py` | decoder vs objdump listing |
| `run_torture.py`, `torture/torture.c` | semantics torture, host vs esp32s3 builds |
| `oracle_demo.py`, `demo/cand_*.c` | differential runs, retail mutations, wrong-C mutants |
| `survey.py`, `dis/*.mnem`, `dis/*.dis` | disassembly surveys |
| `results/torture.txt`, `results/oracle_demo.txt`, `results/decode_check.txt` | outputs of the runs quoted above |
| `run_torture_fp.py`, `torture/torture_fp.c` | FP torture, host vs esp32s3 builds; `--engine unicorn` for the Unicorn build |
| `fp_vectors.py`, `torture/fp_ref.c` | per-instruction FP, boolean and special-register vectors; host-FPU and exact references; `--unicorn` |
| `fp_mutants.py` | negative controls: wrong readings of an instruction that the vectors must catch |
| `results/torture_fp.txt`, `results/fp_vectors.txt`, `results/fp_mutants.txt`, `results/exhaustive_decode_fp.txt` | outputs of the phase 1 FP runs ($BUILD_HOST) |
| `unicorn/` | the Unicorn engine as second engine: `build_unicorn.sh` (pinned build), `ucxt.py`/`uxt.py` (adapter), `vectors.S` (handlers), tests, `run_acceptance.sh`, `negative_controls.py` |
| `results/unicorn/` | output of `unicorn/run_acceptance.sh --controls` on the pinned engine |

Reproduce from this directory, after `source ~/esp/esp-idf/export.sh; ./build.sh` (checks the
inputs against `inputs.sha256`, then regenerates the torture ELFs, host binary and `dis/`):
`python3 run_torture.py`, `python3 oracle_demo.py`,
`python3 check_decode.py dis/libphy.dis dis/libcoexist.dis`.
The FP checks: `python3 run_torture_fp.py`, `python3 fp_vectors.py`, and on a build host
`python3 fp_mutants.py`. With the Unicorn engine (`unicorn/build_unicorn.sh` first, then
`PYTHONPATH=unicorn`): `python3 fp_vectors.py --unicorn`, `python3 run_torture_fp.py --engine unicorn`,
or everything at once with `unicorn/run_acceptance.sh`.
