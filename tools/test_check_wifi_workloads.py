# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""check-wifi-workloads.sh queues a boardq job for every combination of optional workloads.

The boardq branch used to build the workload label with `x=$([[ ... ]] && echo ...)`; a false
last test made the assignment fail and `set -e` exited before the job was queued, unless both
C3_EXTRA_WORKLOADS and C3_API_LINK_SMOKE were ON. C3_BOARDQ_DRY_RUN=ON prints the submit
arguments without building or contacting a host.
"""
import itertools
import os
import shlex
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools/check-wifi-workloads.sh"


def dry_run(**settings):
    env = {k: v for k, v in os.environ.items() if not k.startswith("C3_")}
    env.update(C3_BOARDQ="$RIG_HOST", C3_BOARDQ_DRY_RUN="ON", C3_RIG="k1a", **settings)
    run = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=60)
    return run


class BoardqDryRunTest(unittest.TestCase):
    def test_capture_audit_uses_the_declared_extra_flag(self):
        script = SCRIPT.read_text()
        self.assertIn("[[ $extra == ON ]] && echo --observation-caller sta_extra_workloads", script)
        self.assertNotIn("$extra_workloads", script)

    def test_rust_observations_bind_only_rust_images(self):
        script = SCRIPT.read_text()
        line = "$([[ -n $rust_helpers ]] && echo --retain-observations evidence/c3-rust-03/link-audit.json)"
        self.assertIn(line, script)
        self.assertEqual(script.count("--retain-observations"), 1)
        for helpers, want in (("", ""), ("foo;bar", "--retain-observations evidence/c3-rust-03/link-audit.json")):
            run = subprocess.run(["bash", "-c", f'set -euo pipefail; rust_helpers="{helpers}"; echo "[{line}]"'],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stdout.strip(), f"[{want}]")

    def test_espnow_lmk_caller_is_trusted_only_with_a_peer(self):
        script = SCRIPT.read_text()
        self.assertIn("$([[ -n $peer_sta || $espnow_sweep == ON ]] && echo --source-caller mt_set_lmk_impl)", script)

    def test_uart_console_kconfig_flips_the_choice(self):
        script = SCRIPT.read_text()
        start = script.index("set_kconfig() {")
        function = script[start:script.index("\n}\n", start) + 3]
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp, "sdkconfig")
            config.write_text("CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y\nCONFIG_ESP_CONSOLE_SECONDARY_NONE=y\nCONFIG_X=1\n")
            run = subprocess.run(["bash", "-c", f"set -euo pipefail; ftm=OFF light_sleep=OFF uart_console=ON\n{function}\nset_kconfig {tmp}"],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            lines = config.read_text().splitlines()
        self.assertIn("CONFIG_ESP_CONSOLE_UART_DEFAULT=y", lines)
        self.assertIn("CONFIG_ESP_CONSOLE_SECONDARY_USB_SERIAL_JTAG=y", lines)
        self.assertIn("# CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG is not set", lines)
        self.assertIn("# CONFIG_ESP_CONSOLE_SECONDARY_NONE is not set", lines)
        self.assertNotIn("CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y", lines)
        self.assertIn("CONFIG_X=1", lines)

    def test_every_combination_queues(self):
        flags = ["C3_SOFTAP_CLIENT", "C3_EXTRA_WORKLOADS", "C3_COVERAGE", "C3_API_LINK_SMOKE"]
        labels = ["+softap", "+extra", "+coverage", "+api"]
        for psk in ("", "secret"):
            for values in itertools.product(("OFF", "ON"), repeat=4):
                settings = dict(zip(flags, values), C3_AP_PSK=psk, C3_ROUNDS="2")
                with self.subTest(**settings):
                    run = dry_run(**settings)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    line = [l for l in run.stdout.splitlines() if l.startswith("dry run: ")]
                    self.assertEqual(len(line), 1, run.stdout)
                    argv = shlex.split(line[0][len("dry run: "):])
                    self.assertEqual(argv[:6], ["python3", "-B", "tools/boardq.py", "--host", "$RIG_HOST", "submit"])
                    security = "wpa2-ccmp" if psk else "open"
                    want = security + "".join(l for l, v in zip(labels, values) if v == "ON")
                    self.assertEqual(argv[argv.index("--workload") + 1], want)
                    self.assertEqual(argv[argv.index("--security") + 1], security)
                    self.assertEqual(argv[argv.index("--rig") + 1], "k1a")
                    self.assertEqual(argv[argv.index("--rounds") + 1], "2")
                    self.assertEqual("--softap-client" in argv, values[0] == "ON")
                    self.assertTrue(argv[argv.index("--retail") + 1].endswith("cumulative-check/retail/c3_diagnostic.bin"))

    def test_the_old_pattern_fails_under_set_e(self):
        # The negative control: the construct the script used to have exits 1 before queuing.
        old = 'set -euo pipefail; extra=OFF; w=open$([[ $extra == ON ]] && echo +extra); echo queued'
        run = subprocess.run(["bash", "-c", old], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertNotIn("queued", run.stdout)


if __name__ == "__main__":
    unittest.main()
