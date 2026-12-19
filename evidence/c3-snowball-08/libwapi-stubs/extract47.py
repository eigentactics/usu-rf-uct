# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pilot step 2 (libwapi, wave47): every value each case leaves in each callback's RET slot."""
import collections, json, os, struct, sys
sys.path.insert(0, os.path.join(os.environ["REPO"], "oracle/rv32"))
os.chdir(os.path.join(os.environ["REPO"], "oracle/rv32"))
import importlib.util
_spec = importlib.util.spec_from_file_location("verify_main", "verify.py")
verify = importlib.util.module_from_spec(_spec); sys.modules["verify_main"] = verify; _spec.loader.exec_module(verify)
import verify as shared
import domain_label
import wave47_callbacks as w47
from targets import TARGETS
E = json.load(open(os.path.join(os.environ["REPO"], "ledger/esp32c3.json")))["entries"]
bodies = sorted(k for k, e in E.items() if os.path.basename(e.get("archive") or "") == "libwapi.a")
out = {}
for name in bodies:
    vals = collections.defaultdict(collections.Counter)
    beyond_vals = collections.defaultdict(collections.Counter)
    n = nb = 0
    for args, memory in verify.cases(name, shared.ARENA, verify.NVS, verify.IC, verify.case):
        mem = bytes(memory[:shared.ARENA_BYTES]) if not isinstance(memory, (bytes, bytearray)) else bytes(memory)
        beyond = domain_label.reason_of(memory)
        n += 1; nb += bool(beyond)
        tgt = beyond_vals if beyond else vals
        for cb, addr in w47.RET_MAP.items():
            off = addr - shared.ARENA
            if 0 <= off <= len(mem) - 4:
                tgt[cb][struct.unpack_from("<I", mem, off)[0]] += 1
    out[name] = {"cases": n, "beyond": nb,
                 "in_domain": {cb: {f"0x{v:x}": c for v, c in sorted(cnt.items())} for cb, cnt in vals.items()},
                 "beyond_domain": {cb: {f"0x{v:x}": c for v, c in sorted(cnt.items())} for cb, cnt in beyond_vals.items()}}
    print(name, n, nb, file=sys.stderr)
json.dump(out, open(sys.argv[1], "w"), indent=1)
