# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""oracle/rv32/log_reentry.py: the opt-in re-entrant app log hook fails closed and is inert elsewhere.

Pure Python with a fake CPU (no Unicorn, no ESP-IDF): tier 1."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "oracle/rv32"))
import log_reentry as lr  # noqa: E402
sys.path.pop(0)

ARENA = 0x400000
ENTRY, SIZE = 0x10000, 0xb80


class Rv:
    UC_RISCV_REG_A0, UC_RISCV_REG_A1, UC_RISCV_REG_A2 = 10, 11, 12
    UC_RISCV_REG_RA, UC_RISCV_REG_SP, UC_RISCV_REG_PC = 1, 2, 100


class Cpu:
    def __init__(self):
        self.regs = {}
        self.mem = {}
        self.regions = [(ARENA, ARENA + 0x3fff, 3)]
        self.hooks = []

    def reg_read(self, r):
        return self.regs.get(r, 0)

    def reg_write(self, r, v):
        self.regs[r] = v

    def mem_regions(self):
        return list(self.regions)

    def mem_map(self, address, size, prot):
        self.regions.append((address, address + size - 1, prot))

    def mem_write(self, address, data):
        for i, b in enumerate(bytes(data)):
            self.mem[address + i] = b

    def mem_read(self, address, size):
        return bytes(self.mem.get(address + i, 0) for i in range(size))

    def hook_add(self, kind, fn, begin, end):
        self.hooks.append((fn, begin))
        return len(self.hooks)

    def hook_del(self, handle):
        pass


class Machine:
    def __init__(self, name):
        self.name, self.entry, self.size = name, ENTRY, SIZE
        self.cpu, self.band_calls, self.edges = Cpu(), [], {ENTRY + 0x586: set()}


class Mem(bytes):
    pass


def spec(**over):
    s = {"ordinal": 1, "api": "esp_wifi_set_config", "ifx": 1, "conf": "00" * lr.WIFI_CONFIG_BYTES}
    s.update(over)
    return s


def call_log(m, level, ra=ENTRY + 0x26e, sp=0x803000):
    m.cpu.regs.update({Rv.UC_RISCV_REG_A2: level, Rv.UC_RISCV_REG_RA: ra, Rv.UC_RISCV_REG_SP: sp})
    lr.on_wifi_log(m, m.cpu, Rv)


