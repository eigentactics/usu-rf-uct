# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""The C3 Rust receipt binding detects a source edit to one port."""

import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECKER_PATH = ROOT / "targets/esp32c3/rust/check-current-objects.py"
spec = importlib.util.spec_from_file_location("c3_rust_current_objects", CHECKER_PATH)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def pinned_toolchain_missing():
    """Why the receipt rebuild cannot run, without asking rustup to download anything."""
    toolchain = (ROOT / "targets/esp32c3/rust/rust-toolchain.toml").read_text()
    channel_match = re.search(r'^channel = "([^"]+)"$', toolchain, re.MULTILINE)
    target_match = re.search(r'^targets = \["([^"]+)"\]$', toolchain, re.MULTILINE)
    if not channel_match or not target_match:
        return "cannot read channel and target from rust-toolchain.toml"
    if not shutil.which("rustup"):
        return "rustup is not installed"
    channel, target = channel_match.group(1), target_match.group(1)
    probe = subprocess.run(
        ["rustup", "run", channel, "rustc", "--print", "target-libdir", "--target", target],
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if probe.returncode:
        return f"Rust {channel} with target {target} is not installed"
    return None


class CurrentObjectBindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = pinned_toolchain_missing()
        if missing:
            raise unittest.SkipTest(
                "tier 2 rebuilds the current C3 Rust objects; " + missing
            )

    def test_editing_one_port_breaks_its_published_object_hash(self):
        port = "scan_get_apnum"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            rust = root / "targets/esp32c3/rust"
            rust.mkdir(parents=True)
            source_rust = ROOT / "targets/esp32c3/rust"
            for relative in ("build-object.py", "Cargo.toml", "Cargo.lock",
                             "rust-toolchain.toml", "src/lib.rs"):
                destination = rust / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source_rust / relative, destination)

            output = root / "baseline.o"
            manifest = root / "baseline.json"
            checker.subprocess.run(
                [checker.sys.executable, str(rust / "build-object.py"), port,
                 "--output", str(output), "--manifest", str(manifest)],
                cwd=rust, check=True, stdout=checker.subprocess.DEVNULL,
                stderr=checker.subprocess.DEVNULL,
            )
            object_hash = checker.sha256(output)
            ledger = root / "ledger/esp32c3-rust.json"
            receipts = root / "ledger/receipts/esp32c3-rust"
            receipts.mkdir(parents=True)
            ledger.parent.mkdir(parents=True, exist_ok=True)
            ledger.write_text(json.dumps({"entries": {port: {"object_sha256": object_hash}}}))
            (receipts / f"{port}.json").write_text(json.dumps(
                {"build": {"object_sha256": object_hash}}))

            self.assertEqual(checker.check(rust, ledger, receipts, [port]), [])
            source = rust / "src/lib.rs"
            text = source.read_text()
            old = """pub unsafe extern "C" fn scan_get_apnum() -> u16 {
    trace_entry!(scan_get_apnum);
    unsafe { ptr::read_volatile(&raw const scannum) }
}"""
            self.assertIn(old, text)
            changed = old.replace(
                "unsafe { ptr::read_volatile(&raw const scannum) }",
                "(unsafe { ptr::read_volatile(&raw const scannum) }).wrapping_add(1)",
            )
            source.write_text(text.replace(old, changed, 1))

            problems = checker.check(rust, ledger, receipts, [port])
            self.assertEqual(len(problems), 1)
            self.assertIn("current source builds", problems[0])


if __name__ == "__main__":
    unittest.main()
