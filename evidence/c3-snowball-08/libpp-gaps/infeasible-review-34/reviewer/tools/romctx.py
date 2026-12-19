# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
L=open(sys.argv[1]).read().splitlines(); pat=re.compile(sys.argv[2])
fn=None
for i,l in enumerate(L):
    m=re.match(r'([0-9a-f]+) <(.*)>:',l)
    if m: fn=(m.group(2),m.group(1)); continue
    if pat.search(l): print(fn, l.strip())
