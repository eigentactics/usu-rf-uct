# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import runpy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tool = runpy.run_path(str(ROOT / "tools/rom-override/rom_override.py"), run_name="test_rom_override")
IDF_LD = Path(os.environ.get("IDF_PATH", "/nonexistent")) / "components/esp_rom/esp32c3/ld"
ROM_ELF = next(iter(sorted(Path.home().glob(".espressif/tools/esp-rom-elfs/*/esp32c3_rev3_rom.elf"))[-1:]), None)


def triage04_rows():
    data = json.loads((ROOT / "evidence/rom-equiv-triage-04/pairs-read.json").read_text())
    return {row["symbol"]: row for row in data["pairs"]}


class RomOverrideTest(unittest.TestCase):
    @unittest.skipUnless(IDF_LD.is_dir(), "needs ESP-IDF (IDF_PATH)")
    def test_bodies_are_current(self):
        self.assertEqual(tool["main"](["bodies", "--check"]), 0)

    def test_bodies_cover_the_wifi_hot_path(self):
        rows = {r["symbol"]: r for r in tool["load_bodies"]()}
        self.assertEqual(rows["ppTask"]["rom_address"], "0x40001720")
        self.assertEqual(rows["lmacRxDone"]["table_init"], ["pp_wdev_funcs"])
        self.assertEqual(rows["ieee80211_gettid"]["rom_script"], "esp32c3.rom.eco3.ld")
        self.assertFalse(any(r["archive"].startswith("libbtdm") for r in rows.values()))

    def test_ledger_marks_every_body_a_normal_link_never_runs(self):
        import json
        ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())
        self.assertEqual(tool["sync_ledger"](ledger), [], "rerun rom_override.py ledger --apply")
        self.assertEqual(tool["board_claims"](ledger), [])
        bound = tool["bound_keys"]()
        self.assertEqual(bound["ppTask"], "rom")
        self.assertEqual(bound["r_co_list_push_back"], "rom")
        self.assertEqual(bound["r_ble_sw_cca_check_isr"], "stub")  # bt_funcs.ld and ble_cca.ld: 0 wins
        self.assertEqual(bound["btdm_flash::r_cca_init"], "stub")
        self.assertNotIn("btdm_flash::r_co_list_push_back", bound)  # the flash controller runs its C
        # 752 + 230 that joined when their ledger entries gained a source
        # (fixtures/ledger-truth-01; now accounted by rom-equiv-triage-03).
        self.assertEqual(sum(v == "rom" for v in bound.values()), 982)
        reached = tool["reached_keys"]()
        self.assertEqual(reached["ppTask"], "evidence/rom-override-01/reached.json")
        self.assertEqual(reached["ieee80211_set_tx_pti"],
                         "evidence/romov-board-01/reached-p6-restarts.json")
        self.assertEqual(reached["ieee80211_is_tx_allowed"],
                         "evidence/romov-board-01/reached-k6b-modem-ba-c.json")
        self.assertEqual(reached["coex_hw_timer_enable"],
                         "evidence/romov-coex-02/reached-p6-coex-rom.json")
        coverage = {key: path for key, path in reached.items() if path == tool["COVERAGE_REACHED"]}
        self.assertEqual(len(coverage), 201)
        reached_notes = tool["reached_note_keys"]()
        for key in coverage:
            self.assertRegex(reached_notes[key], r"coverage-instrumented ROM-override image "
                                                   r"\(shard [^;)]+; C3_ROM_OVERRIDE; board_reached\)\.$")
        self.assertNotIn("ppTxPkt", reached)
        historical = tool["historical_reached_keys"]()
        self.assertEqual(len(historical), 12)
        for key, note in historical.items():
            self.assertNotIn(key, reached)
            self.assertIn(note, ledger["entries"][key]["notes"])

    def test_board_claims_are_rewritten(self):
        entry = {"runs_from": "rom", "notes": "Wave 55 (libbtdm_app.a Part 2): RV32 differential pass + "
                 "paired C3 board pass (capture-WlrjuqR1)",
                 "contract": "RV32-verified and board-verified replacement for f in libpp.a(pp.o) (Wave 41)."}
        ledger = {"entries": {"f": entry}}
        self.assertEqual(tool["board_claims"](ledger), ["f"])
        fixed = tool["fix_text"](entry, tool["WHERE"]["rom"])
        self.assertEqual(fixed["notes"], "Wave 55 (libbtdm_app.a Part 2): RV32 differential pass; the paired "
                         "C3 board run (capture-WlrjuqR1) ran the mask-ROM copy, not this C")
        self.assertEqual(fixed["contract"], "RV32-verified replacement for f in libpp.a(pp.o) (Wave 41); "
                         "the board run ran the mask-ROM copy, not this C.")
        self.assertEqual(tool["board_claims"]({"entries": {"f": fixed}}), [])
        self.assertEqual(tool["board_claims"]({"entries": {"f": dict(entry, board_reached="x")}}), [])

    def test_board_claims_of_newly_bound_bodies_are_rewritten(self):
        """The two phrasings of the 236 bodies that joined on 2026-12-01 (fixtures/ledger-truth-01)."""
        entry = {"runs_from": "rom",
                 "notes": "Wave 54 GPT-6.2 Sol reconstruction of libbtdm_app.a Part 1 (10 BLE 5.0 controller "
                          "members retired); RV32 differential oracle + paired ESP32-C3 board verified "
                          "(capture-d6Bq9FO5).",
                 "contract": "Wave 45: retired whole coexist_api.o(coex_bt_release) from libcoexist.a; RV32 "
                             "differential oracle + paired ESP32-C3 board verified."}
        self.assertEqual(tool["board_claims"]({"entries": {"f": entry}}), ["f"])
        fixed = tool["fix_text"](entry, tool["WHERE"]["rom"])
        self.assertTrue(fixed["notes"].endswith("RV32 differential oracle verified; the paired ESP32-C3 board "
                                                "run (capture-d6Bq9FO5) ran the mask-ROM copy, not this C."))
        self.assertTrue(fixed["contract"].endswith("RV32 differential oracle verified; the paired ESP32-C3 "
                                                   "board run ran the mask-ROM copy, not this C."))
        self.assertEqual(tool["board_claims"]({"entries": {"f": fixed}}), [])

    def test_filtered_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            ld, out = Path(tmp, "ld"), Path(tmp, "out")
            ld.mkdir()
            (ld / "esp32c3.rom.ld").write_text("ppTask = 0x40001720;\nlmacRxDone = 0x40001624;\nother = 0x1;\n")
            (ld / "esp32c3.rom.eco3.ld").write_text("/*lmacTxDone = 0x4000162c;*/\nieee80211_gettid = 0x40001b34;\n")
            rows = [{"symbol": "ppTask", "table_init": ["pp_wdev_funcs"]}, {"symbol": "lmacRxDone", "table_init": []},
                    {"symbol": "ieee80211_gettid", "table_init": ["net80211_funcs"]}]
            chosen = tool["select"](rows, exclude=["lmacRxDone"])
            self.assertEqual(chosen, ["ppTask", "ieee80211_gettid"])
            tool["write_ld"](out, chosen, ld, "rom", rows)
            rom = (out / "esp32c3.rom.c3override.ld").read_text()
            self.assertNotRegex(rom, r"(?m)^ppTask =")
            self.assertRegex(rom, r"(?m)^lmacRxDone = 0x40001624;")
            self.assertRegex(rom, r"(?m)^other = 0x1;")
            self.assertNotRegex((out / "esp32c3.rom.eco3.c3override.ld").read_text(), r"(?m)^ieee80211_gettid =")
            self.assertEqual((out / "esp32c3.rom.c3slots.ld").read_text().splitlines()[1:],
                             ["c3_rom_ppTask = 0x40001720;", "c3_rom_ieee80211_gettid = 0x40001b34;"])
            self.assertIn("#define ppTask c3_rom_ppTask", (out / "rom_slots.h").read_text())
            tool["write_ld"](out, chosen, ld, "c", rows)
            self.assertNotIn("#define", (out / "rom_slots.h").read_text())
            with self.assertRaises(SystemExit):
                tool["select"](rows, only=["not_rom"])

    def test_bt_bodies_are_the_controller_bt_funcs_set(self):
        rows = tool["load_bodies"](bt=True)
        bt = [r for r in rows if r["archive"] == "libbtdm_app.a"]
        self.assertEqual(len(rows) - len(bt), len(tool["load_bodies"]()))
        self.assertEqual({r["rom_script"] for r in bt},
                         {"esp32c3.rom.bt_funcs.ld", "esp32c3.rom.eco3_bt_funcs.ld"})
        self.assertIn("r_sdk_config_get_opts", {r["symbol"] for r in bt})
        self.assertFalse(any(r["table_init"] for r in bt))

    def test_filtered_bt_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            ld, out = Path(tmp, "ld"), Path(tmp, "out")
            ld.mkdir()
            (ld / "esp32c3.rom.ld").write_text("ppTask = 0x40001720;\n")
            (ld / "esp32c3.rom.eco3.ld").write_text("\n")
            (ld / "esp32c3.rom.bt_funcs.ld").write_text("r_a = 0x40000b00;\nr_b = 0x40000b04;\n")
            (ld / "esp32c3.rom.eco3_bt_funcs.ld").write_text("r_c = 0x40001b38;\n")
            rows = [{"symbol": "ppTask", "table_init": []}, {"symbol": "r_a", "table_init": []},
                    {"symbol": "r_b", "table_init": []}, {"symbol": "r_c", "table_init": []}]
            chosen = tool["select"](rows, exclude=["r_b"])
            tool["write_ld"](out, chosen, ld, "rom", rows, bt=True)
            text = (out / "esp32c3.rom.bt_funcs.c3override.ld").read_text()
            self.assertNotRegex(text, r"(?m)^r_a =")
            self.assertRegex(text, r"(?m)^r_b = 0x40000b04;")
            self.assertNotRegex((out / "esp32c3.rom.eco3_bt_funcs.c3override.ld").read_text(), r"(?m)^r_c =")
            self.assertEqual((out / "esp32c3.rom.c3slots.ld").read_text().splitlines()[1:], [])
            tool["write_ld"](Path(tmp, "wifi"), ["ppTask"], ld, "rom", rows[:1])
            self.assertFalse(Path(tmp, "wifi", "esp32c3.rom.bt_funcs.c3override.ld").exists())

    def test_rom_equiv_triage03_is_complete(self):
        """All 236 additions are selectable, a documented hazard, or explicitly pending."""
        hazards = {
            "r_lld_cca_bb_sync_found_handle", "r_lld_cca_con_evt_end_handle",
            "r_lld_cca_sw_alloc", "r_lld_cca_sw_free", "r_lld_cca_sw_init",
            "r_lld_adv_frm_isr", "r_lld_init_start",
        }
        self.assertEqual(len(tool["TRIAGE_03_ALL"]), 236)
        triage04 = triage04_rows()
        # 2026-12-21 ruling R1 moved the 18 option-gated pending pairs to ROM_ONLY.
        t04_rom_only = ({n for n, r in triage04.items() if r["disposition"] == "ROM_ONLY"}
                        | set(tool["RULED_1221_ROM_ONLY"]))
        self.assertEqual(len(tool["PENDING_EQUIV"]), 127 - len(tool["TRIAGE_04_EQUAL"]) - len(t04_rom_only))
        self.assertEqual(len(tool["PENDING_DEPENDENCY"]), 4)
        self.assertEqual(tool["PENDING_HIGH_SLOT"], {
            "r_lld_per_adv_frm_isr", "r_lld_sync_frm_eof_isr"})
        self.assertEqual(len(tool["PENDING"]), len(tool["PENDING_EQUIV"]) + 6)
        self.assertLessEqual(set(tool["PENDING_EQUIV"]), set(tool["TRIAGE_03_ALL"]))
        self.assertLessEqual(set(tool["PENDING_DEPENDENCY"]), set(tool["TRIAGE_03_ALL"]))
        self.assertEqual(set(tool["PENDING_HIGH_SLOT"]) & set(tool["TRIAGE_03_ALL"]), set())
        self.assertEqual(set(tool["PENDING_EQUIV"]) & set(tool["PENDING_DEPENDENCY"]), set())
        self.assertEqual(set(tool["PENDING_EQUIV"]) & hazards, set())
        self.assertEqual(set(tool["TRIAGE_03_ALL"]) & set(tool["ROM_ONLY"]), hazards | t04_rom_only)
        rows = tool["load_bodies"](bt=True)
        chosen = set(tool["select"](rows))
        cleared = set(tool["TRIAGE_03_ALL"]) - hazards - t04_rom_only - set(tool["PENDING"])
        self.assertEqual(len(cleared), 98 + len(tool["TRIAGE_04_EQUAL"]))
        self.assertEqual(cleared, chosen & set(tool["TRIAGE_03_ALL"]))
        self.assertEqual(chosen & hazards, set())
        self.assertEqual(chosen & set(tool["PENDING"]), set())
        for name in hazards:
            with self.assertRaises(SystemExit):
                tool["select"](rows, only=[name])

    def test_rom_equiv_triage03_accounts_for_every_pair(self):
        pairs = json.loads((ROOT / "evidence/rom-equiv-01/pairs.json").read_text())["pairs"]
        found = {row["symbol"]: row for row in pairs if row["symbol"] in tool["TRIAGE_03_ALL"]}
        missing = set(tool["TRIAGE_03_ALL"]) - set(found)
        self.assertEqual(missing, {
            "r_lld_cca_bb_sync_found_handle", "r_lld_cca_con_evt_end_handle",
            "r_lld_cca_sw_alloc", "r_lld_cca_sw_free", "r_lld_cca_sw_init",
        })
        counts = {}
        for row in found.values():
            counts[row["class"]] = counts.get(row["class"], 0) + 1
        self.assertEqual(counts, {
            "identical": 29, "equivalent": 62, "similar": 73,
            "differs": 56, "no_rom_code": 11,
        })
        self.assertEqual({found[n]["class"] for n in ("r_lld_adv_frm_isr", "r_lld_init_start")},
                         {"differs"})
        hazards = {"r_lld_adv_frm_isr", "r_lld_init_start"}
        triage04 = triage04_rows()
        hazards |= {n for n, r in triage04.items() if r["disposition"] == "ROM_ONLY"}
        hazards |= set(tool["RULED_1221_ROM_ONLY"])
        expected_pending = ({name for name, row in found.items()
                             if row["class"] in {"similar", "differs"}} - hazards - set(tool["TRIAGE_04_EQUAL"]))
        self.assertEqual(set(tool["PENDING_EQUIV"]), expected_pending)
        self.assertEqual({name for name, row in found.items()
                          if name in tool["PENDING_DEPENDENCY"] and row["class"] == "identical"},
                         set(tool["PENDING_DEPENDENCY"]))
        for name, row in found.items():
            if row["class"] in {"similar", "differs"}:
                self.assertTrue(name in tool["PENDING_EQUIV"] or name in hazards
                                or name in tool["TRIAGE_04_EQUAL"], name)
            if row["class"] == "no_rom_code":
                source = (ROOT / f"targets/esp32c3/baseline/main/rate_helpers/{name}.c").read_text()
                self.assertRegex(source, r"return 0;\s*}", name)

    def test_rom_equiv_triage04_reads_every_pending_pair(self):
        """rom-equiv-triage-04: one per-pair row for each of the 129 pairs pending after triage-03
        and the high-slot audit; only rows read EQUAL (and not awaiting a second read) leave
        PENDING_EQUIV, and the dispositions match the sets."""
        rows = triage04_rows()
        self.assertEqual(len(rows), 129)
        for name, row in rows.items():
            self.assertIn(row["verdict"], {"EQUAL", "DIFFERS"}, name)
            self.assertTrue(row["difference"] and row["argument"], name)
            disposition = row["disposition"]
            if disposition == "selectable":
                self.assertEqual(row["verdict"], "EQUAL", name)
                self.assertIn(name, tool["TRIAGE_04_EQUAL"])
            elif disposition == "ROM_ONLY":
                self.assertEqual(row["verdict"], "DIFFERS", name)
                self.assertIn(name, tool["ROM_ONLY"])
            elif disposition == "second-read":
                self.assertEqual(row["verdict"], "EQUAL", name)
                self.assertIn(name, tool["PENDING_EQUIV"])
            else:
                self.assertEqual((row["verdict"], disposition), ("DIFFERS", "pending"), name)
                if name in tool["RULED_1221_ROM_ONLY"]:
                    self.assertIn(name, tool["ROM_ONLY"])
                else:
                    self.assertIn(name, tool["PENDING_EQUIV"] | tool["PENDING_HIGH_SLOT"])
        self.assertEqual(set(tool["TRIAGE_04_EQUAL"]),
                         {n for n, r in rows.items() if r["disposition"] == "selectable"})
        self.assertEqual(set(tool["TRIAGE_04_EQUAL"]) & tool["PENDING"], set())
        self.assertEqual(set(tool["PENDING_EQUIV"]) | set(tool["PENDING_HIGH_SLOT"]),
                         {n for n, r in rows.items() if r["disposition"] in {"pending", "second-read"}}
                         - set(tool["RULED_1221_ROM_ONLY"]))
        self.assertLessEqual(set(tool["RULED_1221_ROM_ONLY"]),
                             {n for n, r in rows.items() if r["disposition"] == "pending"})

    def test_revoked_bodies_are_never_selected(self):
        # evidence/c3-strength-audit-01: a revoked body's C diverges from retail; the mask ROM copy runs.
        rows = [{"symbol": "a"}, {"symbol": "b"}]
        self.assertEqual(tool["select"](rows, revoked_keys={"b"}), ["a"])
        with self.assertRaises(SystemExit):
            tool["select"](rows, only=["b"], revoked_keys={"b"})
        bt = tool["load_bodies"](bt=True)
        self.assertNotIn("r_hci_cmd_received", tool["select"](bt))

    def test_rom_only_bodies_are_never_selected(self):
        rows = tool["load_bodies"](bt=True)
        chosen = set(tool["select"](rows))
        held = {r["symbol"] for r in rows} & (set(tool["ROM_ONLY"]) | tool["PENDING"] | tool["revoked"]())
        self.assertEqual(len(chosen), len(rows) - len(held))
        for name in tool["ROM_ONLY"]:
            if name.startswith("r_lld_cca_") and name in tool["TRIAGE_03_ALL"]:
                # These five are absent from the ROM body list because ble_cca.ld binds them to 0.
                self.assertNotIn(name, {r["symbol"] for r in rows})
                continue
            self.assertIn(name, {r["symbol"] for r in rows})  # still a ROM-bound ledger body
            self.assertNotIn(name, chosen)
            self.assertNotIn(name, tool["select"](rows, exclude=["r_co_list_push_back"]))
        with self.assertRaises(SystemExit):
            tool["select"](rows, only=["btdm_controller_rom_data_init"])

    def test_phy_rom_version_stays_on_rom(self):
        """triage-02 hazard 1 (rom-chip726-01): phy_get_romfunc_addr takes the rev0 PHY path when
        chip726_phyrom_version_num returns 0, as the archive copy and our C do. ROM returns 2."""
        rows = tool["load_bodies"]()
        self.assertIn("chip726_phyrom_version_num", tool["ROM_ONLY"])
        self.assertNotIn("chip726_phyrom_version_num", tool["select"](rows))
        with self.assertRaises(SystemExit):
            tool["select"](rows, only=["chip726_phyrom_version_num"])
        source = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/chip726_phyrom_version_num.c").read_text()
        self.assertRegex(source, r"return 0;", "the C stays with the archive (retail's normal link)")

    @unittest.skipUnless(ROM_ELF and shutil.which("riscv32-esp-elf-objdump"), "needs esp-rom-elfs and the IDF toolchain")
    def test_phy_rom_version_rom_body_returns_two(self):
        out = subprocess.run(["riscv32-esp-elf-objdump", "-d", "--disassemble=chip726_phyrom_version_num",
                              str(ROM_ELF)], capture_output=True, text=True, check=True).stdout
        self.assertRegex(out, r"4003c820:\s+4509\s+li\s+a0,2\n4003c822:\s+8082\s+ret")

    TRIAGE02 = ("rx11NRate2AMPDULimit", "rssi_margin", "pm_enable_sleep_delay_timer",
                "pm_disable_sleep_delay_timer", "ppResortTxAMPDU")

    def test_triage02_hazards_stay_on_rom(self):
        """triage-02 hazards 2-5 (rom-hazards-02): each archive copy, and our C, differs from the ROM
        copy retail runs. No override build may link the C in ROM's place."""
        rows = tool["load_bodies"]()
        chosen = set(tool["select"](rows))
        for name in self.TRIAGE02:
            self.assertIn(name, tool["ROM_ONLY"])
            self.assertIn(name, {r["symbol"] for r in rows})
            self.assertNotIn(name, chosen)
            with self.assertRaises(SystemExit):
                tool["select"](rows, only=[name])

    def test_triage02_c_stays_with_the_archive(self):
        """The fix is ROM_ONLY, not a C change: our C keeps reconstructing the archive copy."""
        src = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
        limit = (src / "rx11NRate2AMPDULimit.c").read_text()
        self.assertRegex(limit, r"limits\[16\] = \{\s*6490,")
        self.assertIn("(uint8_t)(rate - 16)", limit)
        self.assertIn("rssi == 127", (src / "rssi_margin.c").read_text())
        self.assertIn("g_pm.sleep_delay_armed = 1;", (src / "pm_enable_sleep_delay_timer.c").read_text())
        self.assertIn("g_pm.sleep_delay_armed = 0;", (src / "pm_disable_sleep_delay_timer.c").read_text())
        self.assertRegex((src / "ppResortTxAMPDU.c").read_text(),
                         r"if \(!\(flags & LMAC_TXDESC_BAR\)\)\s*return 0;")

    @unittest.skipUnless(ROM_ELF and shutil.which("riscv32-esp-elf-objdump"), "needs esp-rom-elfs and the IDF toolchain")
    def test_triage02_rom_bodies_differ_from_the_archive(self):
        def body(name):
            out = subprocess.run(["riscv32-esp-elf-objdump", "-d", f"--disassemble={name}", str(ROM_ELF)],
                                 capture_output=True, text=True, check=True).stdout
            return out.split(f"<{name}>:", 1)[1]
        # rx11NRate2AMPDULimit: rate-17 into 15 halfwords; rate codes 16 and 24 give 0 (archive 6490).
        self.assertRegex(body("rx11NRate2AMPDULimit"), r"addi\s+a0,a0,-17\n.*\n.*li\s+a5,14\n")
        dump = subprocess.run(["riscv32-esp-elf-objdump", "-s", "--start-address=0x3ff1b72c",
                               "--stop-address=0x3ff1b74a", str(ROM_ELF)], capture_output=True, text=True,
                              check=True).stdout
        table = bytes.fromhex("".join(w for line in dump.splitlines() if line.startswith(" 3ff1b7")
                                      for w in line.split()[1:5]))
        limits = [int.from_bytes(table[i:i + 2], "little") for i in range(0, 30, 2)]
        rom = lambda rate: limits[(rate - 17) & 255] if (rate - 17) & 255 <= 14 else 0
        self.assertEqual([rom(r) for r in (16, 17, 23, 24, 25, 31)], [0, 9600, 65535, 0, 9600, 65535])
        # rssi_margin: no 127 sentinel in ROM (its sentinel is 255, by unsigned wrap).
        self.assertNotRegex(body("rssi_margin"), r"li\s+a\d,127\b")
        # pm_*_sleep_delay_timer: ROM's copies store nothing (the archive's write g_pm+440).
        for name in ("pm_enable_sleep_delay_timer", "pm_disable_sleep_delay_timer"):
            self.assertNotRegex(body(name), r"\bs[bhw]\s+\w+,440\(", name)
            self.assertIn("<g_pm_ptr>", body(name))
        # ppResortTxAMPDU: no bit-19 (0x80000) test before taking the BAR header.
        resort = body("ppResortTxAMPDU")
        self.assertNotRegex(resort, r"lui\s+\w+,0x80\n")
        self.assertRegex(resort, r"lui\s+\w+,0x480\n")  # it still marks the new head

    def test_stub_mismatches_flag_placeholder_archive_copies(self):
        rows = [{"symbol": "init", "archive": "a.a"}, {"symbol": "hook", "archive": "a.a"},
                {"symbol": "same", "archive": "a.a"}, {"symbol": "nowhere", "archive": "a.a"}]
        archive = {"a.a": {"init": 2, "hook": 4, "same": 40, "nowhere": 2}}
        rom = {"init": 160, "hook": 4, "same": 44}
        self.assertEqual(tool["stub_mismatches"](rows, archive, rom), (["init"], ["nowhere"]))

    @unittest.skipUnless(ROM_ELF and IDF_LD.is_dir(), "needs ESP-IDF and esp-rom-elfs")
    def test_every_placeholder_archive_copy_stays_on_rom(self):
        """Bug C1-1 (romov-acl-01): the archive's btdm_controller_rom_data_init is a bare ret, ROM's
        fills .data_btdm. Our C matched the archive, every per-body oracle passed, and the override
        image wedged ACL TX. Any body of that shape must be ROM_ONLY."""
        rows = tool["load_bodies"](bt=True)
        archives = {}
        for name in {r["archive"] for r in rows}:
            found = [p for p in IDF_LD.parents[2].rglob(name) if "/esp32c3/" in str(p)]
            self.assertEqual(len(found), 1, name)
            archives[name] = tool["defined_sizes"](found[0])
        found, uncompared = tool["stub_mismatches"](rows, archives, tool["defined_sizes"](ROM_ELF))
        self.assertIn("btdm_controller_rom_data_init", found)
        self.assertEqual(sorted(set(found) - set(tool["ROM_ONLY"])), [], "add these to ROM_ONLY")
        # Every body the size check could not compare must be a hook slot with no ROM code, so the
        # audit covers all BT and Wi-Fi ROM-bound bodies.
        low, high = tool["HOOK_SLOT_RANGE"]
        address = {r["symbol"]: int(r["rom_address"], 16) for r in rows}
        # rom-equiv-triage-03 proved the three earlier slots are also zero-filled neutral hooks.
        self.assertEqual([n for n in uncompared if not low <= address[n] < high], [])
        self.assertEqual(len(uncompared), 30)
        dump = subprocess.run(["riscv32-esp-elf-objdump", "-s", f"--start-address={low:#x}",
                               f"--stop-address={high:#x}", str(ROM_ELF)],
                              capture_output=True, text=True, check=True).stdout
        words = [w for line in dump.splitlines() if line.startswith(" 4000")
                 for w in line.split()[1:5] if len(w) == 8
                 and all(c in "0123456789abcdef" for c in w.lower())]
        self.assertEqual(len(words), (high - low) // 4)
        self.assertEqual(set(words), {"00000000"}, "a hook slot now holds ROM code: compare it")

    def test_retail_fragment_keeps_text_bodies_in_iram(self):
        rows = [{"symbol": "ppTask", "archive": "libpp.a", "member": "pp.o", "section": ".text.ppTask"},
                {"symbol": "lmacRxDone", "archive": "libpp.a", "member": "lmac.o", "section": ".wifirxiram.3"},
                {"symbol": "r_a", "archive": "libbtdm_app.a", "member": "x.o", "section": ".text.r_a"}]
        text = tool["retail_fragment"]({"ppTask", "lmacRxDone", "r_a"}, rows)
        self.assertIn("[mapping:c3_rom_override_retail_libpp]\narchive: libpp.a\nentries:\n"
                      "    lmac (c3_romov_libpp_lmac)\n    pp:ppTask (noflash)\n", text)
        self.assertIn("[sections:c3_romov_libpp_lmac]\nentries:\n    .wifirxiram.3\n", text)
        self.assertIn("    c3_romov_libpp_lmac -> iram0_text", text)
        self.assertIn("    x:r_a (noflash)", text)
        with self.assertRaises(SystemExit):
            tool["main"](["ld", "/nonexistent", "--retail", "--tables", "rom", "--ld-dir", "/nonexistent"])

    def test_bt_iram_variant_keeps_rom_bound_controller_bodies(self):
        text = (ROOT / "targets/esp32c3/baseline/main/btdm_iram_rom_override.lf").read_text()
        iram_controller = text.split("    else:")[1]
        self.assertIn("        r_sdk_config_get_opts (noflash)", iram_controller)
        self.assertNotIn(" r_sdk_config_get_opts (noflash)", (ROOT / "targets/esp32c3/baseline/main/btdm_iram.lf").read_text())

    def test_iram_variant_forces_rom_bodies(self):
        text = (ROOT / "targets/esp32c3/baseline/main/wifi_iram_rom_override.lf").read_text()
        always = text.split("    if ")[0]
        self.assertIn("    lmacRxDone (c3_wifi_iram)", always)  # retail .text: ROM runs it
        self.assertNotIn("lmacRxDone (c3_wifi_iram)", (ROOT / "targets/esp32c3/baseline/main/wifi_iram.lf").read_text())


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
