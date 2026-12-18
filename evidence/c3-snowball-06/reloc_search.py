#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 snowball 06 (copied from lane 1's evidence/c3-snowball-04/reloc_search.py, unchanged logic):
independent relocation search over every ESP32-C3 prebuilt archive in ESP-IDF.
For each target body: any relocation, in any section (text, rodata, data, srodata, sdata, init_array...),
whose symbol is the body's name or the body's own section symbol (.text.<name>).

    python3 evidence/c3-snowball-06/reloc_search.py BODY... > evidence/c3-snowball-06/reloc-search.txt

Known positives passed alongside (snowball 06): sms4_encap (.data.sms4, libnet80211), agg_cli_init
(.srodata, libble_mesh), wapi_get_bssid (address taken in .text.wapi_sm_init), and from
libsmartconfig itself sc_PackCallback (address taken in .text.sc_wifi_scan_done) and
restart_delay_cb (address taken in the TOUCH_* bodies)."""
import glob, os, re, subprocess, sys, collections, hashlib
idf = os.path.expanduser('~/esp/esp-idf')
RE = glob.glob(os.path.expanduser('~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-readelf'))[0]
archives = sorted(set(glob.glob(f'{idf}/components/**/esp32c3*/**/*.a', recursive=True) + glob.glob(f'{idf}/components/**/lib/esp32c3/*.a', recursive=True)))
targets = sys.argv[1:]
hits = collections.defaultdict(list); datarel = collections.Counter(); nobj = 0; example = {}
for a in archives:
    out = subprocess.run([RE, '-rW', a], capture_output=True, text=True).stdout
    obj = sec = None
    for line in out.splitlines():
        m = re.match(r"File: .*\((.*)\)", line)
        if m: obj = m.group(1); nobj += 1; continue
        m = re.match(r"Relocation section '\.rela(\S*)'", line)
        if m: sec = m.group(1); continue
        f = line.split()
        if len(f) >= 5 and re.fullmatch(r'[0-9a-f]{8}', f[0]):
            sym = f[4]
            if not sec.startswith('.text') and 'R_RISCV_32' == f[2]:
                datarel[os.path.basename(a)] += 1
                example.setdefault(os.path.basename(a), (obj, sec, sym))
            for t in targets:
                if sym == t or sym == f'.text.{t}':
                    hits[t].append((os.path.relpath(a, idf), obj, sec, f[2], sym))
print('archives', len(archives), 'objects', nobj)
for a in archives: print(' ', hashlib.sha256(open(a,'rb').read()).hexdigest()[:8], os.path.relpath(a, idf))
print('R_RISCV_32 relocations outside .text (data/rodata tables) per archive:', dict(datarel))
print('one data-section example per archive:'); [print(' ', k, v) for k, v in example.items()]
for t in targets:
    print(t, len(hits[t]), 'hits'); [print('   ', h) for h in hits[t]]
