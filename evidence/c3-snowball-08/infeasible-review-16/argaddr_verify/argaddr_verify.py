#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pointer-argument NULL-test verifier (libmesh, snowball 08), v4: v3 (infeasible-review-08) plus the
four soundness fixes and the site-kind check of infeasible-review-16.

A site `beqz/bnez R` (or `bltz/bgez` is out of scope) in body B is accepted (CANDIDATE) only if every
check passes; otherwise the verdict names the first check that failed:

  C1 site-param   every reaching definition of R at the site is the entry value of one parameter P,
                  through plain mv with no relocation; B is analysable (see "analysis" below)
  C2 not-taken    B's address is never taken. Every relocation in the pinned archives that resolves
                  to B's entry (by B's symbol, any symbol at B's section offset 0 including .L labels
                  and aliases, or B's section symbol with addend 0) is a call (R_RISCV_CALL[_PLT]) or
                  a tail jump (R_RISCV_JAL / R_RISCV_RVC_JUMP) from a function section. Anything else,
                  or a section-symbol reference into B with a nonzero addend, is a C2 failure.
  C3 callers      every caller is a libmesh body we can analyse (same archive pin), and each resolved
                  call site is found at its relocation offset
  C4 arg          at every call site, every reaching definition of P is a stack address (addi rd,sp,c,
                  or mv rd,sp after the frame adjustment), the address of a defined object (addi/mv
                  LO12_I S+k whose every base definition is a lui HI20 of exactly S+k), or a caller
                  parameter already proven by this rule (least fixpoint), each plus 0 <= c < 2048
  C5 symbol       the object symbol S is defined: in the referencing member (local, including untyped
                  local anchors at a defined section, per the coordinator's 2026-12-18 rule (b)), or
                  as a global definition in some pinned archive. A weak undefined reference is a C5
                  failure (it may resolve to 0); so is a strong undefined symbol defined nowhere.

Identity: functions are keyed by (archive, member, name), so same-named local functions in different
members are distinct. Relocations resolve through the referencing member's symbol table: a local
definition there wins, else every global definition in the pinned archives.

Analysis (wrapping review-05's rd.py, unmodified):
  - tail jumps `j sym` / `jal zero,sym` whose relocation names a non-label symbol are exits (tail calls);
  - an indirect `jr` that is not a resolved tail call, in a function with no jump table, makes the
    function unanalysable (conservative, not treated as an exit);
  - objdump --disassemble=NAME prints nothing when the address carries another name: retry with each
    alias at the same section offset, and fail (unanalysable) if none prints.

Pinned archives: the (archive, archive_sha256) pairs of ledger/esp32c3.json, each located under the
ESP-IDF tree and checked against its sha256 (a mismatch stops the run).

Usage: argaddr_verify.py LEDGER.json IDF_DIR SITES.json OUT.json [--all-params] [--archives A.a ...  (controls: first is the 'libmesh')]
OUT.json: meta (archives with sha256), per-site results with call evidence, and `params`: the proof
for every proven non-NULL parameter (its call sites and argument definitions), plus the caller map for
every function involved."""
import hashlib, json, os, re, sys, subprocess, collections, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # rd.py (review-05's reaching definitions, unmodified) ships beside this file
import rd

ledger_p, idf, sites_p, out = sys.argv[1:5]
ALL_PARAMS = '--all-params' in sys.argv[5:]
OVERRIDE = sys.argv[sys.argv.index('--archives') + 1:] if '--archives' in sys.argv else None   # controls only

def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

# ---- pinned archives -------------------------------------------------------------------------------
if '--archives' not in sys.argv:
    led = json.load(open(ledger_p)); E = led['entries'] if 'entries' in led else led
    pins = sorted({(e.get('archive') or 'libnet80211.a', e.get('archive_sha256')) for e in (E.values() if isinstance(E, dict) else E)
                   if isinstance(e, dict) and e.get('archive_sha256')})
def locate(name, want):
    cands = [os.path.join(idf, name)] if '/' in name and name.startswith('components') else []
    base = os.path.basename(name)
    for root, _, files in os.walk(os.path.join(idf, 'components')):
        if base in files and ('esp32c3' in root.split(os.sep)):
            cands.append(os.path.join(root, base))
    for c in cands:
        if os.path.exists(c) and sha(c) == want: return c
    raise SystemExit('pinned archive %s (%s) not found under %s' % (name, want[:12], idf))
ARCH = {}
if OVERRIDE:
    for p in OVERRIDE: ARCH[os.path.basename(p)] = p
    MESH = os.path.basename(OVERRIDE[0])
else:
    for name, want in pins:
        p = locate(name, want)
        if p not in ARCH.values(): ARCH[name] = p
    MESH = [k for k in ARCH if k.endswith('libmesh.a')][0]

# ---- extract members, symbol tables ---------------------------------------------------------------
work = tempfile.mkdtemp(prefix='argaddr-')
MEMDIR, SYMS, SECNAME = {}, {}, {}
GLOBAL_DEF = collections.defaultdict(list)      # name -> [(ar, mem)]
for ar, path in ARCH.items():
    d = os.path.join(work, re.sub(r'[^A-Za-z0-9]', '_', ar)); os.makedirs(d)
    subprocess.run(['ar', 'x', os.path.abspath(path)], cwd=d, check=True)
    for mem in sorted(os.listdir(d)):
        p = os.path.join(d, mem); MEMDIR[(ar, mem)] = p
        secs = {m.group(1): m.group(2) for m in re.finditer(r'\[\s*(\d+)\]\s+(\S+)', sh('riscv32-esp-elf-readelf', '-SW', p))}
        SECNAME[(ar, mem)] = secs
        tab = []
        for l in sh('riscv32-esp-elf-readelf', '-sW', p).splitlines():
            q = l.split()
            if len(q) >= 7 and q[0].endswith(':') and q[0][:-1].isdigit():
                name = q[7] if len(q) >= 8 else ''
                tab.append(dict(value=int(q[1], 16), type=q[3], bind=q[4], ndx=q[6], name=name))
        SYMS[(ar, mem)] = tab
        for s in tab:
            if s['bind'] in ('GLOBAL', 'WEAK') and s['ndx'] not in ('UND', 'ABS') and s['name']:  # review-16 gap 3
                GLOBAL_DEF[s['name']].append((ar, mem))

def defined_here(ar, mem, name):
    # review-16 gap 3: an absolute symbol (ndx ABS, e.g. `.set zabs,0`) is not a defined address.
    return [s for s in SYMS[(ar, mem)] if s['name'] == name and s['ndx'] not in ('UND', 'ABS')]
def undef_kind(ar, mem, name):
    u = [s for s in SYMS[(ar, mem)] if s['name'] == name and s['ndx'] == 'UND']
    return u[0]['bind'] if u else None
def func_of_section(ar, mem, secname):
    """the function whose code section is SECNAME (.text.X -> X), with its entry symbol names"""
    if not secname.startswith('.text.'): return None
    return secname[len('.text.'):]
def entry_names(ar, mem, fname):
    """all symbol names at offset 0 of .text.<fname> in this member (aliases, .L labels, section sym)"""
    secs = SECNAME[(ar, mem)]
    idx = [i for i, n in secs.items() if n == '.text.' + fname]
    out = set()
    for s in SYMS[(ar, mem)]:
        if s['ndx'] in idx and s['value'] == 0 and s['name']: out.add(s['name'])
    out.add('.text.' + fname)
    return out

def resolve(ar, mem, sym):
    """targets (ar, mem, fname, offset) a relocation symbol names; offset None if not a function entry."""
    m = re.fullmatch(r'(\S+?)(?:\s*\+\s*(?:0x)?([0-9a-f]+))?', sym)
    name, add = m.group(1), int(m.group(2), 16) if m.group(2) else 0
    if name.startswith('.text.'):
        f = func_of_section(ar, mem, name)
        return [(ar, mem, f, add)]
    loc = defined_here(ar, mem, name)
    if loc:
        res = []
        for s in loc:
            secname = SECNAME[(ar, mem)].get(s['ndx'], '')
            f = func_of_section(ar, mem, secname)
            if f: res.append((ar, mem, f, s['value'] + add))
        return res
    res = []
    for (a2, m2) in GLOBAL_DEF.get(name, []):
        for s in defined_here(a2, m2, name):
            f = func_of_section(a2, m2, SECNAME[(a2, m2)].get(s['ndx'], ''))
            if f: res.append((a2, m2, f, s['value'] + add))
    return res

# ---- relocation scan: calls and address-taking ---------------------------------------------------
CALLREL = ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')
TAILREL = ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')
calls = collections.defaultdict(list)    # (ar,mem,f) -> [(ar,mem,callerf, offset-in-section, kind)]
taken = collections.defaultdict(list)    # (ar,mem,f) -> [descriptions]
for (ar, mem), p in MEMDIR.items():
    r = sh('riscv32-esp-elf-readelf', '-rW', p)
    sec = None
    for l in r.splitlines():
        m = re.match(r"Relocation section '\.rela(\S+)'", l)
        if m: sec = m.group(1); continue
        f = l.split()
        if not (len(f) >= 5 and re.fullmatch(r'[0-9a-f]{8}', f[0])): continue
        typ = f[2]
        if typ in ('R_RISCV_RELAX', 'R_RISCV_ALIGN'): continue
        sym = ' '.join(f[4:])
        if typ in ('R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP') and sym.split()[0].startswith('.L') \
                and resolve(ar, mem, sym) and all(t[2] == func_of_section(ar, mem, sec or '') for t in resolve(ar, mem, sym)):
            continue                                       # intra-function control flow
        for t in resolve(ar, mem, sym):
            tf = t[:3]
            if t[3] != 0:
                if sec == '.text.' + t[2]: continue          # internal reference within the function
                if sec == '.rodata.' + t[2] and (ar, mem) == t[:2]: continue   # the function's own jump table
                taken[tf].append('%s:%s:%s %s -> +0x%x (mid-function)' % (ar, mem, sec, typ, t[3])); continue
            caller = func_of_section(ar, mem, sec or '')
            if (typ in CALLREL or typ in TAILREL) and caller:
                # review-16 gap 1: a jump to the own entry re-enters with new arguments: a call site.
                calls[tf].append((ar, mem, caller, int(f[0], 16), typ))
            else:
                # review-16 gap 2: no same-section exemption; a body taking its own address is taken.
                taken[tf].append('%s:%s:%s %s' % (ar, mem, sec, typ))

# ---- analysis wrappers around rd.py ---------------------------------------------------------------
class Unanalysable(Exception): pass
_orig_sem = rd.semantics
def semantics(i, ins):
    _orig_sem(i, ins)
    if i['mn'] in ('j', 'jal'):
        # review-16 gap 4: a jump to a named (non-.L) symbol inside the function being analysed is an
        # intra-function edge (a loop back edge), not a tail-call exit.
        ext = [s for t, s in i['rel'] if t in TAILREL and not s.startswith('.L') and not _intra(s)]
        if ext and (i['mn'] == 'j' or i['opsl'][0] == 'zero'):
            i['exit'] = True; i['tail'] = True; i['succ_kind'] = 'fall'
rd.semantics = semantics
_CUR = [None]   # (ar, mem, function) being analysed by A()
def _intra(sym):
    if _CUR[0] is None: return False
    ar, mem, f = _CUR[0]
    t = resolve(ar, mem, sym)
    return bool(t) and all(x[2] == f and x[3] != 0 for x in t)
_ALIAS_TRY = {}
_orig_disasm = rd.disasm
def disasm(member, name):
    ins, labels = _orig_disasm(member, name)
    if ins: return ins, labels
    for alt in sorted(_ALIAS_TRY.get((member, name), ())):
        if alt.startswith('.text.'): continue
        ins, labels = _orig_disasm(member, alt)
        if ins: return ins, labels
    raise Unanalysable('objdump printed nothing for %s (aliases tried: %s)' % (name, sorted(_ALIAS_TRY.get((member, name), ()))))
rd.disasm = disasm
cache = {}
def A(fq):
    if fq not in cache:
        ar, mem, f = fq
        p = MEMDIR[(ar, mem)]
        _ALIAS_TRY[(p, f)] = entry_names(ar, mem, f) - {f}
        _CUR[0] = fq
        try:
            res = rd.analyse(p, f)
        except Unanalysable: raise
        except Exception as e: raise Unanalysable('rd.analyse failed: %s' % e)
        ins, IN, end, ind, labels = res
        if ind[0] and ind[1] == 0:
            raise Unanalysable('indirect jr with no jump table (not a resolved tail call)')
        cache[fq] = res
    return cache[fq]

def fq_by_name(name):
    out = []
    for (ar, mem), tab in SYMS.items():
        if ar != MESH: continue
        for s in tab:
            if s['name'] == name and s['type'] in ('FUNC', 'NOTYPE') and s['ndx'] != 'UND' and SECNAME[(ar, mem)].get(s['ndx']) == '.text.' + name:
                out.append((ar, mem, name))
    return out

def entry_regs(fq, a, reg, seen=None):
    seen = seen or set(); ins, IN = A(fq)[:2]; res = set()
    for k, d in IN.get(a, {}).get(reg, ()):
        if k == 'ENTRY': res.add(reg); continue
        if k != 'DEF': return None
        i = ins[d]
        if i['mn'] != 'mv' or i['rel'] or (d, reg) in seen: return None
        seen.add((d, reg)); r = entry_regs(fq, d, i['opsl'][1], seen)
        if r is None: return None
        res |= r
    return res

NONNULL = {}
def addr_arg(fq, a, reg, seen=None):
    seen = seen or set(); ins, IN = A(fq)[:2]; res = []
    ar, mem, fn = fq
    for k, d in sorted(IN.get(a, {}).get(reg, ())):
        if k == 'ENTRY':
            if (fq, reg) in NONNULL: res.append('nonnull-param(%s:%s:%s)' % (mem, fn, reg)); continue
            return None, 'C4 arg: %s at %s+0x%x is %s\'s own unproven parameter' % (reg, fn, a, fn)
        if k == 'CALL': return None, 'C4 arg: %s at %s+0x%x is clobbered by the call at 0x%x' % (reg, fn, a, d)
        i = ins[d]; ops = i['opsl']
        lo = [s for t, s in i['rel'] if t == 'R_RISCV_LO12_I']
        if i['mn'] == 'addi' and ops[1] == 'sp' and not i['rel']:
            res.append('&stack%+d@%x' % (int(ops[2]), d))
        elif i['mn'] in ('addi', 'mv') and lo:
            hi = list(IN[d].get(ops[1], ()))
            if not hi or any(x[0] != 'DEF' for x in hi):
                return None, 'C4 arg: base of LO12_I %s at %s+0x%x is not a lui on every path' % (lo[0], fn, d)
            for x in hi:
                h = ins[x[1]]
                if not (h['mn'] == 'lui' and ('R_RISCV_HI20', lo[0]) in h['rel']):
                    return None, 'C4 arg: LO12_I %s at %s+0x%x pairs with `%s` (symbol+addend must match exactly)' % (lo[0], fn, d, h['text'].split('\t')[-1].strip())
            sname = re.split(r'[+-]', lo[0])[0] if not lo[0].startswith('.') else lo[0].split('+')[0]
            if defined_here(ar, mem, sname): pass
            elif undef_kind(ar, mem, sname) == 'WEAK':
                return None, 'C5 symbol: %s is a weak undefined reference in %s (may resolve to 0)' % (sname, mem)
            elif not GLOBAL_DEF.get(sname):
                return None, 'C5 symbol: %s is undefined in %s and defined in no pinned archive' % (sname, mem)
            res.append('&%s@%x' % (lo[0], d))
        elif i['mn'] == 'mv' and not i['rel'] and (d, reg) not in seen:
            seen.add((d, reg))
            if ops[1] == 'sp':
                sd = IN[d].get('sp', ())
                if not sd or any(x[0] != 'DEF' or not (ins[x[1]]['mn'] == 'addi' and ins[x[1]]['opsl'][1] == 'sp') for x in sd):
                    return None, 'C4 arg: mv from sp at %s+0x%x without a frame adjustment reaching it' % (fn, d)
                res.append('sp@%x' % d); continue
            r, why = addr_arg(fq, d, ops[1], seen)
            if r is None: return None, why
            res += r
        elif i['mn'] == 'addi' and not i['rel'] and re.fullmatch(r'\d+', ops[2]) and int(ops[2]) < 2048 and (d, reg) not in seen:
            seen.add((d, reg)); r, why = addr_arg(fq, d, ops[1], seen)
            if r is None: return None, why
            res += [x + '+' + ops[2] for x in r]
        else:
            return None, 'C4 arg: %s at %s+0x%x defined by `%s` (not an accepted address form)' % (reg, fn, a, i['text'].split('\t')[-1].strip())
    return (res, None) if res else (None, 'C4 arg: no definition of %s at %s+0x%x' % (reg, fn, a))

def call_insn(cq, off, kind):
    """the instruction address in the caller that transfers control (jalr after auipc, or the jump)"""
    ins = A(cq)[0]
    if kind in CALLREL:
        nxt = [a for a in ins if a > off]
        if not nxt or ins[off]['mn'] != 'auipc': raise Unanalysable('call relocation at 0x%x is not an auipc' % off)
        return min(nxt)
    return off

def param_ok(fq, p):
    if taken.get(fq): return None, 'C2 not-taken: ' + '; '.join(taken[fq][:3])
    cs = calls.get(fq, [])
    if not cs: return None, 'C3 callers: no call or tail jump resolves to %s' % fq[2]
    ev = []
    for (ar, mem, cf, off, kind) in cs:
        cq = (ar, mem, cf)
        if ar != MESH: return None, 'C3 callers: caller %s in %s is outside libmesh' % (cf, ar)
        try: ca = call_insn(cq, off, kind)
        except Unanalysable as e: return None, 'C3 callers: caller %s unanalysable (%s)' % (cf, e)
        try: d, why = addr_arg(cq, ca, p)
        except Unanalysable as e: return None, 'C3 callers: caller %s unanalysable (%s)' % (cf, e)
        if d is None: return None, why
        ev.append('%s:%s+0x%x: %s=%s' % (mem, cf, ca, p, '|'.join(sorted(set(d)))))
    return ev, None

REGS = ('a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7')
SITES = [x for x in json.load(open(sites_p)) if x.get('cat', 'ARG-MIXED') in ('ARG-ADDR-ONLY', 'ARG-MIXED')]
site_fq = {}
for x in SITES:
    c = fq_by_name(x['body']); site_fq[x['body']] = c
params = {(c[0], r) for c in site_fq.values() if len(c) == 1 for r in REGS}
if ALL_PARAMS:
    params |= {((ar, mem, s['name']), r) for (ar, mem), tab in SYMS.items() if ar == MESH
               for s in tab if s['type'] in ('FUNC', 'NOTYPE') and s['ndx'] != 'UND' and SECNAME[(ar, mem)].get(s['ndx']) == '.text.' + s['name'] for r in REGS}
changed = True
while changed:
    changed = False
    for bp in sorted(params - set(NONNULL)):
        try: ev, _ = param_ok(*bp)
        except Unanalysable: ev = None
        if ev: NONNULL[bp] = ev; changed = True
res = []
for x in SITES:
    b, s = x['body'], x['site']; a = int(s, 16)
    c = site_fq[b]
    if len(c) != 1: res.append(dict(body=b, site=s, verdict='REJECT: C1 site-param: body name resolves to %d libmesh functions' % len(c))); continue
    fq = c[0]
    if taken.get(fq): res.append(dict(body=b, site=s, verdict='REJECT: C2 not-taken: ' + '; '.join(taken[fq][:3]))); continue
    try: ins, IN = A(fq)[:2]; i = ins[a]
    except (Unanalysable, KeyError) as e: res.append(dict(body=b, site=s, verdict='REJECT: C1 site-param: body unanalysable (%s)' % e)); continue
    if i['mn'] not in ('beqz', 'bnez'):
        res.append(dict(body=b, site=s, verdict='REJECT: C1 site-param: site is `%s`, not beqz/bnez' % i['mn'])); continue
    reg = i['opsl'][0]; v = dict(body=b, member=fq[1], site=s, insn=i['mn'] + ' ' + ','.join(i['opsl']), reg=reg,
                                 null_arm='taken' if i['mn'] == 'beqz' else 'fall-through')
    er = entry_regs(fq, a, reg)
    if not er or len(er) != 1:
        v['verdict'] = 'REJECT: C1 site-param: tested register not solely the entry value of one parameter'; res.append(v); continue
    p = er.pop(); v['param'] = p
    if (fq, p) in NONNULL: v['verdict'] = 'CANDIDATE'; v['calls'] = NONNULL[(fq, p)]
    else:
        try: _, why = param_ok(fq, p)
        except Unanalysable as e: why = 'C3 callers: %s' % e
        v['verdict'] = 'REJECT: ' + (why or 'C4 arg: not in the fixpoint')
    res.append(v)
# evidence for every proven parameter that some accepted site's chain uses (transitively)
used, todo = {}, [((r['member'], r['body']), r['param']) for r in res if r['verdict'] == 'CANDIDATE']
byname = {(fq[1], fq[2]): fq for fq, _ in NONNULL}
while todo:
    (mem, fn), reg = todo.pop()
    fq = byname.get((mem, fn))
    if fq is None or (fq, reg) not in NONNULL or '%s:%s:%s' % (mem, fn, reg) in used: continue
    ev = NONNULL[(fq, reg)]; used['%s:%s:%s' % (mem, fn, reg)] = ev
    for e in ev:
        for m in re.finditer(r'nonnull-param\(([^:]+):([^:]+):(a\d)\)', e): todo.append(((m.group(1), m.group(2)), m.group(3)))
caller_map = {}
for key in used:
    mem, fn, _ = key.split(':'); fq = byname[(mem, fn)]
    caller_map['%s:%s' % (mem, fn)] = sorted('%s:%s:%s+0x%x %s' % (a, m, c, o, k) for a, m, c, o, k in calls.get(fq, []))
meta = dict(tool='argaddr_verify.py v3', ledger=ledger_p, archives=[dict(name=k, path=v, sha256=sha(v)) for k, v in sorted(ARCH.items())],
            all_params=ALL_PARAMS)
json.dump(dict(meta=meta, results=res, params=used, caller_map=caller_map), open(out, 'w'), indent=1)
cnt = collections.Counter(r['verdict'].split(':')[0] + (':' + r['verdict'].split(':')[1].split()[0] if r['verdict'] != 'CANDIDATE' else '') for r in res)
print(dict(cnt))
