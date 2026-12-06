# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Strict-log modelling checks of verify_ble_mesh.py (C3_STRICT_LOGS=1, both libble_mesh builds).

1. Unmapped buffers. A bt_hex() or compressed_buf_out() of a pointer the emulator cannot read
   is recorded as ("unmapped", address, length) on both sides, so the length is compared.
   opcodes_aggregator_status generic case 0 passes such a pointer (the generic buffers hold
   pattern bytes, so buf->data is 0x03020100); a C variant that logs one byte more of it must
   fail in both builds.
2. Hex arguments follow ble_log_compress.py: only a direct two-argument bt_hex() call argument
   is a compressed_buf_out buffer. rpr_link_open's `uuid ? bt_hex(uuid, 16) : "Not Present"` is
   a string argument in the log_compressed retail (rpr_srv.c.o +0x8c..+0xaa, size type 1), so
   the ledger C passes. A variant that logs the raw uuid pointer as %s, or passes bt_hex(uuid, 16)
   directly, must fail.
   Two C calls with one format but different hex shapes make the verifier fail closed.
3. MESH_LINE: forwarding_table_add's "InvBr:%d" __LINE__ argument. The log_compressed retail
   passes no argument (df_srv.c.o +0x34a, argc 0); the pre-fix C, which passes 886 in both
   builds, must fail there and pass the standard build.

Needs uv, the RISC-V toolchain and the pinned SDK; skipped otherwise.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELPERS = ROOT / "targets/esp32c3/baseline/main/ble_mesh_helpers"
VERIFY = ROOT / "oracle/rv32/verify_ble_mesh.py"
SDK = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components/bt/esp_ble_mesh/lib/lib/esp32c3"
MEMBERS = {"opcodes_aggregator_status": "agg_cli.c.o", "rpr_link_open": "rpr_srv.c.o",
           "forwarding_table_add": "df_srv.c.o"}
AGG_LOG = 'bt_mesh_lib_log_error("Invalid Opcodes Aggregator Status:%s", bt_hex(buf->data, len));'
UUID_LOG = 'uuid ? bt_hex(uuid, 16) : "Not Present", timeout);'


