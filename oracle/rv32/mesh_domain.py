#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Dynamic input-domain check for searched libmesh cases (complements mesh_filter.py).

Replays each body's cases on the pinned retail image, in verifier order, and moves a
stored case to mesh_cases/excluded.json when, on that case, retail
  * does not return cleanly (fault or instruction bound) under the current stubs, or
  * performs a data load from its own .text: libmesh code keeps no literals in .text
    (GCC RV32 places constants in .rodata/.srodata), so such a load can only come from
    a pointer the case made up, and the bytes read differ between retail and candidate;
  * dereferences a pointer the case made up into code/rodata: a value v in
    0xF000..0x2B000 in an argument or in an arena word the case changed, and a data
    load from v..v+0xFFF in the image (a field of a made-up struct there). Those bytes
    are image layout, not function state. Integer values that are never dereferenced
    stay in.
Repeats until every remaining case is clean (removing one shifts later case indices).

  uv run --script oracle/rv32/mesh_domain.py NAME...
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("rv32_verify", HERE / "verify.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)
import targets as T  # noqa: E402
from elftools.elf.elffile import ELFFile  # noqa: E402


def check(name):
    path = HERE / "mesh_cases" / f"{name}.json"
    if not path.is_file():
        return 0
    data = json.loads(path.read_text())
    found = []
    dropped = 0
    with tempfile.TemporaryDirectory() as w:
        w = Path(w)
        V.build(w, name, None)
        text = ELFFile(open(w / "retail.elf", "rb")).get_section_by_name(".text")
        lo, hi = text["sh_addr"], text["sh_addr"] + text["sh_size"]
        while True:
            r = V.Machine(w / "retail.elf", name)
            hits = []
            image = []
            r.cpu.hook_add(V.shared.uc.UC_HOOK_MEM_READ, lambda cpu, acc, a, n, v, _: hits.append(a), begin=lo, end=hi - 1)
            r.cpu.hook_add(V.shared.uc.UC_HOOK_MEM_READ, lambda cpu, acc, a, n, v, _: image.append(a), begin=0x10000, end=0x2AFFF)
            base = list(T.cases(name, V.shared.ARENA, V.NVS, V.IC, V.case, mesh_base_only=True))
            for i, (a, m) in enumerate(base):
                r.run(a, m, i)
            bad = None
            for j, (a, m) in enumerate(T.mesh_extra_cases(name, base)):
                c = data["cases"][j]
                made = [x & 0xffffffff for x in a if 0xF000 <= (x & 0xffffffff) < 0x2B000]
                for off, hexdata in c["diff"]:
                    for wd in range(off & ~3, off + len(hexdata) // 2, 4):
                        v = int.from_bytes(m[wd:wd + 4], "little")
                        if 0xF000 <= v < 0x2B000:
                            made.append(v)
                hits.clear()
                image.clear()
                try:
                    r.run(a, m, 12 + j)
                except Exception as exc:
                    bad = (j, f"retail does not return cleanly: {exc}")
                    break
                if hits:
                    bad = (j, f"retail loads data from its own .text at {hits[0]:#x} (case-made pointer)")
                    break
                deref = next(((v, x) for x in image for v in made if v <= x < v + 0x1000), None)
                if deref:
                    bad = (j, f"retail dereferences case-made pointer {deref[0]:#x} into the image (load at {deref[1]:#x})")
                    break
            if bad is None:
                break
            c = data["cases"].pop(bad[0])
            found.append(dict(case=c, reason=bad[1]))
            path.write_text(json.dumps(data, separators=(",", ":")) + "\n")
            dropped += 1
    if found:
        import fcntl
        logp = HERE / "mesh_cases" / "excluded.json"
        with open(HERE / "mesh_cases" / ".excluded.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            log = json.loads(logp.read_text()) if logp.is_file() else {}
            log.setdefault(name, []).extend(found)
            logp.write_text(json.dumps(dict(sorted(log.items())), separators=(",", ":")) + "\n")
    return dropped


if __name__ == "__main__":
    for n in sys.argv[1:]:
        d = check(n)
        if d:
            print(n, "excluded", d)
