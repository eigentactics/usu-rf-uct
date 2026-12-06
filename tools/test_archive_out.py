# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""archive-out: the milestone table matches the pinned archives; the default out-list and its escape hatch."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import io
import os
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
archives = runpy.run_path(str(ROOT / "tools/archive-out/archives.py"), run_name="test_archive_out")


class ArchiveTable(unittest.TestCase):
    def test_keys_equal_pinned_archives(self):
        self.assertEqual(sorted(archives["load"]()), sorted(archives["pinned_keys"]()))
        self.assertEqual(len(archives["pinned_keys"]()), 17)

    def test_rows(self):
        for name, row in archives["load"]().items():
            self.assertIn(row["status"], archives["STATUSES"], name)
            if row["status"] != "pending":
                self.assertRegex(row.get("since", ""), r"^\d{4}-\d\d-\d\d$", name)
            if row["status"] == "out":
                for field in ("images", "evidence", "method", "built_from"):
                    self.assertIn(field, row, name)
                self.assertIn(row["method"], ("identity", "board"), name)
                self.assertTrue((ROOT / row["evidence"]).is_dir(), f"{name}: {row['evidence']} missing")

    def test_out_archives_have_a_link_target(self):
        cmake = (ROOT / "tools/archive-out/archive_out.cmake").read_text()
        for name, row in archives["load"]().items():
            if row["status"] == "out":
                self.assertIn(f"    {name}=", cmake, name)


class IdentityExemptions(unittest.TestCase):
    """identity-exemptions.json: per pinned archive, exact names, each with a written reason (#839)."""
    def test_well_formed(self):
        import json
        table = json.loads((ROOT / "tools/archive-out/identity-exemptions.json").read_text())
        pinned = archives["pinned_keys"]()
        for archive, names in table.items():
            if archive.startswith("_"):
                continue
            self.assertIn(archive, pinned)
            for name, entry in names.items():
                self.assertRegex(name, r"^[A-Za-z_][A-Za-z0-9_.$]*$", f"{archive}: {name}")
                self.assertIn(entry["class"], ("a", "b"), f"{archive}: {name}")
                self.assertGreater(len(entry["reason"]), 40, f"{archive}: {name} needs a written reason")

    def test_btdm_class_b_is_derived_from_the_retail_handler_tables(self):
        """Ruling #863: class b of libbtdm_app.a must equal the symbols that the six members the
        removed BLE-IRAM link pulls reference from their non-code sections (the llc/llm message
        handler tables), that a ROM linker script assigns, and that have a whole C replacement."""
        import glob, json, re, shutil, subprocess, tempfile
        tool = os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-")
        idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
        archive = idf / "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"
        if not shutil.which(tool + "readelf") or not archive.is_file():
            self.skipTest("needs the IDF toolchain on PATH and the pinned libbtdm_app.a")
        rom = set()
        for script in glob.glob(str(idf / "components/esp_rom/esp32c3/ld/*.ld")):
            for line in Path(script).read_text().splitlines():
                if m := re.match(r"\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*(0x[0-9a-fA-F]+|0)\s*\)?\s*;", line):
                    rom.add(m[1])
        referenced = set()
        for member in ("llc_task.o", "lld_cca.o", "lld_init.o", "llm_task.o", "misc.o", "sdk_config_hl.o"):
            data = subprocess.check_output([tool + "ar", "p", str(archive), member])
            with tempfile.NamedTemporaryFile(suffix=".o") as obj:
                obj.write(data)
                obj.flush()
                section = None
                for line in subprocess.check_output([tool + "readelf", "-r", "-W", obj.name], text=True).splitlines():
                    if m := re.match(r"Relocation section '\.rela(\S+)'", line):
                        section = m[1]
                        continue
                    parts = line.split()
                    if (section and not section.startswith((".text", ".iram", ".debug", ".eh_frame"))
                            and len(parts) >= 5 and re.fullmatch(r"[0-9a-f]{8}", parts[0])):
                        referenced.add(parts[4])
        entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
        # bodies with a graded C replacement: "whole" (board reach shown) or "candidate" (reach not
        # shown, ledger-reach-01); both link our C in place of the retail body
        with_c = {k for k, e in entries.items() if "::" not in k and e.get("archive", "").endswith("libbtdm_app.a")
                  and e.get("coverage") in ("whole", "candidate")}
        table = json.loads((ROOT / "tools/archive-out/identity-exemptions.json").read_text())["libbtdm_app.a"]
        class_b = {name for name, entry in table.items() if entry["class"] == "b"}
        self.assertEqual(class_b, referenced & rom & with_c)
        self.assertEqual(len(class_b), 40)


class OutList(unittest.TestCase):
    TABLE = {"libcoexist.a": {"status": "out"}, "libcore.a": {"status": "pending"},
             "libbtbb.a": {"status": "out"}}

    def out_list(self, extra="", back=""):
        warn = io.StringIO()
        return archives["out_list"](self.TABLE, extra, back, warn=warn), warn.getvalue()

    def test_default_is_every_out_archive(self):
        self.assertEqual(self.out_list(), (["libcoexist.a", "libbtbb.a"], ""))

    def test_extra_archives_are_added_once(self):
        self.assertEqual(self.out_list("libcore.a;libcoexist.a")[0], ["libcoexist.a", "libbtbb.a", "libcore.a"])

    def test_back_in_removes_and_warns(self):
        result, warning = self.out_list(back="libcoexist.a")
        self.assertEqual(result, ["libbtbb.a"])
        self.assertIn("WARNING: C3_ARCHIVE_IN=libcoexist.a", warning)
        self.assertIn("verify_tip refuses it", warning)

    def test_cli_reads_the_environment(self):
        env = dict(os.environ, C3_ARCHIVE_OUT="libcore.a", C3_ARCHIVE_IN="")
        out = subprocess.run([sys.executable, "-B", str(ROOT / "tools/archive-out/archives.py"), "out-list"],
                             env=env, capture_output=True, text=True, check=True).stdout.strip().split(";")
        self.assertIn("libcore.a", out)
        for name, row in archives["load"]().items():
            if row["status"] == "out":
                self.assertIn(name, out)


class BoardqLabel(unittest.TestCase):
    """The default out-list gets no workload label; an extra archive or the escape hatch does."""
    def label(self, **settings):
        env = {k: v for k, v in os.environ.items() if not k.startswith("C3_")}
        env.update(C3_BOARDQ="$RIG_HOST", C3_BOARDQ_DRY_RUN="ON", C3_RIG="k1a", **settings)
        run = subprocess.run(["bash", str(ROOT / "tools/check-wifi-workloads.sh")], env=env,
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        line = next(l for l in run.stdout.splitlines() if l.startswith("dry run: "))
        argv = line.split()
        return argv[argv.index("--workload") + 1], run.stderr

    def test_default_has_no_label(self):
        self.assertEqual(self.label()[0], "open")

    def test_extra_archive_is_labelled(self):
        self.assertEqual(self.label(C3_ARCHIVE_OUT="libcore.a")[0], "open+out")

    def test_escape_hatch_is_labelled_and_warns(self):
        workload, stderr = self.label(C3_ARCHIVE_IN="libcoexist.a")
        self.assertEqual(workload, "open+in")
        self.assertIn("WARNING: C3_ARCHIVE_IN=libcoexist.a", stderr)




_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
