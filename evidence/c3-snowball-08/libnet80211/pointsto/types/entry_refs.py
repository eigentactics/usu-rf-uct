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
A third column says what every C declaration found gives as the return type: `void`, `scalar` (a
non-pointer integer, boolean or floating type from a fixed list; enums and other typedefs do not count),
or `-` (a pointer, a mix, or no declaration found). An outside caller compiled against a `void` or `scalar`
declaration never dereferences what the body leaves in a0/a1, so ptsto.py does not treat it as a pointer
returned to outside code (assumption A-PROTO: outside callers follow the C declarations).
A data symbol (nm type other than T/W) counts in text only where an `extern` declaration names it, since
short data names (`ccmp`, `bars`) recur as local identifiers. Both tests over-approximate (any mention counts, every chip's archives count). The ROM linker scripts
(components/esp_rom/*/ld) are skipped: ROM code was linked before the application and reaches flash code
only through RAM tables, whose ROM-script names ptsto.py --fnptr treats as escaped globals (--rom-ld). Names not listed are entered from outside only if their address
escapes, which ptsto.py --fnptr tracks.

  entry_refs.py IDF_PATH OBJ... > entry_refs.txt"""
import os, re, subprocess, sys

NM = 'riscv32-esp-elf-nm'
TEXT = ('.c', '.h', '.cpp', '.hpp', '.cc', '.S', '.s', '.ld', '.lf', '.in', '.txt', '.cmake', '.inc', '.def', '.y', '.py')

def defined(objs):
    out, data = set(), set()
    for p in objs:
        for l in subprocess.run([NM, '-g', '--defined-only', p], capture_output=True, text=True, check=True).stdout.splitlines():
            q = l.split()
            if len(q) == 3:
                out.add(q[2])
                if q[1] not in 'TtWw': data.add(q[2])
    return out, data

NOTTYPE = {'return', 'else', 'case', 'if', 'while', 'for', 'do', 'goto', 'sizeof', 'define', 'extern', 'static', 'inline',
           'IRAM_ATTR', 'const', 'volatile', '__attribute__'}
SCALAR = {'int', 'unsigned', 'signed', 'char', 'short', 'long', 'bool', '_Bool', 'float', 'double', 'esp_err_t', 'size_t', 'ssize_t',
          'uint8_t', 'uint16_t', 'uint32_t', 'uint64_t', 'int8_t', 'int16_t', 'int32_t', 'int64_t', 'BaseType_t', 'UBaseType_t',
          'TickType_t', 'u8', 'u16', 'u32', 'u64', 's8', 's16', 's32', 'uint8', 'uint16', 'uint32', 'int8', 'int16', 'int32'}
def decl_kinds(txt, names, kinds):
    # line-start declarations or definitions: [qualifiers] TYPE [*] NAME (
    for m in re.finditer(r'^[ \t]*((?:[A-Za-z_]\w*[ \t]+)+)(\**)[ \t]*([A-Za-z_]\w*)[ \t]*\(', txt, re.M):
        if m[3] not in names: continue
        words = [w for w in m[1].split() if w not in NOTTYPE]
        if not words or m[1].split()[0] in ('return', 'else', 'case', 'if', 'while', 'for', 'do', 'goto', 'define'): continue
        kinds.setdefault(m[3], set()).add('other' if m[2] else ('void' if words[-1] == 'void' else ('scalar' if words[-1] in SCALAR else 'other')))

def main():
    idf, objs = sys.argv[1], sys.argv[2:]
    names, data = defined(objs)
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
                ext = set(re.findall(r'\bextern\b[^;(]*?\b([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)?;', txt)) if 'extern' in txt else set()
                for w in set(ident.findall(txt)) & names:
                    # a data symbol counts only where it is declared extern (a common word such as `ccmp` or
                    # `bars` used as a local name is not a reference); a function counts at any mention
                    if w in data and w not in ext: continue
                    if w not in seen: seen.add(w); why[w] = os.path.relpath(p, idf)
    for n in sorted(seen):
        k = kinds.get(n, set())
        print('%s\t%s\t%s' % (n, why[n], 'void' if k == {'void'} else ('scalar' if k and k <= {'scalar'} else '-')))

if __name__ == '__main__':
    main()
