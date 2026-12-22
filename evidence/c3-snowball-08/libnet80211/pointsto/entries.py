#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""External entry list for ptsto.py --entry-list (pt-channels, 2026-12-21).

A global function of the analysed archives is an external entry (code outside the analysed set may
call it, from any task) when its name appears as an identifier anywhere in ESP-IDF's source tree
(*.c, *.h, *.S, *.cpp, *.ld, *.lf, *.in, *.inc, *.cmake, CMakeLists.txt, Kconfig*), or when the
cross-reference table of a link map shows an object outside the analysed archives referencing it.
The source-text test is deliberately loose: a name in a comment, a header declaration (public or
esp_private), a linker fragment or any Kconfig-guarded file counts, whatever the sdkconfig, so it
over-approximates every configuration's callers. It misses only names built by token pasting; the
script reports every `##` paste site in esp_wifi/esp_coex/esp_rom/esp_phy for review.

`--target CHIP [--rev-min N]` (n80-proofs2, 2026-12-22; coordinator ruling of that date) narrows the
source-text test to code that can call the function in a CHIP image: an external entry is then a name
(a) assigned in one of CHIP's ROM linker scripts (components/esp_rom/CHIP/ld/CHIP.rom*.ld) that the
chip revision links (`ecoN` scripts only when --rev-min reaches that revision: for esp32c3 eco3 = 3,
eco7 = 101; the default C3 REV_MIN is 3), or (b) an identifier, outside comments, in a C/C++/assembly
source or header that is not in another chip's directory (a path component naming another chip of
components/soc/, or a file whose name starts with `OTHERCHIP.`), or an alias assignment
(`NAME =`, PROVIDE) in another linker script, or (c) as before, the map's cross references and the
--outside archives' undefined symbols. Placement-only mentions (linker fragments *.lf, sections named
in *.ld), CMake and Kconfig text and other chips' files no longer count; every name the narrowing
drops is printed as a `# dropped` comment with the first place the loose test found it.
`--rom-overridden bodies.json` (ruling "n80-proofs2 contexts 2" (c)): a name assigned in a C3 ROM script
counts only when the flash body is ROM-overridden (listed in tools/rom-override/bodies.json with a non-empty
table_init: ROM reaches it through a table the flash code fills); otherwise the
name binds the ROM copy and the flash body is not an entry from that script. Kconfig-guarded
code still counts whatever the sdkconfig, and so do declarations in headers, so (b) still
over-approximates the default image's callers.

Names that ROM linker scripts give (ROM bodies) stay entries in ptsto.py itself (rom_names).

Each name also gets the return kind its ESP-IDF header declarations give (`ret=scalar` when every
declaration found returns void, an integer type, bool, float or an enum/integer typedef; `ret=ptr`
when one returns a pointer or another type; `ret=unknown` with no declaration). ptsto.py --channels
lets an outside caller's a0 escape unless the kind is scalar, and never a1 (no entry returns 64-bit
pointers in a0/a1; 64-bit integers are scalar).

  python3 entries.py IDF_PATH [--target esp32c3 [--rev-min 3]] [--map APP.map [--map-skip SUBSTR]...] [--outside OTHER.a]... [--exclude NAME=REASON]... ARCHIVE.a... > entries.txt