class Tests(unittest.TestCase):
    def test_default_level_and_targets(self):
        self.assertEqual(lr.LOG_HOOK_LEVEL, 3)
        self.assertEqual(set(lr.TARGETS), {"wifi_softap_set_config", "wifi_connect_process"})
        self.assertEqual(set(lr.NESTED), {"wifi_connect_process"})
        self.assertEqual(lr.NESTED["wifi_connect_process"][0], "wifi_set_config_process")

    def test_unicorn_constants(self):
        try:
            import unicorn
        except ImportError:
            self.skipTest("unicorn not installed")
        self.assertEqual(lr.UC_HOOK_CODE, unicorn.UC_HOOK_CODE)
        self.assertEqual(lr.UC_PROT_RW, unicorn.UC_PROT_READ | unicorn.UC_PROT_WRITE)

    def test_inert_without_attribute(self):
        for name in ("wifi_connect_process", "wifi_softap_set_config"):
            m = Machine(name)
            lr.arm(m, Mem(bytes(16)), ARENA)
            self.assertIsNone(m._log_reentry_state)
            call_log(m, 1)
            lr.finish(m)
            self.assertEqual(m.band_calls, [])
        # only registered bodies map the request page
        self.assertEqual(len(Machine("x").cpu.regions), 1)

    def test_errors_are_distinct_from_behaviour(self):
        # verify.py's negative-control run reports these as infrastructure failures, not catches
        # (review 61 C2), and hashes log_reentry.py and wave30_callbacks.py for every body (C1).
        self.assertTrue(issubclass(lr.LogReentryError, ValueError))
        m = Machine("wifi_softap_set_config")
        mem = Mem(bytes(16))
        mem.log_reentry = spec()
        lr.arm(m, mem, ARENA)
        with self.assertRaises(lr.LogReentryError):
            lr.finish(m)
        text = (ROOT / "oracle/rv32/verify.py").read_text()
        self.assertIn("except log_reentry.LogReentryError as exc:", text)
        self.assertIn('    tools.append(HERE / "log_reentry.py")\n    tools.append(HERE / "wave30_callbacks.py")', text)

    def test_leaves_other_machine_state_alone(self):
        # verify.Machine keeps label_realize in self._lr (libmesh realize pass): the full regrade of
        # 2026-12-21 caught an earlier version that reused that name.
        m = Machine("esp_mesh_ie_init")
        marker = object()
        m._lr = marker
        lr.arm(m, Mem(bytes(16)), ARENA)
        lr.finish(m)
        self.assertIs(m._lr, marker)

    def test_unregistered_body_or_api_fails_closed(self):
        mem = Mem(bytes(16))
        mem.log_reentry = spec()
        with self.assertRaises(ValueError):
            lr.arm(Machine("wifi_station_set_config_local_2"), mem, ARENA)
        mem.log_reentry = spec(api="esp_wifi_disconnect")
        with self.assertRaises(ValueError):
            lr.arm(Machine("wifi_softap_set_config"), mem, ARENA)

    def test_debug_and_verbose_logs_do_not_run_the_hook(self):
        m = Machine("wifi_softap_set_config")
        mem = Mem(bytes(16))
        mem.log_reentry = spec()
        lr.arm(m, mem, ARENA)
        call_log(m, 4)
        call_log(m, 5)
        call_log(m, 2, ra=0x2c000)  # not a call from the graded body
        self.assertEqual(m._log_reentry_state["state"], "armed")
        with self.assertRaises(ValueError):
            lr.finish(m)  # the ordinal was never reached: the case errors

    def test_fires_enters_body_and_isolates_nested_edges(self):
        m = Machine("wifi_softap_set_config")
        mem = Mem(bytes(16))
        mem.log_reentry = spec(ordinal=2)
        lr.arm(m, mem, ARENA)
        outer_edges = m.edges
        call_log(m, 1)
        self.assertEqual(m._log_reentry_state["state"], "armed")
        call_log(m, 3)
        self.assertEqual(m.cpu.regs[Rv.UC_RISCV_REG_PC], ENTRY)
        self.assertEqual(m.cpu.regs[Rv.UC_RISCV_REG_A0], lr.LOG_REENTRY_PAGE + 20)
        self.assertEqual(m.cpu.regs[Rv.UC_RISCV_REG_A1], 1)  # g_ic[533] == 0
        self.assertIn(("log_reentry", "esp_wifi_set_config", 1), m.band_calls)
        self.assertIsNot(m.edges, outer_edges)
        m.edges[ENTRY + 0x586].add(ENTRY + 0x59a)  # a nested edge
        with self.assertRaises(ValueError):
            lr.finish(m)  # still nested: did not return
        self.assertIs(m.edges, outer_edges)
        self.assertEqual(outer_edges[ENTRY + 0x586], set())

    def test_return_restores_outer_edges(self):
        m = Machine("wifi_softap_set_config")
        mem = Mem(bytes(16))
        mem.log_reentry = spec()
        lr.arm(m, mem, ARENA)
        outer = m.edges
        call_log(m, 3)
        fn, begin = m.cpu.hooks[-1]
        self.assertEqual(begin, ENTRY + 0x26e)
        m.cpu.regs[Rv.UC_RISCV_REG_SP] = 0x802f00  # deeper frame: not the return
        fn(m.cpu, begin, 4, None)
        self.assertEqual(m._log_reentry_state["state"], "nested")
        m.cpu.regs[Rv.UC_RISCV_REG_SP] = 0x803000
        fn(m.cpu, begin, 4, None)
        self.assertIs(m.edges, outer)
        lr.finish(m)

    def test_bad_config_length(self):
        m = Machine("wifi_softap_set_config")
        mem = Mem(bytes(16))
        mem.log_reentry = spec(conf="00" * 10)
        lr.arm(m, mem, ARENA)
        with self.assertRaises(ValueError):
            call_log(m, 3)


    def test_sta_effect_enters_retail_handler_with_request(self):
        m = Machine("wifi_connect_process")
        handler = lr.NESTED_TEXT + 0x566
        m._log_reentry_symbols = {"wifi_set_config_process": handler,
                                  "wifi_station_set_config_local_2": lr.NESTED_TEXT}
        mem = Mem(bytes(16))
        conf = bytes(range(lr.WIFI_CONFIG_BYTES))
        mem.log_reentry = spec(ifx=0, conf=conf.hex())
        lr.arm(m, mem, ARENA)
        call_log(m, 2, ra=ENTRY + 0x220)
        self.assertEqual(m.cpu.regs[Rv.UC_RISCV_REG_PC], handler)  # not the graded body
        self.assertEqual(m.cpu.regs[Rv.UC_RISCV_REG_A0], lr.LOG_REENTRY_PAGE)
        request = m.cpu.mem_read(lr.LOG_REENTRY_PAGE, 20 + lr.WIFI_CONFIG_BYTES)
        self.assertEqual(request[0], 11)
        self.assertEqual(int.from_bytes(request[4:8], "little"), handler)
        self.assertEqual(request[8], 0)  # WIFI_IF_STA: wifi_set_config_process's STA arm
        self.assertEqual(request[20:], conf)
        self.assertIn(("log_reentry", "esp_wifi_set_config", 0), m.band_calls)

    def test_sta_effect_needs_sta_interface(self):
        m = Machine("wifi_connect_process")
        m._log_reentry_symbols = {"wifi_set_config_process": lr.NESTED_TEXT}
        mem = Mem(bytes(16))
        mem.log_reentry = spec(ifx=1)
        lr.arm(m, mem, ARENA)
        with self.assertRaises(lr.LogReentryError):
            call_log(m, 2)

    def test_attach_is_inert_for_other_bodies(self):
        m = Machine("wifi_softap_set_config")
        lr.attach(m, Path("/nonexistent.elf"))  # never opened
        self.assertEqual(m._log_reentry_symbols, {})

    def test_build_keeps_nested_out_of_stubs_and_places_them(self):
        text = (ROOT / "oracle/rv32/verify.py").read_text()
        self.assertIn("selected = set(wave30_callbacks.CALLBACKS) - {name} - set(nested)", text)
        self.assertIn("log_reentry.attach(self, image)", text)
        self.assertIn('candidate_only.append("log_reentry_nested.o")', text)
        self.assertLess(lr.NESTED_TEXT, lr.NESTED_TEXT_END)
        sys.path.insert(0, str(ROOT / "oracle/rv32"))
        try:
            import wave30_callbacks as w30
        finally:
            sys.path.pop(0)
        self.assertEqual(lr.NESTED_TEXT_END, w30.CALLBACK_BASE)


