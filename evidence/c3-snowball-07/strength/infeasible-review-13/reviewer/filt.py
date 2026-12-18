# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 13 (infeasible-review-13); shipped unchanged otherwise.
import json,sys
R=[(112,120,'slice_end'),(408,416,'interval_start'),(416,424,'window_start'),(424,432,'window_time'),(432,440,'rest')]
for f in sys.argv[1:]:
    for d in json.load(open(f)):
        if d['kind'] in ('STORE_UNK','DERIVED','HI_ADDI_NOREL'):
            print(f,d['kind'],d['sec'],d['addr'],d['detail']);continue
        if not d['kind'].startswith('STORE'): continue
        ea=d['detail'].split('ea=')[1].split()[0]; w=int(d['detail'].split('w=')[1])
        ea=int(ea)
        for lo,hi,n in R:
            if ea<hi and ea+w>lo: print(f,n,d['sec'],d['addr'],d['detail'])
