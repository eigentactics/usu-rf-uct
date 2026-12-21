<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-dead-branches: three one-way sites decided by earlier tests of the same register

Author: claude/n80-s-ioctl (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed: infeasible
review 51, all three sites APPROVED.

Archive: libnet80211.a, sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`
(ESP-IDF v6.1.1, `components/esp_wifi/lib/esp32c3/`). Offsets are retail body offsets, as in
`oracle/rv32/verify.py`'s exemption table.

Each site below compares a register whose value is already fixed by earlier tests on every path to
the site. The basis is the body's own control flow and register dataflow. Nothing depends on memory
contents, other tasks, callbacks or callee behaviour, except that callees preserve `s0`–`s11`, as
the RISC-V psABI requires of every callee. So no domain assumption is needed beyond "the retail
bytes execute as written".

Regenerate the listings (not committed):

```sh
A=~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libnet80211.a
riscv32-esp-elf-ar x "$A" ieee80211_ioctl.o ieee80211_sta.o
riscv32-esp-elf-objdump -d --disassemble=wifi_set_channel_process  ieee80211_ioctl.o > ch.txt
riscv32-esp-elf-objdump -d --disassemble=wifi_set_protocol_process ieee80211_ioctl.o > pr.txt
riscv32-esp-elf-objdump -d --disassemble=sta_input                 ieee80211_sta.o   > si.txt
```

`reachdef.py` (this directory) prints the definitions of a register that reach a site, and a site's
predecessors (fall-through and branch edges), from such a listing. It refuses bodies with indirect
jumps other than `ret` or tail calls. Calls are modelled per the psABI. Outputs quoted below came
from these commands.

## wifi_set_channel_process +0x94 (`beq s0,a5,122`, a5 = 3): never taken

```
6c: addi  s7,s0,-2
70: li    a5,1
74: bltu  a5,s7,8e      # to 0x8e only when (u32)(s0 - 2) > 1, i.e. s0 not in {2, 3}
...
8e: beq   s0,a5,12a     # a5 = 1
92: li    a5,3
94: beq   s0,a5,122     # the site
```

- `reachdef.py ch.txt zero 8e|92|94`: predecessors 0x8e ← [0x74], 0x92 ← [0x8e], 0x94 ← [0x92].
  So 0x94 is reached only along 0x74 (taken) → 0x8e (not taken) → 0x92.
- `reachdef.py ch.txt s0 94`: the only definition of s0 that reaches 0x94 is `26: lbu s0,0(a5)`.
  `reachdef.py ch.txt s7 74`: s7 is `6c: addi s7,s0,-2`. So s0 at 0x94 is the s0 that 0x74 tested.
- `reachdef.py ch.txt a5 94`: a5 = 3 (`92: li a5,3`).
- 0x74's taken edge needs (u32)(s0 − 2) > 1, so s0 ∉ {2, 3}. Hence s0 ≠ 3 at 0x94, and the taken
  arm (to 0x122) is infeasible. The fall-through arm (0x98) is the one every case reaches.

## wifi_set_protocol_process +0xa0 (`bnez s0,f6`): never taken

```
10: lbu   s0,8(a0)
32: li    a2,1
3a: bne   s0,a2,52      # not taken: s0 == 1
3e: addi  a5,a5,-2
40: bgeu  s0,a5,60      # to 0x60 with s0 == 1
...
52: li    a0,258
56: bnez  s0,44         # not taken: s0 == 0
58: andi  a5,a5,253
5c: bne   a5,a2,44      # falls through to 0x60 with s0 == 0
60: ...
6c: bne   s0,a5,98      # a5 = 1 (66: li a5,1); to 0x98 only when s0 != 1
98: lbu   a5,156(a4)
9c: bne   s1,a5,b8
a0: bnez  s0,f6         # the site
```

- Predecessors (`reachdef.py pr.txt zero …`): 0x3e ← [0x3a], 0x40 ← [0x3e], 0x52 ← [0x3a],
  0x56 ← [0x52], 0x58 ← [0x56], 0x5c ← [0x58], 0x60 ← [0x40, 0x5c], 0x6c ← [0x68], 0x98 ← [0x6c],
  0x9c ← [0x98], 0xa0 ← [0x9c].
- `reachdef.py pr.txt s0 a0`: the only definition of s0 reaching 0xa0 is `10: lbu s0,8(a0)`. The
  same holds at 0x3a, 0x56 and 0x6c, since no instruction in the body between 0x10 and 0xa0 writes
  s0. a2 = 1 at 0x3a (`32: li a2,1`), and a5 = 1 at 0x6c (`66: li a5,1`).
- 0x60 is entered either from 0x40, which follows 0x3a not taken (s0 = 1), or from 0x5c, which
  follows 0x56 not taken (s0 = 0). So s0 ∈ {0, 1} at 0x60.
- 0x98 is entered only from 0x6c taken (s0 ≠ 1). So s0 = 0 on 0x98 → 0x9c → 0xa0.
- Hence `bnez s0` at 0xa0 never branches, and the taken arm (to 0xf6) is infeasible. The 0xf6 block
  is still reached, from 0x14 (s1 == 0), so it is not dead code. Only this edge is.

## sta_input +0x49c (`bne s9,a1,3e8`, a1 = 8): never taken

```
206: lbu   s11,0(s10)    # frame-control byte 0
216: andi  s9,s11,12     # s9 = type bits: 0, 4, 8 or 12
...
2ac: andi  a5,s11,4
2b0: beqz  a5,39a        # to 0x39a only when bit 2 is clear
...
39a: ... (ieee80211_gettid call at 0x3a4)
3ba: bnez  s9,498        # to 0x498 only when s9 != 0
498: li    a1,8
49a: li    a2,1
49c: bne   s9,a1,3e8     # the site
```

- Predecessors: 0x49c ← [0x49a], 0x498 ← [0x3ba], 0x3ba ← [0x3b6], 0x39a ← [0x2b0],
  0x2b0 ← [0x2ac]. `.L936` (0x498) is referenced only from 0x3ba, and `.L930` (0x39a) only from 0x2b0.
- `reachdef.py si.txt s9 49c` and `… s9 3ba`: the only definition of s9 reaching either is
  `216: andi s9,s11,12`. The body's other writes to s9 (0x240 `li s9,0`, then `j 480`; 0x4f6 and
  0x51c `li s9,8`) do not reach these sites. Calls in between (memcmp, the esp_mesh_quick_funcs
  slot at 0x350, ieee80211_gettid at 0x3a4) preserve s9 under the psABI.
- `reachdef.py si.txt s11 2ac`: the only definition of s11 reaching 0x2ac is `206: lbu s11,0(s10)`,
  the same value that produced s9 at 0x216. (The body's `li s11,24` at 0x2b8 is after 0x2b0.)
- On the only path, 0x2b0 is taken, so s11 & 4 == 0, and therefore s9 = s11 & 12 ∈ {0, 8}. 0x3ba is
  taken, so s9 ≠ 0, and therefore s9 = 8. `reachdef.py si.txt a1 49c`: a1 = 8 (`498: li a1,8`). So
  `bne s9,a1` at 0x49c never branches, and its taken arm is infeasible.
- This holds whatever bytes the received frame carries (the received-frame ruling): the argument
  uses only the relation between two masks of one loaded byte.
- sta_input keeps one other one-way site, 0x5c. It is held (see README) and is not covered here.

## What a reviewer should check

1. That no other edge enters the quoted windows. Branch targets were taken from the listing's
   encoded offsets. reachdef.py builds predecessor lists from every branch, jump and fall-through
   in the body, and it refuses indirect jumps.
2. That the quoted defining instructions are the only writes of the register on the paths. This is
   reachdef.py's output; spot-check it by searching the listing for the register name.
3. Codegen dependency (infeasible_sites policy): a C change touching these compares needs fresh
   evidence.
