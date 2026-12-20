# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh chain harness P1 (oracle/rv32/mesh_chain.py).

Scheduler (no emulator): FreeRTOS picks the highest-priority ready task, FIFO among equal
priorities, and a woken task of higher priority preempts the running one. A negative control
runs the same scenarios with a FIFO-only picker and must see them fail, so the scenarios
discriminate.

Smoke chain (needs ESP-IDF and uv, as tier 2): esp_mesh_init, esp_mesh_set_config and
esp_mesh_start on the real libmesh.a return ESP_OK; start creates the five mesh tasks with their
retail priorities; each runs to its queue and blocks; the network task requests a scan; the chain
records the models it used.
"""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

import syspath_guard

ROOT = Path(__file__).resolve().parent.parent
with syspath_guard.rv32_capacity():
    import mesh_chain  # imports nothing from unicorn at module level

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave


def task(name, prio):
    return mesh_chain.Task(0, name, None, 0, prio, 0)


class InitialWifiState(unittest.TestCase):
    def test_only_legal_public_api_orders_are_accepted(self):
        legal = [{"inited": False, "started": False, "mode": 0}] + \
                [{"inited": True, "started": False, "mode": m} for m in range(4)] + \
                [{"inited": True, "started": True, "mode": m} for m in (1, 2, 3)]
        illegal = [{"inited": False, "started": True, "mode": 1}, {"inited": False, "started": False, "mode": 3},
                   {"inited": True, "started": True, "mode": 0}]
        self.assertTrue(all(mesh_chain.Chain.legal_wifi_state(w) for w in legal))
        self.assertFalse(any(mesh_chain.Chain.legal_wifi_state(w) for w in illegal))


class FifoOnly(mesh_chain.Scheduler):
    """The wrong rule: ready order alone, ignoring priority."""

    def pick(self):
        ready = [t for t in self.tasks if t.state == "ready"]
        return min(ready, key=lambda t: t.ready_since) if ready else None

    def preempts(self, woken, running):
        return False


def scenarios(sched_cls):
    """[(what, expected, got)] for scenarios that separate FreeRTOS from FIFO-only."""
    out = []
    s = sched_cls()
    low, high = task("low", 1), task("high", 15)
    s.add(low)
    s.add(high)                      # high became ready second
    out.append(("highest priority first", "high", s.pick().name))
    s = sched_cls()
    a, b, c = task("a", 13), task("b", 13), task("c", 7)
    for t in (c, a, b):
        s.add(t)
    out.append(("FIFO among equal priority", "a", s.pick().name))
    s = sched_cls()
    running, woken = task("app", 1), task("MNWK", 15)
    out.append(("higher-priority wake preempts", True, s.preempts(woken, running)))
    out.append(("equal-priority wake does not preempt", False, s.preempts(task("x", 13), task("y", 13))))
    s = sched_cls()
    first, second = task("first", 13), task("second", 13)
    s.add(first)
    s.add(second)
    first.state = "blocked"
    s.make_ready(first)              # first re-enters the ready list after second
    out.append(("re-ready goes to the back of its priority", "second", s.pick().name))
    return out


class Scheduler(unittest.TestCase):
    def test_freertos_rules(self):
        for what, want, got in scenarios(mesh_chain.Scheduler):
            self.assertEqual(got, want, what)

    def test_negative_control_fifo_only_is_caught(self):
        wrong = [what for what, want, got in scenarios(FifoOnly) if got != want]
        self.assertIn("highest priority first", wrong)
        self.assertIn("higher-priority wake preempts", wrong)

    def test_blocked_tasks_are_never_picked(self):
        s = mesh_chain.Scheduler()
        t = task("only", 15)
        s.add(t)
        t.state = "blocked"
        self.assertIsNone(s.pick())


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-gcc")
                     and not os.environ.get("MESH_CHAIN_MUTATION_RUN"), "needs uv and ESP-IDF (tier 2)")
class ReasonSweep(unittest.TestCase):
    """DISCONNECT_REASON_MODEL's data: re-run reason_sweep.py on the pinned libnet80211 and compare."""

    def sweep(self, *command):
        return subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "oracle/rv32/reason_sweep.py"), *command],
                              capture_output=True, text=True, timeout=3600)

    def test_table_matches_a_fresh_sweep(self):
        # the stored table swept every code; tier 2 re-sweeps every low byte and one high byte (512 codes)
        # in every context, which also re-checks that the high byte does not change the outcome
        p = self.sweep("table", "--codes", "512")
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        fresh = json.loads(p.stdout)
        stored = json.loads((ROOT / "oracle/rv32/mesh_disconnect_reasons.json").read_text())
        rows = lambda t: {(c, st, f): t["rows"][rid] for c, sts in t["index"].items() for st, fs in sts.items()
                          for f, rid in fs.items()}
        self.assertEqual(rows(fresh), rows(stored))

    def test_no_knob_changes_a_reason(self):
        p = self.sweep("knobs")
        self.assertEqual((p.returncode, p.stdout.strip()), (0, "[]"), p.stderr[-3000:])


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-gcc"),
                     "needs uv and ESP-IDF (tier 2)")
class Smoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "oracle/rv32/mesh_chain.py"), "smoke"],
                           capture_output=True, text=True, timeout=1800)
        if p.returncode:
            raise AssertionError(p.stderr[-3000:])
        cls.out = json.loads(p.stdout)

    def test_init_config_start_succeed(self):
        for fn in ("esp_mesh_init", "esp_mesh_set_config", "esp_mesh_start"):
            self.assertEqual(self.out[fn], {"result": 0, "outcome": "app", "fault": None}, fn)

    def test_five_tasks_with_retail_priorities_all_blocked(self):
        tasks = {name: (prio, state, waiting) for name, prio, state, waiting in self.out["tasks"]}
        callers = {"app", "wifi", "event"}   # caller tasks: blocked while idle
        self.assertEqual({n: p for n, (p, _, _) in tasks.items() if n not in callers},
                         {"MTXBLK": 7, "MTX": 13, "MTXON": 13, "MRX": 13, "MNWK": 15})
        self.assertEqual(tasks["wifi"][0], 23)   # libpp pp_create_task: configMAX_PRIORITIES - 2
        self.assertEqual(tasks["event"][0], 20)  # esp_task.h ESP_TASKD_EVENT_PRIO: configMAX_PRIORITIES - 5
        for n, (_, state, waiting) in tasks.items():
            if n not in callers:
                self.assertEqual((state, waiting), ("blocked", "recv"), n)
        self.assertEqual(self.out["quiesce"], "idle")

    def test_network_task_requests_a_scan(self):
        # once after start, and again after the scan-done event found no mesh AP to join
        self.assertEqual(self.out["outside_calls"].get("esp_wifi_scan_start"), 2)

    def test_models_used_are_recorded(self):
        self.assertEqual(set(self.out["models"]), {"_nvs_open", "_nvs_get", "chm_check_channel_is_valid",
                                                   "g_wifi_global_lock", "g_log_level", "esp_wifi_vnd_mesh_init",
                                                   "beacon_rx", "event bases", "esp_event_handler_register",
                                                   "esp_wifi_scan_start", "scan_list", "scan_done_event",
                                                   "esp_wifi_scan_get_cur_ap_info", "esp_wifi_scan_get_cur_ap_record",
                                                   "esp_wifi_set_mode", "esp_wifi_get_mode",
                                                   "esp_mesh_send_event_internal", "event_loop"} - {"event_loop"} | (
                             {"event_loop"} & set(self.out["models"])))

    def test_scan_done_reaches_libmesh_once_through_its_registered_handler(self):
        # MNWK's esp_wifi_scan_start made the scan active; the beacon added one AP; WIFI_EVENT and
        # WIFI_MESH_EVENT are distinct non-NULL bases (NULL would be ESP_EVENT_ANY_BASE); the scan-done
        # event runs mesh_wifi_event_cb once on the event task, and MNWK then reads the list
        self.assertEqual(self.out["scan_entries"], 1)
        bases = {h[0] for h in self.out["handlers"]}
        self.assertEqual(len(bases), 2)
        self.assertNotIn(0, bases)
        events, outcome = self.out["scan_done"]
        self.assertEqual([(e[0], e[2], e[3]) for e in events][:1], [("event", 1, 1)])   # SCAN_DONE, one handler
        self.assertEqual(outcome, "idle")
        self.assertIsNone(self.out["fault_after_scan_done"])
        self.assertEqual(self.out["quiesce_after_scan_done"], "idle")
        self.assertGreaterEqual(self.out["outside_calls"].get("esp_wifi_scan_get_cur_ap_record", 0), 1)

    def test_outside_data_with_relocated_initial_values_is_known(self):
        # raw bytes of a pointer-valued initializer read as 0; each such object needs a model:
        # WIFI_MESH_EVENT (event base, modelled); g_wifi_nvs (open item, not yet dereferenced)
        self.assertEqual(self.out["relocated_data"], ["WIFI_MESH_EVENT", "g_wifi_nvs"])

    def test_mode_changes_post_interface_events(self):
        # WIFI_STATE_MODEL: started in STA; esp_mesh_init sets APSTA (AP_START, before libmesh registers its
        # handler: no handler runs); set_config sets APSTA again (nothing); MNWK's
        # mesh_process_parent_organized sets STA (AP_STOP, which libmesh's handler receives)
        seq = [e for e in self.out["events"] if e[0] in ("set_mode", "wifi_event", "event")]
        self.assertEqual([e[:3] for e in seq[:6]],
                         [["set_mode", 3, 1], ["wifi_event", "AP_START"], ["event", seq[2][1], 12],
                          ["set_mode", 3, 3], ["set_mode", 1, 3], ["wifi_event", "AP_STOP"]])
        self.assertEqual(seq[2][3], 0)     # AP_START: no handler registered yet
        self.assertEqual(seq[6][2:], [13, 1])

    def test_mesh_before_wifi_start_is_a_legal_order(self):
        # the initial Wi-Fi state is a step choice (coordinator 2026-12-19): here Wi-Fi is inited but not
        # started; libmesh's esp_wifi_vnd_mesh_init call gets 0x3002, esp_mesh_start still returns ESP_OK,
        # and esp_wifi_start afterwards runs cleanly
        a = self.out["alt_order"]
        for fn in ("esp_mesh_init", "esp_mesh_set_config", "esp_mesh_start"):
            self.assertEqual(a[fn], [0, "app", None], fn)
        self.assertEqual((a["wifi_start"], a["quiesce"], a["fault"]), (0, "idle", None))

    def test_ap_station_events_are_unmodelled(self):
        # AP_STA_MODEL (review 42 2.3): aid, is_mesh_child and the station table come from association (P4);
        # until then a station join ends the chain, even with the AP up, and nothing is posted or dispatched
        outcome, fault, events, queued = self.out["ap_sta_up"]
        self.assertEqual(outcome, "fault")
        self.assertTrue(fault.startswith("unmodelled: AP station"), fault)
        self.assertEqual((events, queued), ([], 0))

    def test_event_loop_is_bounded_and_blocks_the_poster(self):
        # CONFIG_ESP_SYSTEM_EVENT_QUEUE_SIZE (32): a portMAX_DELAY post to a full queue blocks the poster;
        # the loop task drains it, the poster (the Wi-Fi task, above the loop) resumes, and the post returns ESP_OK
        # the loop's first take readies the Wi-Fi task, which outranks it and takes the freed slot at once
        # (review 44 E2'): 32 queued when its post returns; the loop drains them afterwards
        q = self.out["queue_probe"]
        self.assertTrue(q["blocked"])
        self.assertEqual((q["result"], q["outcome"], q["left_at_return"], q["fault"]), (0, "app", 32, None))
        self.assertEqual((q["quiesce"], q["left"]), ("idle", 0))

    def test_low_priority_poster_yields_to_the_loop(self):
        # review 48 M4: the app (1) posts to a full queue; the loop drains it, the app's retry queues its item
        # and readies the loop, which outranks the app and takes it before the post returns: 33 events taken
        q = self.out["queue_probe_low"]
        self.assertEqual((q["first"], q["blocked_first"]), ("idle", True))   # the app blocked on the full queue
        self.assertEqual((q["result"], q["outcome"], q["left_at_return"], q["taken"], q["fault"]), (0, "app", 0, 33, None))
        self.assertTrue(q["taken_before_return"])

    def test_mesh_ssid_override_through_beacon(self):
        # review 48 M7, M8, M10, M11: the override, classified by libmesh's real is_esp_mesh_ssid (slot 84), wins
        # after the SSID IE; a hidden override and one whose length reaches past its IE are refused; an override
        # above 32 bytes is dropped, even behind a short SSID IE
        o = self.out["override_probe"]
        self.assertTrue(o["scan_active"])
        self.assertEqual(o["override_wins"], {"dropped": None, "classified": 1, "ssid": "meshnet"})
        self.assertIn("hidden SSID", o["hidden_override"]["refused"])
        self.assertIn("outside its IE", o["override_past_ie"]["refused"])
        self.assertEqual((o["override_too_long"]["dropped"], o["override_too_long"]["ssid"]),
                         ("parse_beacon: SSID length above 32", None))
        self.assertIsNone(o["fault"])

    def test_scan_done_bypass_requires_an_empty_queue(self):
        outcome, fault = self.out["scan_done_guard"]
        self.assertEqual(outcome, "fault")
        self.assertTrue(fault.startswith("unmodelled: scan_done posted with 1 event(s) queued"), fault)

    def test_unmodelled_pointer_data_is_guarded(self):
        # g_wifi_nvs and g_ic's vif pointers (review 42 G1) have no model yet: each points into an unmapped
        # guard window, and a dereference ends the chain as unmodelled instead of reading through NULL
        self.assertEqual(self.out["guards"], ["g_ic+16 (STA vif)", "g_ic+20 (AP vif)", "g_wifi_nvs"])
        self.assertTrue(self.out["guard_probe"].startswith("unmodelled: g_wifi_nvs dereferenced"), self.out["guard_probe"])

    def test_plain_beacon_reaches_parse_beacon_without_classification(self):
        # mesh on (set by the real ieee80211_mesh_quick_init); no IE is a mesh IE, so no field is
        # filled; esp_mesh_parse_beacon still runs (not connected), and nothing faults
        b = self.out["beacon"]
        self.assertTrue(b["mesh_on"])
        self.assertEqual(b["classified"], [])
        self.assertEqual(b["parse_beacon"], [0, "app"])
        self.assertIsNone(self.out["fault_after_beacon"])
        self.assertEqual(self.out["quiesce_after_beacon"], "idle")

    def test_outside_written_globals_come_from_real_code(self):
        # esp_mesh_start -> esp_wifi_vnd_mesh_init -> (modelled ioctl) -> real ieee80211_mesh_quick_init
        self.assertIn(["nested", "esp_wifi_vnd_mesh_init", 0], self.out["events"])
        self.assertEqual(self.out["globals"]["g_mesh_is_started"], 1)
        self.assertTrue(self.out["globals"]["esp_mesh_appie_set"])
        self.assertEqual(self.out["globals"]["g_log_level"], 3)   # WIFI_LOG_INFO after esp_wifi_init


if __name__ == "__main__":
    unittest.main()
