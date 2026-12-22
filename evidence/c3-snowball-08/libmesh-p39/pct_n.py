#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""No printf %n conversion anywhere in the given archives (every byte, so every string section of every
member is covered). Controls: the pattern must find %n and %hhn and must not find %%n or %d.
    python3 pct_n.py ARCHIVE.a ..."""
import re, sys
PAT = re.compile(rb'(?<!%)(%%)*%[-+ #0]*(\d+|\*)?(\.(\d+|\*))?(hh|h|ll|l|j|z|t|L)?n')
assert PAT.search(b'abc %n x') and PAT.search(b'%hhn') and PAT.search(b'%-08.3ln')
assert not PAT.search(b'100%%n') and not PAT.search(b'%d %s')
bad = 0
for a in sys.argv[1:]:
    d = open(a, 'rb').read()
    n = len(PAT.findall(d)); bad += n
    print('%s\t%d' % (a.split('/')[-1], n))
sys.exit(1 if bad else 0)
