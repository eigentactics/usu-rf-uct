# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Self-tests of the sequence harness (tools/seqdiff): injected stateful bugs.

The mutant drops `g_pm.beacon_parsed = 0;` from pm_stop. Every per-body pm_stop
case starts with beacon_parsed already 0, so the per-body verifier (rv32-capacity
verify.py, strict logs) accepts it. The sequence harness links the whole of
libpp.a(pm.o) and lets pm_parse_beacon set the flag before pm_stop runs, so it
must report the stale byte (g_pm+0x11) after pm_stop, both on a fixed two-call
sequence and in a small random campaign started from pm_stop's own (clean) states.

The station check makes the two-sample RSSI ring always overwrite slot zero. Every
single-call sta_recv_mgmt case accepts it, while two consecutive beacons expose the
wrong retained sample.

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
HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
SDK = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components/esp_wifi/lib/esp32c3/libpp.a"
RESET = "    g_pm.beacon_parsed = 0;\n"
DEEP_RESET = "    g_pm.beacon_monitor_lost_count = 0;\n"
RSSI_STORE = "            rssi_saved[index] = rssi;\n"
RSSI_BAD_STORE = "            rssi_saved[index & ~1u] = rssi;\n"
SEQUENCE = {"initial": ["pm_stop", 1], "steps": [["pm_parse_beacon", 0], ["pm_stop", 0]]}
SCAN_SEQUENCE = {
    "initial": ["ieee80211_scan_attach", 0],
    "steps": [["ieee80211_scan_attach", 0], ["scan_start", 4], ["scan_next_channel", 0],
              ["scan_bitmap_to_channel_list", 1], ["scan_op_end", 1], ["scan_op_end", 4]],
}
# wl_cnx.o: retail defines g_sta_connected_flag in .dram1.2 (the Wave 28 layout puts it
# at arena+0x85c). A candidate that emits it as ordinary .bss clears arena+0x3454 instead.
NODE_REMOVE_LOOP = "    for (uint8_t slot = 1; slot <= limit; ++slot) {\n"
NODE_REMOVE_BAD_LOOP = "    for (uint8_t slot = 0; slot <= limit; ++slot) {\n"
# Per-body grading accepts the slot-0 scan (cnx_node_remove's cases never put the node in
# slot 0); the real cnx_node_join sibling call reaches it and the candidate faults.
NODE_REMOVE_SEQUENCE = {"initial": ["_cnx_start_connect_without_scan", 0], "steps": [["cnx_node_join", 1]]}
CNX_FLAG_SEQUENCE = {"initial": ["_cnx_start_connect_without_scan", 0], "steps": [["cnx_sta_leave", 0]]}
# A successful SoftAP start (case 3 completes the real ieee80211_hostap_attach), traffic,
# beacons, the timer and stop: the canonical lifecycle that hostap_softap's grammar draws.
SOFTAP_SEQUENCE = {
    "initial": ["ieee80211_hostap_attach", 0],
    "steps": [["wifi_ap_reg_rxcb", 2], ["wifi_softap_start", 3], ["hostap_recv_mgmt", 0],
              ["hostap_input", 0], ["hostap_recv_ctl", 0], ["hostap_deliver_data", 0],
              ["ieee80211_hostap_send_beacon_process", 0], ["ieee80211_hostapd_beacon_txcb", 0],
              ["hostap_handle_timer_process", 0], ["wifi_softap_stop", 0]],
}
STA_RSSI_SEQUENCE = {
    "initial": ["sta_recv_mgmt", 9],
    "steps": [["sta_recv_mgmt", 9], ["sta_recv_mgmt", 10]],
}


