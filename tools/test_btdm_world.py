# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Cross-object invariants of the host BLE connection and LLC fixtures."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import sys
import unittest
from pathlib import Path
from struct import unpack_from

import syspath_guard

CAP = Path(__file__).resolve().parent / "rv32-capacity"
with syspath_guard.rv32_capacity():
    import btdm_world as w
    import wave55_callbacks as iram_llc
    import wave56_callbacks as iram_lld
    import wave59_callbacks as flash

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave


class WorldTest(unittest.TestCase):
    def image(self, scene, family):
        raw, overlay = w.case_image(scene, family)
        blocks = [(w.ARENA, raw), *overlay]

        def read(address, fmt):
            for start, data in blocks:
                if start <= address < start + len(data):
                    return unpack_from("<" + fmt, data, address - start)
            self.fail(f"no fixture block at {address:#x}")

        return read

    def test_shared_link_and_clock_units(self):
        for family in (iram_llc, iram_lld, flash):
            read = self.image(w.PAIRED, family)
            symbols = {name: w.ARENA + entry[1] for name, entry in family.LAYOUT.items()}
            for link in w.PAIRED.links:
                i = link.link
                env = link.env
                if "lld_con_env" in symbols:
                    self.assertEqual(read(symbols["lld_con_env"] + 4 * i, "I"), (env,))
                if "llc_env" in symbols:
                    self.assertEqual(read(symbols["llc_env"] + 4 * i, "I"), (link.llc,))
                base, = read(symbols["p_llm_env"], "I")
                activities, = read(base + 8, "I")
                self.assertEqual(read(activities + 68*i + 32, "H"), (i,))
                self.assertEqual(read(activities + 68*i + 64, "B"), (9,))
                self.assertEqual(read(env + 142, "B"), (i,))
                self.assertEqual(read(env + 100, "I"), (4 * read(link.llc + 14, "H")[0],))
                self.assertEqual(read(env + 104, "I"), (32 * read(link.llc + 18, "H")[0],))
                control = w.CONTROL_EM + 90 * i
                self.assertEqual(read(control + 28, "H"), (0x1400 + i * 126,))
                self.assertEqual(read(control + 80, "H"), read(env + 124, "H"))
                for desc in range(2):
                    self.assertEqual(read(w.TX_EM + 126*i + 14*desc, "H"),
                                     (0x9400 + 126*i + 14*(1-desc),))
                self.assertEqual(read(control + 34, "5s"), read(link.llc + 8, "5s"))
                if "sch_slice_env" in symbols:
                    slot = symbols["sch_slice_env"] + 12 + 8*i
                    self.assertEqual(read(slot, "IH"), (link.period, link.duration))

    def test_arbiter_membership(self):
        read = self.image(w.PAIRED, flash)
        arb = w.ARENA + flash.LAYOUT["sch_arb_env"][1]
        self.assertEqual(read(arb, "5I"), (w.CENTRAL.env, w.PERIPHERAL.env, 0, 0, 0))
        self.assertEqual(read(w.CENTRAL.env, "I"), (w.PERIPHERAL.env,))
        self.assertEqual(read(w.PERIPHERAL.env, "I"), (0,))
        read = self.image(w.RUNNING, flash)
        self.assertEqual(read(arb, "5I"), (0, 0, w.ACTIVE.env, 0, 0))

    def test_hci_message_ownership_and_timer(self):
        for family in (iram_llc, flash):
            ke = w.ARENA + family.LAYOUT["ke_env"][1]
            for index, scene in enumerate(w.VERSIONS):
                read = self.image(scene, family)
                queued = scene.version == w.VersionStage.QUEUED
                waiting = scene.version == w.VersionStage.WAITING
                self.assertEqual(read(w.VERSION_HEADER + 4, "4H"), (262, 257, 257, 12))
                self.assertEqual(read(ke, "2I"), (w.VERSION_HEADER if queued else 0,) * 2)
                self.assertEqual(read(w.ACTIVE.llc, "I"), (0 if queued else w.VERSION_PARAM,))
                self.assertEqual(read(w.TASK_STATES + 1, "B"), (int(not queued),))
                self.assertEqual(read(w.TIMER, "I"), (w.VERSION_TIMER if waiting else 0,))
                if waiting:
                    self.assertEqual(read(w.VERSION_TIMER, "IHHI"), (0, 256, 257, 4100))
                self.assertEqual(read(w.VERSION_PARAM + 6, "B")[0], (0, 0, 1, 2, 3)[index])
                self.assertEqual(w.returns(scene, family)[
                    "r_llc_proc_get" if family is flash else "ip_slot_1652"
                ], 0 if queued else w.VERSION_PARAM)
            read = self.image(w.POSTED, family)
            self.assertEqual(read(ke + 16, "2I"), (0, 0))
            self.assertEqual(read(ke, "2I"), (w.MESSAGE, w.MESSAGE))
            self.assertEqual(read(w.MESSAGE + 4, "4H"), (4, 0, 255, 0))
            self.assertEqual(read(w.ARENA + family.LAYOUT["ke_event_env"][1], "I"), (8,))

    def test_periodic_train_and_sync_share_the_wrapped_timeline(self):
        for family in (iram_llc, flash):
            read = self.image(w.PERIODIC_WRAP, family)
            symbols = {name: w.ARENA + entry[1] for name, entry in family.LAYOUT.items()}
            train, sync = w.TRAIN_WRAP, w.SYNC_WRAP
            self.assertEqual((sync.anchor - train.anchor) & w.CLOCK_MASK, 64)
            self.assertEqual(train.period, sync.period)
            self.assertEqual(read(symbols["lld_per_adv_env"], "I"), (train.env,))
            self.assertEqual(read(symbols["lld_sync_env"] + 4, "I"), (sync.env,))
            arb = symbols["sch_arb_env"]
            self.assertEqual(read(arb, "5I"), (train.env, sync.env, 0, 0, 0))
            self.assertEqual(read(train.env, "I"), (sync.env,))
            self.assertEqual(read(sync.env, "I"), (0,))
            self.assertEqual(read(train.env + 64, "I"), (sync.period,))
            self.assertEqual(read(sync.env + 64, "I"), (train.period,))
            self.assertEqual(read(w.CONTROL_EM + 80, "H"), (train.event,))
            self.assertEqual(read(w.CONTROL_EM + 90 + 80, "H"), (sync.event,))
            self.assertEqual(read(symbols["p_lld_env"], "I"), (w.PERIODIC_RADIO,))

    def test_periodic_start_inputs_and_callback_effects(self):
        for family in (iram_llc, flash):
            read = self.image(w.PERIODIC_STARTING, family)
            self.assertEqual(read(w.PER_ADV_PARAMS, "H"), (24,))
            self.assertEqual(read(w.PER_ADV_PARAMS + 11, "B"), (127,))
            self.assertEqual(read(w.SYNC_PARAMS, "I"), (w.SYNC_INFO,))
            self.assertEqual(read(w.SYNC_INFO + 4, "H"), (24,))
            per = w.returns(w.PERIODIC_STARTING, family, "r_lld_per_adv_start")
            sync = w.returns(w.PERIODIC_STARTING, family, "r_lld_sync_start")
            alloc = "r_ke_malloc" if family is flash else "mod_slot_288"
            self.assertEqual(per[alloc], w.PER_ADV_ENV)
            self.assertEqual(sync[alloc], w.SYNC_ENV)
            self.assertEqual(sync["__sync_insert_done"], 1)

    def test_domain_and_wrap(self):
        for invalid in (dict(link=3), dict(link=1, interval=5), dict(link=1, timeout=10, latency=2),
                        dict(link=0, event=65536), dict(link=1, received=True)):
            with self.assertRaises(ValueError):
                w.Connection(**invalid)
        for links in ((w.ACTIVE, w.ACTIVE), (w.ACTIVE, w.ENDING),
                      (w.CENTRAL, w.Connection(1, anchor=w.CENTRAL.anchor))):
            with self.assertRaises(ValueError):
                w.World(links)
        with self.assertRaises(ValueError):
            w.World(version=w.VersionStage.REGISTERED)
        with self.assertRaises(ValueError):
            w.World((w.PERIPHERAL,), timer_stage="posted")
        with self.assertRaises(ValueError):
            w.World(trains=(w.TRAIN_WRAP,))
        with self.assertRaises(ValueError):
            w.World(trains=(w.TRAIN_WRAP,), syncs=(w.SyncReceiver(0),),
                    periodic_config=True)
        # A peripheral reservation starts in the previous clock epoch.
        c = w.Connection(0, peripheral=True, anchor=0)
        read = self.image(w.World((c,)), flash)
        self.assertEqual(read(c.env + 4, "II"), (w.CLOCK_MASK, 625-c.drift))
        w.World((c, w.Connection(1, anchor=20)))

    def test_case_source_is_opt_in_and_repeatable(self):
        self.assertEqual(list(w.flash_cases("unrelated")), [])
        self.assertEqual(list(w.iram_cases("unrelated", "unavailable")), [])
        self.assertEqual(list(w.flash_cases("r_sch_slice_compute")),
                         list(w.flash_cases("r_sch_slice_compute")))
        scenes = {scene for stream in w.STREAMS.values() for scene, _ in stream}
        for scene in scenes:
            for family in (iram_llc, iram_lld, flash):
                blocks = sorted((a, a + len(b)) for a, b in scene.writes(family))
                self.assertTrue(all(end <= start for (_, end), (start, _) in zip(blocks, blocks[1:])))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
