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