def _toolchain():
    if not shutil.which("uv") or not SDK.is_file():
        return False
    if shutil.which("riscv32-esp-elf-gcc"):
        return True
    return bool(list((Path.home() / ".espressif/tools/riscv32-esp-elf").glob(
        "*/riscv32-esp-elf/bin/riscv32-esp-elf-gcc")))


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class InjectedStatefulBug(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="seqdiff-test-")
        work = Path(cls.tmp.name)
        # The mutant sits next to symlinks of the helper include directories, so its
        # quoted includes ("pp/pm.h") resolve exactly as for the ledger source.
        for sub in HELPERS.iterdir():
            if sub.is_dir():
                (work / sub.name).symlink_to(sub)
        source = (HELPERS / "pm_stop.c").read_text()
        assert source.count(RESET) == 1, "pm_stop.c no longer has the reset this test removes"
        cls.mutant = work / "pm_stop.c"
        cls.mutant.write_text(source.replace(RESET, ""))
        # The deep mutant needs its own directory: the file name is the body's.
        deep = work / "deep"
        deep.mkdir()
        for sub in HELPERS.iterdir():
            if sub.is_dir():
                (deep / sub.name).symlink_to(sub)
        assert source.count(DEEP_RESET) == 1, "pm_stop.c no longer has the lost-count reset"
        cls.deep_mutant = deep / "pm_stop.c"
        cls.deep_mutant.write_text(source.replace(DEEP_RESET, ""))
        sta_source = (HELPERS / "sta_recv_mgmt.c").read_text()
        assert sta_source.count(RSSI_STORE) == 1, "sta_recv_mgmt.c no longer has the RSSI ring store"
        cls.sta_mutant = work / "sta_recv_mgmt.c"
        cls.sta_mutant.write_text(sta_source.replace(RSSI_STORE, RSSI_BAD_STORE))
        (work / "seq.json").write_text(json.dumps(SEQUENCE))
        (work / "scan-seq.json").write_text(json.dumps(SCAN_SEQUENCE))
        (work / "sta-rssi-seq.json").write_text(json.dumps(STA_RSSI_SEQUENCE))
        (work / "cnx-flag-seq.json").write_text(json.dumps(CNX_FLAG_SEQUENCE))
        (work / "node-remove-seq.json").write_text(json.dumps(NODE_REMOVE_SEQUENCE))
        node_source = (HELPERS / "cnx_node_remove.c").read_text()
        assert node_source.count(NODE_REMOVE_LOOP) == 1, "cnx_node_remove.c no longer has its slot loop"
        cls.node_mutant = work / "cnx_node_remove.c"
        cls.node_mutant.write_text(node_source.replace(NODE_REMOVE_LOOP, NODE_REMOVE_BAD_LOOP))
        (work / "softap-seq.json").write_text(json.dumps(SOFTAP_SEQUENCE))
        cls.work = work
        cls.env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def seqdiff(self, *args):
        return subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "tools/seqdiff/seqdiff.py"), *args],
                              cwd=ROOT, env=self.env, capture_output=True, text=True, timeout=900)

    def replay(self, *source):
        out = self.seqdiff("pm", "--replay", str(self.work / "seq.json"), *source)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        return json.loads(out.stdout)

    def sta_replay(self, *source):
        out = self.seqdiff("sta", "--replay", str(self.work / "sta-rssi-seq.json"), *source)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        return json.loads(out.stdout)

    def test_per_body_verifier_accepts_the_mutant(self):
        receipt = self.work / "per-body.json"
        out = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "oracle/rv32/verify.py"),
                              "pm_stop", str(self.mutant), "--receipt", str(receipt)],
                             cwd=ROOT, env={**self.env, "C3_STRICT_LOGS": "1"}, capture_output=True,
                             text=True, timeout=900)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(receipt.read_text())["outcome"], "accepted")

    def test_sequence_catches_the_mutant(self):
        result = self.replay("--source", f"pm_stop={self.mutant}")
        divergence = result["divergence"]
        self.assertIsNotNone(divergence)
        self.assertEqual((divergence["step"], divergence["entry"]), (1, "pm_stop"))
        self.assertIn("g_pm+0x10", [d["at"] for d in divergence["arena"]])  # the word holding +0x11

    def test_ledger_source_passes_the_same_sequence(self):
        result = self.replay()
        self.assertEqual(result["calls"], 2)
        self.assertIsNone(result["divergence"])
        self.assertIsNone(result["return_only"])

    def test_random_campaign_finds_and_shrinks_it(self):
        report = self.work / "campaign.json"
        out = self.seqdiff("pm", "--sequences", "400", "-j", "4", "--seed", "selftest", "--initial", "pm_stop",
                           "--source", f"pm_stop={self.mutant}", "--report", str(report))
        self.assertEqual(out.returncode, 1, out.stdout[-2000:] + out.stderr[-2000:])
        found = json.loads(report.read_text())["divergences"]
        self.assertTrue(any(d["divergence"]["entry"] == "pm_stop" for d in found))
        shortest = min(len(d["minimal"]["steps"]) for d in found if d["divergence"]["entry"] == "pm_stop")
        self.assertLessEqual(shortest, 3)

    def test_lifecycle_grammar_reaches_the_deep_mutant(self):
        """Dropping beacon_monitor_lost_count's reset needs configure, start, a beacon
        loss and stop in order. 5,000 random sequences from pm_stop's clean states
        never reach it (README); the lifecycle grammar does, and shrinks it to a
        lifecycle of at most seven calls."""
        report = self.work / "grammar.json"
        out = self.seqdiff("pm", "--sequences", "400", "-j", "4", "--seed", "selftest", "--initial", "pm_stop",
                           "--grammar", "1", "--source", f"pm_stop={self.deep_mutant}", "--report", str(report))
        self.assertEqual(out.returncode, 1, out.stdout[-2000:] + out.stderr[-2000:])
        found = [d for d in json.loads(report.read_text())["divergences"] if d["divergence"]["entry"] == "pm_stop"]
        self.assertTrue(found)
        self.assertTrue(any("g_pm+0x184" in [a["at"] for a in d["divergence"]["arena"]] for d in found))
        self.assertLessEqual(min(len(d["minimal"]["steps"]) for d in found), 7)

    def test_scan_done_ignores_only_event_padding(self):
        """The retail scan-done event leaves two ABI padding bytes at the call's
        stack fill; the six defined status/count/id bytes still compare."""
        out = self.seqdiff("scan", "--replay", str(self.work / "scan-seq.json"))
        self.assertEqual(out.returncode, 0, out.stdout[-2000:] + out.stderr[-2000:])
        result = json.loads(out.stdout)
        self.assertEqual(result["calls"], 6)
        self.assertIsNone(result["divergence"])
        self.assertIsNone(result["return_only"])

    def test_connection_flag_keeps_retail_dram_placement(self):
        """g_sta_connected_flag in .bss instead of retail's .dram1.2 diverges here
        (arena+0x3454 after cnx_sta_leave); the ledger data source must not."""
        out = self.seqdiff("cnx", "--replay", str(self.work / "cnx-flag-seq.json"))
        self.assertEqual(out.returncode, 0, out.stdout[-2000:] + out.stderr[-2000:])
        result = json.loads(out.stdout)
        self.assertEqual((result["calls"], result["skipped"]), (1, []))
        self.assertIsNone(result["divergence"])

    def test_connection_sequence_catches_node_remove_slot_zero(self):
        """cnx_node_remove scanning from the SoftAP's own slot 0 passes per-body grading
        (mutation survivor 1->0@268); cnx_node_join's real call into it faults."""
        out = self.seqdiff("cnx", "--replay", str(self.work / "node-remove-seq.json"),
                           "--source", f"cnx_node_remove={self.node_mutant}")
        self.assertEqual(out.returncode, 0, out.stdout[-2000:] + out.stderr[-2000:])
        divergence = json.loads(out.stdout)["divergence"]
        self.assertEqual((divergence["step"], divergence["entry"], divergence["kind"]),
                         (0, "cnx_node_join", "candidate_fault"))
        ledger = self.seqdiff("cnx", "--replay", str(self.work / "node-remove-seq.json"))
        self.assertEqual(ledger.returncode, 0, ledger.stdout[-2000:] + ledger.stderr[-2000:])
        result = json.loads(ledger.stdout)
        self.assertEqual((result["calls"], result["skipped"]), (1, []))
        self.assertIsNone(result["divergence"])

    def test_canonical_softap_lifecycle_runs_without_skips(self):
        """Every step of the canonical start/receive/beacon/stop sequence stays in the
        retail domain, so a renumbered or broken wifi_softap_start case fails here."""
        out = self.seqdiff("hostap_softap", "--replay", str(self.work / "softap-seq.json"))
        self.assertEqual(out.returncode, 0, out.stdout[-2000:] + out.stderr[-2000:])
        result = json.loads(out.stdout)
        self.assertEqual(result["skipped"], [])
        self.assertEqual(result["calls"], len(SOFTAP_SEQUENCE["steps"]))
        self.assertIsNone(result["divergence"])
        self.assertIsNone(result["return_only"])

    def test_per_body_verifier_accepts_station_rssi_ring_mutant(self):
        """One beacon cannot tell whether the two-sample RSSI ring always writes slot 0."""
        receipt = self.work / "sta-rssi-per-body.json"
        out = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "oracle/rv32/verify.py"),
                              "sta_recv_mgmt", str(self.sta_mutant), "--receipt", str(receipt)],
                             cwd=ROOT, env={**self.env, "C3_STRICT_LOGS": "1"}, capture_output=True,
                             text=True, timeout=900)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(receipt.read_text())["outcome"], "accepted")

    def test_station_sequence_catches_rssi_ring_mutant(self):
        result = self.sta_replay("--source", f"sta_recv_mgmt={self.sta_mutant}")
        divergence = result["divergence"]
        self.assertIsNotNone(divergence)
        self.assertEqual((divergence["step"], divergence["entry"]), (1, "sta_recv_mgmt"))
        self.assertIn("rssi_saved+0x0", [d["at"] for d in divergence["arena"]])

    def test_station_ledger_source_passes_rssi_ring_sequence(self):
        result = self.sta_replay()
        self.assertEqual(result["calls"], 2)
        self.assertIsNone(result["divergence"])
        self.assertIsNone(result["return_only"])


