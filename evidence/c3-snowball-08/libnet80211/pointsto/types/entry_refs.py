#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pt-types lane (claude/pt-types, 2026-12-21): names that code outside the analysed archives can refer to,
for `ptsto.py --fnptr --entry-refs`.

A global symbol defined in the analysed objects is listed when
  - it appears as an identifier in any text file under IDF_PATH/components (C/C++ sources and headers,
    assembly, linker scripts and fragments, CMake/Kconfig): ESP-IDF code and the public headers an
    application compiles against; or
  - another prebuilt archive under IDF_PATH/components that is not one of the Wi-Fi/coex blobs
    (esp_wifi/lib, esp_coex/lib) has it as an undefined symbol (libphy, libbtbb, the BT controller, ...).
A third column `void` marks a function every C declaration found declares with a plain `void` return type
(and none with another type): an outside caller compiled against it never reads a0/a1, so ptsto.py does not
treat what the body leaves there as returned to outside code.
Both tests over-approximate (any mention counts, every chip's archives count). The ROM linker scripts
(components/esp_rom/*/ld) are skipped: ROM code was linked before the application and reaches flash code
only through RAM tables, whose ROM-script names ptsto.py --fnptr treats as escaped globals (--rom-ld). Names not listed are entered from outside only if their address
escapes, which ptsto.py --fnptr tracks.

  entry_refs.py IDF_PATH OBJ... > entry_refs.txt"""
import os, re, subprocess, sys

NM = 'riscv32-esp-elf-nm'
TEXT = ('.c', '.h', '.cpp', '.hpp', '.cc', '.S', '.s', '.ld', '.lf', '.in', '.txt', '.cmake', '.inc', '.def', '.y', '.py')

def defined(objs):
    out = set()
    for p in objs:
        for l in subprocess.run([NM, '-g', '--defined-only', p], capture_output=True, text=True, check=True).stdout.splitlines():
            q = l.split()
            if len(q) == 3: out.add(q[2])
    return out

NOTTYPE = {'return', 'else', 'case', 'if', 'while', 'for', 'do', 'goto', 'sizeof', 'define', 'extern', 'static', 'inline',
           'IRAM_ATTR', 'const', 'volatile', '__attribute__'}
def decl_kinds(txt, names, kinds):
    # line-start declarations or definitions: [qualifiers] TYPE [*] NAME (
    for m in re.finditer(r'^[ \t]*((?:[A-Za-z_]\w*[ \t]+)+)(\**)[ \t]*([A-Za-z_]\w*)[ \t]*\(', txt, re.M):
        if m[3] not in names: continue
        words = [w for w in m[1].split() if w not in NOTTYPE]
        if not words or m[1].split()[0] in ('return', 'else', 'case', 'if', 'while', 'for', 'do', 'goto', 'define'): continue
        kinds.setdefault(m[3], set()).add('void' if words[-1] == 'void' and not m[2] else 'other')

def main():
    idf, objs = sys.argv[1], sys.argv[2:]
    names = defined(objs)
    seen, why, kinds = set(), {}, {}
    ident = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
    comp = os.path.join(idf, 'components')
    for root, dirs, files in os.walk(comp):
        rel = os.path.relpath(root, comp)
        for fn in files:
            p = os.path.join(root, fn)
            if fn.endswith('.a'):
                if rel.startswith(('esp_wifi/lib', 'esp_coex/lib')): continue
                r = subprocess.run([NM, '-u', p], capture_output=True, text=True)
                for l in r.stdout.splitlines():
                    q = l.split()
                    if q and q[-1] in names and q[-1] not in seen: seen.add(q[-1]); why[q[-1]] = os.path.relpath(p, idf)
            elif rel.startswith('esp_rom') and fn.endswith('.ld'):
                # ROM linker scripts give ROM addresses to ROM bodies and ROM data; ROM code reaches flash code
                # only through RAM tables (ptsto.py --fnptr escapes the ROM-named data)
                continue
            elif fn.endswith(TEXT) or fn in ('CMakeLists.txt', 'Kconfig', 'linker.lf'):
                try: txt = open(p, errors='replace').read()
                except OSError: continue
                if fn.endswith(('.c', '.h', '.cpp', '.hpp', '.cc', '.inc')): decl_kinds(txt, names, kinds)
                for w in set(ident.findall(txt)) & names:
                    if w not in seen: seen.add(w); why[w] = os.path.relpath(p, idf)
    for n in sorted(seen): print('%s\t%s\t%s' % (n, why[n], 'void' if kinds.get(n) == {'void'} else '-'))

if __name__ == '__main__':
    main()
