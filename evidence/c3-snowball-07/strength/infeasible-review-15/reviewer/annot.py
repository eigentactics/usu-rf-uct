# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
import sys,re
# annotate objdump -dr output with object and function
obj=fn=None
for line in open(sys.argv[1]):
    m=re.match(r'^(\S+\.o):\s+file format',line)
    if m: obj=m.group(1).split('/')[-1]; continue
    m=re.match(r'^[0-9a-f]{8} <([^>]+)>:',line)
    if m and not m.group(1).startswith('.L'): fn=m.group(1)
    elif line.startswith('Disassembly of section'): fn=line.split()[-1].rstrip(':')
    print(f"{obj}\t{fn}\t{line.rstrip()}")