WAPI_FRAG_RESET = "(U16(368) != read_be16(packet + 8) || packet[10] == 0)"
WAPI_FRAG_SEQUENCE = {
    "initial": ["wapi_process_packet_type", 12],
    "steps": [["wapi_process_packet_type", 0], ["wapi_process_packet_type", 13]],
}


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class WapiFragmentState(unittest.TestCase):
    """libwapi.a(wapi.o) with one persistent sm (members.WapiSM, keep_stubbed bodies).
    A per-body survivor (strict sweep label 10->9@743) tests the fragment number in
    packet[9] instead of packet[10] when deciding to drop a stale reassembly. One call
    cannot tell (every case starts its own fragment state); a whole frame that leaves
    the more-fragments flag set, followed by a first fragment, can."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="seqdiff-wapi-test-")
        work = Path(cls.tmp.name)
        source = (HELPERS / "wapi_process_packet_type.c").read_text()
        assert source.count(WAPI_FRAG_RESET) == 1, "the stale-fragment test moved"
        cls.mutant = work / "wapi_process_packet_type.c"
        cls.mutant.write_text(source.replace(WAPI_FRAG_RESET, WAPI_FRAG_RESET.replace("[10]", "[9]")))
        cls.seq = work / "seq.json"
        cls.env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def replay(self, *source):
        self.seq.write_text(json.dumps(WAPI_FRAG_SEQUENCE))
        out = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "tools/seqdiff/seqdiff.py"), "wapi_sm",
                              "--replay", str(self.seq), *source],
                             cwd=ROOT, env=self.env, capture_output=True, text=True, timeout=900)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        return json.loads(out.stdout)

    def test_sequence_catches_the_fragment_mutant_and_ledger_passes(self):
        bad = self.replay("--source", f"wapi_process_packet_type={self.mutant}")["divergence"]
        self.assertIsNotNone(bad)
        self.assertEqual((bad["step"], bad["entry"]), (1, "wapi_process_packet_type"))
        self.assertIn("case sm object+0x198", [d["at"] for d in bad["arena"]])  # the fragment buffer
        good = self.replay()
        self.assertEqual(good["calls"], 2)
        self.assertIsNone(good["divergence"])
        self.assertIsNone(good["return_only"])


# --- Lane D: libespnow.a(espnow.o+manatick.o) ---
# esp_now_init (privacy MAC off), register a send callback, add a peer by MAC, send to
# it, complete the send, delete it, count, deinit. Indices past each entry's per-body
# cases are members.Manatick.sequence_cases inputs (12: the first MAC's open peer).
ESPNOW_SEQUENCE = {
    "initial": ["mt_deinit", 0],
    "steps": [["esp_now_init", 16], ["esp_now_register_send_cb", 12], ["esp_now_add_peer", 12],
              ["esp_now_is_peer_exist", 12], ["esp_now_send", 16], ["mt_send_cb", 1],
              ["esp_now_del_peer", 12], ["esp_now_get_peer_num", 1], ["esp_now_deinit", 0]],
}


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class EspNowLifecycle(unittest.TestCase):
    """The linked espnow.o+manatick.o member: the API reaches its real mt_* siblings,
    the modelled init flag and heap persist, and the ledger C matches retail."""

    def test_api_lifecycle_reaches_the_peer_list(self):
        with tempfile.TemporaryDirectory(prefix="seqdiff-espnow-") as tmp:
            path = Path(tmp) / "seq.json"
            path.write_text(json.dumps(ESPNOW_SEQUENCE))
            out = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "tools/seqdiff/seqdiff.py"),
                                  "espnow", "--replay", str(path)], cwd=ROOT, capture_output=True, text=True,
                                 timeout=900, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        result = json.loads(out.stdout)
        self.assertEqual((result["calls"], result["skipped"]), (9, []))
        self.assertIsNone(result["divergence"])
        self.assertIsNone(result["return_only"])

# --- libbtdm_app.a(co_list.o): the fixture's persistent list world (members3.CoList) ---
# push_back(L0, E13) then extract(L0, E13): removing the tail must move L0.last back.
CO_LIST_TAIL = "            if (header[1] == target)\n                header[1] = previous;\n"
CO_LIST_SEQUENCE = {"initial": ["r_co_list_init", 0],
                    "steps": [["r_co_list_push_back", 13], ["r_co_list_extract", 13]]}


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class CoListTail(unittest.TestCase):
    """A co_list_extract that never updates the list's last pointer is caught on the
    second call of a two-call sequence over the persistent list world; the ledger C
    passes the same sequence."""

    def replay(self, tmp, *source):
        path = Path(tmp) / "seq.json"
        path.write_text(json.dumps(CO_LIST_SEQUENCE))
        out = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "tools/seqdiff/seqdiff.py"),
                              "co_list", "--replay", str(path), *source], cwd=ROOT, capture_output=True,
                             text=True, timeout=900, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        return json.loads(out.stdout)

    def test_tail_mutant_caught_and_ledger_passes(self):
        with tempfile.TemporaryDirectory(prefix="seqdiff-co-list-") as tmp:
            source = (HELPERS / "r_co_list_extract.c").read_text()
            self.assertEqual(source.count(CO_LIST_TAIL), 1, "r_co_list_extract.c no longer updates the tail")
            mutant = Path(tmp) / "r_co_list_extract.c"
            mutant.write_text(source.replace(CO_LIST_TAIL, ""))
            bad = self.replay(tmp, "--source", f"r_co_list_extract={mutant}")["divergence"]
            self.assertIsNotNone(bad)
            self.assertEqual((bad["step"], bad["entry"]), (1, "r_co_list_extract"))
            self.assertIn("L0+0x4", [d["at"] for d in bad["arena"]])
            good = self.replay(tmp)
            self.assertEqual((good["calls"], good["skipped"]), (2, []))
            self.assertIsNone(good["divergence"])
            self.assertIsNone(good["return_only"])


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and the pinned ESP-IDF SDK")
class SequenceRegressions(unittest.TestCase):
    """results/round3/regressions.json: per-body survivors only a sequence kills, and
    old sources of bodies seqdiff found wrong. The ledger source must pass each
    sequence and the mutant must fail it the recorded way (regressions.py)."""

    def test_regressions_stay_killed(self):
        out = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "tools/seqdiff/regressions.py"),
                              "-j", str(min(8, os.cpu_count() or 2))],
                             cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                             capture_output=True, text=True, timeout=3600)
        report = json.loads(out.stdout) if out.stdout.strip().startswith("{") else None
        self.assertIsNotNone(report, out.stderr[-3000:])
        bad = [r for r in report["results"] if not r["ok"]]
        self.assertEqual(bad, [], json.dumps(bad, indent=1)[:4000])
        self.assertEqual(out.returncode, 0)


@unittest.skipUnless(_toolchain(), "needs the RISC-V toolchain and the pinned ESP-IDF SDK")
class RetailArgumentRegisters(unittest.TestCase):
    """argregs.py: the registers a retail callee reads, which lower the stub arity."""

    def test_known_callees(self):
        import sys
        sys.path.insert(0, str(ROOT / "tools/seqdiff"))
        import argregs
        # bb_init calls these with rf_cal_level_check's leftovers in a1 (wave44 records 2).
        self.assertEqual(argregs.arity("txcal_gain_check"), 0)
        # set_pbus_mem makes an indirect call after its first local label, so the
        # retail analysis is inexact (phy_init's count comes from its ledger definition).
        self.assertIsNone(argregs.arity("set_pbus_mem"))
        # hal_mac_tx_config_timeout: lbu a4,4(a0) ... slli a1,a1,0x14 (LMAC.arity's argument).
        self.assertEqual(argregs.arity("hal_mac_tx_config_timeout"), 2)
        # "bltu a1,a4,a6 <.L91>": a branch target offset is not register a6.
        self.assertEqual(argregs.arity("rf_cal_level_check"), 0)
        # ROM routine (esp-rom-elfs, when installed): ets_delay_us(us).
        if argregs._index_rom():
            self.assertEqual(argregs.arity("ets_delay_us"), 1)
        # An indirect call makes the analysis inexact: no count.
        self.assertIsNone(argregs.arity("esf_buf_recycle"))

    def test_local_labels_do_not_end_a_body(self):
        """Objects that keep .L symbols (libmesh) print "0000006c <.L748>:" inside a
        function. The body continues past it: cutting it there under-counted reads."""
        import sys
        sys.path.insert(0, str(ROOT / "tools/seqdiff"))
        import argregs
        where = argregs._index()["esp_mesh_forward_packet"]
        body = argregs._disassembly(*where)["esp_mesh_forward_packet"]
        # retail esp_mesh_forward_packet: first label .L748 at +0x6c, last call at +0x44c.
        self.assertGreaterEqual(max(addr for addr, *_ in body), 0x44c)
        self.assertNotIn(".L748", argregs._disassembly(*where))
        # wr_rf_freq_mem reads a1 after its first label (2 registers, not 1).
        self.assertEqual(argregs.arity("wr_rf_freq_mem"), 2)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
