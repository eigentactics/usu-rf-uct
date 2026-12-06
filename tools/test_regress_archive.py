# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""regress.py --archive must never select nothing and still exit 0."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regress  # noqa: E402

KNOWN = {
    "libnet80211.a",
    "libbtdm_app.a",
    "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a",
    "components/esp_phy/lib/esp32c3/librftest.a",
    "libble_mesh.a",
    "log_compressed/libble_mesh.a",
}


class ResolveArchive(unittest.TestCase):
    def test_exact_spelling_wins(self):
        self.assertEqual(regress.resolve_archive("libbtdm_app.a", KNOWN), "libbtdm_app.a")
        self.assertEqual(regress.resolve_archive("log_compressed/libble_mesh.a", KNOWN),
                         "log_compressed/libble_mesh.a")

    def test_unique_basename_resolves_to_full_spelling(self):
        # The librftest footgun: the bare name used to grade 0 bodies and exit 0.
        self.assertEqual(regress.resolve_archive("librftest.a", KNOWN),
                         "components/esp_phy/lib/esp32c3/librftest.a")

    def test_unknown_archive_exits(self):
        with self.assertRaises(SystemExit) as cm:
            regress.resolve_archive("libnope.a", KNOWN)
        self.assertIn("matches no ledger archive", str(cm.exception.code))

    def test_ambiguous_basename_exits(self):
        known = {"a/libx.a", "b/libx.a"}
        with self.assertRaises(SystemExit) as cm:
            regress.resolve_archive("libx.a", known)
        self.assertIn("ambiguous", str(cm.exception.code))


class SelectArchive(unittest.TestCase):
    def test_every_spelling_of_one_archive_is_selected(self):
        entries = {"a": {"archive": "libbtdm_app.a", "archive_sha256": "s1"},
                   "b": {"archive": "components/x/libbtdm_app.a", "archive_sha256": "s1"},
                   "c": {"archive": "libble_mesh.a", "archive_sha256": "m1"},
                   "d": {"archive": "log_compressed/libble_mesh.a", "archive_sha256": "m2"},
                   "e": {"source": "x.c"}}
        arch_of = {k: v.get("archive", "libnet80211.a") for k, v in entries.items()}
        self.assertEqual(set(regress.select_archive(entries, arch_of, "libbtdm_app.a", "n")), {"a", "b"})
        # Different archives that share a basename stay apart.
        self.assertEqual(set(regress.select_archive(entries, arch_of, "libble_mesh.a", "n")), {"c"})
        self.assertEqual(set(regress.select_archive(entries, arch_of, "libnet80211.a", "n")), {"e"})

    def test_real_ledger_libbtdm_app_selects_both_spellings(self):
        import json
        ledger = json.loads(regress.LEDGER.read_text())
        entries = ledger["entries"]
        arch_of = {k: v.get("archive") or "libnet80211.a" for k, v in entries.items()}
        chosen = regress.select_archive(entries, arch_of, "libbtdm_app.a", ledger["archive"]["sha256"])
        spellings = {arch_of[k] for k in chosen}
        self.assertEqual(len(spellings), 2, spellings)


class EmptySelection(unittest.TestCase):
    def test_pattern_selecting_nothing_fails(self):
        script = Path(__file__).resolve().parent / "regress.py"
        proc = subprocess.run([sys.executable, "-B", str(script), "no-such-ledger-key-*"],
                              capture_output=True, text=True, timeout=120)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("no ledger entries selected", proc.stderr)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