Output: one `name<TAB>ret=KIND` line per entry, then `# ` comment lines with the counts and paste sites."""
import argparse, collections, json, os, re, subprocess, sys

EXT = ('.c', '.h', '.S', '.s', '.cpp', '.hpp', '.ld', '.lf', '.in', '.inc', '.cmake')
IDENT = re.compile(rb'[A-Za-z_][A-Za-z0-9_]*')
SCALAR = {'void', 'int', 'unsigned', 'signed', 'char', 'short', 'long', 'bool', '_Bool', 'float', 'double', 'size_t',
          'ssize_t', 'esp_err_t', 'BaseType_t', 'UBaseType_t', 'TickType_t'} | {'%sint%d_t' % (u, n) for u in ('', 'u') for n in (8, 16, 32, 64)}
QUAL = {'extern', 'static', 'inline', '__inline', 'const', 'volatile', 'IRAM_ATTR', 'FORCE_INLINE_ATTR', 'ESP_EVENT_DECLARE_BASE'}
DECL = re.compile(r'(?:^|[;{}]|\*/|\n\s*#[^\n]*\n)([^;{}()#=]*?)\b(\w+)\s*\(', re.S)

def ret_kinds(text, want, kinds, enum_like):
    text = re.sub(r'/\*.*?\*/|//[^\n]*', ' ', text, flags=re.S)
    for m in DECL.finditer(text):
        name = m[2]
        if name not in want: continue
        pre = re.sub(r'__attribute__\s*\(\(.*?\)\)', ' ', re.sub(r'/\*.*?\*/|//[^\n]*', ' ', m[1], flags=re.S))
        if 'return' in pre.split() or not pre.strip(): continue
        toks = [t for t in re.findall(r'\w+|\*', pre) if t not in QUAL]
        if not toks: continue
        k = 'ptr' if '*' in toks else ('scalar' if toks[-1] in SCALAR or toks[-1] in enum_like else 'ptr')
        old = kinds.get(name)
        kinds[name] = 'ptr' if 'ptr' in (old, k) else 'scalar'


ECO_REV = {'esp32c3': {'eco3': 3, 'eco7': 101}}
ROM_ASSIGN = re.compile(rb'^\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=', re.M)
CCOMMENT = re.compile(rb'/\*.*?\*/|//[^\n]*', re.S)

def target_class(rel, fn, b, target, others, rev_min):
    """For --target: ('rom'|'src'|'alias'|None, reason, ident bytes to scan)."""
    parts = rel.split(os.sep)
    if any(p in others for p in parts[:-1]) or any(fn.startswith(o + '.') for o in others):
        return None, 'another chip', b''
    if fn.endswith('.ld'):
        if parts[:2] == ['components', 'esp_rom'] and target in parts[:-1] and fn.startswith(target + '.rom'):
            eco = re.search(r'\.(eco\d+)', fn)
            need = ECO_REV.get(target, {}).get(eco[1], 0) if eco else 0
            if eco and eco[1] not in ECO_REV.get(target, {}): sys.stderr.write('note: %s: unknown revision, counted\n' % rel)
            if need > rev_min: return None, 'ROM script for rev >= %d' % need, b''
            return 'rom', '', b' '.join(ROM_ASSIGN.findall(b))
        return 'alias', '', b' '.join(ROM_ASSIGN.findall(CCOMMENT.sub(b' ', b)))
    if fn.endswith('.lf'): return None, 'linker fragment (placement)', b''
    if fn == 'CMakeLists.txt' or fn.endswith(('.cmake', '.in')) or fn.startswith('Kconfig'): return None, 'build or Kconfig text', b''
    return 'src', '', CCOMMENT.sub(b' ', b)

def defined_globals(archives):
    out = {}
    for a in archives:
        for l in subprocess.run(['riscv32-esp-elf-nm', '-g', '--defined-only', a], capture_output=True, text=True, check=True).stdout.splitlines():
            q = l.split()
            if len(q) == 3 and q[1] in 'TtWw': out.setdefault(q[2], os.path.basename(a))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('idf'); ap.add_argument('archives', nargs='+'); ap.add_argument('--map', action='append', default=[])
    ap.add_argument('--outside', action='append', default=[], help='ARCHIVE.a outside the analysed set: every symbol it leaves undefined is an entry')
    ap.add_argument('--map-skip', action='append', default=[], help='SUBSTR: a map cross reference from an object whose path contains SUBSTR does not count (the app\'s own code, e.g. esp-idf/main/ of a diagnostic image)')
    ap.add_argument('--rom-overridden', default=None, help='with --target: tools/rom-override/bodies.json; a C3 ROM-script name is an entry only for these bodies')
    ap.add_argument('--target', help='narrow the source-text test to code a CHIP image can contain (see the docstring)')
    ap.add_argument('--rev-min', type=int, default=3, help='with --target: minimum chip revision (ESP32C3_REV_MIN_FULL; default 3)')
    ap.add_argument('--exclude', action='append', default=[], help='NAME=REASON: not an entry, with the reviewed reason (printed)')
    A = ap.parse_args()
    names = defined_globals(A.archives)
    want = set(names)
    seen = {}; pastes = []; kinds = {}; headers = []; loose = {}; why = {}; romonly = {}
    ovr = {b['symbol'] for b in json.load(open(A.rom_overridden))['bodies'] if b.get('table_init', True)} if A.rom_overridden else None
    others = set()
    if A.target:
        others = {d for d in os.listdir(os.path.join(A.idf, 'components', 'soc')) if d.startswith('esp32')} - {A.target}
        if A.target not in os.listdir(os.path.join(A.idf, 'components', 'soc')): sys.exit('unknown target ' + A.target)
    for root, dirs, files in os.walk(os.path.join(A.idf, 'components')):
        dirs[:] = [d for d in dirs if d not in ('.git',)]
        for fn in files:
            if not (fn.endswith(EXT) or fn == 'CMakeLists.txt' or fn.startswith('Kconfig')): continue
            p = os.path.join(root, fn)
            try: b = open(p, 'rb').read()
            except OSError: continue
            if fn.endswith(('.h', '.hpp')): headers.append(b.decode(errors='replace'))
            rel = os.path.relpath(p, A.idf)
            scan = b
            if A.target:
                for m in IDENT.findall(b):
                    s = m.decode()
                    if s in want and s not in loose: loose[s] = rel
                cls, reason, scan = target_class(rel, fn, b, A.target, others, A.rev_min)
                if cls is None:
                    for m in IDENT.findall(b):
                        s = m.decode()
                        if s in want and s not in why: why[s] = '%s (%s)' % (rel, reason)
            for m in IDENT.findall(scan):
                s = m.decode()
                if A.target and cls == 'rom' and ovr is not None:
                    # ruling "n80-proofs2 contexts 2" (c): a ROM-script name binds the ROM copy; it makes the flash
                    # body an entry only when the body is ROM-overridden (ROM reaches it through override tables)
                    if s in want and s not in ovr:
                        romonly.setdefault(s, rel); continue
                if s in want and s not in seen: seen[s] = rel
            if b'##' in b and any(k in p for k in ('/esp_wifi/', '/esp_coex/', '/esp_rom/', '/esp_phy/')):
                for i, l in enumerate(b.split(b'\n')):
                    if re.search(rb'\w\s*##|##\s*\w', l): pastes.append('%s:%d' % (os.path.relpath(p, A.idf), i + 1))
    enum_like = set()
    for h in headers:
        enum_like.update(re.findall(r'typedef\s+enum\b[^;]*?\}\s*(\w+)\s*;', h, re.S))
        enum_like.update(n for t, n in re.findall(r'typedef\s+((?:unsigned\s+)?\w+)\s+(\w+)\s*;', h) if t in SCALAR)
    for h in headers: ret_kinds(h, want, kinds, enum_like)
    arch = {os.path.basename(a) for a in A.archives}
    cref = set(); skipped = set()
    for mp in A.map:
        lines = open(mp, errors='replace').read().split('\n')
        try: i = lines.index('Cross Reference Table')
        except ValueError: sys.exit('no cross reference table in ' + mp)
        cur = None; refs = []
        def flush():
            if cur not in want: return
            ext = [r for r in refs[1:] if not any(('/' + a + '(') in r or r.startswith(a + '(') for a in arch)]
            if any(not any(k in r for k in A.map_skip) for r in ext): cref.add(cur)
            elif ext: skipped.add(cur)
        for l in lines[i + 1:]:
            if not l.strip(): continue
            if not l[0].isspace():
                flush(); q = l.split(None, 1); cur = q[0]; refs = [q[1].strip()] if len(q) > 1 else []
            else: refs.append(l.strip())
        flush()
    for a in A.outside:
        for l in subprocess.run(['riscv32-esp-elf-nm', '-u', a], capture_output=True, text=True, check=True).stdout.splitlines():
            q = l.split()
            if len(q) == 2 and q[0] == 'U' and q[1] in want: cref.add(q[1])
    excl = dict(e.split('=', 1) for e in A.exclude)
    for n in excl:
        if n in cref: sys.exit('%s is referenced from outside in a link map; it cannot be excluded' % n)
    ent = sorted((set(seen) | cref) - set(excl))
    for n in ent: print('%s\tret=%s' % (n, kinds.get(n, 'unknown')))
    print('# %d global functions defined in %d archives; %d named in ESP-IDF sources, %d referenced from outside in %d map(s) or %d outside archive(s); %d entries'
          % (len(names), len(A.archives), len(seen), len(cref), len(A.map), len(A.outside), len(ent)))
    print('# return kinds: %s' % dict(collections.Counter(kinds.get(n, 'unknown') for n in ent)))
    for n in sorted(skipped - cref - set(seen)): print('# dropped %s (referenced in a map only from --map-skip objects)' % n)
    if A.target:
        print('# --target %s --rev-min %d: %d names the loose source-text test finds; %d remain' % (A.target, A.rev_min, len(loose), len(seen)))
        for n in sorted(set(loose) - set(seen)):
            w = (romonly[n] + ' (ROM script binds the ROM copy; body not ROM-overridden)') if n in romonly else why.get(n) or loose[n] + ' (comment only)'
            print('# dropped %s (named at %s)%s' % (n, w, '; still an entry: map or outside archive' if n in cref else ''))
    for n, r in sorted(excl.items()): print('# excluded %s (named at %s): %s' % (n, seen.get(n, '-'), r))
    for p in pastes: print('# token-paste site (review):', p)

if __name__ == '__main__':
    main()
