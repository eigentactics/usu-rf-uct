# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The S3 relink helpers run the app's link command as argv and refuse shell syntax in their inputs.

    python3 -B -m unittest discover -s targets/esp32s3 -p 'test_linkcmd.py'
"""
import contextlib
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PORT = Path(__file__).resolve().parent
sys.path.insert(0, str(PORT))
import linkcmd  # noqa: E402
import relink_app  # noqa: E402

EVIL = ["x; touch PWNED", "$(touch PWNED)", "`touch PWNED`", "a b", "../escape", "-o", "", "x|y", "x&&y", "x\ny"]


def fake_tool(path, body):
    path.write_text("#!" + sys.executable + "\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


class Validation(unittest.TestCase):
    def test_stems_and_symbols_reject_shell_syntax(self):
        for bad in EVIL:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    linkcmd.stem(bad)
                with self.assertRaises(ValueError):
                    linkcmd.symbol(bad)
        self.assertEqual(linkcmd.stem("s3_mesh11s_ours"), "s3_mesh11s_ours")
        self.assertEqual(linkcmd.symbol("coex_core_unlock.isra.0"), "coex_core_unlock.isra.0")
        self.assertEqual(linkcmd.defsym_value("coex_core_unlock_isra_0"), "coex_core_unlock_isra_0")
        with self.assertRaises(ValueError):
            linkcmd.defsym_value("x;id")

    def test_relink_app_cli_rejects_a_malicious_extra_u_before_running_anything(self):
        argv = ["relink_app.py", "--build-dir", "/nonexistent", "--target", "app", "--libs-dir", "/nonexistent",
                "--out", "app_ours", "--extra-u", "wifi_assert; touch PWNED"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(relink_app.subprocess, "check_call") as run, \
                mock.patch.object(relink_app.subprocess, "check_output") as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as cm:
                relink_app.main()
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("not a valid symbol name", err.getvalue())
        run.assert_not_called()
        out.assert_not_called()

    def test_relink_app_cli_rejects_a_malicious_output_stem(self):
        for flag in ("--out", "--target"):
            argv = ["relink_app.py", "--build-dir", "/nonexistent", "--target", "app", "--libs-dir", "/nonexistent",
                    "--out", "app_ours"]
            argv[argv.index(flag) + 1] = "app;touch PWNED"
            with mock.patch.object(sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as cm:
                    relink_app.main()
            self.assertEqual(cm.exception.code, 2, flag)

    def test_link_argv_refuses_extra_shell_operators(self):
        with self.assertRaises(ValueError):
            linkcmd.link_argv(": && gcc a.o -o app.elf ; touch PWNED && :", "app")
        with self.assertRaises(ValueError):
            linkcmd.link_argv(": && gcc a.o -o other.elf && :", "app")


class ArgvRelink(unittest.TestCase):
    """relink_app's edit of a ninja-style link line, run through a fake linker that records argv."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", str(self.tmp)]))
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        # libs directory whose name would run a command if it ever reached a shell
        self.ldir = self.tmp / "libs; touch PWNED $(touch PWNED2)"
        self.ldir.mkdir()
        self.bdir = self.tmp / "build"
        self.bdir.mkdir()
        (self.bdir / "build.ninja").write_text("# fake\n")
        linker = self.bin / "fake-g++"
        fake_tool(linker, "import json, sys\nopen('argv.json', 'w').write(json.dumps(sys.argv[1:]))\n")
        line = (f': && {linker} @"{self.bdir}/toolchain/ldflags" -Wl,--Map={self.bdir}/app.map '
                f'-T esp32s3.rom.ld -T sections.ld esp-idf/esp_wifi/libnet80211.a esp-idf/x/libpp.a '
                f'esp-idf/y/libcore.a -o app.elf && :')
        fake_tool(self.bin / "ninja", f"print({line!r})\n")
        self.env = mock.patch.dict(os.environ, {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_values_stay_single_arguments_and_nothing_is_interpreted(self):
        norom = PORT / "esp32s3.rom.noromwifi.ld"
        argv = relink_app.relink_argv(self.bdir, self.ldir, norom, "app", "app_ours", ["extra_sym"])
        subprocess.check_call(argv, cwd=str(self.bdir))
        seen = json.loads((self.bdir / "argv.json").read_text())
        self.assertEqual(seen, [
            f"@{self.bdir}/toolchain/ldflags", f"-Wl,--Map={self.bdir}/app_ours.map",
            "-T", str(norom), "-T", "sections_ours.ld",
            str(self.ldir / "libnet80211.a"), str(self.ldir / "libpp.a"), "esp-idf/main/libmain.a",
            str(self.ldir / "libcore.a"),
            "-u", "wifi_assert", "-u", "extra_sym", "-o", "app_ours.elf"])
        for marker in ("PWNED", "PWNED2"):
            self.assertFalse((self.bdir / marker).exists())
            self.assertFalse((self.tmp / marker).exists())

    def test_malicious_symbol_never_reaches_the_link(self):
        with self.assertRaises(ValueError):
            relink_app.relink_argv(self.bdir, self.ldir, "x.ld", "app", "app_ours", ["s; touch PWNED"])
        self.assertFalse((self.bdir / "argv.json").exists())


if __name__ == "__main__":
    unittest.main()
