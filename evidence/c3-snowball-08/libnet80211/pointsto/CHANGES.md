<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ptsto.py interface log

The vap lane (claude/n80-pointsto) owns `ptsto.py`. The node lane (claude/n80-pt-node) and the
eb/TX-descriptor lane (claude/n80-pt-eb) branch from it. Any change to the command line, the output
format or the soundness assumptions is listed here, newest first, so they can rebase.

## claude/n80-pt-eb (eb lane): additions, all opt-in except two soundness fixes

New options (nothing changes when they are absent):
- `--alloc TYPE=SLOT:*@FN`: an allocation site of any size, only at OS-adapter calls inside function
  FN (eb: `ebd=344:*@esf_buf_alloc_dynamic`, `ebd=360:*@esf_buf_alloc_dynamic`). It returns the new
  object or NULL (`('C', 0)`), not X.
- `--layout TYPE=SUB@OFF,...`: sub-objects of an allocation (eb: `ebd=eb@0,lld@48,txd@60,buf@96`).
  Arithmetic by an unknown amount gives `('T', 'TYPE.SUB', None)`, "somewhere inside SUB"
  (assumption A-SUB). Escapes cover every sub-object of the allocation.
- `--static-obj TYPE=MEMBER_SUFFIX:SYM:STRIDE`: a static array of objects; offsets are taken modulo the
  stride (eb: `eb5=esf_buf.o:.LANCHOR5:48`, `txd5=esf_buf.o:.LANCHOR6:36` and the named symbols).
- `--rom-elf ELF --rom-bound NAMES`: analyse the mask-ROM bodies of the names the retail link binds to
  ROM, closed under direct calls, instead of their archive copies (`load_rom`; relocations are
  synthesised from jal targets and lui+use pairs named by the ROM linker scripts).
- `--esc-keep-offsets` (assumption A-EXT in eb/README.md): an escaped atom of a --layout or
  --static-obj type keeps its offset instead of becoming "any offset".
- `--writes-out FILE`: every recorded write and ESC as JSON (`eb/ebq.py` queries it).

Changes in shared code paths (they affect every lane; review them):
- Soundness: ESC is closed under field contents (outside code holding an escaped object can load its
  fields), and a known-offset load from an escaped object's field also returns X | ESC.
- A-NULL: a constant address below 0x1000 is in PMP entry 0's no-access region, so a store there writes
  nothing (no escape) and a load reads nothing. NULL plus a small constant stays NULL; any other constant
  after arithmetic is X (before, `addi` left a stale constant).
- Widening: more than WIDEN distinct constants in one set collapse to X (NULL kept). This bounds the
  work in large functions such as mesh_nwk_task_main.
- Controls: `eb/controls-eb.sh` (positives, negatives, escape); `controls/run.sh` still passes.

## 18e17d2d (stage 0c): the base for the node and eb lanes

- Command line: `ptsto.py [--osi-arity FILE] [--alloc TYPE=SLOT:SIZE]... [--field TYPE:OFF:SIZE]...
  [--extern-entry FN]... [--rom-ld FILE]... [--dump FM.json] OBJ...`
  - `--osi-arity` takes the output of `osi_arity.py IDF_PATH`. With it, only a slot's declared
    arguments escape at an OS-adapter call.
  - `--alloc` takes a g_osi_funcs_p slot and a constant `a0` size. Known C3 sites:
    - node: `372:1008` (`_wifi_zalloc`);
    - vap: `372:580`.
- Output (stdout):
  - `## FIELD` header;
  - `WRITE\tmember\tfn+0xaddr\tinsn\toff=\twidth=\tvalue=`;
  - `## ESC ...`;
  - `ESCAPE\twhy\tatoms\tsites`;
  - `WILD\t(...)`.
- `PTSTO_DEBUG=esc` prints the first site of each escape reason to stderr. `PTSTO_DEBUG=slow`
  prints intraprocedural progress. `PTSTO_DEBUG=bumps` prints parameter growth.
- Controls: `controls/run.sh` (sets a and b, `expected.txt`).

## stage 0d (vap lane)

The command line and output format are unchanged. Model changes:
- The `zero` register and `li` immediates are `('C', n)` atoms (small constants). Stores and loads
  through a C base fault and write or read nothing. Fields keep C values, so NULL stores are visible.
- Allocation results are `{('T', type, 0), ('C', 0)}`: the new object, or NULL.
- OS-adapter calls (`--osi-arity`):
  - Arguments escape only for retaining slots (`OSI_RETAIN`: callbacks, tasks, timers' setfn,
    queues, events, NVS blobs). Their contents escape too.
  - Slots not in `OSI_NOWRITE` record `EXTW:` writes (width None) through their pointer arguments.
  - Without `--osi-arity`, every slot is unknown: it writes and retains all eight argument registers.
- Indirect calls bind the shared `PARAM_IND` / `RET_IND` summaries; every address-taken function
  reads `PARAM_IND`.
- An indirect `jr` follows the function's jump table (R_RISCV_32 to its labels). Without a jump
  table it is an indirect tail call.
- `PTSTO_DEBUG=progress` reports functions that take more than 2 s.

## stage 0e (vap lane): anchor-aware globals

- G atoms are `('G', 'member:section', offset)`. `canon()` resolves a global name, a local anchor
  (`.LANCHORn`) or a section symbol to its defining section, so all three spellings of one address
  agree (control set c).
- An `HI20`/`LO12` load or store uses symbol+addend as the address. The displayed immediate, which
  objdump fills with the addend, is not added again. Before this fix it was counted twice.
- New `--gfield SYMBOL:OFF:SIZE` prints `GWRITE` lines, in the same format as `WRITE`, for stores
  and block writes that can overlap that global field.
- `PTSTO_DEBUG=esctype` prints where each tracked type first enters ESC.

## after the node and eb merges (vap lane)

- `--max-passes N` stops after N global passes. It prints a `## NOT CONVERGED` line, and every
  count in that output is a lower bound.
- The merges into the vap lane kept every lane's options. ROM front ends: `--rom`/`--rom-live-ld`
  (node) and `--rom-elf`/`--rom-bound` (eb). Also `--layout`, `--static-obj`,
  `--esc-keep-offsets` (A-EXT: not evidence, by ruling), `--writes-out` and `--trace-args`.
  `gatom` composes the static-object mapping with the anchor-aware `gkey`. Only A-NULL constants
  (0 <= c < 0x1000) fault.
