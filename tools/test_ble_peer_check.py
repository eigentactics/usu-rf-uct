# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ble_peer_check.py: the C3 central peer stands in for the host adapter (a bench host's adapter can hear almost
nothing). Result parsing, argument checks, and ble-board-pair.py's --peer-port wiring."""
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ble_peer_check", HERE / "ble_peer_check.py")
peer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(peer)


class PeerCheckTest(unittest.TestCase):
    def test_pass(self):
        lines = ["PEER STEP connected", "PEER STEP found", "PEER STEP read", "PEER STEP write", "PEER STEP verify",
                 "PEER STEP disconnected", "PEER RESULT pass token=c3p:0123abcd written=aa echoed=aa"]
        passed, steps, fields = peer.parse_result(lines)
        self.assertTrue(passed)
        self.assertEqual(steps[-1], "disconnected")
        self.assertEqual(fields["token"], "c3p:0123abcd")

    def test_fail_and_missing(self):
        passed, steps, fields = peer.parse_result(["PEER STEP connected", "PEER RESULT fail step=token rc=0 token=x"])
        self.assertFalse(passed)
        self.assertEqual(fields["step"], "token")
        self.assertIsNone(peer.parse_result(["PEER STEP connected"])[0])

    def test_bad_arguments_are_refused(self):
        for extra in (["--addr", "nope", "--token", "c3p:0123abcd"], ["--addr", "02:00:00:00:00:01", "--token", "x"]):
            run = subprocess.run([sys.executable, "-B", str(HERE / "ble_peer_check.py"), "--port", "/nonexistent",
                                  "--name", "n", *extra], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2, run.stderr)

    def test_pair_runner_uses_the_peer_when_given(self):
        source = (HERE / "ble-board-pair.py").read_text()
        self.assertIn('"--peer-port"', source)
        self.assertIn('ANALYSIS / "ble_peer_check.py"', source)

    def test_rich_arguments(self):
        base = [sys.executable, "-B", str(HERE / "ble_peer_check.py"), "--port", "/nonexistent", "--name", "n",
                "--addr", "02:00:00:00:00:01", "--token", "c3p:0123abcd"]
        for extra in (["--rich", "501"], ["--smp"], ["--rich", "-1"]):
            run = subprocess.run(base + extra, capture_output=True, text=True)
            self.assertEqual(run.returncode, 2, (extra, run.stderr))
        source = (HERE / "ble-board-pair.py").read_text()
        self.assertIn('"--peer-rich"', source)
        self.assertIn('command += ["--rich", str(self.args.peer_rich)', source)

    def test_pair_runner_lingers_for_a_coverage_dump(self):
        source = (HERE / "ble-board-pair.py").read_text()
        self.assertIn('"--linger"', source)
        self.assertIn('extra.startswith(b"COVER done")', source)



def hci_comparison():
    """ble-board-pair.py's hci_comparison, compiled alone (the script imports serial at load)."""
    import ast
    source = (HERE / "ble-board-pair.py").read_text()
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "hci_comparison")
    namespace = {}
    exec(compile(ast.Module([node], []), "ble-board-pair.py", "exec"), namespace)
    return namespace["hci_comparison"]


class HciComparisonTest(unittest.TestCase):
    def scenarios(self, **lines):
        return {name: {"markers": {"hci": got}} for name, got in lines.items()}

    def test_no_sweep_is_not_compared(self):
        self.assertIsNone(hci_comparison()(self.scenarios(retail=[], removed=[])))

    def test_identical_lines_match(self):
        same = ["le_rd_supp_states rc=0x0", "le_encrypt rc=0x0"]
        result = hci_comparison()(self.scenarios(retail=same, removed=list(same)))
        self.assertEqual((result["hci_lines"], result["hci_lines_match"]), (2, True))

    def test_a_differing_line_is_reported(self):
        result = hci_comparison()(self.scenarios(retail=["a rc=0x0", "b rc=0x0"], removed=["a rc=0x0", "b rc=0x20c"]))
        self.assertFalse(result["hci_lines_match"])
        self.assertEqual(result["hci_differences"][0]["index"], 1)
        self.assertEqual(result["hci_differences"][0]["got"], "b rc=0x20c")

    def test_a_missing_sweep_is_a_difference(self):
        result = hci_comparison()(self.scenarios(retail=["a rc=0x0"], removed=[]))
        self.assertFalse(result["hci_lines_match"])
        self.assertIsNone(result["hci_differences"][0]["got"])


if __name__ == "__main__":
    unittest.main()
