# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""integration.cmake's source-selection loops keep dotted stems whole (NAME_WLE, not NAME_WE).

NAME_WE strips everything after the first dot: esp_mesh_clear_parent.constprop.0.isra.0.c became
esp_mesh_clear_parent and took that body's coverage selection (a naked body got instrumented and hung
the mesh task). coverage_sources.py prints Path.stem, which removes only the last suffix."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CMAKE = ROOT / "tools/leaf-campaign/integration.cmake"


class IntegrationStemTest(unittest.TestCase):
    def test_selection_loops_use_name_wle(self):
        text = CMAKE.read_text()
        for marker in ("radio_opt_excluded)", "coverage_stems)"):
            loop = text[text.index("foreach(source IN LISTS main_sources)", text.index(marker) - 2000):]
            loop = loop[:loop.index("endforeach()")]
            self.assertIn('get_filename_component(stem "${source}" NAME_WLE)', loop, marker)
            self.assertNotIn("NAME_WE)", loop, marker)

    def test_name_wle_keeps_a_dotted_stem(self):
        cmake = shutil.which("cmake")
        if not cmake:
            self.skipTest("cmake not installed")
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp, "stem.cmake")
            script.write_text('get_filename_component(a "/x/esp_mesh_clear_parent.constprop.0.isra.0.c" NAME_WLE)\n'
                              'get_filename_component(b "/x/esp_mesh_clear_parent.constprop.0.isra.0.c" NAME_WE)\n'
                              'message("${a}|${b}")\n')
            out = subprocess.run([cmake, "-P", str(script)], capture_output=True, text=True).stderr.strip()
        self.assertEqual(out, "esp_mesh_clear_parent.constprop.0.isra.0|esp_mesh_clear_parent")
        self.assertEqual(Path("esp_mesh_clear_parent.constprop.0.isra.0.c").stem, out.split("|")[0])


if __name__ == "__main__":
    unittest.main()