@unittest.skipUnless(os.environ.get("C3_CHECK_TIER") == "2", "tier 2: needs the pinned SDK and toolchain")
class NestedLayoutCheck(unittest.TestCase):
    """Review 63 C1: the build-time layout check passes on the real wifi_connect_process link and
    catches a nested rule that moves one of the graded body's callees."""

    def test_layout_check(self):
        import subprocess
        import tempfile
        source = ROOT / "targets/esp32c3/baseline/main/rate_helpers/wifi_connect_process.c"
        code = f"""
import sys
from pathlib import Path
import importlib.util
sys.path.insert(0, {str(ROOT / "oracle/rv32")!r})
spec = importlib.util.spec_from_file_location("rv32verify", {str(ROOT / "oracle/rv32/verify.py")!r})
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)
d = Path(sys.argv[1])
print(verify.build(d, "wifi_connect_process", Path({str(source)!r})))
ld = d / "layout.ld"
text = ld.read_text()
assert "*(.text.memcpy)" not in text
ld.write_text(text.replace("*(.text.memset)", "*(.text.memset) *(.text.memcpy)", 1))
import subprocess
cmd = [verify.shared.tool("ld"), "-melf32lriscv", "--no-relax", "--gc-sections", "--require-defined",
       "wifi_connect_process", "-e", "wifi_connect_process", "-T", "layout.ld",
       "--undefined=wifi_set_config_process", "retail.o", "extra.o", "libc.o", "w30callbacks.o", "-o", "moved.elf"]
subprocess.run(cmd, cwd=d, check=True)
print("MOVED:", verify.log_reentry_layout_check(d, "wifi_connect_process", cmd,
      ("wifi_set_config_process",), "moved.elf"))
"""
        with tempfile.TemporaryDirectory() as work:
            out = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33",
                                  "--with", "unicorn==2.1.4", "python", "-B", "-c", code, work],
                                 capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("(0, '')", out.stdout)
        self.assertIn("MOVED: log re-entry: the nested link changed output sections", out.stdout)


if __name__ == "__main__":
    unittest.main()
