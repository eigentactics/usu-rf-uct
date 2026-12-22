# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# usage: redigest.py OLDTREE NEWTREE  -> rewrites NEWTREE/oracle/rv32/domain_overrides.json digests for libmesh bodies
# (raw args+bytes must match between trees), and moves twin g_log_level words to 3 where the twin's adapter is installed.
import json, sys, subprocess, hashlib
olds, new = sys.argv[1].split(','), sys.argv[2]
SCRIPT = r'''
import sys, json, hashlib
T0=sys.argv[1]; sys.path.insert(0,T0+'/oracle/rv32'); sys.path.insert(0,T0+'/tools/leaf-campaign')
from cases import case, IC, NVS
import targets as T
from catalog import TARGETS
import importlib
d=json.load(open(T0+'/oracle/rv32/domain_overrides.json'))
out={}
for name,tab in d.items():
    fam=TARGETS[name][3]
    if fam not in ('wave50','wave51'): continue
    want={int(i) for i in tab}
    res={}
    for i,(a,m) in enumerate(T._cases_unlabelled(name,0x400000,NVS,IC,case)):
        if i in want:
            h=hashlib.sha256(repr(tuple(a)).encode()+b'\0'+bytes(m)).hexdigest()
            res[str(i)]=[h,T.case_digest(a,m),int.from_bytes(bytes(m)[0x840:0x844],'little')]
    mod=importlib.import_module(fam+'_callbacks')
    out[name]={'cases':res,'log':0x400000+mod.LAYOUT['g_log_level'][1] if 'g_log_level' in mod.LAYOUT else None}
print(json.dumps(out))
'''
def run(tree):
    p = subprocess.run(["uv","run","-q","--no-project","--with","pyelftools==0.33","--with","unicorn==2.1.4","python3","-B","-c",SCRIPT,tree],capture_output=True,text=True)
    if p.returncode: raise SystemExit(p.stderr[-3000:])
    return json.loads(p.stdout.strip().splitlines()[-1])
As = [run(o) for o in olds]; B = run(new)
path = new + "/oracle/rv32/domain_overrides.json"
d = json.load(open(path))
nd = nl = 0
for name, info in B.items():
    for i, (raw, full, osi) in info["cases"].items():
        e = d[name][i]
        src = [A[name]["cases"][i] for A in As if name in A and i in A[name]["cases"] and A[name]["cases"][i][1] == e["sha256"]]
        assert src, (name, i, "no tree where the recorded digest holds")
        assert src[0][0] == raw, (name, i, "case bytes changed")
        if e["sha256"] != full:
            e["sha256"] = full; nd += 1
        for tw in e.get("twins", ()):
            for w in tw.get("set", ()):
                if info["log"] is not None and w[0] == info["log"] and w[2] != 3:
                    osi_t = next((x[2] for x in tw["set"] if x[0] == 0x400840), osi)
                    if osi_t or w[2] not in (0, 3):
                        w[2] = 3; nl += 1
                        tw["why"] = tw["why"].replace("0..7", "3 after esp_wifi_init (a1222-fix ruling)")
json.dump(d, open(path, "w"), indent=1); open(path, "a").write("\n")
print("digests", nd, "log words", nl)
