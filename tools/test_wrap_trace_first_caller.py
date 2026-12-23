# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wrap_trace.py --first-caller (evidence/c3-snowball-01): the default trampoline is unchanged, and the
first-caller variant saves and restores every register it touches, writes the slot only while it is
zero, and still ends in a direct jump to the body."""
import importlib.util
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wrap_trace", HERE / "wrap_trace.py")
wrap_trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wrap_trace)


def body(text):
    start = text.index("__wrap_bt_x:\n") + len("__wrap_bt_x:\n")
    return [line.strip() for line in text[start:text.index(".option pop")].splitlines() if line.strip()]


class FirstCallerTest(unittest.TestCase):
    def test_default_is_the_original_trampoline(self):
        self.assertEqual(wrap_trace.trampoline("bt_x", 3, ".text.c3w.3"),
                         wrap_trace.TRAMPOLINE.format(name="bt_x", index=3, text_section=".text.c3w.3"))

    def test_first_caller_is_register_neutral(self):
        lines = body(wrap_trace.trampoline("bt_x", 3, ".text.c3w.3", first_caller=True))
        self.assertEqual(lines[0], "addi sp, sp, -16")
        self.assertEqual(lines[-2], "addi sp, sp, 16")
        self.assertEqual(lines[-1], "j __real_bt_x")
        written = {m[1] for line in lines for m in [re.match(r"^(?:lui|lw|addi)\s+(\w+),", line)] if m}
        self.assertEqual(written - {"sp"}, {"t0", "t1"})
        for reg, offset in (("t0", 12), ("t1", 8)):
            save, restore = f"sw {reg}, {offset}(sp)", f"lw {reg}, {offset}(sp)"
            self.assertLess(lines.index(save), min(i for i, l in enumerate(lines) if re.match(rf"^(lui|lw) {reg},", l)))
            self.assertGreater(lines.index(restore), lines.index("1:"))

    def test_first_caller_writes_the_slot_only_while_zero(self):
        lines = body(wrap_trace.trampoline("bt_x", 3, ".text.c3w.3", first_caller=True))
        load = lines.index("lw t1, %lo(c3w_slot_3)(t0)")
        self.assertEqual(lines[load + 1], "bnez t1, 1f")
        self.assertEqual(lines[load + 2], "sw ra, %lo(c3w_slot_3)(t0)")
        self.assertEqual(lines[load + 3], "1:")


class WeakReferenceTest(unittest.TestCase):
    """--weak-refs-from (evidence/c3-cert-01): a name some object references only weakly is skipped."""

    def test_weak_undefined_names_are_found(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.obj").write_bytes(b"")
            listing = "a.obj:\n         w esp_phy_getstopcmd\n         U phy_init\n"
            run = mock.Mock(return_value=mock.Mock(stdout=listing))
            # NM is the ESP-IDF toolchain's nm, absent on CI runners (no ESP-IDF); the run is mocked anyway.
            with mock.patch.object(wrap_trace.subprocess, "run", run), \
                    mock.patch.object(wrap_trace, "NM", [Path("riscv32-esp-elf-nm")]):
                self.assertEqual(wrap_trace.weak_references(tmp), {"esp_phy_getstopcmd"})

    def test_no_objects_is_an_error(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                wrap_trace.weak_references(tmp)


if __name__ == "__main__":
    unittest.main()