def _toolchain():
    if not shutil.which("uv") or not (SDK / "log_compressed/libble_mesh.a").is_file():
        return False
    if shutil.which("riscv32-esp-elf-gcc"):
        return True
    return bool(list((Path.home() / ".espressif/tools/riscv32-esp-elf").glob(
        "*/riscv32-esp-elf/bin/riscv32-esp-elf-gcc")))


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class StrictLogModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="vbm-strict-test-")
        cls.work = Path(cls.tmp.name)
        cls.env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "C3_STRICT_LOGS": "1"}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def variant(self, name, fn, old, new):
        """A copy of the ledger source with `old` (which must occur) replaced by `new`."""
        source = (HELPERS / f"{fn}.c").read_text()
        self.assertIn(old, source, f"{fn}.c no longer has the text this test changes")
        directory = self.work / name
        directory.mkdir()
        path = directory / f"{fn}.c"
        path.write_text(source.replace(old, new))
        return path

    def verify(self, fn, cand, compressed):
        receipt = self.work / f"{fn}-{cand.parent.name}-{'lc' if compressed else 'std'}.json"
        out = subprocess.run(["uv", "run", "-q", "--script", str(VERIFY), *(["--compressed"] if compressed else []),
                              "--fn", fn, "--member", MEMBERS[fn], "--cand", str(cand), "--receipt", str(receipt)],
                             cwd=ROOT, env=self.env, capture_output=True, text=True, timeout=900)
        self.assertTrue(receipt.is_file(), out.stderr[-2000:])
        return json.loads(receipt.read_text())

    def assert_accepted(self, fn, cand, compressed):
        r = self.verify(fn, cand, compressed)
        self.assertEqual(r["outcome"], "accepted", r["diagnostic"])

    def assert_log_failure(self, fn, cand, compressed, case=None):
        r = self.verify(fn, cand, compressed)
        self.assertEqual(r["outcome"], "behavior_failure", r["diagnostic"])
        message = r["diagnostic"]["message"] if isinstance(r["diagnostic"], dict) else r["diagnostic"]
        self.assertIn("log calls differ", message)
        if case is not None:
            self.assertTrue(message.startswith(case + ":"), message)
        return r["diagnostic"]

    def test_unmapped_buffer_length_is_compared(self):
        # One byte more wherever the length is not zero. Before the change the standard
        # build accepted this: both sides recorded the same "<unmapped 0x3020100>" text.
        # Generic case 0 logs 256 bytes of buf->data 0x03020100: the standard build compares
        # the length (256 against 257); compressed_buf_out takes a uint8_t length, so the
        # log_compressed retail reads nothing (0) where the variant reads one byte.
        cand = self.variant("agg-len", "opcodes_aggregator_status", AGG_LOG,
                            AGG_LOG.replace("bt_hex(buf->data, len)", "bt_hex(buf->data, (uint16_t)(len ? len + 1 : 0))"))
        expect = {False: ("(('hex', ('unmapped', 50462976, 256)),)", "(('hex', ('unmapped', 50462976, 257)),)"),
                  True: ("('',)", "(('unmapped', 50462976, 1),)")}
        for compressed, (retail, candidate) in expect.items():
            with self.subTest(compressed=compressed):
                detail = self.assert_log_failure("opcodes_aggregator_status", cand, compressed, "case 0")
                self.assertEqual(detail["retail_view"][0][2], retail)
                self.assertEqual(detail["candidate_view"][0][2], candidate)

    def test_ledger_sources_pass(self):
        for fn in MEMBERS:
            for compressed in (False, True):
                with self.subTest(fn=fn, compressed=compressed):
                    self.assert_accepted(fn, HELPERS / f"{fn}.c", compressed)

    def test_raw_uuid_pointer_as_string_fails(self):
        cand = self.variant("uuid-raw", "rpr_link_open", UUID_LOG, 'uuid ? (const char *)uuid : "Not Present", timeout);')
        for compressed in (False, True):
            with self.subTest(compressed=compressed):
                self.assert_log_failure("rpr_link_open", cand, compressed)

    def test_direct_bt_hex_is_a_buffer_in_the_compressed_build(self):
        # Same bytes, but a direct bt_hex() argument is a compressed_buf_out buffer, where
        # the retail passes a string: the standard build cannot tell them apart.
        cand = self.variant("uuid-direct", "rpr_link_open", UUID_LOG, "bt_hex(uuid, 16), timeout);")
        self.assert_log_failure("rpr_link_open", cand, True)

    def test_same_format_with_two_hex_shapes_fails_closed(self):
        # A second "InvNppiUidSet:%02x:%s" call whose %s is a plain string: the format text
        # no longer identifies which shape a call has, so the verifier must refuse to
        # classify (infrastructure_failure) rather than pick either.
        cand = self.variant("two-shapes", "rpr_link_open", 'bt_mesh_lib_log_warn("InvNppi:%d:%d", srv[94], nppi);',
                            'bt_mesh_lib_log_warn("InvNppiUidSet:%02x:%s", srv[94], "none");')
        r = self.verify("rpr_link_open", cand, True)
        self.assertEqual(r["outcome"], "infrastructure_failure", r["diagnostic"])
        self.assertIn("InvNppiUidSet", r["diagnostic"])
        self.assertIn("cannot be keyed by format text", r["diagnostic"])

    def test_line_argument_dropped_in_the_compressed_build(self):
        # The pre-fix C at the line-886 site, which searched case 12 reaches.
        cand = self.variant("line-arg", "forwarding_table_add", 'MESH_LINE_FMT(886) MESH_LINE(886)', '"%d", 886')
        self.assert_accepted("forwarding_table_add", cand, False)
        detail = self.assert_log_failure("forwarding_table_add", cand, True, "searched case 12")
        self.assertEqual(detail["candidate_view"][0], ["2", "(886,)", "()"])
        self.assertEqual(detail["retail_view"][0], ["2", "()", "()"])


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
