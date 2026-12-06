# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wave58 (libopenthread_br.a) layout: retail and candidate read-only data stays readable.

Before the fix the resolver member's .rodata._ZL3TAG was placed at ARENA + 0x1800 and the
linker put the member's other .rodata right after it (.LC18 "dns_upstream_query" at
0x40180c). Every case's arena image overwrote both, so retail bodies read garbage where
their literals should be (evidence/string-audit/README.md). This test builds the
real images (needs uv, the RISC-V toolchain and the pinned SDK) and checks that no
read-only section of either image lies in a per-case writable range, and that
esp_openthread_dns_upstream_resolver_init's retail literal reads as the real string after
every case and is the workflow name the fixture records."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SDK = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / \
    "components/openthread/lib/esp32c3/libopenthread_br.a"

CHECK = r'''
import importlib.util, json, sys, tempfile
from pathlib import Path
from elftools.elf.elffile import ELFFile
root = Path(sys.argv[1])
here = root / "oracle/rv32"
sys.path.insert(0, str(here)); sys.path.insert(0, str(here / "case_families"))
spec = importlib.util.spec_from_file_location("verify_rv32", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
ledger = json.loads((root / "ledger/esp32c3.json").read_text())["entries"]
# Every range a case writes before the run: the arena image and the wave58 high region
# (0x410000..0x450000, refilled by Machine.run).
writable = [(v.shared.ARENA, v.shared.ARENA + v.shared.ARENA_BYTES), (0x410000, 0x450000)]

def read_only_in_writable(elf_path):
    hits = []
    with open(elf_path, "rb") as f:
        for s in ELFFile(f).iter_sections():
            if s["sh_flags"] & 2 and not s["sh_flags"] & 1 and s["sh_size"]:
                lo, hi = s["sh_addr"], s["sh_addr"] + s["sh_size"]
                if any(lo < b and hi > a for a, b in writable):
                    hits.append(f"{elf_path.name}:{s.name}@{lo:#x}")
    return hits

def literal_address(elf_path, text):
    with open(elf_path, "rb") as f:
        for s in ELFFile(f).iter_sections():
            if s["sh_flags"] & 2 and s["sh_type"] == "SHT_PROGBITS":
                at = s.data().find(text + b"\0")
                if at >= 0:
                    return s["sh_addr"] + at
    raise SystemExit(f"literal {text!r} missing from {elf_path}")

problems = []
for name in ("esp_openthread_dns_upstream_resolver_init", "_ZN8Resolver4InitEv",
             "_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh",
             "_ZN8Resolver5QueryEP22otPlatDnsUpstreamQueryPK9otMessage"):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        code, err = v.build(d, name, root / ledger[name]["source"])
        if code:
            raise SystemExit(f"{name}: build {code}: {err}")
        problems += [f"{name}: {h}" for h in read_only_in_writable(d / "retail.elf")]
        problems += [f"{name}: {h}" for h in read_only_in_writable(d / "candidate.elf")]
        if name != "esp_openthread_dns_upstream_resolver_init":
            continue
        address = literal_address(d / "retail.elf", b"dns_upstream_query")
        m = v.Machine(d / "retail.elf", name)
        names = []
        for i, (args, memory) in enumerate(v.cases(name, v.shared.ARENA, v.NVS, v.IC, v.case)):
            m.run(args, memory, i)
            seen = m.c_string(address)
            if seen != "dns_upstream_query":
                problems.append(f"{name} case {i}: literal at {address:#x} reads {seen[:24]!r}")
            names += [c[3] for c in m.band_calls
                      if c[0] == "esp_openthread_platform_workflow_register" and len(c) > 3]
        if ("STR", "dns_upstream_query") not in names:
            problems.append(f"{name}: workflow name not recorded as text: {names[:3]!r}")
print("\n".join(problems) if problems else "ok")
'''


def _toolchain():
    if not shutil.which("uv") or not SDK.is_file():
        return False
    return bool(shutil.which("riscv32-esp-elf-gcc") or list(
        (Path.home() / ".espressif/tools/riscv32-esp-elf").glob("*/riscv32-esp-elf/bin/riscv32-esp-elf-gcc")))


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class ResolverLiteralsReadable(unittest.TestCase):
    def test_resolver_rodata_outside_writable_ranges(self):
        env = {k: v for k, v in os.environ.items() if k != "C3_STRICT_LOGS"}
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-c", CHECK, str(ROOT)], capture_output=True, text=True, cwd=ROOT, env=env)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertEqual(p.stdout.strip(), "ok")


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
