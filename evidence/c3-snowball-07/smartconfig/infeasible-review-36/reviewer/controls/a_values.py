#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
"""Control/check for site A. Mirrors ht40_scanning_sync_frame's loop as read from the disassembly:
for s7 in (1,0): for s2 in (3,2,1,0): v = fixed[2*s2] (lbu) + sync0 (lhu sc_sync_frame[0]) + 2*s7; compare v == len (a2).
Guard: fixed[0]+128 < len <= fixed[6]+1050.  The found flag a4 starts 0 at 0x72 and is set to 1 at 0x1ae
after any match; 0xa2 (bnez a4) is taken iff a second match occurs in one call.
Reports distinctness and, by exhaustive simulation over every 32-bit-relevant len in the guard window
(any other len cannot match since values lie inside it or the guard exits), the max matches per call."""
import sys
def run(fixed, sync0, label):
    vals=[(s7,s2,fixed[2*s2]+sync0+2*s7) for s7 in (1,0) for s2 in (3,2,1,0)]
    vs=[v for *_,v in vals]
    lo=fixed[0]+128; hi=fixed[6]+1050
    worst=0; worst_len=None
    for L in range(0, 0x10000):
        if not (lo < L <= hi): continue
        m=sum(1 for v in vs if v==L)
        if m>worst: worst, worst_len = m, L
    print(f'{label}: values={vs} distinct={len(set(vs))==8} window=({lo},{hi}] max_matches={worst} at len={worst_len} -> 0xa2 {"REACHABLE" if worst>=2 else "never taken"}')
    return worst
fixed=bytes.fromhex(sys.argv[1]); sync=bytes.fromhex(sys.argv[2]); sync0=sync[0]|sync[1]<<8
r=run(fixed,sync0,'retail')
m1=bytearray(fixed); m1[2]=m1[0]; run(bytes(m1),sync0,'mutant1 fixed[2]=fixed[0] (exact dup)')
m2=bytearray(fixed); m2[2]=m2[0]+2; run(bytes(m2),sync0,'mutant2 fixed[2]=fixed[0]+2 (cross-s7 dup)')
m3=bytearray(fixed); m3[6]=m3[4]; run(bytes(m3),sync0,'mutant3 fixed[6]=fixed[4]')
