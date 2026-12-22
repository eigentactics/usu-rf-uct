<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ptsto.py interface log

The vap lane (claude/n80-pointsto) owns `ptsto.py`. The node lane (claude/n80-pt-node) and the
eb/TX-descriptor lane (claude/n80-pt-eb) branch from it. Any change to the command line, the output
format or the soundness assumptions is listed here, newest first, so they can rebase.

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
