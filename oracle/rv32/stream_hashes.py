# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hash every target's case stream with verify.py's own case factory (stream-identity proofs).

  uv run --with pyelftools==0.33 --with unicorn==2.1.4 python3 -B oracle/rv32/stream_hashes.py REPO OUT.json [--retail FAMILY]

--retail FAMILY also builds each FAMILY target's retail image and hashes its observations
(return, compared memory, call trace) over the stream; FAMILY may be a comma-separated list.
--prefix-from BEFORE.json hashes just the original number of cases for each target.
--callback-returns also includes per-callback overrides of legacy searched cases.
Compare two OUT.json files by key.
"case_digests" / "retail_case_digests" hold each case's own digest (12 hex digits), so
a stream that only gained cases can be shown to keep its earlier cases unchanged.

  ... stream_hashes.py REPO OUT.json --flash [JOBS]

hashes the retail observations of every libbtdm_app_flash.a ledger body instead (verify_btdm_flash.py,
which this script's case factory does not cover): each body's retail image runs its generic and
searched cases, or its fixture cases, and the hash covers every returned field (return, preserved
registers, arena, call trace, MMIO, wide memory) in order; a faulting case hashes its exception."""
import hashlib, importlib.util, json, sys, tempfile
from itertools import islice
from pathlib import Path
repo = Path(sys.argv[1]).resolve(); out = sys.argv[2]


def _flash_one(item):
    key, fn, member, section, source = item
    import verify_btdm_flash as vb
    h = hashlib.sha256(); n = 0
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        st, msg = vb.build_pair(d, fn, member, repo / source, section)
        if st != "ok":
            return key, ["build", st]
        rm = vb.FlashMachine(d / "retail.elf", fn)
        fixture = vb.fx.cases_for(fn, {**rm.symbols, **rm.helpers})
        if fixture is not None:
            runs = [(c["args"], vb._fixture_mem(c), 0, True, False, c.get("noreturn", False),
                     tuple(c.get("abs", {}).items()), c.get("timer"), c.get("aes_polls"), c.get("ret_by_cb"),
                     c.get("cb_writes"), c.get("cb_effects")) for c in fixture]
        else:
            runs = vb.generic_cases() + vb.searched_cases(fn)
        for run_args in runs:
            try:
                h.update(repr(rm.run(*run_args)).encode())
            except Exception as exc:
                h.update(repr(exc).encode())
            n += 1
    return key, [n, h.hexdigest()]


if len(sys.argv) > 3 and sys.argv[3] == "--flash":
    import os
    saved = sys.path[:]
    own = Path(__file__).resolve().parent
    sys.path = [p for p in sys.path if Path(p or ".").resolve() != own]  # rv32-capacity/queue.py
    import multiprocessing, multiprocessing.queues
    from concurrent.futures.process import ProcessPoolExecutor
    sys.path = saved
    sys.path.insert(0, str(repo / "tools"))
    import regress
    ledger = json.loads((repo / "ledger/esp32c3.json").read_text())
    entries = {k: e for k, e in ledger["entries"].items() if e.get("archive") == "libbtdm_app_flash.a"}
    jobs, _ = regress.plan(entries, default_sha=ledger["archive"]["sha256"])
    items = [(j["key"], j["target"], entries[j["key"]]["member"], entries[j["key"]].get("section") or None,
              j["source"]) for j in jobs]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else (os.cpu_count() or 4)
    sys.path.insert(0, str(repo / "oracle/rv32"))
    only = os.environ.get("STREAM_FLASH_ONLY")  # comma-separated keys (a quick local check)
    if only:
        items = [i for i in items if i[0] in only.split(",")]
    with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("fork")) as pool:
        flash = dict(pool.map(_flash_one, items, chunksize=4))
    json.dump({"flash": flash}, open(out, "w"), indent=0, sort_keys=True)
    print(len(flash), "flash bodies", sum(x[0] for x in flash.values() if isinstance(x[0], int)), "cases")
    raise SystemExit(0)
retail_family = None; prefix_from = None; callback_returns = False
_opts = sys.argv[3:]
while _opts:
    _o = _opts.pop(0)
    if _o == "--retail": retail_family = _opts.pop(0)
    elif _o == "--prefix-from": prefix_from = Path(_opts.pop(0))
    elif _o == "--callback-returns": callback_returns = True
    else: raise SystemExit(f"stream_hashes: unknown option {_o}")
prefixes = json.loads(prefix_from.read_text())["cases"] if prefix_from else None
here = repo / "oracle/rv32"
# Match verify.py's import path. The case_families/scan_lock.py dispatcher
# and the top-level scan_lock.py observable have distinct roles.
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)


def case_stream(name):
    cases = v.cases(name, v.shared.ARENA, v.NVS, v.IC, v.case)
    return islice(cases, prefixes[name][0] if prefixes is not None else None)


res = {}
per_case = {}
for name in sorted(v.TARGETS):
    h = hashlib.sha256(); n = 0
    try:
        digests = []
        for args, memory in case_stream(name):
            h.update(repr(tuple(args)).encode()); h.update(bytes(memory))
            h.update(repr(getattr(memory, "overlay", ())).encode()); n += 1
            if hasattr(memory, "world_ranges"):
                h.update(repr((memory.world_ranges, memory.ret_by_cb)).encode())
            elif callback_returns and getattr(memory, "ret_by_cb", None):
                h.update(repr(memory.ret_by_cb).encode())
            if getattr(memory, "log_reentry", None):
                h.update(repr(("log_reentry", memory.log_reentry)).encode())
            c = hashlib.sha256(repr(tuple(args)).encode() + bytes(memory)
                               + repr(getattr(memory, "overlay", ())).encode())
            if hasattr(memory, "world_ranges"):
                c.update(repr(("world_ranges", memory.world_ranges)).encode())
            for attr in ("ret_by_cb", "fill_by_cb", "mmio_reads", "read_seq", "log_reentry"):
                if getattr(memory, attr, None):
                    c.update(repr((attr, getattr(memory, attr))).encode())
            digests.append(c.hexdigest()[:12])
        res[name] = [n, h.hexdigest()]
        per_case[name] = digests
    except Exception as exc:
        res[name] = ["error", repr(exc)]
retail = {}
retail_cases = {}
if retail_family:
    families = set(retail_family.split(","))
    for name in sorted(k for k, t in v.TARGETS.items() if t[3] in families):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            code, err = v.build(d, name, None)
            if code:
                retail[name] = ["build", code]; continue
            m = v.Machine(d / "retail.elf", name)
            h = hashlib.sha256(); n = 0
            digests = []
            for i, (args, memory) in enumerate(case_stream(name)):
                try:
                    r = m.run(args, memory, i)
                    obs = repr((r[0], r[2])).encode() + r[1]
                except Exception as exc:
                    obs = repr(exc).encode()
                h.update(obs)
                digests.append(hashlib.sha256(obs).hexdigest()[:12])
                n += 1
            retail[name] = [n, h.hexdigest()]
            retail_cases[name] = digests
json.dump({"cases": res, "retail": retail, "case_digests": per_case, "retail_case_digests": retail_cases},
          open(out, "w"), indent=0, sort_keys=True)
print(len(res), "targets", sum(x[0] for x in res.values() if isinstance(x[0], int)), "cases;", len(retail), "retail")
