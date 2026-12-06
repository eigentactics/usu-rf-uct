# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Member configurations for the sequence harness (seqdiff.py).

A member entry says which retail object to link whole, which verifier family's
callbacks and layout it shares, which entry points a sequence may call, which arena
ranges a step may write (inputs: argument buffers and callback return slots), how
the fixture's world outside the arena is filled once at the start, and labels for
reporting arena differences. See README.md, "Adding a member".
"""
from targets import TARGETS

ARENA = 0x400000


class Member:
    compare_ranges = ()      # named external RAM ranges shared by both links
    archive = ""
    member = ""
    family = ""
    representative = ""      # any per-body target of the family in this member (for verify.build)
    support = ("extra.o", "libc.o")  # objects verify.build() leaves in the build directory
    extra_sources = ()       # non-ledger data/support C linked into the production member replacement
    # layout.ld PROVIDEs per-body stand-ins for member globals. When an extra
    # source supplies their production definitions, remove those stand-ins so
    # the real .data/.bss sections are retained in the whole-member candidate.
    extra_symbols = ()       # or "auto": every global an extra source defines that layout.ld PROVIDEs
    keep_stubbed = ()        # member symbols to keep as stubs (e.g. bodies the fixture cannot model)
    exclude = ()             # entry points a sequence never calls
    input_ranges = ()        # arena offset ranges [lo, hi) a step's case may write
    regions = ()             # (lo, hi, label) for reports
    state_labels = ()        # labels of regions holding member state (coverage features for the corpus)
    world_ranges = ()        # (address, size) of fixture memory outside the arena (MMIO), snapshotted per step
    arity_from_headers = True  # osi/bof table slots: argument counts from the C headers
    arity_from_ledger = True   # stubs that are ledger bodies: argument counts from their C definitions
    arity_from_retail = True   # lower counts to the registers the retail callee reads (argregs.py)
    arity = {}               # further {stub name: argument registers} corrections, argued
    # {entry: argument registers} replacing every case's arguments, for an entry whose
    # catalog parameter list omits a register the real callee reads (argued per entry).
    entry_args = {}
    weights = {}             # {entry: relative weight}; default 1 (bias toward the member's API)
    # auto_state: the member's own writable sections (from the retail link map) and
    # state_ranges persist; every other arena byte is a per-call input (see
    # seqdiff.layout_ranges). persist_ranges: arena ranges that are neither state nor
    # rewritten per step (rarely needed).
    auto_state = False
    state_ranges = ()        # (lo, hi, label): world the member owns and keeps between calls
    persist_ranges = ()
    # Lifecycle grammar (seqdiff.py --grammar F): {scenario: (phases, repeat)}. A phase is
    # (items, lo, hi): lo..hi calls, each to an item drawn at random ("entry", or
    # "entry[a0=1]" to draw only cases with those argument registers). The scenario
    # repeats 1..repeat times. Write legal call orders (init, start, ..., stop, deinit;
    # connect, ..., disconnect), not a bug's recipe; --noise mixes random calls in.
    grammar = {}
    initial = None           # entry or entry[aN=value] initial-case selector (as --initial)
    # Per-body cases intentionally start from a nonzero arena fill. A member whose
    # init entry does not overwrite all of its .bss/.data can instead begin each
    # sequence with its linked ELF state, while retaining the initial case's inputs.
    initial_state_from_image = False

    # Further members of the same archive linked with this one as one unit (their
    # bodies are entries and ledger sources too; seqdiff links them with `ld -r`).
    linked_with = ()

    def objects(self):
        return (self.member, *self.linked_with)

    def label(self):
        return f"{self.archive}({'+'.join(self.objects())})"

    def after_stub(self, machine, callback, cpu, args):
        """Runs after the family's stub handler (which records the call and may already
        have set a0); args are a0..a7 as the stub was entered. A member may model world
        that one external sets and another reads back. Keep such state in
        `machine._w*` attributes, so a sequence start and a skipped step undo it."""

    def sequence_cases(self, material):
        """{entry: [(args, arena bytes)]}: inputs only sequences use, appended after the
        entry's per-body cases (material: {entry: [(args, arena bytes)]}). For states a
        sequence builds that no per-body case needs, such as an argument naming a peer an
        earlier call added. They must stay in the body's real input domain."""
        return {}

    def world_writes(self):
        """[(arena offset, bytes)] written into both copies after every step's inputs:
        the world that init-time code outside the member sets up once (an OS adapter
        table pointer) and that a real sibling needs although the drawn case, written
        for a stubbed sibling, leaves it zero. A third element, a set of entry names,
        skips the write on those entries' steps (their own cases model that world)."""
        return ()

    def setup_callbacks(self, module):
        """Adjust the family's callback module in this process only (never the
        per-body verifier's): e.g. a stub model the family enables per target."""

    def step_writes(self, entry, memory):
        """[(arena offset, bytes)] written after a step's inputs, computed from the
        drawn case's arena (memory): keeps an input the case leaves free inside the
        domain the member's real siblings accept (see members3.PhyTsens)."""
        return ()

    def default_writes(self):
        """[(arena offset, bytes)] written into both copies on a step whose case left
        those bytes at the family's base fill (case_fill()), i.e. did not model them:
        a valid default for world a real sibling reads but the drawn case, written
        for a stubbed sibling, leaves as fill. A case that writes there keeps its
        own value."""
        return ()

    def case_fill(self):
        """The base arena fill every per-body case of the family starts from."""
        import cases
        return cases.INITIAL

    def material(self, material):
        """{entry: [(args, arena bytes)]} -> the same: adjust or add an entry's cases
        when its per-body cases, written for stubbed siblings, leave the world its
        real siblings read unset (argued per member)."""
        return material

    def entries(self):
        return sorted(n for n, t in TARGETS.items()
                      if t[0] in self.objects() and t[3] == self.family and n not in self.exclude
                      and n not in self.keep_stubbed)

    def member_data(self, name):
        return True

    def world_fill(self, machine, memory):
        """Fixture memory outside the arena, written once per sequence."""

    def prepare(self, obj, tool):
        """Adjust the extracted retail member object in place, as verify.build() does
        for the family (symbol renames the C relies on)."""

    def compile_flags(self, directory):
        """Extra candidate compile flags local to this member build."""
        return ()

    def normalize_trace(self, calls):
        """Return the externally observable part of a step's call trace."""
        return calls


# The MMIO the family's verify.Machine.run fills from the case's seed word (ARENA+0x890)
# before every per-body call. A sequence fills it once, from the initial case.
FAMILY_WORLD = {
    "wave21": ((0x60035000, 0x1000),),           # MAC timer word used by HostAP handlers
    "wave22": ((0x60035000, 0x1000),),           # MAC timer word used by scan handlers
    "wave27": ((0x60035000, 0x1000),),           # wave7 MMIO_BASE page: the MAC timer word
    "wave28": ((0x60035000, 0x1000),),           # MAC timer word used by connection-manager timers
    "wave31": ((0x60033000, 0x3000), (0x6001c000, 0x2000)),
    "wave39": ((0x60033000, 0x3000), (0x6001c000, 0x2000)),
    "wave40": ((0x60032000, 0x4000), (0x6001c000, 0x2000)),
    "wave41": ((0x60035000, 0x1000),),
    "wave42": ((0x60033000, 0x3000),),
    "wave45": ((0x60000000, 0x41000),),
    "wave46": ((0x60000000, 0x41000),),
}


class FamilyMember(Member):
    """A member configured from its family's defaults: auto_state (own sections
    persist, everything else is per-call input) and the family's seeded MMIO."""
    auto_state = True

    @property
    def world_ranges(self):
        """None for a family without an entry here: the harness then snapshots every
        region the family's Machine maps outside code, arena and stack, and leaves it
        as mapped (the family's per-call fill in verify.Machine.run is not applied;
        add the family to FAMILY_WORLD, or override world_fill, to seed it)."""
        if self.family in ("wave43", "wave44"):
            base = (0x60000000, 0x41000) if self.family == "wave44" else (0x60006000, 0x3B000)
            return (base, (0x600C0000, 0x1000), (0x3FC00000, 0x101000))
        return FAMILY_WORLD.get(self.family)

    def world_fill(self, machine, memory):
        if self.family not in FAMILY_WORLD and self.family not in ("wave43", "wave44"):
            return
        seed = bytes(memory[0x890:0x894])
        if self.family in ("wave22", "wave27", "wave28"):
            # verify.Machine.run mirrors the case's MAC timer word into MMIO_BASE.
            machine.cpu.mem_write(0x60035000, seed)
            return
        if self.family in ("wave43", "wave44"):
            import wave43_callbacks
            fill = wave43_callbacks.mmio_fill
            lo, size = self.world_ranges[0]
            machine.cpu.mem_write(lo, fill(machine.name, lo, size, seed))
            machine.cpu.mem_write(0x600C0000, fill(machine.name, 0x600C0000, 0x1000, seed))
            return
        for lo, size in FAMILY_WORLD[self.family]:
            machine.cpu.mem_write(lo, seed * (size // 4))


class PM(Member):
    """libpp.a(pm.o): power management (wave42)."""
    archive = "libpp.a"
    member = "pm.o"
    family = "wave42"
    representative = "pm_stop"
    # Steps write the per-body case's argument buffers (buf0..alloc_buf at +0x1000..+0x1700)
    # and the callback return slots (RET_MAP, +0x980 for 228 slots); never g_pm and the
    # other member globals, the osi/bof/mqf tables or the mesh flags.
    input_ranges = ((0x980, 0x980 + 4 * 228), (0x1000, 0x1500))
    regions = (
        (0x2000, 0x2248, "g_pm"),
        (0x2280, 0x22cc, "g_pm_cfg"),
        (0x22d0, 0x22e4, "beacon_monitor_data.0"),
        (0x22e8, 0x22f0, "beacon_monitor_tbtt_time.1"),
        (0x22f0, 0x22f4, "g_offchan_ready_cb"),
        (0x22f4, 0x22f8, "g_offchan_ready_ctx"),
        (0x22f8, 0x22fc, "g_pm_tx_null_func"),
        (0x2300, 0x2380, "g_pm_cnt"),
        (0x2400, 0x2438, "wDevCtrl"),
        (0x980, 0x980 + 4 * 228, "ret_slot"),
        (0x1000, 0x1200, "buf0"), (0x1200, 0x1400, "buf1"), (0x1400, 0x1500, "buf2"),
        (0x1500, 0x1600, "node"), (0x1600, 0x1700, "alloc_buf"),
        (0x2800, 0x2a00, "osi_tbl"), (0x2a00, 0x2a80, "bof_tbl"),
    )
    state_labels = ("g_pm", "g_pm_cfg", "beacon_monitor_data.0", "beacon_monitor_tbtt_time.1",
                    "g_offchan_ready_cb", "g_offchan_ready_ctx", "g_pm_tx_null_func")
    # pbus_rx_dco_cal is a libphy body graded in wave42's case block; it is not pm.o.
    exclude = ("pbus_rx_dco_cal",)
    world_ranges = ((0x60033000, 0x3000),)
    # The member's API and timer/event handlers (what libnet80211, pp and the timer task call)
    # are drawn 6x as often as internal helpers, so sequences reach started/sleeping states.
    weights = dict.fromkeys((
        "pm_attach", "pm_deattach", "pm_start", "pm_stop", "pm_set_sleep_type", "pm_update_params",
        "pm_on_beacon_rx", "pm_process_tim", "pm_rx_data_process", "pm_tx_data_process",
        "pm_tx_data_done_process", "pm_tx_null_data_done_process", "pm_send_nullfunc",
        "pm_on_tbtt", "pm_tbtt_process", "pm_go_to_sleep", "pm_go_to_wake", "pm_sleep", "pm_wake_up",
        "pm_wake_done", "pm_set_state", "pm_on_channel", "pm_off_channel", "pm_enable_beacon_monitor_timer",
        "pm_beacon_monitor_timeout_process", "pm_beacon_monitor_tbtt_timeout_process",
        "pm_sleep_delay_timeout_process", "pm_active_timeout_process", "pm_keep_alive_timeout_process",
        "pm_dream_timeout_process", "pm_disconnected_start", "pm_disconnected_stop",
        "pm_send_probe_start", "pm_send_probe_stop", "pm_on_probe_resp_rx",
        "pm_beacon_monitor_configure", "pm_beacon_monitor_init"), 6)

    # Legal orders, from libnet80211's use of pm.o: ic_pm_attach at wifi init; on connect
    # pm_beacon_monitor_configure (from the connect config), pm_beacon_monitor_init and
    # pm_start (ieee80211_sta new state RUN), then beacons, TIM, TBTT, data and timers
    # drive pm_set_state and the timeout handlers; pm_stop on disconnect; pm_deattach
    # at deinit. Disconnected power save brackets the idle period.
    RUNNING = ("pm_set_state", "pm_on_beacon_rx", "pm_process_tim", "pm_on_tbtt", "pm_tbtt_process",
               "pm_rx_data_process", "pm_tx_data_process", "pm_tx_data_done_process", "pm_send_nullfunc",
               "pm_tx_null_data_done_process", "pm_enable_beacon_monitor_timer",
               "pm_beacon_monitor_timeout_process", "pm_beacon_monitor_tbtt_timeout_process",
               "pm_sleep_delay_timeout_process", "pm_active_timeout_process", "pm_keep_alive_timeout_process",
               "pm_go_to_sleep", "pm_go_to_wake", "pm_wake_up", "pm_wake_done", "pm_on_channel", "pm_off_channel",
               "pm_send_probe_start", "pm_send_probe_stop", "pm_on_probe_resp_rx", "pm_set_sleep_type",
               "pm_update_params")
    grammar = {
        "connect": ((
            (("pm_attach",), 0, 1),
            (("pm_beacon_monitor_configure",), 1, 2),
            (("pm_beacon_monitor_init",), 1, 1),
            (("pm_start",), 1, 1),
            (RUNNING, 1, 10),
            (("pm_stop",), 1, 1),
            (("pm_deattach",), 0, 1),
        ), 3),
        "disconnected": ((
            (("pm_disconnected_start",), 1, 1),
            (("pm_dream_timeout_process", "pm_sleep_delay_timeout_process", "pm_set_sleep_type",
              "pm_go_to_sleep", "pm_wake_up"), 1, 6),
            (("pm_disconnected_stop",), 1, 1),
        ), 3),
    }

    def material(self, material):
        # pm_beacon_misc_process(frame) is a tail call of the member's own
        # pm_beacon_timestamp_statistic with the incoming a0 (retail: auipc t1; jr t1,
        # nothing set), which loads through it unless it is NULL (beqz a0, then
        # +0xc: lw a1,4(a0)). The catalog lists misc_process's parameters as `void`,
        # so its cases have no arguments and a0 was the register fill: every step
        # faulted (387 skipped, never compared). Its cases are now its callee's
        # domain: timestamp_statistic's three cases (NULL and two beacon frames),
        # plus its own arenas with a NULL frame.
        stat = material.get("pm_beacon_timestamp_statistic")
        misc = material.get("pm_beacon_misc_process")
        if stat and misc:
            material["pm_beacon_misc_process"] = list(stat) + [((0,), memory) for _, memory in misc]
        return material

    def world_fill(self, machine, memory):
        # As verify.Machine.run does for wave42 per call: MMIO seeded from ARENA+0x890.
        seed = bytes(memory[0x890:0x894])
        machine.cpu.mem_write(0x60033000, seed * (0x3000 // 4))


class LMAC(Member):
    """libpp.a(lmac.o): lower MAC, TX completion (wave39). Entry points include
    lmacTxDone, lmacProcessTxComplete, lmacProcessTxSuccess, the retry/timeout/error
    handlers and lmacTxFrame/lmacSetTxFrame."""
    archive = "libpp.a"
    member = "lmac.o"
    family = "wave39"
    # lmac_record_txtime: the family handler then records wDev_ftm_record_t1t4 with all
    # seven argument registers for every caller (wave39_callbacks.FTM_T1T4_FULL_TARGETS).
    representative = "lmac_record_txtime"
    # Inputs: the frame being sent or completed and its descriptors (eb/eb2, tx_ctrl,
    # desc, hdr, ampdu, trc, sched at +0x1200..+0x1700; eb3/eb4, ftm and cfg buffers at
    # +0x1800..+0x1b00) and the callback return slots. State that persists: lmac's
    # globals (+0x2000..), the AC instance array lmacInit/our_instances_ptr point at
    # (+0x1000..+0x11e0) and pp's pTxRx block (+0x1700..+0x1800).
    input_ranges = ((0x980, 0x980 + 4 * 78), (0x1200, 0x1700), (0x1800, 0x1b00))
    regions = (
        (0x2000, 0x2030, "lmacConfMib"),
        (0x2040, 0x2043, "g_txop_queue_status"),
        (0x2044, 0x2045, "g_pp_tx_pkt_num"),
        (0x2048, 0x2049, "txopstart_index"),
        (0x2050, 0x2054, "our_instances_ptr"),
        (0x205c, 0x2060, "pTxRx"),
        (0x2060, 0x2061, "offchan_tx_progress_in(w39)"),
        (0x2080, 0x20b0, "our_tx_eb"),
        (0x20c0, 0x20f0, "our_wait_eb"),
        (0x2100, 0x2200, "g_lmac_cnt"),
        (0x1000, 0x11e0, "ac[]"),
        (0x1700, 0x1800, "pTxRx_block"),
        (0x3d68, 0x3d69, "offchan_tx_progress_in"),
        (0x980, 0x980 + 4 * 78, "ret_slot"),
        (0x1200, 0x1280, "eb"), (0x1280, 0x1300, "eb2"), (0x1300, 0x13c0, "tx_ctrl"),
        (0x13c0, 0x1400, "desc"), (0x1400, 0x1480, "hdr"), (0x1480, 0x1500, "ampdu"),
        (0x1500, 0x1600, "trc"), (0x1600, 0x1700, "sched"), (0x1800, 0x1900, "buf1800"),
        (0x1900, 0x1980, "eb3"), (0x1980, 0x1a00, "eb4"), (0x1a00, 0x1b00, "buf1a00"),
    )
    state_labels = ("lmacConfMib", "g_txop_queue_status", "g_pp_tx_pkt_num", "txopstart_index",
                    "our_tx_eb", "our_wait_eb", "g_lmac_cnt", "ac[]", "pTxRx_block")
    world_ranges = ((0x60033000, 0x3000), (0x6001c000, 0x2000))
    # Retail hal_mac.o hal_mac_tx_config_timeout reads only a0 (config) and a1 (timeout):
    # lbu a4,4(a0); ... slli a1,a1,0x14 ... ; li a0,0; ret. wave39 ARITY records 3, and
    # lmacSetTxFrame's mesh path leaves whatever its real callees left in a2.
    arity = {"hal_mac_tx_config_timeout": 2}
    # lmacInit and the AC parameters at start; frames queued and sent, then completed
    # (success, retry, timeout and error paths); transmit stopped/disabled at the end.
    grammar = {
        "tx": ((
            (("lmacInit",), 1, 1),
            (("lmacInitAc", "lmacSetAcParam", "esp_wifi_internal_set_retry_counter", "esp_wifi_internal_set_rts",
              "esp_wifi_internal_set_msdu_lifetime"), 0, 3),
            (("lmacTxFrame", "lmacSetTxFrame", "lmacRequestTxopQueue", "GetAccess", "lmacTxDone",
              "lmacProcessTxComplete", "lmacProcessTxSuccess", "lmacProcessTxError", "lmacProcessTxRtsError",
              "lmacProcessTxTimeout", "lmacProcessAckTimeout", "lmacProcessCtsTimeout", "lmacProcessCollisions",
              "lmacProcessShortRetryFail", "lmacProcessLongRetryFail", "lmacProcessTxopSuccess",
              "lmacProcessTxopQComplete", "lmacRetryTxFrame", "lmacPostTxComplete", "lmacRxDone",
              "lmacProcessAllTxTimeout", "lmacDiscardAgedMSDU", "lmacReleaseTxopQueue"), 1, 14),
            (("lmacStopTransmit", "lmacDisableTransmit", "lmac_stop_hw_txq"), 1, 2),
        ), 2),
    }
    weights = dict.fromkeys((
        "lmacTxDone", "lmacProcessTxComplete", "lmacProcessTxSuccess", "lmacProcessTxError",
        "lmacProcessTxRtsError", "lmacProcessTxTimeout", "lmacProcessAckTimeout", "lmacProcessCtsTimeout",
        "lmacProcessCollisions", "lmacProcessShortRetryFail", "lmacProcessLongRetryFail",
        "lmacProcessTxopSuccess", "lmacProcessTxopQComplete", "lmacTxFrame", "lmacSetTxFrame",
        "lmacRetryTxFrame", "lmacPostTxComplete", "lmacInit", "lmacStopTransmit", "lmacDisableTransmit",
        "lmacRxDone", "lmacProcessAllTxTimeout"), 6)

    def world_fill(self, machine, memory):
        # As verify.Machine.run does for wave31/wave39 per call.
        seed = bytes(memory[0x890:0x894])
        machine.cpu.mem_write(0x60033000, seed * (0x3000 // 4))
        machine.cpu.mem_write(0x6001c000, seed * (0x2000 // 4))

    def prepare(self, obj, tool):
        import subprocess
        # verify.build(): the C names lmac.o's file-local offchan_in_progress
        # lmac_offchan_in_progress, and calls the local alias lmacDebugTxDrop by its
        # global name dbg_cnt_lmac_drop.
        subprocess.run([tool("objcopy"), "--redefine-sym=offchan_in_progress=lmac_offchan_in_progress",
                        "--redefine-sym=lmacDebugTxDrop=dbg_cnt_lmac_drop", obj], check=True)


class TRC(FamilyMember):
    """libpp.a(trc.o): transmit rate control (wave31): per-station rate tables,
    AMPDU/PER thresholds, the rate-adaptation update and the fixed-rate path."""
    archive = "libpp.a"
    member = "trc.o"
    family = "wave31"
    representative = "trc_init"
    # The rate state lives in the per-station trc objects the case family places at
    # +0x1000 (three of 136 bytes: g_per_conn_trc[] points at trc_obj, +136, +272) and
    # in g_per_conn_trc[] itself (+0x2b80, 19 slots, written by rc_enable_trc and
    # rc_disable_trc). Both persist, so rcUpdateTxDone/rcUpdateRxDone/rcUpSched/
    # rcLowerSched act on the station that rc_enable_trc set up earlier in the sequence.
    state_ranges = ((0x1000, 0x1198, "trc_obj[3]"), (0x2b80, 0x2bcc, "g_per_conn_trc"))
    # A station's rate control: trc_init at pp init; rc_enable_trc on association (or
    # rcAttach); TX/RX completion and AMPDU events while connected; trc_onDisconnect /
    # rc_disable_trc on leaving. Scans bracket with trc_onScanStart/Done.
    grammar = {
        "station": ((
            (("trc_init",), 0, 1),
            (("rc_enable_trc", "rcAttach"), 1, 2),
            (("rcUpdateTxDone", "rcUpdateTxDoneAmpdu2", "rcUpdateRxDone", "rcUpdateRate", "rcGetSched",
              "rcGetAmpduSched", "rcUpSched", "rcLowerSched", "rcReachRetryLimit", "rcTxUpdatePer",
              "trc_onPPTxDone", "trc_onAmpduOp", "trc_SetTxAmpduState", "trcAmpduSetState", "rcUpdatePhyMode",
              "trc_update_def_rate", "rc_set_per_conn_fix_rate", "rcUpdateAckSnr", "rcSetTxAmpduLimit",
              "rcUpdateAMPDUParam", "trc_update_ifx_phy_mode"), 1, 12),
            (("trc_onScanStart",), 0, 1),
            (("rcUpdateTxDone", "rcGetSched", "trc_onPPTxDone"), 0, 3),
            (("trc_onScanDone",), 0, 1),
            (("trc_onDisconnect", "rc_disable_trc", "rc_disable_trc_by_interface"), 1, 1),
            (("trc_deinit",), 0, 1),
        ), 3),
    }
    weights = dict.fromkeys((
        "trc_init", "trc_deinit", "rcAttach", "rc_enable_trc", "rc_disable_trc", "rc_disable_trc_by_interface",
        "rcUpdateTxDone", "rcUpdateTxDoneAmpdu2", "rcUpdateRxDone", "rcUpdateRate", "rcUpdatePhyMode",
        "rcGetSched", "rcGetAmpduSched", "rcUpSched", "rcLowerSched", "rcReachRetryLimit", "rcTxUpdatePer",
        "rc_set_fix_rate", "rc_set_per_conn_fix_rate", "trc_onPPTxDone", "trc_onDisconnect", "trc_onScanStart",
        "trc_onScanDone", "trc_onAmpduOp", "trc_update_def_rate", "trc_set_80211_tx_rate"), 6)

    def prepare(self, obj, tool):
        import subprocess
        # verify.build(): the C names trc.o's constprop clones by their base names.
        subprocess.run([tool("objcopy"), "--redefine-sym=trcResumeAmpdu.constprop.0=trcResumeAmpdu",
                        "--redefine-sym=trcStopAmpdu.constprop.0=trcStopAmpdu", obj], check=True)


class RateControl(FamilyMember):
    """libpp.a(rate_control.o): RC_* basic-rate and duration helpers (wave31)."""
    archive = "libpp.a"
    member = "rate_control.o"
    family = "wave31"
    representative = "RC_SetBasicRate"
    # RC_GetCtsTime, RC_GetAckTime and RC_GetBlockAckTime call the member's own
    # RC_GetDuration, which reads the rate table through our_controls_ptr
    # (+0x3420; retail: lui a5,0x403; lw a5,1056(a5); lw a4,0(a5+rate*8)). Per-body
    # grading stubs RC_GetDuration, so their cases leave the pointer 0 and every call
    # faulted (36,536 skipped steps, RC_GetCtsTime never compared). The pointer and the
    # 64-entry table belong to pp's init, not to a call: they persist, seeded from
    # RC_GetDuration's own case (the initial state).
    persist_ranges = ((0x3420, 0x3424), (0x1000, 0x1200))
    initial = "RC_GetDuration"


class EsfBuf(FamilyMember):
    """libpp.a(esf_buf.o): the esf_buf allocator (wave31): setup/setdown of the static
    pools, alloc/recycle through the per-type handlers, the dynamic path."""
    archive = "libpp.a"
    member = "esf_buf.o"
    family = "wave31"
    representative = "esf_buf_setup"
    weights = dict.fromkeys(("esf_buf_setup", "esf_buf_setup_static", "esf_buf_setup_for_mesh", "esf_buf_setdown",
                             "esf_buf_alloc", "esf_buf_recycle", "esf_buf_alloc_dynamic", "esf_buf_free_static"), 6)
    # esf_buf_setup at pp init (static pools; the mesh variant when mesh is on), then
    # alloc/recycle traffic, esf_buf_setdown at deinit; repeated (Wi-Fi stop/start).
    grammar = {
        "pools": ((
            (("esf_buf_setup", "esf_buf_setup_static", "esf_buf_setup_for_mesh"), 1, 1),
            (("esf_buf_alloc", "esf_buf_recycle", "esf_buf_alloc_dynamic", "esf_buf_free_static",
              "esf_buf_alloc_default_handler", "esf_buf_recycle_default_handler"), 1, 12),
            (("esf_buf_setdown",), 1, 1),
        ), 3),
    }


class HalMac(FamilyMember):
    """libpp.a(hal_mac.o): MAC HAL register programming (wave31)."""
    archive = "libpp.a"
    member = "hal_mac.o"
    family = "wave31"
    representative = "hal_mac_tx_config_timeout"

    def material(self, material):
        # hal_mac_tx_set_ppdu(txq, htsig) calls the member's own mac_tx_set_plcp0,
        # mac_tx_set_duration and mac_tx_set_pti on txq (retail: mv s0,a0; call
        # mac_tx_set_plcp0; ... call mac_tx_set_duration; ... call mac_tx_set_pti).
        # Its one per-body case stubs them and leaves txq as the arena fill, so the
        # real mac_tx_set_plcp0 faulted at its second load (+0x6: lw a5,4(a4) with
        # a4 = txq->eb = fill): 2,846 skipped steps, never compared. Its cases are now
        # mac_tx_set_plcp0's 20 txq/eb/flags/rate setups, completed with what the
        # other two read: eb+4 is the data descriptor (duration: lw 4(eb) -> desc,
        # lw 4(desc) -> header; plcp0 keeps only its low 20 bits), the header's
        # duration field, and the PTI byte at cb+32 (mac_tx_set_pti's cases).
        from struct import pack
        plcp0 = material.get("mac_tx_set_plcp0")
        if not plcp0 or "hal_mac_tx_set_ppdu" not in material:
            return material
        txq, eb, cb, desc, hdr = 0x1000, 0x1040, 0x10c0, 0x1180, 0x11c0
        cases = []
        for i, (args, memory) in enumerate(plcp0):
            mem = bytearray(memory)
            for off, data in ((eb + 4, pack("<I", ARENA + desc)), (desc + 4, pack("<I", ARENA + hdr)),
                              (hdr, pack("<HHHHHH", 0, 0x1234 + i, 0, 0, 0, 0x5678)),
                              (cb + 32, pack("<BBH", (2, 10)[i & 1], 0, 0x123))):
                mem[off:off + len(data)] = data
            cases.append(((ARENA + txq, ARENA + 0x1100), bytes(mem)))
        material["hal_mac_tx_set_ppdu"] = cases
        return material
    grammar = {
        "mac": ((
            (("hal_init", "hal_mac_init", "mac_txrx_init"), 1, 2),
            (("hal_enable_mac", "hal_mac_rx_enable", "mac_rxbuf_init", "mac_last_rxbuf_init", "hal_mac_rx_set_base",
              "hal_mac_set_addr", "hal_mac_set_bssid", "hal_mac_txq_enable", "hal_mac_tx_config_edca",
              "hal_mac_tx_config_timeout", "hal_mac_tsf_set_time", "hal_mac_tsf_reset", "hal_enable_sta_beacon_filter",
              "hal_set_sta_beacon_filter", "hal_mac_interrupt_get_event", "hal_mac_interrupt_clr_event",
              "hal_mac_set_rxq_policy", "hal_mac_rx_set_policy", "hal_mac_txq_disable", "hal_mac_clr_bssid",
              "hal_disable_sta_beacon_filter", "hal_mac_enable_low_rate", "hal_mac_disable_low_rate"), 1, 12),
            (("hal_mac_rx_disable", "hal_disable_mac", "mac_rxbuf_disable"), 1, 2),
            (("hal_mac_deinit", "hal_deinit"), 0, 1),
        ), 3),
    }


class WDev(FamilyMember):
    """libpp.a(wdev.o): wDev RX/TBTT/key/promiscuous control (wave40)."""
    archive = "libpp.a"
    member = "wdev.o"
    family = "wave40"
    representative = "wdev_data_init"
    weights = dict.fromkeys(("wdev_funcs_init", "wdev_funcs_deinit", "wdev_data_init", "wDev_Rxbuf_Init",
                             "wDev_Rxbuf_Deinit", "wdev_mac_sleep_init", "wdev_mac_sleep_deinit", "wdev_mac_sleep",
                             "wdev_mac_wakeup", "wDev_ProcessFiq", "wdev_process_tbtt", "wdev_set_promis",
                             "wDev_Insert_KeyEntry", "wDev_remove_KeyEntry", "wDev_remove_KeyEntry_all_cnx",
                             "wDev_SetCurChannel", "wDev_Set_Beacon_Int", "wDev_Reset_TBTT"), 6)
    # wdev_funcs_init / wdev_data_init / wDev_Rxbuf_Init at Wi-Fi start; interrupts,
    # RX, TBTT, keys and promiscuous mode while running; Rxbuf_Deinit and
    # wdev_funcs_deinit at stop. MAC sleep has its own init/deinit bracket.
    grammar = {
        "running": ((
            (("wdev_funcs_init",), 1, 1),
            (("wdev_data_init",), 0, 1),
            (("wDev_Rxbuf_Init",), 1, 1),
            (("wDev_ProcessFiq", "wdevProcessRxSucDataAll", "wDev_ProcessRxSucData", "wdev_process_tbtt",
              "wdev_process_tsf_timer", "wdev_process_beacon_filter", "wDev_Insert_KeyEntry",
              "wDev_remove_KeyEntry", "wDev_remove_KeyEntry_all_cnx", "wdev_set_promis", "wdev_set_promis_filter",
              "wdev_set_promis_ctrl_filter", "wDev_SetCurChannel", "wDev_Set_Beacon_Int", "wDev_Reset_TBTT",
              "wDev_AppendRxBlocks", "wDev_IndicateFrame", "wdev_set_csi_rx_cb", "wdev_csi_rx_process",
              "wDev_enable_low_rate", "wDev_disable_low_rate"), 1, 12),
            (("wDev_Rxbuf_Deinit",), 1, 1),
            (("wdev_funcs_deinit",), 0, 1),
        ), 2),
        "sleep": ((
            (("wdev_mac_sleep_init",), 1, 1),
            (("wdev_mac_sleep", "wdev_mac_wakeup", "wdev_mac_reg_store", "wdev_mac_reg_load", "wdev_bank_store",
              "wdev_bank_load", "wdev_mac_special_reg_store", "wdev_mac_special_reg_load"), 1, 8),
            (("wdev_mac_sleep_deinit",), 1, 1),
        ), 3),
    }


class PP(FamilyMember):
    """libpp.a(pp.o): ppTask, the TX/RX queue and event dispatch (wave41)."""
    archive = "libpp.a"
    member = "pp.o"
    family = "wave41"
    representative = "ppTask"
    # g_net80211_tx_func (stub cb_net80211_tx) takes no arguments: retail
    # pp_process_hmac_waiting_txq tail-calls it with config_is_cache_tx_buf_enabled's
    # a0 (lw a5,1664(a5); jr a5) and ppTask calls it with nothing set (+0x14c:
    # lw a5,1664(s5); jalr a5). wave27 records the registered callee,
    # ieee80211_output_pending_eb, with no arguments. wave41's default records 4.
    # Retail wdev.o wDev_AppendRxBlocks reads only a0/a1: it writes a2 (+0xa lui a2)
    # and a3 (+0x14 addi a3,s1,-733, the wifi_assert line) before any read of them.
    # The fixed argregs.py is inexact for it (indirect calls in the assert and
    # wdev_record_rx_linked_list), so wave41's 4 stood, and ppRecycleRxPkt's
    # leftover a3 (retail junk, C 128) showed as a trace difference.
    arity = {"cb_net80211_tx": 0, "wDev_AppendRxBlocks": 2}

    def world_writes(self):
        # The station's AMPDU length limits in its trc object (trc.o's rate control
        # sets them per peer; wave41 places the object at +0x1800). ppCalTxAMPDULength
        # calls the member's own ppCheckTxAMPDUlength with eb->trc (+0x1e: lw s5,36(s0);
        # mv a0,s5; call ppCheckTxAMPDUlength), which compares the frame length with
        # lhu 122(trc) and lhu 124(trc) (+0x38, +0x4e). Per-body cases of
        # ppCalTxAMPDULength stub the check and zero the trc object, so the real check
        # rejected the head frame and ppCalTxAMPDULength then stored through its empty
        # local list (+0x11c: lw a4,8(s8); sw zero,8(a4), with s8 = sp+32 and
        # 8(s8) = 0): every step faulted, never compared. ppCheckTxAMPDUlength's own
        # cases set these limits, so they are exempt. 65535 is the largest A-MPDU
        # length an HT peer can advertise; the cases' frames carry descriptor
        # lengths up to 0x2188 (low 14 bits of the first word, +0x32: slli/srli 0x12).
        from struct import pack
        return ((0x1800 + 122, pack("<HH", 0xffff, 0xffff), {"ppCheckTxAMPDUlength"}),)

    def material(self, material):
        # ppCalTxAMPDULength copies the frame's BA window from eb+27 into the queue's
        # TxRxCxt slot (+0x86: lbu a4,27(s0); sb a4,47(a5)), and the real
        # ppCheckTxAMPDUlength rejects any frame whose sequence offset is not below it
        # (+0xa6: lbu a5,47(a5); bgeu a2,a5 -> return 0). Eleven of its cases leave
        # eb+27 zero (eb is zeroed; per-body grading stubs the check), a window no
        # A-MPDU session has, so the head frame was rejected and retail stored
        # through its empty local list. Those cases get a window of 8 frames.
        # An accepted frame then reaches the real ppAssembleAMPDU, which asserts
        # (wifi_log, then +0x5a: j . ) unless the frame's rate byte (tx_ctrl+12, eb+44
        # -> tx_ctrl) is an HT MCS, 16..31 (its own cases use 16 and 31); the zeroed
        # tx_ctrl blocks of these cases give rate 0, so both blocks get MCS0 (16).
        cases = material.get("ppCalTxAMPDULength")
        if cases:
            eb, ctrls = 0x1000, (0x1180, 0x1680)
            out = []
            for args, memory in cases:
                mem = bytearray(memory)
                if not mem[eb + 27]:
                    mem[eb + 27] = 8
                for ctrl in ctrls:
                    if not 16 <= mem[ctrl + 12] <= 31:
                        mem[ctrl + 12] = 16
                out.append((args, bytes(mem)))
            material["ppCalTxAMPDULength"] = out
        return material

    # pp_attach and the callback registrations at init, the task created, then TX
    # queueing/processing, TX done and RX through ppTask's events; pp_deattach at deinit.
    weights = dict.fromkeys(("pp_attach", "pp_deattach", "ppTask", "pp_post", "ppTxPkt", "ppProcessTxQ",
                             "ppProcTxDone", "ppRxPkt", "ppEnqueueRxq", "ppEnqueueTxDone", "ppDequeueTxQ",
                             "ppInitTxq", "ppClearTxq", "ppClearAlldataTxq_ifx", "ppRegisterTxCallback",
                             "ppUnregisterTxCallback", "pp_register_tx_cb", "pp_unregister_tx_cb",
                             "ppEnableQueue", "ppDisableQueue", "pp_stop_sw_txq"), 6)
    grammar = {
        "traffic": ((
            (("pp_attach",), 0, 1),
            (("ppInitTxq",), 0, 1),
            (("pp_register_net80211_tx_cb", "pp_register_config_cb", "pp_register_timer_cb", "pp_register_tx_cb",
              "ppRegisterTxCallback", "ppRegisterRxCallback", "ppRegisterTxDoneUserActionCallback",
              "pp_register_michael_mic_failure_cb", "ppRegisterPromisRxCallback"), 1, 4),
            (("ppTxPkt", "ppProcessTxQ", "ppProcTxDone", "ppEnqueueTxDone", "ppRxPkt", "ppEnqueueRxq", "pp_post",
              "ppTask", "ppDequeueTxQ", "ppProcessWaitQ", "ppProcessWaitingQueue", "ppTxqUpdateBitmap",
              "ppEnableQueue", "ppDisableQueue", "ppResumeTxAMPDU", "ppPauseTxAMPDU", "ppSetInterface",
              "pp_coex_tx_request", "pp_coex_tx_release", "ppProcessLifeTime"), 1, 12),
            (("pp_stop_sw_txq", "ppClearTxq", "ppClearAlldataTxq_ifx"), 1, 2),
            (("ppUnregisterTxCallback", "pp_unregister_tx_cb"), 0, 2),
            (("pp_deattach",), 0, 1),
        ), 2),
    }


class CoexScheme(FamilyMember):
    """libcoexist.a(coexist_scheme.o): the coexistence scheduler (wave45): init/deinit,
    phase and period bookkeeping, status bits, the timeout/restart processing."""
    archive = "libcoexist.a"
    member = "coexist_scheme.o"
    family = "wave45"
    representative = "coex_schm_init"
    weights = dict.fromkeys(("coex_schm_init", "coex_schm_deinit", "coex_schm_register_callback",
                             "coex_schm_status_bit_set", "coex_schm_status_bit_clear", "coex_schm_status_change",
                             "coex_schm_change_phase", "coex_schm_timeout_process", "coex_schm_process_restart",
                             "coex_schm_interval_set", "coex_schm_flexible_period_set",
                             "coex_schm_curr_phase_idx_set", "coex_wifi_channel_set"), 6)
    # coex_schm_init at coex init, callbacks registered, then status changes (Wi-Fi and
    # BT states), phase changes and the period timer; coex_schm_deinit at deinit.
    grammar = {
        "scheduler": ((
            (("coex_schm_init",), 1, 1),
            (("coex_schm_register_callback", "coex_register_wifi_channel_change_callback"), 0, 2),
            (("coex_schm_status_bit_set", "coex_schm_status_bit_clear", "coex_schm_status_change",
              "coex_schm_change_phase", "coex_schm_timeout_process", "coex_schm_process_restart",
              "coex_schm_interval_set", "coex_schm_flexible_period_set", "coex_schm_curr_phase_idx_set",
              "coex_wifi_channel_set", "coex_schm_curr_phase_get", "coex_schm_curr_period_get"), 1, 12),
            (("coex_schm_deinit",), 1, 1),
        ), 3),
    }


class CoexCore(FamilyMember):
    """libcoexist.a(coexist_core.o): request/release arbitration (wave45)."""
    archive = "libcoexist.a"
    member = "coexist_core.o"
    family = "wave45"
    representative = "coex_core_init"
    weights = dict.fromkeys(("coex_core_pre_init", "coex_core_init", "coex_core_enable", "coex_core_disable",
                             "coex_core_deinit", "coex_core_request", "coex_core_release", "coex_core_pti_set",
                             "coex_core_register_start_cb"), 6)
    grammar = {
        "arbitration": ((
            (("coex_core_pre_init",), 0, 1),
            (("coex_core_init",), 1, 1),
            (("coex_core_register_start_cb",), 0, 1),
            (("coex_core_enable",), 1, 1),
            (("coex_core_request", "coex_core_release", "coex_core_pti_set", "coex_core_status_get",
              "coex_core_event_duration_get", "coex_core_timer_idx_get"), 1, 12),
            (("coex_core_disable",), 1, 1),
            (("coex_core_deinit",), 0, 1),
        ), 3),
    }


class PhyInit(FamilyMember):
    """libphy.a(phy_init.o): RF calibration data (backup/recovery/check) and init (wave44)."""
    archive = "libphy.a"
    member = "phy_init.o"
    family = "wave44"
    # Retail phy_tx_cal.o txiq_cal_init never reads a1: its early-return path
    # (+0x18 bltz -> .L94, +0x96 ret) passes only a0 through, and the main path
    # writes a1 (+0x38 lui a1 / +0x48 addi a1) before its first call. bb_init
    # calls it with tx_pwctrl_init's leftover a1 (retail 1, C a stack word). The
    # fixed argregs.py (84542c96) reads the whole body and is inexact here (indirect
    # calls beneath rfcal_txiq), so wave44's default of 2 registers stood.
    arity = {"txiq_cal_init": 1}
    representative = "rf_cal_data_backup"
    # rf_cal_data_backup(cal_data) takes the calibration buffer in a0 and passes it on:
    # retail is `li a1,1; call phy_rfcal_data_sub; li a0,0; ret`, and the real
    # phy_rfcal_data_sub stores through it (+0x38: sb a4,-1(a0) with a0 = base + 12..856).
    # Its callers pass the buffer (register_chipv7_phy, esp_wr_cal_data:
    # rf_cal_data_backup(cal_data)), but catalog.py lists its parameters as `void`, so
    # its cases have no arguments and a0 was the machine's register fill (0 on the
    # first step): every step faulted (13,098 skipped, never compared). Give it the
    # family's calibration buffer, the a0 its siblings' cases pass (register_chipv7_phy,
    # phy_rfcal_data_sub, rf_cal_data_recovery: ARENA+0x3720).
    entry_args = {"rf_cal_data_backup": (ARENA + 0x3720,)}
    # register_chipv7_phy (full init and calibration) or the wakeup path, then the
    # calibration data checked, backed up and recovered, RF closed; repeated (sleep/wake).
    grammar = {
        "calibration": ((
            (("register_chipv7_phy_init_param",), 0, 1),
            (("register_chipv7_phy", "ram1_phy_wakeup_init", "rf_init", "bb_init"), 1, 2),
            (("phy_rfcal_data_check", "phy_rfcal_data_check_value", "phy_rfcal_data_sub", "rf_cal_data_backup",
              "rf_cal_data_recovery", "rf_cal_level_check", "get_txcap_data", "phy_set_mac_data"), 1, 6),
            (("ram1_phy_close_rf",), 0, 1),
        ), 3),
    }


class PhyTxCal(FamilyMember):
    """libphy.a(phy_tx_cal.o): TX DC/IQ/power-control calibration (wave43)."""
    archive = "libphy.a"
    member = "phy_tx_cal.o"
    family = "wave43"
    representative = "tx_pwctrl_init"

    def material(self, material):
        # txdc_cal_init(buf, mode, config, enable) hands buf to the member's own
        # txdc_cal_v70 (+0x2e: mv s4,a0 ... mv a0,s4; call txdc_cal_v70), which stores
        # the DC results through it. Its callers pass a calibration buffer (retail
        # bb_init: addi a0,s0,292; li a1,15; li a2,32; li a3,0; call txdc_cal_init),
        # but the catalog's generic integer cases give buf = 0..0xffffffff, so the real
        # txdc_cal_v70 faulted on every step (+0x180 store; 11,782 skipped, never
        # compared). a0 becomes txdc_cal_v70's own case buffer (ARENA+0x1020); the
        # mode/config/enable registers keep their values.
        cases = material.get("txdc_cal_init")
        if cases:
            material["txdc_cal_init"] = [((ARENA + 0x1020, *args[1:]), memory) for args, memory in cases]
        return material
    grammar = {
        "calibration": ((
            (("tx_pwctrl_init", "bt_tx_pwctrl_init", "tx_cap_init", "txdc_cal_init", "txiq_cal_init"), 1, 3),
            (("tx_pwctrl_init_cal", "txdc_cal_v70", "rfcal_txiq", "rfcal_txcap", "rfcal_pwrctrl", "bt_txdc_cal",
              "bt_txiq_cal", "pwdet_code_cal", "pwdet_ref_code", "tx_ict_stg0_cal", "txiq_cover",
              "txiq_get_mis_pwr", "get_power_atten", "bt_txpwr_freq"), 1, 8),
        ), 3),
    }


class Output(FamilyMember):
    """libnet80211.a(ieee80211_output.o): the TX/output path (wave27)."""
    archive = "libnet80211.a"
    member = "ieee80211_output.o"
    family = "wave27"
    representative = "ieee80211_output_init"

    def world_writes(self):
        # The case family's osi_base (case_families/wave27.py): g_osi_funcs_p -> the
        # table at +0x3200 with the lock/unlock/pti and timer slots. The esp_wifi_internal_tx,
        # ieee80211_output and *_construct cases omit it because per-body grading stubs
        # ieee80211_output_do and friends; the real ones read it at once (retail
        # ieee80211_output_do +0x76: lw a5,-1984(s4) <g_osi_funcs_p>; lw a5,84(a5)), so
        # 13 entries faulted on every step without it.
        import struct
        import wave27_callbacks as w27
        tbl = 0x3200
        cb = w27.CALLBACK_ADDRS
        return ((0x840, struct.pack("<I", ARENA + tbl)),
                (tbl + 84, struct.pack("<I", cb["osi_lock_cb"])), (tbl + 88, struct.pack("<I", cb["osi_unlock_cb"])),
                (tbl + 424, struct.pack("<I", cb["osi_pti_cb"])), (tbl + 224, struct.pack("<I", cb["osi_timer_arm_cb"])),
                (tbl + 228, struct.pack("<I", cb["osi_timer_disarm_cb"])), (0x3608, struct.pack("<I", 0x403700)))
    def default_writes(self):
        # A valid g_ic/stub world for the frame constructors, used only where the drawn
        # case left the base fill (Member.default_writes). Per-body grading stubs the
        # siblings that read it (ieee80211_vnd_ie_size.part.0, ieee80211_get_robustmgtframe,
        # ieee80211_alloc_proberesp, ...), so those cases never wrote it; in a sequence
        # the real siblings run and retail faulted on every draw of the nine
        # *_construct/*_alloc*/send_probe* entries.
        import struct
        import wave27_callbacks as w27
        ic = 0x20
        p = lambda v: struct.pack("<I", v)
        # Arena space no wave27 case writes. The buffer is where the family's
        # getmgtframe/getbcnframe handler points the frame (arena+0x2a00+hdrlen), so the
        # constructors' length checks (body = frm - (desc->buf + 24)) measure the frame.
        eb, desc, txdesc, buf, ch = 0x3180, 0x31c0, 0x3200, 0x2a00, 0x3220
        ret = lambda name: w27.RET_MAP[name] - ARENA
        out = []
        # ieee80211_vnd_ie_size.part.0 (retail +0x0..+0x32): lw a3,0(g_ic+(type+20)*8);
        # beqz a3; lw a2,4(a3) ... and lw a5,164(g_ic+type*8); beqz a5; lw a4,4(a5):
        # the two vendor-IE pointers per type 0..5. Default: none installed.
        out += [(ic + 160 + 4 * i, p(0)) for i in range(12)]
        # ieee80211_get_robustmgtframe -> ieee80211_getmgtframe (stub): the frame buffer.
        # deauth/disassoc_construct then read eb+44 (retail +0x28: lw a3,44(a0); lw a5,0(a3)),
        # the constructors eb+4 -> desc and desc+4 -> the frame body.
        out += [(ret("ieee80211_getmgtframe"), p(ARENA + eb)), (ret("ieee80211_getbcnframe"), p(ARENA + eb)),
                (eb + 4, p(ARENA + desc)), (eb + 20, struct.pack("<H", 24)), (eb + 44, p(ARENA + txdesc)),
                (desc + 4, p(ARENA + buf)), (txdesc, p(0))]
        # alloc_proberesp/beacon_construct: chm_get_home_channel returns the home channel
        # object (retail alloc_proberesp +0x5e: lbu a0,0(a0)); channel 6.
        out += [(ret("chm_get_home_channel"), p(ARENA + ch)), (ch, b"\x06\x00\x00\x00"),
                (ret("chm_get_chan_info"), p(0))]
        # alloc_proberesp/beacon_alloc with a protected VAP (vap+316 nonzero; retail
        # alloc_proberesp +0x8e: lw a5,436(g_ic); lw a5,44(a5); jalr a5): the WPA
        # callback table, its IE getter (wpa_cb_1) returning no IE by default.
        wpa = 0x3100
        out += [(ic + 436, p(ARENA + wpa)), (wpa + 44, p(w27.CALLBACK_ADDRS["wpa_cb_1"])),
                (ret("wpa_cb_1"), p(0))]
        # ieee80211_add_beacon_app_ies (retail +0x6: lw a1,636(a1); beqz a1; lhu a2,0(a1)):
        # no application IE installed.
        out += [(ic + 636, p(0))]
        # The other g_ic IE/extension pointers the constructors test before use
        # (alloc_proberesp +0xf8: lw a4,100(g_ic); beqz a4; lhu t1,0(a4); then
        # lw a6,116(g_ic), the mesh function table; 136/144 vendor elements; 640 the
        # probe-response application IE): none installed, mesh off.
        out += [(ic + off, p(0)) for off in (100, 116, 136, 144, 640)]
        # The SoftAP SSID in wifi NVS (+872 length word, +876 bytes; the probe-response
        # and beacon builders memcpy it into the frame): a fill length overran the
        # frame (send_proberesp -> alloc_proberesp memcpy write fault) or tripped the
        # length asserts. Default: a 4-byte SSID, beacon interval 100.
        nvs = 0x900
        out += [(nvs + 872, p(4)), (nvs + 876, b"AP01"), (nvs + 1016, struct.pack("<H", 100))]
        return out

    # ieee80211_output_init at net80211 init; data and management frames out (the
    # internal TX API, the management senders, encapsulation and the TX completion
    # callback); pending ebs flushed; HMAC stop.
    grammar = {
        "tx": ((
            (("ieee80211_output_init",), 0, 1),
            (("ieee80211_reg_netstack_buf_cb", "ieee80211_reg_encap_amsdu_cb"), 0, 2),
            (("esp_wifi_internal_tx", "esp_wifi_internal_tx_by_ref", "esp_wifi_80211_tx", "ieee80211_output",
              "ieee80211_output_do", "ieee80211_output_process", "ieee80211_output_raw_process",
              "ieee80211_send_mgmt", "ieee80211_mgmt_output", "ieee80211_send_nulldata",
              "ieee80211_send_probereq", "ieee80211_send_proberesp", "ieee80211_send_deauth_no_bss",
              "ieee80211_encap_esfbuf", "ieee80211_encap_amsdu", "ieee80211_tx_mgt_cb", "ieee80211_post_hmac_tx",
              "ieee80211_pm_tx_null_process", "ieee80211_classify", "ieee80211_set_tx_desc"), 1, 12),
            (("ieee80211_output_pending_eb", "ieee80211_recycle_cache_eb", "ieee80211_empty_txq"), 0, 2),
            (("ieee80211_set_hmac_stop",), 0, 1),
        ), 2),
    }


class Scan(FamilyMember):
    """libnet80211.a(ieee80211_scan.o): scan setup, channel traversal and teardown
    (wave22)."""
    archive = "libnet80211.a"
    member = "ieee80211_scan.o"
    family = "wave22"
    representative = "ieee80211_scan_attach"
    support = ("scan_seq_support.o", "extra.o", "libc.o")
    # g_scan is installed by net80211 init and points at the scan object the member
    # mutates throughout a scan.  Keep that external object across calls;
    # auto_state discovers the member's own gScanStruct backing object.
    state_ranges = ((0x1800, 0x191c, "scan object"),)
    initial = "ieee80211_scan_attach"
    weights = dict.fromkeys((
        "ieee80211_scan_attach", "scan_reset_default_app_params", "scan_set_default_params",
        "wifi_sta_set_scan_default_params", "scan_set_global_scan_times", "scan_start",
        "scan_start_handler", "scan_inter_channel_timeout", "scan_inter_channel_timeout_process",
        "scan_next_channel", "scan_op_start", "scan_op_end", "scan_pm_channel_op_cb",
        "scan_enter_oper_channel", "scan_enter_oper_channel_process",
        "scan_enter_oper_channel_handler", "scan_send_probe", "scan_done", "scan_cancel",
        "ieee80211_scan_deattach"), 6)

    # Net80211 attaches the scan object, applies application/default timing and
    # channel parameters, starts a scan, receives channel/timer callbacks, then
    # completes or cancels it before detaching at Wi-Fi teardown.
    DWELL = (
        "scan_inter_channel_timeout[a0=0]", "scan_inter_channel_timeout_process",
        "scan_pm_channel_op_cb", "scan_enter_oper_channel[a0=0]",
        "scan_enter_oper_channel_process", "scan_send_probe",
    )
    grammar = {
        "complete": ((
            (("ieee80211_scan_attach",), 1, 1),
            (("scan_reset_default_app_params", "scan_set_default_params",
              "wifi_sta_set_scan_default_params", "scan_set_global_scan_times"), 0, 3),
            (("scan_start[a2=0,a3=0]",), 1, 1),
            (("scan_next_channel",), 1, 3),
            (("scan_op_start",), 0, 2),
            (DWELL, 0, 5),
            (("scan_op_end",), 1, 3),
            (("scan_done",), 1, 1),
            (("ieee80211_scan_deattach",), 1, 1),
        ), 3),
        "cancel": ((
            (("ieee80211_scan_attach",), 1, 1),
            (("scan_reset_default_app_params", "scan_set_default_params",
              "wifi_sta_set_scan_default_params", "scan_set_global_scan_times"), 0, 3),
            (("scan_start[a2=0,a3=0]",), 1, 1),
            (("scan_next_channel", "scan_op_start", "scan_op_end"), 0, 3),
            (DWELL, 0, 3),
            (("scan_cancel",), 1, 1),
            (("ieee80211_scan_deattach",), 1, 1),
        ), 3),
    }

    def world_writes(self):
        import struct
        import wave22_callbacks as w22

        scan = ARENA + 0x1800
        osi = ARENA + 0x1c00
        cb = w22.cb_addr
        return (
            # These queues belong to g_ic, not ieee80211_scan.o.  No exposed
            # Wave 22 entry produces them, so model the valid empty world that
            # scan_start_handler/scan_done and scan_op_end consume.
            (0x150, struct.pack("<II", 0, ARENA + 0x150)),
            (0x1c4, struct.pack("<II", 0, ARENA + 0x1c4)),
            (0x824, struct.pack("<I", scan)),
            (0x840, struct.pack("<I", osi)),
            (0x1c00 + 84, struct.pack("<I", cb("osi_lock_cb"))),
            (0x1c00 + 88, struct.pack("<I", cb("osi_unlock_cb"))),
            (0x1c00 + 176, struct.pack("<I", cb("osi_free_cb"))),
            (0x1c00 + 224, struct.pack("<I", cb("osi_timer_arm_cb"))),
            (0x1c00 + 228, struct.pack("<I", cb("osi_timer_disarm_cb"))),
            (0x1c00 + 232, struct.pack("<I", cb("osi_timer_done_cb"))),
            (0x1c00 + 236, struct.pack("<I", cb("osi_timer_setfn_cb"))),
            (0x1c00 + 264, struct.pack("<I", cb("osi_get_time_us_cb"))),
            (0x1c00 + 320, struct.pack("<I", cb("osi_gettime_cb"))),
            (0x1c00 + 372, struct.pack("<I", cb("osi_zalloc_cb"))),
            (0x1c00 + 400, struct.pack("<I", cb("osi_coex_en_cb"))),
            (0x1c00 + 444, struct.pack("<I", cb("osi_coex_slice_cb"))),
        )

    def prepare(self, obj, tool):
        import subprocess
        from pathlib import Path

        # Three legacy scan bodies live outside rate_helpers and carry host-side
        # self-test includes.  Their callable sections use only these small ABI
        # declarations; make them available to seqdiff's freestanding compiler.
        inc = Path(obj).parent / "scan-seq-include"
        (inc / "freertos").mkdir(parents=True, exist_ok=True)
        (inc / "esp_private").mkdir(parents=True, exist_ok=True)
        (inc / "freertos/FreeRTOS.h").write_text(
            "typedef void *TaskHandle_t;\nTaskHandle_t xTaskGetCurrentTaskHandle(void);\n")
        (inc / "freertos/semphr.h").write_text(
            "#include <freertos/FreeRTOS.h>\n"
            "typedef void *SemaphoreHandle_t;\n"
            "TaskHandle_t xSemaphoreGetMutexHolder(SemaphoreHandle_t);\n")
        (inc / "esp_private/wifi_os_adapter.h").write_text(
            "#include <stdint.h>\n"
            "typedef struct wifi_osi_funcs_t {\n"
            "  unsigned char _pad0[84];\n"
            "  int32_t (*_mutex_lock)(void *);\n"
            "  int32_t (*_mutex_unlock)(void *);\n"
            "  unsigned char _pad1[84];\n"
            "  void (*_free)(void *);\n"
            "} wifi_osi_funcs_t;\n")
        # The hardware-validation versions of check_bss_queue/scan_check_hidden
        # count calls with C11 atomics.  RV32IMC has no A extension and these
        # instrumentation-only counters live in a candidate-only, read-only ELF
        # segment here.  Both return values are discarded, so a non-writing load
        # preserves the callable firmware bodies without adding comparison state.
        support_s = Path(obj).parent / "scan_seq_support.S"
        support_s.write_text(
            ".section .text.__atomic_fetch_add_4, \"ax\"\n"
            ".globl __atomic_fetch_add_4\n"
            "__atomic_fetch_add_4:\n"
            "  lw a0, 0(a0)\n"
            "  ret\n")
        subprocess.run([tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-c",
                        support_s.name, "-o", "scan_seq_support.o"],
                       cwd=Path(obj).parent, check=True)
        # verify.build() applies these aliases and globalizations one body at a
        # time.  The whole-member link needs every Wave 22 entry visible at once.
        # scan_parse_beacon belongs to the separate scan_beacon fixture; localize
        # that root so --gc-sections does not retain its unmodelled dependency tree.
        local_entries = (
            "scan_add_owe_channel", "scan_done", "scan_enter_oper_channel",
            "scan_inter_channel_timeout", "scan_next_channel", "scan_op_end",
            "scan_op_start", "scan_owe_trans_bssid_valid", "scan_send_probe",
            "scan_set_global_scan_times", "scan_parse_owe_opclass_chan",
        )
        subprocess.run([
            tool("objcopy"),
            "--redefine-sym=scan_set_global_scan_times.constprop.0=scan_set_global_scan_times",
            "--redefine-sym=scan_parse_owe_opclass_chan.constprop.0.isra.0=scan_parse_owe_opclass_chan",
            "--localize-symbol=scan_parse_beacon",
            *["--globalize-symbol=" + name for name in local_entries],
            obj,
        ], check=True)

    def compile_flags(self, directory):
        from pathlib import Path

        root = Path(__file__).resolve().parents[2]
        return (f"-I{Path(directory) / 'scan-seq-include'}",
                f"-I{root / 'targets/esp32c3/baseline/main'}",
                f"-I{root / 'targets/esp32c3/baseline/main/rate_helpers'}")

    def normalize_trace(self, calls):
        # wifi_event_sta_scan_done_t has six initialized bytes followed by two
        # ABI padding bytes.  Retail deliberately leaves that padding at the
        # caller's prior stack fill, so it is not an external firmware value.
        out = []
        for call in calls:
            if (len(call) == 4 and call[0] == "wifi_event_post" and
                    call[1] == 1 and call[3] == 8 and len(call[2]) == 8):
                call = (call[0], call[1], call[2][:6], call[3])
            out.append(call)
        return tuple(out)


class Sta(FamilyMember):
    """libnet80211.a(ieee80211_sta.o): station receive and MLME state (wave26)."""
    archive = "libnet80211.a"
    member = "ieee80211_sta.o"
    family = "wave26"
    representative = "wifi_station_start"
    initial = "wifi_station_start"
    initial_state_from_image = True
    extra_sources = ("targets/esp32c3/baseline/main/rate_helpers/ieee80211_sta_data.c",)
    extra_symbols = (
        "g_dynamic_cs", "send_deauth", "sta_csa_timer", "s_eapol_txdone_cb",
        "send_wake_null_timer", "esp_test_dump_htc", "sta_rxcb", "rssi_index",
        "rssi_saved", "in_rssi_adjust", "s_disconnect_evt_pending",
        "s_pending_disconnect_evt",
    )
    # sta_rxcb is an un-sized legacy .bss symbol that the retail map cannot
    # discover automatically. The other timers, callbacks and pending-event
    # storage are ordinary member sections found by auto_state.
    state_ranges = ((0x3600, 0x3604, "sta_rxcb"),)
    weights = dict.fromkeys((
        "wifi_station_start", "wifi_station_stop", "ieee80211_sta_new_state",
        "sta_recv_mgmt", "sta_recv_assoc", "sta_input", "sta_rx_cb", "sta_rx_eapol",
        "sta_rx_csa", "sta_recv_ctl", "sta_retry_assoc", "sta_assoc_comeback",
        "sta_try_sa_query", "sta_try_sa_query_process", "sta_sa_query_timeout",
        "sta_sa_query_process_timeout", "send_wake_null_timeout",
        "send_wake_null_timeout_process", "ieee80211_sta_tx_disconnect_cb",
        "wifi_sta_reg_rxcb", "wifi_sta_reg_eapol_txdone_cb", "sta_eapol_txdone_cb"), 6)

    # Legal station orders. The callback addresses are Wave 26's callable
    # fixture hooks; unlike the per-body sentinel-pointer cases, they remain
    # valid when a later member call consumes the registered callback.
    ACTIVE = (
        "sta_rx_cb", "sta_recv_ctl", "sta_rx_csa", "sta_rx_eapol",
        "sta_eapol_txdone_cb", "send_wake_null_timeout",
        "send_wake_null_timeout_process", "sta_assoc_comeback",
        "sta_sa_query_timeout", "sta_try_sa_query",
    )
    grammar = {
        "connect_rx_disconnect": ((
            (("wifi_sta_reg_rxcb[a0=0x2cd00]",), 1, 1),
            (("wifi_sta_reg_eapol_txdone_cb[a0=0x2cdc0]",), 1, 1),
            (("wifi_station_start",), 1, 1),
            (("ieee80211_sta_new_state[a1=2]",), 1, 1),
            (("ieee80211_sta_new_state[a1=3]",), 1, 1),
            (("ieee80211_sta_new_state[a1=5]",), 1, 1),
            (ACTIVE, 2, 10),
            (("ieee80211_sta_new_state[a1=0]",), 1, 1),
            (("wifi_station_stop",), 1, 1),
        ), 3),
        "rssi_hysteresis": ((
            (("wifi_station_start",), 1, 1),
            (("sta_recv_mgmt[a2=0x80,a3=0xffffffec]",), 1, 1),
            (("sta_recv_mgmt[a2=0x80,a3=0xffffffc4]",), 1, 1),
            (("sta_recv_mgmt[a2=0x80]",), 1, 4),
            (("wifi_station_stop",), 1, 1),
        ), 3),
    }

    def prepare(self, obj, tool):
        import subprocess

        # These four callable sections are local in the retail member. Per-body
        # grading exposes them one at a time; the whole-member link needs them as
        # sequence entry points while retaining their real sibling calls.
        subprocess.run([
            tool("objcopy"),
            "--globalize-symbol=ieee80211_is_action_category_robust",
            "--globalize-symbol=sta_assoc_comeback",
            "--globalize-symbol=sta_sa_query_timeout",
            "--globalize-symbol=sta_try_sa_query",
            obj,
        ], check=True)


class StaMLME(Sta):
    """Canonical STA VAP/BSS lifecycle through the real receive-side siblings.

    The broad Sta campaign compares every direct fixture entry while persisting
    only member-owned data. This view additionally persists the external objects
    that the MLME owns across AUTH, ASSOC, RUN and disconnect calls. Direct auth
    and association fixtures invert the VAP/BSS addresses, so the grammar reaches
    those bodies only as real siblings of sta_recv_mgmt.
    """
    initial = "wifi_station_start[a0=0x401880]"
    regions = (
        (0x20, 0x318, "g_ic"),
        (0x900, 0xecc, "wifi_nvs"),
        (0xf00, 0xf3c, "misc_nvs"),
        (0x1000, 0x1244, "STA VAP"),
        (0x1400, 0x17f0, "joined BSS"),
        (0x2fc8, 0x2fe4, "g_cnxMgr current/RC tail"),
        (0x3800, 0x3840, "g_hmac_cnt"),
    )
    # The wave fixture overlays its per-call return slots on the otherwise
    # persistent NVS object.  Leave that window as step input: in particular,
    # the association-comeback case supplies ieee80211_find_ie there.
    persist_ranges = (
        (0x20, 0x318),
        (0x900, 0x980), (0xa6c, 0xecc),
        (0xf00, 0xf3c),
        (0x1000, 0x1244), (0x1400, 0x17f0),
        (0x2fc8, 0x2fe4), (0x3800, 0x3840),
    )
    world_ranges = ((0x60035000, 0x1000),)
    exclude = ("sta_auth_ft", "sta_auth_open", "sta_auth_sae", "sta_auth_shared",
               "sta_recv_assoc")
    grammar = {
        "connect_disconnect": ((
            (("wifi_station_start[a0=0x401880]",), 1, 1),
            (("ieee80211_sta_new_state[a0=0x400020,a1=2,a2=0]",), 1, 1),
            (("sta_recv_mgmt[a2=0xb0,a3=0xffffffe1]",), 1, 1),
            (("sta_recv_mgmt[a2=0x10,a3=0xffffffdf]",), 1, 1),
            (("sta_recv_mgmt[a2=0x80,a3=0xffffffdd]",), 1, 4),
            (("sta_recv_mgmt[a2=0xc0,a3=0xffffffdc]",), 1, 1),
            (("wifi_station_stop",), 1, 1),
        ), 3),
        "auth_failure": ((
            (("wifi_station_start[a0=0x401880]",), 1, 1),
            (("ieee80211_sta_new_state[a0=0x400020,a1=2,a2=0]",), 1, 1),
            (("sta_recv_mgmt[a2=0xb0,a3=0xffffffe0]",), 1, 1),
            (("wifi_station_stop",), 1, 1),
        ), 3),
        "assoc_comeback": ((
            (("wifi_station_start[a0=0x401880]",), 1, 1),
            (("ieee80211_sta_new_state[a0=0x400020,a1=2,a2=0]",), 1, 1),
            (("sta_recv_mgmt[a2=0xb0,a3=0xffffffe1]",), 1, 1),
            (("sta_recv_mgmt[a2=0x10,a3=0xffffffde]",), 1, 1),
            (("sta_assoc_comeback",), 1, 1),
            (("sta_retry_assoc",), 1, 1),
            (("sta_recv_mgmt[a2=0x10,a3=0xffffffdf]",), 1, 1),
            (("sta_recv_mgmt[a2=0x80,a3=0xffffffdd]",), 1, 2),
            (("wifi_station_stop",), 1, 1),
        ), 2),
    }

    def world_writes(self):
        from struct import pack
        import wave26_callbacks as w26

        nvs, misc = 0x900, 0x0f00
        osi, wpa, wapi = 0x2c00, 0x3000, 0x3100
        chm, scan = 0x3200, 0x3400
        writes = [
            (0x810, pack("<I", ARENA + nvs)),
            (0x824, pack("<I", ARENA + scan)),
            (0x828, pack("<I", ARENA + chm)),
            (0x840, pack("<I", ARENA + osi)),
            (0x84c, pack("<I", ARENA + misc)),
            (0x890, pack("<I", 0x55667788)),
            (osi, bytes(0x1a0)),
            (osi + 176, pack("<I", w26.CALLBACK_ADDRS["osi_free_cb"])),
            (osi + 224, pack("<I", w26.CALLBACK_ADDRS["osi_timer_arm_cb"])),
            (osi + 228, pack("<I", w26.CALLBACK_ADDRS["osi_timer_disarm_cb"])),
            (osi + 232, pack("<I", w26.CALLBACK_ADDRS["osi_timer_done_cb"])),
            (osi + 236, pack("<I", w26.CALLBACK_ADDRS["osi_timer_setfn_cb"])),
            (osi + 240, pack("<I", w26.CALLBACK_ADDRS["osi_timer_arm_us_cb"])),
            (osi + 316, pack("<I", w26.CALLBACK_ADDRS["osi_get_random_cb"])),
            (osi + 400, pack("<I", w26.CALLBACK_ADDRS["osi_coex_cb"])),
            (osi + 412, pack("<I", w26.CALLBACK_ADDRS["osi_led_cb"])),
            (wpa, bytes(0x80)),
            (wpa + 0, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_0"])),
            (wpa + 4, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_1"])),
            (wpa + 16, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (wapi, bytes(0x80)),
            (chm, bytes(0x100)), (chm + 80, b"\x06"),
            (scan, bytes(0x100)),
            (0x3740 + 64, pack("<I", 0)),
            (0x367c, b"\x00"), (0x3680, pack("<I", 0)),
            (0x3b00, bytes(0x80)), (0x3d20, b"\xff" * 6),
            (w26.RET_MAP["wifi_nvs_get"] - ARENA, pack("<I", ARENA + nvs)),
            (w26.RET_MAP["wifi_nvs_compare_cfg_diff"] - ARENA, pack("<I", 0)),
            (w26.RET_MAP["wifi_nvs_set"] - ARENA, pack("<I", 0)),
            (w26.RET_MAP["wifi_nvs_commit"] - ARENA, pack("<I", 0)),
            (w26.RET_MAP["ieee80211_send_mgmt"] - ARENA, pack("<I", 1)),
            (w26.RET_MAP["ic_get_ptk_alg"] - ARENA, pack("<I", 3)),
            (w26.RET_MAP["osi_coex_cb"] - ARENA, pack("<I", 0)),
            (w26.RET_MAP["mesh_sta_auth_expire_time"] - ARENA, pack("<I", 1500)),
        ]
        return tuple(writes)

    def world_fill(self, machine, memory):
        machine.cpu.mem_write(0x60035000, bytes(memory[0x890:0x894]))

    def normalize_trace(self, calls):
        # wpa_cb_2 is reached here as ieee80211_sta_new_state's one-argument
        # disconnect/status callback while sta_recv_mgmt remains the outer
        # fixture entry.  Wave 26 keys its observer on that outer name and
        # records dead a1..a7 residues, so compare only the callback ABI.
        # The disconnect callback takes an 8-bit reason. Depending on the
        # outer entry, Wave 26 records either three or seven dead registers
        # after it. Keep the distinct three-argument EAPOL callback intact:
        # its first argument is a frame-source pointer, not a reason byte.
        return tuple(call[:2]
                     if (call and call[0] == "wpa_cb_2" and len(call) in (5, 9)
                         and isinstance(call[1], int) and 0 <= call[1] <= 0xff)
                     else call
                     for call in calls)


class Hostap(FamilyMember):
    """libnet80211.a(ieee80211_hostap.o): SoftAP receive and MLME state."""
    archive = "libnet80211.a"
    member = "ieee80211_hostap.o"
    family = "wave21"
    representative = "ieee80211_hostap_attach"
    initial = "ieee80211_hostap_attach"
    initial_state_from_image = True
    extra_sources = (
        "targets/esp32c3/baseline/main/rate_helpers/ieee80211_hostap_data.c",
        "targets/esp32c3/gen/data/libnet80211_ieee80211_hostap.c",
    )
    extra_symbols = (
        "APRecvBcnStartTick", "ApFreqCalTimer", "BcnIntvl",
        "TmpSTAAPCloseAP", "ap_rxcb", "beacon_send_start_flag",
        "beacon_timer", "g_assoc_mac_list", "g_auth_mac_list",
        "g_beacon_dtim_send_mc", "g_beacon_eb", "g_beacon_eb_allocated",
        "g_beacon_idx", "g_deauth_mac_list", "g_sa_query_mac_list",
        "tim_offset",
    )
    weights = dict.fromkeys((
        "wifi_softap_start", "wifi_softap_stop", "ieee80211_hostap_attach",
        "ieee80211_hostap_send_beacon_process", "ieee80211_hostapd_beacon_txcb",
        "hostap_handle_timer_process", "hostap_input", "hostap_recv_mgmt",
        "hostap_recv_ctl", "hostap_auth_open", "ap_rx_cb", "wifi_ap_reg_rxcb",
        "ap_try_sa_query_process", "ap_sa_query_timeout_process",
        "hostap_add_in_mac_list", "hostap_query_mac_in_list",
        "hostap_del_mac_info_from_list", "clear_mac_queue",
    ), 6)
    grammar = {
        "softap_lifecycle": ((
            (("wifi_ap_reg_rxcb[a0=0x2a040]",), 1, 1),
            (("ieee80211_hostap_attach",), 1, 1),
            (("wifi_softap_start",), 1, 1),
            (("hostap_recv_mgmt", "hostap_input", "hostap_recv_ctl",
              "hostap_deliver_data"), 2, 10),
            (("ieee80211_hostap_send_beacon_process",
              "ieee80211_hostapd_beacon_txcb", "hostap_handle_timer_process"), 1, 5),
            (("wifi_softap_stop",), 1, 1),
        ), 3),
        "sa_query": ((
            (("ieee80211_hostap_attach",), 1, 1),
            (("ap_try_sa_query_process", "ap_sa_query_timeout_process"), 1, 6),
            (("wifi_softap_stop",), 1, 1),
        ), 3),
        "mac_lists": ((
            (("ieee80211_hostap_attach",), 1, 1),
            (("hostap_add_in_mac_list", "hostap_query_mac_in_list",
              "hostap_del_mac_info_from_list"), 2, 12),
            (("clear_mac_queue",), 1, 4),
        ), 3),
    }

    def prepare(self, obj, tool):
        import subprocess

        subprocess.run([
            tool("objcopy"),
            "--globalize-symbol=ap_sa_query_timeout",
            "--globalize-symbol=ap_try_sa_query",
            "--globalize-symbol=clear_mac_queue",
            "--globalize-symbol=free_mac_info",
            "--globalize-symbol=ieee80211_hostap_send_beacon",
            "--globalize-symbol=ieee80211_is_action_category_robust",
            "--globalize-symbol=is_esp_manufacturer_oui",
            "--globalize-symbol=is_non_esp_oui",
            obj,
        ], check=True)


class Cnx(FamilyMember):
    """libnet80211.a(wl_cnx.o): station connection manager (wave28).

    The candidate links every ledger body plus wl_cnx_data.c, the production
    definitions of the member's writable objects. g_sta_connected_flag is the
    member's one .dram1.2 object, so the per-body layout places it beside the
    other DRAM objects rather than in the member's .bss run."""
    archive = "libnet80211.a"
    member = "wl_cnx.o"
    family = "wave28"
    representative = "ieee80211_cnx_attach"
    initial = "ieee80211_cnx_attach"
    initial_state_from_image = True
    extra_sources = ("targets/esp32c3/baseline/main/rate_helpers/wl_cnx_data.c",)
    extra_symbols = (
        "ap_no_lr", "cnx_csa_timer", "g_authmode_incompatible",
        "g_authmode_threshold_failure", "g_cnx_probe_rc_list_cb",
        "g_cnxMgr", "g_in_blacklist_flag", "g_in_blacklist_scanned_again",
        "g_sta_connected_flag", "g_rssi_threshold_failure", "is_connected_sync",
        "s_csa_timer_bss", "s_sta_last_start_txseq", "sta_con_timer",
        "join_deny_flag",
    )
    # The Wave 28 layout also PROVIDEs these two at fixed addresses, so the retail
    # link discards member.o's input sections and auto_state never sees them. Without
    # this the connection manager (four in-place BSS records, the RC list, the
    # blacklist head and the connect timer) would be rewritten from every step's case.
    state_ranges = ((0x2000, 0x3008, "g_cnxMgr"),
                    (0x3408, 0x3409, "g_in_blacklist_scanned_again"))
    weights = dict.fromkeys((
        "ieee80211_cnx_attach", "cnx_sta_connect_cmd", "cnx_sta_scan_cmd",
        "cnx_connect_op", "cnx_connect_to_bss", "cnx_auth_done",
        "cnx_sta_associated", "cnx_update_bss", "cnx_update_bss_more",
        "cnx_do_handoff", "cnx_do_handoff_internal", "cnx_sta_leave",
        "cnx_node_alloc", "cnx_node_join", "cnx_node_leave", "cnx_node_remove",
        "cnx_add_rc", "cnx_remove_rc", "cnx_remove_all_rc",
        "cnx_add_to_blacklist", "cnx_remove_from_blacklist", "cnx_clear_blacklist",
        "cnx_auth_timeout_process", "cnx_assoc_timeout_process",
        "cnx_handshake_timeout_process", "cnx_beacon_timeout_process",
        "cnx_start_obss_scan", "cnx_obss_scan", "cnx_stop_obss_scan",
    ), 6)
    grammar = {
        "station": ((
            (("ieee80211_cnx_attach",), 1, 1),
            (("cnx_sta_scan_cmd", "cnx_sta_connect_cmd", "cnx_connect_op"), 1, 3),
            (("cnx_connect_to_bss", "cnx_auth_done", "cnx_sta_associated",
              "cnx_update_bss", "cnx_update_bss_more"), 1, 8),
            (("cnx_auth_timeout_process", "cnx_assoc_timeout_process",
              "cnx_handshake_timeout_process", "cnx_beacon_timeout_process"), 0, 4),
            (("cnx_sta_leave",), 1, 1),
        ), 3),
    }


def _cases(skip, count):
    """A grammar case selector for indices 0..count-1 except skip."""
    return "case=" + "|".join(str(i) for i in range(count) if i not in skip)


class HostapSoftAP(Hostap):
    """Canonical successful SoftAP lifecycle, chosen by per-body case index.

    wifi_softap_start is argument-less, so an aN selector cannot separate its
    early-return and fault cases from the ones that complete the real
    ieee80211_hostap_attach sibling. Its successful cases (return 0 after both
    beacon allocations, the TBTT reset and timer setup) are named by index; so are
    the receive and MAC-list cases that stay in the retail domain after such a
    start. The excluded ones fault in retail too: hostap_recv_mgmt 39/41/44/67-74/
    123, hostap_auth_open 4-7 and hostap_add_in_mac_list 1-2 write through an
    unmapped MAC-list link at retail +0x13808; the 22 hostap_input exclusions are
    retail unmapped reads at six sites (fixture work, not yet diagnosed).
    test_seqdiff replays one canonical start/receive/beacon/stop sequence and requires
    no skipped step, so renumbering these cases fails the unit gate. MAC-list and SA
    Query draws can still skip: their list nodes live in per-case input memory.
    """
    START = "wifi_softap_start[case=" + "|".join(map(str, (
        3, 6, 7, 8, 9, 10, 11, *range(15, 25), *range(27, 32)))) + "]"
    RECV_MGMT = "hostap_recv_mgmt[" + _cases({39, 41, 44, *range(67, 75), 123}, 130) + "]"
    INPUT = "hostap_input[" + _cases({20, 30, 38, 39, 40, 42, 45, 47, 64, 65, 66, 68, 69, 73,
                                      83, 84, 85, 87, 94, 95, 96, 110}, 111) + "]"
    grammar = {
        "softap_canonical": ((
            (("wifi_ap_reg_rxcb[a0=0x2a040]",), 1, 1),
            ((START,), 1, 1),
            ((RECV_MGMT, INPUT, "hostap_recv_ctl", "hostap_deliver_data", "ap_rx_cb",
              "hostap_auth_open[case=0|1|2|3]"), 2, 10),
            (("ieee80211_hostap_send_beacon_process", "ieee80211_hostapd_beacon_txcb",
              "hostap_handle_timer_process"), 1, 5),
            (("ap_try_sa_query_process", "ap_sa_query_timeout_process",
              "hostap_add_in_mac_list[case=0|3|4|5|6|7|8]", "hostap_query_mac_in_list",
              "hostap_del_mac_info_from_list"), 0, 4),
            (("wifi_softap_stop",), 1, 1),
        ), 3),
    }


class Manatick(FamilyMember):
    """libespnow.a(manatick.o): ESP-NOW peer lifecycle (wave48)."""
    archive = "libespnow.a"
    member = "manatick.o"
    family = "wave48"
    representative = "mt_deinit"
    initial = "mt_deinit"
    exclude = ()
    # wave48 bump-allocates peer and key objects here through the OS adapter; the
    # sequences' own heap (after_stub) replaces those addresses with HEAP blocks.
    HEAP = (0x3100, 0x3740)
    state_ranges = ((0x3900, 0x3d00, "ESP-NOW allocations"), (*HEAP, "ESP-NOW heap"))
    weights = {"mt_send": 3, "mt_send_cb": 3, "mt_recv_cb": 3}

    grammar = {
        "peer_lifecycle": ((
            (("mt_init",), 1, 1),
            (("mt_add_peer", "mt_get_peer_num", "mt_get_peer", "mt_is_peer_exist", "mt_get_version"), 1, 8),
            (("mt_deinit",), 1, 1),
        ), 3),
        # Registration, peers named again by MAC, traffic and its completions.
        "traffic": ((
            (("mt_init",), 1, 1),
            (("mt_register_send_cb[seq]", "mt_register_recv_cb[seq]", "mt_set_pmk"), 0, 3),
            (("mt_add_peer[seq]", "mt_add_peer[seq]", "mt_add_peer[seq]", "mt_add_peer"), 1, 4),
            (("mt_mod_peer[seq]", "mt_mod_peer", "mt_get_peer[seq]", "mt_is_peer_exist[seq]",
              "mt_get_peer_num", "mt_set_pmk", "mt_fetch_peer"), 0, 6),
            (("mt_send[seq]", "mt_send[seq]", "mt_send", "mt_send_cb", "mt_recv_cb",
              "mt_fetch_peer", "mt_get_peer_num"), 1, 8),
            (("mt_del_peer[seq]", "mt_unregister_send_cb", "mt_unregister_recv_cb"), 0, 3),
            (("mt_deinit",), 1, 1),
        ), 3),
    }

    # Peers the sequences add, then name again: (MAC, channel, ifidx, encrypt). Channel
    # 1 is the home channel (world_writes); 6 is not. The first MAC is the one wave48's
    # targeted mt_add_peer cases add.
    _macs = (bytes.fromhex("021122334455"), bytes.fromhex("021122334466"), bytes.fromhex("1afe34aabb01"))
    _peers = ((0, 0, 0), (1, 1, 1), (6, 0, 0))
    _roles = {"add": "mt_add_peer", "mod": "mt_mod_peer", "get": "mt_get_peer",
              "exist": "mt_is_peer_exist", "del": "mt_del_peer", "send": "mt_send",
              "send_cb": "mt_register_send_cb", "recv_cb": "mt_register_recv_cb"}

    def sequence_cases(self, material):
        """esp_now_peer_info_t arguments naming a small set of MACs, so a peer one call
        adds is the peer a later mod/get/del/send(/rate) call names. The per-body cases
        stub their siblings and never need that. Each is the generic case 1 world
        (callbacks succeed, allocations on) with the argument buffers rewritten."""
        from struct import pack
        bufs = [ARENA + 0x2800 + i * 0x180 for i in range(6)]
        roles = {k: v for k, v in self._roles.items() if v in material}

        def info(mac, channel, ifidx, encrypt):
            # esp_now_peer_info_t: peer_addr[6], lmk[16], channel, ifidx (+24),
            # encrypt (+28), priv (+32): the layout mt_add_peer reads.
            return mac + bytes(range(0x30, 0x40)) + pack("<BxIB3xI", channel, ifidx, encrypt, 0x1234)

        def case(name, args, writes):
            memory = bytearray(material[name][1][1])
            for addr, data in writes:
                memory[addr - ARENA:addr - ARENA + len(data)] = data
            return tuple(args), bytes(memory)

        out = {name: [] for name in roles.values()}
        from wave48_callbacks import ADDR_MAP
        for role, stub in (("send_cb", "mt_fp_8"), ("recv_cb", "mt_fp_12")):
            # A registered callback is code: the per-body cases pass small integers,
            # which the later mt_send_cb/mt_recv_cb would call (retail faults).
            if role in roles:
                out[roles[role]].append(case(roles[role], (ADDR_MAP[stub],), []))
        for mac in self._macs:
            for channel, ifidx, encrypt in self._peers:
                for role in ("add", "mod"):
                    if role in roles:
                        out[roles[role]].append(case(roles[role], (bufs[0],),
                                                     [(bufs[0], info(mac, channel, ifidx, encrypt))]))
            if "get" in roles:
                out[roles["get"]].append(case(roles["get"], (bufs[0], bufs[1]), [(bufs[0], mac), (bufs[1], bytes(36))]))
            for role in ("exist", "del"):
                if role in roles:
                    out[roles[role]].append(case(roles[role], (bufs[0],), [(bufs[0], mac)]))
            for length in (10, 250):
                if "send" in roles:
                    out[roles["send"]].append(case(roles["send"], (bufs[0], bufs[1], length), [(bufs[0], mac)]))
            if "rate" in roles:
                # wifi_now_rate_config_t {phymode, rate, ersu, dcm}: 11b at rate 5, and 11g.
                for phymode, rate in ((1, 5), (2, 11)):
                    out[roles["rate"]].append(case(roles["rate"], (bufs[0], bufs[1]), [
                        (bufs[0], mac), (bufs[1], pack("<IIBBH", phymode, rate, 0, 0, 0))]))
        return out

    def after_stub(self, machine, callback, cpu, args):
        """A heap for the OS adapter's _wifi_malloc/_wifi_zalloc (osi +360/+372) and
        _free (+176). wave48's handler bump-allocates from a 1 KiB window and wraps,
        so in a long sequence a later allocation reuses a live peer node (both images
        alike: no divergence, but the list is gone). Here a block stays owned until
        freed. A zero return slot is still an injected allocation failure, and an
        exhausted heap fails the same way."""
        from unicorn import riscv_const as rv
        if callback in ("osi_slot_360", "osi_slot_372"):
            if cpu.reg_read(rv.UC_RISCV_REG_A0) == 0:
                return
            heap = getattr(machine, "_w48_heap", None)
            if heap is None:
                heap = machine._w48_heap = {}
            size = max(16, (args[0] + 15) & ~15)
            at, addr = ARENA + self.HEAP[0], 0
            for lo in sorted(heap):
                if lo - at >= size:
                    break
                at = lo + heap[lo]
            if at + size <= ARENA + self.HEAP[1]:
                addr = at
                heap[addr] = size
                cpu.mem_write(addr, bytes(size))
            cpu.reg_write(rv.UC_RISCV_REG_A0, addr)
        elif callback == "osi_slot_176":
            getattr(machine, "_w48_heap", {}).pop(args[0], None)

    def world_writes(self):
        from wave48_callbacks import RET_MAP

        # These lifecycle sequences exercise peers after registration succeeds.
        # g_chm (resolved at ARENA+0x828 by the shared layout) is net80211's channel
        # manager, always valid in firmware; most cases leave it as fill, and mt_send
        # reads its home channel (+80) for a peer with a channel. Point it at wave48's
        # chm block, as the mt_set_peer_rate_config cases do, with home channel 1.
        return ((RET_MAP["pp_register_tx_cb"] - ARENA, bytes(4)),
                (0x828, (ARENA + 0x2020).to_bytes(4, "little")),
                (0x2020 + 80, bytes([1])))

# --- lane D: libmesh members (seqdiff-mesh) ---------------------------------

class MeshMember(FamilyMember):
    """Shared rules for the libmesh members (wave50/wave51)."""
    archive = "libmesh.a"
    # wave50/51 record each stub's retail live-in registers (mesh_live_args.json,
    # from mesh_live_args.py) unless ARITY names it. seqdiff's ledger count would
    # put the C definition's parameter list into ARITY, and several C definitions
    # keep unused ABI-shape parameters: esp_mesh_push_to_tx_queue(item, wait_arg,
    # unused2, unused3) and esp_mesh_forward_packet(packet, arg1, arg2, arg3), whose
    # retail bodies read only a0,a1 and a0 (LIVE_ARGS [0, 1] and [0]). In a sequence
    # the extra registers hold what real siblings left (mesh.o: a3 = 7 vs 0 after
    # mesh_send_stop_vote, 0 vs 64 after mesh_waive_root). The family's per-body
    # recording is used instead; argregs lowering is redundant with LIVE_ARGS.
    arity_from_ledger = False
    arity_from_retail = False
    # wave50/51 hand out mesh_malloc/osi malloc blocks from a bump region at
    # arena+0x3900..0x3d80 (machine._w50_bump/_w51_bump, reset per sequence).
    # Objects the member allocates and links into its own state (routing-table
    # entries, child and candidate records) must persist with that state, as
    # Manatick's peer objects do; otherwise the next case rewrites them under
    # live pointers.
    state_ranges = ((0x3900, 0x3d80, "mesh allocations"),)
    # The family handlers record a value in [0x10000, 0x20000) as "RODATA" (the
    # per-body image's code/rodata window). A whole member's image is larger:
    # mesh_parent.o's .rodata ends at 0x21c88, so the same string pointer is
    # "RODATA" in the C image and a raw 0x205f0 in retail (osi_slot_148's task
    # name in esp_mesh_nwk_task_init). Values from there up to the stub block
    # (CALLBACK_BASE 0x2b000, above every image) get the same class.
    IMAGE_TOP = 0x2B000

    def normalize_trace(self, calls):
        out = []
        for call in calls:
            if call and call[0] != "log_write":
                call = (call[0], *("RODATA" if isinstance(v, int) and 0x20000 <= v < self.IMAGE_TOP else v
                                   for v in call[1:]))
            out.append(call)
        return tuple(out)

    def normalize_trace_on(self, machine, calls):
        """normalize_trace, but a value in [0x20000, IMAGE_TOP) becomes "RODATA" only if it
        is a real address into MACHINE's own image (machine.image_addrs, which verify.Machine
        builds for wave50/wave51; image_addrs.py). Other values there (packed words, sizes,
        periods) compare exactly, as the family handlers now do below 0x20000
        (libmesh-rodata-01)."""
        from image_addrs import is_image_addr
        out = []
        for call in calls:
            if call and call[0] != "log_write":
                call = (call[0], *("RODATA" if is_image_addr(machine, v, 0x20000, self.IMAGE_TOP) else v
                                   for v in call[1:]))
            out.append(call)
        return tuple(out)


class MeshRoute(MeshMember):
    """libmesh.a(mesh_route.o): routing table, sub-children and announcements (wave50)."""
    member = "mesh_route.o"
    family = "wave50"
    representative = "esp_mesh_route_init"
    ROUTE_OPS = ("mesh_update_route_table", "esp_mesh_lookup_route", "esp_mesh_lookup_sub_route",
                 "esp_mesh_get_routing_table", "esp_mesh_get_routing_table_size",
                 "esp_mesh_refresh_routing_table", "esp_mesh_delete_sub_children",
                 "esp_mesh_get_total_children_num", "esp_mesh_get_sub_capacity", "esp_mesh_match_self",
                 "esp_mesh_process_redundant_subchildren", "esp_mesh_check_nonassociated_children",
                 "esp_mesh_remove_nonassociated_children", "esp_mesh_monitor_nonassociated_children",
                 "mesh_get_subnet_nodes_num", "mesh_get_subnet_nodes_list", "esp_mesh_print_route_table")
    ANNOUNCE = ("esp_mesh_send_add_announcement", "esp_mesh_send_rtable_request", "esp_mesh_send_rtable_ack",
                "esp_mesh_pack_multi_routing_table", "esp_mesh_copy_mgmt_announce",
                "mesh_malloc_rmv_announcement", "mesh_fill_rmv_sub_child", "mesh_construct_rmv_announcement",
                "mesh_pack_rmv_announcement", "esp_mesh_pack_rmv_announcement",
                "esp_mesh_check_multi_redundant_ack", "esp_mesh_combine_multi_redundant_ack",
                "esp_mesh_nwk_redundant_route", "esp_mesh_ie_update_capacity")
    weights = dict.fromkeys(("esp_mesh_route_init", "esp_mesh_route_deinit", "mesh_update_route_table",
                             "esp_mesh_lookup_route", "esp_mesh_refresh_routing_table",
                             "esp_mesh_get_routing_table", "esp_mesh_delete_sub_children"), 6)
    # The routing table is set up by esp_mesh_route_init when mesh starts, children
    # and sub-routes are added, looked up, refreshed and removed while the node runs,
    # routing-table changes arm the rt_change timer, and esp_mesh_route_deinit runs
    # at mesh stop.
    grammar = {
        "table": ((
            (("esp_mesh_route_init",), 1, 1),
            (ROUTE_OPS, 1, 12),
            (("esp_mesh_route_deinit",), 1, 1),
        ), 3),
        "announce": ((
            (("esp_mesh_route_init",), 1, 1),
            (("mesh_update_route_table", "esp_mesh_refresh_routing_table"), 1, 3),
            (ANNOUNCE + ("mesh_rt_change_timer_start", "mesh_rt_change_timeout",
                         "mesh_rt_change_timeout_process"), 1, 10),
            (("esp_mesh_route_deinit",), 1, 1),
        ), 3),
    }


class MeshCore(MeshMember):
    """libmesh.a(mesh.o): configuration getters/setters, start/stop, groups (wave50)."""
    member = "mesh.o"
    family = "wave50"
    representative = "esp_mesh_get_layer"
    SETTERS = ("esp_mesh_set_config", "esp_mesh_set_router", "esp_mesh_set_id", "esp_mesh_set_type",
               "esp_mesh_set_max_layer", "esp_mesh_set_vote_percentage", "esp_mesh_set_ap_password",
               "esp_mesh_set_ap_authmode", "esp_mesh_set_ap_connections", "esp_mesh_set_non_mesh_connections",
               "esp_mesh_set_attempts", "esp_mesh_set_switch_parent_paras", "esp_mesh_set_passive_scan_time",
               "esp_mesh_set_root_healing_delay", "esp_mesh_set_announce_interval", "esp_mesh_set_xon_qsize",
               "esp_mesh_set_capacity_num", "esp_mesh_set_self_organized", "esp_mesh_set_topology",
               "esp_mesh_set_ie_crypto_funcs", "esp_mesh_set_ie_crypto_key", "esp_mesh_fix_root",
               "esp_mesh_enable_ps", "esp_mesh_disable_ps", "esp_mesh_set_group_id")
    GETTERS = ("esp_mesh_get_config", "esp_mesh_get_router", "esp_mesh_get_id", "esp_mesh_get_type",
               "esp_mesh_get_max_layer", "esp_mesh_get_vote_percentage", "esp_mesh_get_ap_authmode",
               "esp_mesh_get_ap_connections", "esp_mesh_get_non_mesh_connections", "esp_mesh_get_attempts",
               "esp_mesh_get_switch_parent_paras", "esp_mesh_get_passive_scan_time",
               "esp_mesh_get_root_healing_delay", "esp_mesh_get_announce_interval", "esp_mesh_get_xon_qsize",
               "esp_mesh_get_capacity_num", "esp_mesh_get_self_organized", "esp_mesh_get_topology",
               "esp_mesh_get_ie_crypto_key", "esp_mesh_is_root_fixed", "esp_mesh_is_ps_enabled",
               "esp_mesh_is_my_ie_encrypted", "esp_mesh_get_layer", "esp_mesh_is_root",
               "esp_mesh_get_root_addr", "esp_mesh_get_parent_bssid", "esp_mesh_get_group_num",
               "esp_mesh_get_group_list", "esp_mesh_is_my_group")
    RUNNING = ("esp_mesh_send", "esp_mesh_recv", "esp_mesh_recv_toDS", "esp_mesh_recv_release",
               "esp_mesh_waive_root", "esp_mesh_send_stop_vote", "esp_mesh_switch_channel",
               "esp_mesh_set_parent", "esp_mesh_look_for_network", "esp_mesh_get_rx_pending",
               "esp_mesh_get_total_node_num", "esp_mesh_get_subnet_nodes_num", "esp_mesh_ps_get_duties",
               "esp_mesh_is_device_active", "esp_mesh_flush_tcpip_queue", "esp_mesh_print_rxQ_waiting")
    weights = dict.fromkeys(("esp_mesh_init", "esp_mesh_deinit", "esp_mesh_start", "esp_mesh_stop",
                             "esp_mesh_set_config", "esp_mesh_get_config", "esp_mesh_insert_group_addr",
                             "esp_mesh_delete_group_addr"), 6)
    # The application initialises mesh, configures it through the setters (reading
    # back with the getters), starts it, sends/receives and changes root or group
    # settings while it runs, then stops and deinitialises.
    grammar = {
        "config": ((
            (("esp_mesh_init",), 1, 1),
            (SETTERS + GETTERS, 1, 12),
            (("esp_mesh_start",), 1, 1),
            (RUNNING + GETTERS + SETTERS, 0, 10),
            (("esp_mesh_stop",), 1, 1),
            (GETTERS, 0, 3),
            (("esp_mesh_deinit",), 1, 1),
        ), 3),
        "groups": ((
            (("esp_mesh_init",), 1, 1),
            (("esp_mesh_insert_group_addr", "esp_mesh_delete_group_addr", "esp_mesh_set_group_id",
              "esp_mesh_delete_group_id", "esp_mesh_get_group_list", "esp_mesh_get_group_num",
              "esp_mesh_is_my_group"), 1, 12),
            (("esp_mesh_deinit",), 1, 1),
        ), 3),
    }


class MeshParent(MeshMember):
    """libmesh.a(mesh_parent.o): parent/child connections, voting, timers (wave51)."""
    member = "mesh_parent.o"
    family = "wave51"
    representative = "esp_mesh_get_child_num"

    @property
    def support(self):
        # mesh_ps_control_set_sleep and mesh_ps_control_timeout_process call
        # __ctzsi2/__popcountsi2; verify.build() links libgcc for wave51 too.
        import shutil
        import subprocess
        gcc = shutil.which("riscv32-esp-elf-gcc")
        libgcc = subprocess.check_output([gcc, "-march=rv32imc", "-mabi=ilp32", "-print-libgcc-file-name"],
                                         text=True).strip()
        return ("extra.o", "libc.o", libgcc)

    CHILDREN = ("esp_mesh_insert_child", "esp_mesh_get_child_num", "esp_mesh_get_child_idx",
                "esp_mesh_get_child_idx_lock", "esp_mesh_remove_child", "esp_mesh_remove_children",
                "is_mesh_child", "mesh_process_child_macconnected", "mesh_nwk_process_child_event",
                "mesh_child_set_ps_duty", "mesh_child_clr_ps_duty")
    PARENT = ("esp_mesh_sta_connect", "esp_mesh_sta_disconnect", "esp_mesh_connect", "esp_mesh_disconnect",
              "esp_mesh_set_ie", "esp_mesh_ie_update_rssi", "mesh_update_current_parent",
              "esp_mesh_parent_select", "mesh_parent_select_done", "mesh_select_parent",
              "esp_mesh_parent_reselect", "esp_mesh_clear_parent", "is_mesh_last_parent",
              "esp_mesh_set_rssi_threshold", "esp_mesh_get_rssi_threshold", "esp_mesh_set_beacon_interval",
              "esp_mesh_get_beacon_interval", "esp_mesh_set_parent_candidate_config", "esp_mesh_is_switch_parent")
    VOTE = ("esp_mesh_compute_votes", "esp_mesh_compute_my_votes", "esp_mesh_scan_done_vote",
            "mesh_vote_root_candidate", "esp_mesh_revote_root", "mesh_nwk_process_vote_done",
            "mesh_set_root_candidate", "mesh_set_root_candidate_ie", "mesh_process_root_candidate",
            "mesh_process_same_root_candidate", "mesh_init_rcandidate", "mesh_update_rcandidate_rssi",
            "mesh_check_last_rcandidate", "mesh_is_last_rc_existing", "mesh_check_rc_expire",
            "mesh_add_invalid_rc", "mesh_find_root_competitor", "_mesh_find_root_competitor",
            "mesh_is_yield_root", "is_self_mac_greater", "esp_mesh_send_root_switch")
    TIMERS = (("route_announce_timer_start", "route_announce_timeout_process", "mesh_route_announce_timeout",
               "candidate_monitor_timer_start", "mesh_candidate_monitor_timeout",
               "mesh_candidate_monitor_timeout_process", "mesh_bcn_change_timer_start",
               "mesh_bcn_change_timeout", "mesh_bcn_change_timeout_process", "mesh_root_connect_timer_start",
               "mesh_root_connect_timeout", "mesh_root_connect_timeout_process", "mesh_ie_monitor_timeout",
               "mesh_ie_monitor_timeout_process", "mesh_ps_control_timeout", "mesh_ps_control_timeout_process"))
    weights = dict.fromkeys(("esp_mesh_conn_init", "esp_mesh_conn_deinit", "esp_mesh_nwk_task_init",
                             "esp_mesh_nwk_task_deinit", "esp_mesh_insert_child", "esp_mesh_remove_child",
                             "esp_mesh_compute_votes", "mesh_vote_root_candidate"), 6)
    # esp_mesh_start creates the connection state and the network task; children
    # associate and leave, the node connects to (and reselects) a parent, root
    # voting runs on scan results, the module's timers are armed and fire, and
    # esp_mesh_stop removes the children and deinitialises the task and state.
    grammar = {
        "children": ((
            (("esp_mesh_conn_init",), 1, 1),
            (("esp_mesh_nwk_task_init",), 0, 1),
            (CHILDREN, 1, 10),
            (("esp_mesh_remove_children",), 0, 1),
            (("esp_mesh_nwk_task_deinit", "mesh_nwk_task_deinit"), 0, 1),
            (("esp_mesh_conn_deinit",), 1, 1),
        ), 3),
        "parent": ((
            (("esp_mesh_conn_init",), 1, 1),
            (("esp_mesh_nwk_task_init",), 0, 1),
            (PARENT + CHILDREN, 1, 10),
            (("esp_mesh_sta_disconnect", "esp_mesh_disconnect"), 0, 1),
            (("esp_mesh_nwk_task_deinit",), 0, 1),
            (("esp_mesh_conn_deinit",), 1, 1),
        ), 3),
        "vote": ((
            (("esp_mesh_conn_init",), 1, 1),
            (("esp_mesh_scan_done", "mesh_nwk_process_scan_done", "esp_mesh_flush_scan_result"), 0, 2),
            (VOTE, 1, 12),
            (("esp_mesh_conn_deinit",), 1, 1),
        ), 3),
        "timers": ((
            (("esp_mesh_conn_init",), 1, 1),
            (TIMERS, 1, 10),
            (("route_announce_timer_stop", "candidate_monitor_timer_stop", "mesh_nwk_delete_timers"), 1, 3),
            (("esp_mesh_conn_deinit",), 1, 1),
        ), 3),
    }


MESH_MEMBERS = {"mesh_route": MeshRoute(), "mesh_core": MeshCore(), "mesh_parent": MeshParent()}
# --- end lane D libmesh members ---------------------------------------------

class MeshSchedule(FamilyMember):
    """libmesh.a(mesh_schedule.o): ESP-WIFI-MESH TX scheduling and XON flow control (wave50)."""
    archive = "libmesh.a"
    member = "mesh_schedule.o"
    family = "wave50"
    representative = "esp_mesh_send_block_init"
    # Task bodies loop forever on their mailboxes; per-body cases cover one pass each.
    exclude = ("mesh_tx_task_main", "mesh_xon_task_main", "mesh_send_block_main",
               "tx_task_main", "xon_task_main")
    # mesh_xon_deliver_packet -> esp_mesh_delivery_toDS recorded a3 (RODATA vs 32): a leftover.
    # Retail libmesh.a(mesh_main.o) esp_mesh_delivery_toDS reads only a0 (sw a0,28(sp) at +0x12;
    # lw a5,0(a0) at +0xc0). Every log path calls _log_timestamp(void) (osi +0x154) and then sets
    # a1..a4 before _log_write (+0x42..+0x5a, +0x98..+0xbc, +0x18c..+0x1bc, +0x1ec..+0x210). The
    # data path calls esp_mesh_match_self(a0), memcmp(a0, .LANCHOR2, 6), _task_ms_to_tick(ms)
    # (osi +0xa0, one argument), esp_mesh_push_to_tcpip_queue(sp+28, a0) and
    # esp_mesh_send_block_start(4, 0, a2, 0x400d), all with fresh registers. argregs.py gave no
    # count only because of the indirect osi calls. esp_mesh_delivery_toSelf (same object) is the
    # same case: mesh_xon_deliver_packet's toSelf call recorded a3 331660857 vs 32. It saves a0 at
    # +0x3e and calls memset(sp+88, 0, 184) at +0xc0 on the started path; the not-started path
    # sets a1..a4 after _log_timestamp. Backward liveness with each indirect call resolved by its
    # osi slot (+0x78 _queue_msg_waiting 1, +0xa0 _task_ms_to_tick 1, +0x14c _log_write 3 fixed,
    # +0x154 _log_timestamp 0; the only slots either body calls) gives exactly {a0} for both.
    # mesh_tx_cb -> mesh_topo_get_ttl recorded a2/a3 (3/0xffffffff vs 782/2, case 16): the
    # ledger count comes from the C definition mesh_topo_get_ttl(header, option, unused2,
    # unused3), whose last two parameters are ABI placeholders, and argregs.py gives no
    # exact count for it. Retail libmesh.a(mesh_wifi.o) mesh_topo_get_ttl reads a0 and a1
    # only, and every retail caller (esp_mesh_delivery_toSelf +0x2e6, mesh_tx_cb +0xa2,
    # esp_mesh_wifi_recv_cb +0x114) writes exactly a0 and a1 for the call
    # (extern_arity_audit.py --catalog-retail, evidence/libmesh-arity-01).
    arity = {"esp_mesh_delivery_toDS": 1, "esp_mesh_delivery_toSelf": 1, "mesh_topo_get_ttl": 2}

    # Legal orders, from libmesh mesh.o: esp_mesh_start calls esp_mesh_send_block_init
    # (+0x1b8) then esp_mesh_tx_task_init (+0x1c2); esp_mesh_stop calls
    # esp_mesh_send_block_deinit (+0x18e) then esp_mesh_tx_task_deinit (+0x212). While
    # started, the TX/XON paths run: queue pushes, upstream pending and XON bookkeeping,
    # child join/leave (mesh_parent.o esp_mesh_remove_child -> txupQ_pending_insert_child,
    # esp_mesh_insert_child -> txupQ_pending_delete_child), send-block events, flushes.
    # mesh_tx_task_deinit and mesh_send_block_deinit are the inits'/deinits' own helpers.
    RUNNING = (
        "esp_mesh_push_to_tx_queue", "esp_mesh_push_to_wnd_queue", "esp_mesh_push_to_ack_state_queue",
        "esp_mesh_push_to_ps_tx_queue", "esp_mesh_best_effort_tx", "mesh_tx_cb", "mesh_check_tid_mbox_full",
        "esp_mesh_txupQ_pending", "esp_mesh_force_txupQ_pending", "esp_mesh_process_txupQ_pending",
        "esp_mesh_txupQ_pending_insert_child", "esp_mesh_txupQ_pending_delete_child",
        "esp_mesh_txupQ_pending_get_cidx", "esp_mesh_txupQ_pending_get_xonseq",
        "esp_mesh_txupQ_pending_clear_xonseq", "esp_mesh_available_txupQ_num", "esp_mesh_send_xon",
        "esp_mesh_recv_xon", "esp_mesh_operation_rxseqno", "mesh_xon_deliver_packet",
        "mesh_xon_flush_packets", "mesh_xon_process_disconnected", "mesh_xon_process_expired",
        "mesh_xon_process_no_wnd", "mesh_ps_tx", "esp_mesh_forward_check_active",
        "esp_mesh_discard_context", "esp_mesh_send_block_start", "esp_mesh_send_block_event",
        "esp_mesh_send_block_time", "esp_mesh_flush_upstream_packets", "mesh_flush_upstream_packets",
        "mesh_flush_txQ", "esp_mesh_tx_tid_flush", "mesh_tx_tid_stop", "esp_mesh_get_tx_pending",
        "mesh_get_tx_pending", "esp_mesh_print_txQ_waiting", "mesh_print_txQ_waiting")
    grammar = {
        "start_stop": ((
            (("esp_mesh_send_block_init",), 1, 1),
            (("esp_mesh_tx_task_init",), 1, 1),
            (RUNNING, 1, 12),
            (("esp_mesh_send_block_deinit",), 1, 1),
            (("esp_mesh_tx_task_deinit",), 1, 1),
        ), 3),
    }


# --- libwapi.a (wave47), lane D seqdiff-wapi -----------------------------------------
# WAPI keeps its state in gWapiSm (.bss.gWapiSm, member state) and the three objects
# wapi_sm_init allocates through osi_slot_372 (callback table 28 B, sm 428 B, sub-ctx
# 16 B). wave47's bump allocator places them in arena 0x3800..0x3f80.
W47_ALLOC = (0x3800, 0x3f80, "WAPI allocations")
W47_SM = (0x2400, 0x25e0, "case sm object")


class Wapi(FamilyMember):
    """libwapi.a(wapi.o): WAI state machine through gWapiSm (wave47).

    The global entries (init, the net80211 callback table wapi_sm_init registers,
    the TX-done callback and deinit) read gWapiSm. After a real wapi_sm_init,
    gWapiSm points at the allocated sm, whose sub-ctx holds the real wapi_get_bssid,
    wapi_sm_ether_send and wapi_set_key, so receive-side negotiation runs through
    the real siblings."""
    archive = "libwapi.a"
    member = "wapi.o"
    family = "wave47"
    representative = "wapi_sm_init"
    state_ranges = (W47_ALLOC,)
    weights = {n: 6 for n in ("wapi_sm_init", "wapi_sm_deinit", "esp_wifi_internal_wapi_init",
                              "esp_wifi_internal_wapi_deinit", "wapi_sm_rx_pkt", "wapi_txcb",
                              "wapi_sm_notify_assoc", "wapi_set_bssid", "wapi_set_assoc_wapi_ie",
                              "wapi_parse_wapi_ie", "wapi_derive_base_key", "wapi_set_ap_wapi_ie")}
    grammar = {
        # init, the association-time callbacks net80211 makes, key negotiation
        # frames and the TX-done callback, then disassociation/deinit.
        "assoc": ((
            (("wapi_sm_init", "esp_wifi_internal_wapi_init"), 1, 1),
            (("wapi_parse_wapi_ie", "wapi_set_ap_wapi_ie", "wapi_set_bssid", "wapi_set_assoc_wapi_ie"), 1, 5),
            (("wapi_derive_base_key",), 0, 1),
            (("wapi_sm_notify_assoc",), 1, 1),
            (("wapi_sm_rx_pkt", "wapi_txcb"), 1, 10),
            (("wapi_sm_deinit", "esp_wifi_internal_wapi_deinit"), 1, 1),
        ), 3),
        # reassociation (rekey) without deinit
        "reassoc": ((
            (("wapi_sm_init",), 1, 1),
            (("wapi_set_bssid", "wapi_set_assoc_wapi_ie", "wapi_sm_notify_assoc"), 1, 3),
            (("wapi_sm_rx_pkt",), 1, 6),
            (("wapi_set_bssid", "wapi_sm_notify_assoc"), 1, 2),
            (("wapi_sm_rx_pkt", "wapi_txcb"), 1, 6),
            (("wapi_sm_deinit",), 1, 1),
        ), 2),
    }


    def world_writes(self):
        return _w47_world()


def _w47_world():
    """wpa_crypto_funcs.hmac_sha256_vector: esp_wifi_init always installs the
    supplicant's crypto table before WAPI runs, and the real wapi_mk_mic and
    wapi_check_mic call through it (lw a5,8(wpa_crypto_funcs)). wave47 leaves
    0x2a00 at the arena fill, so retail jumps to a garbage address. Point it at the
    otherwise unused wapi_fp_124 stub (records the call, returns its slot)."""
    from wave47_callbacks import ADDR_MAP
    return ((0x2a00 + 8, ADDR_MAP["wapi_fp_124"].to_bytes(4, "little")),)


class WapiSM(Wapi):
    """libwapi.a(wapi.o), WAI key negotiation on one persistent sm object.

    Every retail caller hands the receive path the single gWapiSm object, so this
    view persists the case sm (arena 0x2400..0x25e0: state word +4, sequence
    counters +368/+370, BKID +320, challenges +224/+256, key slots +12.., the
    fragment buffer +408/+412/+416 and the rekey flags +389/+405) across calls.
    Its ops table (+0) stays the case's wapi_fp stubs. HMAC-SHA256 is not modelled
    (the hmac pointer is a stub that writes nothing), and neither is the peer
    address, which the stub ops[2] never writes. The bodies whose verdict is
    decided by that unwritten memory stay stubbed, and their return slots come
    from the drawn case (wave47 already sets them per case): wapi_check_mic (the
    MIC compare), wapi_check_addid (memcmp against ops[2]'s unwritten 6-byte
    stack buffer) and key_derivation_hmac_sha256 (whose short tail copies an
    uninitialised 32-byte stack digest into the sm). Without them every 1/3 and
    3/3 frame stopped at "Invalid ADDID" (692 of 200 grammar sequences' rejects)."""
    initial = "wapi_process_packet_type[a2=106]"
    keep_stubbed = ("wapi_check_mic", "wapi_check_addid", "key_derivation_hmac_sha256")
    # wave47 ARITY records neither stub (default 2). Retail wapi_check_mic reads
    # a0..a5 (mv s0,a5 at +6: the log label; a3 the key id at +0x10, a4 the MIC at
    # +0x54); wapi_check_addid reads a0..a2 (mv s2,a2 at +0x14: the log label).
    arity = {"wapi_check_mic": 6, "wapi_check_addid": 3}
    state_ranges = (W47_ALLOC, W47_SM)
    weights = {"wapi_process_packet_type": 6, "wapi_unicast_1_3": 6}
    grammar = {
        # 1/3 -> 3/3 (unicast key installed, state 0) -> 1/2 multicast announcements,
        # then a USK rekey round (1/3 again from IDLE).
        "unicast_multicast": ((
            (("wapi_unicast_1_3[a2=62]",), 1, 2),
            (("wapi_process_packet_type[a2=106]",), 1, 2),
            (("wapi_process_packet_type[a2=96]",), 1, 3),
        ), 3),
        # fragmented WAI frames: first, next and last fragments (more-fragment and
        # sequence state at +408..+427), mixed with whole frames.
        "fragments": ((
            (("wapi_process_packet_type[a2=28]",), 1, 4),
            (("wapi_process_packet_type[a2=20]",), 1, 2),
            (("wapi_process_packet_type[a2=106]", "wapi_process_packet_type[a2=96]", "wapi_unicast_1_3"), 0, 2),
        ), 3),
    }


class WapiGlue(FamilyMember):
    """libwapi.a(wapi_glue.o): sm parameters, AP/assoc IE buffers, WAI header
    sequence checks and negotiation completion on one persistent sm object."""
    archive = "libwapi.a"
    member = "wapi_glue.o"
    family = "wave47"
    representative = "wapi_sm_set_param"
    state_ranges = (W47_ALLOC, W47_SM)
    weights = {n: 6 for n in ("wapi_sm_set_param", "wapi_sm_get_param", "wapi_sm_set_ap_wapi_ie",
                              "wapi_sm_set_assoc_wapi_ie_default", "wapi_sm_check_header",
                              "wapi_supplicant_key_neg_complete")}
    grammar = {
        # association: parse the AP IE, record cipher/AKM params, build and store the
        # assoc IE and the AP IE, check WAI headers, complete negotiation; again on
        # reassociation (the IE buffers are freed and reallocated).
        "assoc": ((
            (("wapi_sm_parse_wapi_ie", "wapi_sm_set_param"), 1, 4),
            (("wapi_sm_set_assoc_wapi_ie_default", "wapi_sm_set_ap_wapi_ie"), 1, 3),
            (("wapi_sm_get_param", "wapi_sm_check_header", "wapi_sm_set_header", "wapi_sm_asue_challenge"), 1, 8),
            (("wapi_supplicant_key_neg_complete", "wapi_neg_complete"), 1, 1),
        ), 3),
    }

    def world_writes(self):
        return _w47_world()


# --- libsmartconfig.a (lane D): sniffer session, ESP-Touch and AirKiss decoders (wave49) ---
# wave49 places every libsmartconfig global at a fixed arena slot (LAYOUT, 0x2000..0x2300)
# and serves the OS adapter's malloc/calloc/zalloc (osi_slot_360/368/372) from a bump
# area at 0x3900..0x3d80 (_w49_bump). The decoders' globs live there, so it persists.
_SC_ALLOCATIONS = ((0x3900, 0x3d80, "smartconfig allocations"),)


class _SmartConfigMember(FamilyMember):
    archive = "libsmartconfig.a"
    family = "wave49"
    state_ranges = _SC_ALLOCATIONS

    @property
    def support(self):
        # verify.build() links wave49 against libgcc (sc_listen_next_channel's 64-bit
        # channel-mask shift calls __lshrdi3); the whole member needs it too.
        import subprocess
        import verify as shared
        libgcc = subprocess.check_output([shared.tool("gcc"), "-march=rv32imc", "-mabi=ilp32",
                                          "-print-libgcc-file-name"], text=True).strip()
        return ("extra.o", "libc.o", libgcc)


class ScSniffer(_SmartConfigMember):
    """libsmartconfig.a(sc_sniffer.o): the SmartConfig session (SnifGlob, the AP and
    channel lists, the channel timer): configure, start, scan done, channel hopping,
    restart and stop."""
    member = "sc_sniffer.o"
    representative = "sc_init_sniffer_glob"
    _running = ("sc_wifi_scan_done", "sc_channel_timer_cb_local", "sc_listen_next_channel", "sc_add_bss",
                "sc_PackCallback", "smartconfig_get_status", "esp_smartconfig_get_type",
                "esp_smartconfig_get_version", "esp_smartconfig_get_rvd_data", "sc_smartconfig_restart_local",
                "sc_system_init_done")
    # esp_smartconfig_set_type, start and stop run their *_local bodies on the Wi-Fi task
    # (esp_wifi_ipc_internal); a session is configure, start, the scan-done and channel
    # timer callbacks while sniffing, then stop. Repeated, since a second start after a
    # stop is where a missed reset shows.
    grammar = {
        "session": ((
            (("esp_smartconfig_set_type_local", "esp_smartconfig_fast_mode_local",
              "esp_esptouch_set_timeout_local", "esp_smartconfig_internal_set_encrypt"), 0, 3),
            (("esp_smartconfig_start_local",), 1, 1),
            (("sc_wifi_scan_done",), 0, 1),
            (_running, 1, 12),
            (("esp_smartconfig_stop_local",), 1, 1),
        ), 3),
    }
    weights = dict.fromkeys(("esp_smartconfig_start_local", "esp_smartconfig_stop_local",
                             "esp_smartconfig_set_type_local", *_running), 6)


class ScEsptouch(_SmartConfigMember):
    """libsmartconfig.a(sc_esptouch.o): the ESP-Touch v1 decoder (pETGuideGlob,
    pTouchGlob and the restart timers): init, feed frames, lock, free."""
    member = "sc_esptouch.o"
    representative = "TOUCH_Init_glob"
    _frames = ("TOUCH_Deal_with", "TOUCH_Find_sync_ht20", "TOUCH_Find_sync_ht40",
               "TOUCH_Find_sync_ht20_end.constprop.0")
    # esp_smartconfig_start_local inits the guide glob; the sniffer callback feeds frames
    # to TOUCH_Deal_with (the sync searches run under it, or directly from the HT40
    # path); locking a channel allocates the decode glob; stop frees both.
    grammar = {
        "decode": ((
            (("TOUCH_Init_guide_glob",), 1, 1),
            (_frames + ("get_delay_restart_flag",), 1, 10),
            (("TOUCH_Init_glob",), 0, 1),
            (_frames + ("set_delay_restart_flag", "get_delay_restart_flag", "restart_delay_cb_local"), 1, 10),
            (("TOUCH_Free_glob",), 0, 1),
            (("TOUCH_Free_guide_glob",), 1, 1),
        ), 3),
    }
    weights = dict.fromkeys(("TOUCH_Init_guide_glob", "TOUCH_Init_glob", "TOUCH_Free_glob",
                             "TOUCH_Free_guide_glob", *_frames), 6)


class ScAirkiss(_SmartConfigMember):
    """libsmartconfig.a(sc_airkiss.o): the AirKiss decoder (pAKGuideGlob, pAkDiret,
    pAkTrans): init, find the channel, decode, free."""
    member = "sc_airkiss.o"
    representative = "KISS_Init_guide_glob"
    _frames = ("KISS_Deal_with", "KISS_Deal_with_ht20", "KISS_Find_channel", "KISS_Find_channel_direct",
               "KISS_Find_channel_trans", "KISS_Find_channel_end", "KISS_Get_sequ_data")
    grammar = {
        "decode": ((
            (("KISS_Init_guide_glob",), 1, 1),
            (("KISS_Init_Glob_Diret", "KISS_Init_Glob_Trans"), 0, 2),
            (_frames, 1, 15),
            (("KISS_Free_Glob_Diret", "KISS_Free_Glob_Trans"), 0, 2),
            (("KISS_Free_guide_glob",), 1, 1),
        ), 3),
    }
    weights = dict.fromkeys(("KISS_Init_guide_glob", "KISS_Init_Glob_Diret", "KISS_Init_Glob_Trans",
                             "KISS_Free_Glob_Diret", "KISS_Free_Glob_Trans", "KISS_Free_guide_glob", *_frames), 6)


SMARTCONFIG_MEMBERS = {"sc_sniffer": ScSniffer(), "sc_esptouch": ScEsptouch(), "sc_airkiss": ScAirkiss()}
# --- end libsmartconfig.a ---


class BTSlice(Member):
    """Periodic connection reservations, with the member's real compute sibling."""
    archive = "libbtdm_app.a"
    member = "sch_slice.o"
    family = "wave55"
    representative = "r_sch_slice_compute"
    initial = representative
    arity_from_headers = arity_from_retail = arity_from_ledger = False
    grammar = {"reservation": ((
        (("r_sch_slice_per_add",), 1, 1),
        (("r_sch_slice_compute",), 1, 3),
        (("r_sch_slice_per_remove",), 1, 1),
        (("r_sch_slice_compute",), 1, 2),
    ), 3)}

    def entries(self):
        return ("r_sch_slice_compute", "r_sch_slice_per_add", "r_sch_slice_per_remove")

    def sequence_cases(self, material):
        import btdm_world as world
        import wave55_callbacks as cb
        arena, _ = world.case_image(world.PAIRED, cb)
        c = world.PERIPHERAL
        args = {"r_sch_slice_compute": (), "r_sch_slice_per_add": (4, c.link, c.period, c.duration, 0),
                "r_sch_slice_per_remove": (4, c.link)}
        return {name: [(args[name], arena)] for name in self.entries()}

    @property
    def compare_ranges(self):
        import wave55_callbacks as cb
        return tuple((s, ARENA + cb.LAYOUT[s][1], n) for s, n in
                     (("sch_slice_env", 96), ("sch_slice_params", 6)))

    @property
    def world_ranges(self):
        return tuple((addr, size) for _, addr, size in self.compare_ranges)

    def world_fill(self, machine, memory):
        from struct import pack
        import btdm_world as world
        import wave55_callbacks as cb
        _, globals_ = world.case_image(world.PAIRED, cb)
        for address, raw in globals_:
            machine.cpu.mem_write(address, raw)
        machine.ret_by_cb = world.returns(world.PAIRED, cb)
        machine.cpu.mem_write(cb.PLF_TBL + 56, pack("<I", cb.ADDR_MAP["plf_slot_56"]))
        # IRAM tail-calls through this table. Each image has its own linked address.
        machine.cpu.mem_write(cb.IP_TBL + 1820, pack("<I", machine.image.functions[self.representative]))


MEMBERS = {"bt_slice": BTSlice(), "pm": PM(), "lmac": LMAC(), "trc": TRC(), "rate_control": RateControl(), "esf_buf": EsfBuf(),
           "hal_mac": HalMac(), "wdev": WDev(), "pp": PP(), "coex_schm": CoexScheme(), "coex_core": CoexCore(),
           "phy_init": PhyInit(), "phy_tx_cal": PhyTxCal(), "output": Output(), "scan": Scan(),
           "sta": Sta(), "sta_mlme": StaMLME(), "cnx": Cnx(), "hostap": Hostap(),
           "hostap_softap": HostapSoftAP(), "manatick": Manatick(),
           "wapi": Wapi(), "wapi_sm": WapiSM(), "wapi_glue": WapiGlue()}
MEMBERS.update(MESH_MEMBERS)
MEMBERS["mesh_schedule"] = MeshSchedule()
MEMBERS.update(SMARTCONFIG_MEMBERS)


# --- Lane D: libespnow.a(espnow.o), the esp_now_* API over manatick.o (2026-11-29) ---

class EspNow(Manatick):
    """libespnow.a(espnow.o) linked with manatick.o (wave48).

    Every esp_now_* body takes g_espnow_lock and calls its mt_* sibling directly, so
    the two members are one unit: the API's state is manatick.o's g_mt and peer list.
    Linking espnow.o alone would stub every mt_* and leave nothing to persist."""
    member = "espnow.o"
    linked_with = ("manatick.o",)
    representative = "esp_now_deinit"
    initial = "mt_deinit"
    exclude = ()
    weights = {n: 6 for n in (
        "esp_now_init", "esp_now_deinit", "esp_now_add_peer", "esp_now_del_peer", "esp_now_mod_peer",
        "esp_now_get_peer", "esp_now_fetch_peer", "esp_now_is_peer_exist", "esp_now_get_peer_num",
        "esp_now_send", "esp_now_set_pmk", "esp_now_register_send_cb", "esp_now_register_recv_cb",
        "esp_now_unregister_send_cb", "esp_now_unregister_recv_cb", "mt_send_cb", "mt_recv_cb")}

    _adds = ("esp_now_add_peer[seq]", "esp_now_add_peer[seq]", "esp_now_add_peer[seq]", "esp_now_add_peer")
    _peer_ops = ("esp_now_mod_peer[seq]", "esp_now_mod_peer[seq]", "esp_now_mod_peer",
                 "esp_now_get_peer[seq]", "esp_now_is_peer_exist[seq]", "esp_now_get_peer_num",
                 "esp_now_fetch_peer", "esp_now_set_peer_rate_config[seq]", "esp_now_set_pmk",
                 "esp_now_get_version", "esp_now_set_user_oui", "esp_now_get_user_oui",
                 "esp_now_set_wake_window", "esp_now_get_peer[seq]", "esp_now_is_peer_exist[seq]")
    _traffic = ("esp_now_send[seq]", "esp_now_send[seq]", "esp_now_send", "mt_send_cb", "mt_recv_cb",
                "esp_now_fetch_peer", "esp_now_get_peer_num")
    grammar = {
        # esp_now_init, callbacks, peers, traffic and its completions, teardown.
        "api_lifecycle": ((
            (("esp_now_init[seq]", "esp_now_init[seq]", "esp_now_init"), 1, 1),
            (("esp_now_register_send_cb[seq]", "esp_now_register_recv_cb[seq]", "esp_now_set_pmk"), 0, 3),
            (_adds, 1, 4),
            (_peer_ops, 1, 8),
            (_traffic, 0, 6),
            (("esp_now_del_peer[seq]", "esp_now_del_peer", "esp_now_get_peer_num",
              "esp_now_is_peer_exist[seq]"), 0, 3),
            (("esp_now_unregister_send_cb", "esp_now_unregister_recv_cb"), 0, 2),
            (("esp_now_deinit",), 1, 1),
        ), 3),
        # API calls on either side of init and deinit (not-initialized returns).
        "uninitialized": ((
            (_adds + _peer_ops + _traffic + ("esp_now_deinit", "esp_now_del_peer[seq]"), 1, 4),
            (("esp_now_init[seq]", "esp_now_init"), 1, 1),
            (_adds + _peer_ops, 1, 4),
            (("esp_now_deinit",), 1, 2),
        ), 2),
    }

    _roles = {"add": "esp_now_add_peer", "mod": "esp_now_mod_peer", "get": "esp_now_get_peer",
              "exist": "esp_now_is_peer_exist", "del": "esp_now_del_peer", "send": "esp_now_send",
              "rate": "esp_now_set_peer_rate_config",
              "send_cb": "esp_now_register_send_cb", "recv_cb": "esp_now_register_recv_cb"}

    def sequence_cases(self, material):
        """Also esp_now_init from the generic case 1 world with its privacy-MAC IPC
        succeeding or not needed (g_wifi_menuconfig +0x61), so a lifecycle starts."""
        from wave48_callbacks import RET_MAP
        out = super().sequence_cases(material)
        menu = 0x3740 + 0x61
        ipc = RET_MAP["esp_wifi_ipc_internal"] - ARENA
        for privacy in (0, 1):
            memory = bytearray(material["esp_now_init"][1][1])
            memory[menu] = privacy
            memory[ipc:ipc + 4] = bytes(4)
            out.setdefault("esp_now_init", []).append(((), bytes(memory)))
        return out

    def after_stub(self, machine, callback, cpu, args):
        """net80211's ESP-NOW init flag (`ieee80211_espnow_set_init_flag` /
        `_get_init_flag`, one byte in g_ic) is the flag esp_now_init sets after a
        successful mt_init and esp_now_deinit clears after mt_deinit; every API body
        reads it back. Model it as world, starting cleared (the mt_deinit initial
        state), instead of taking each case's constant return slot."""
        from unicorn import riscv_const as rv
        super().after_stub(machine, callback, cpu, args)
        if callback == "ieee80211_espnow_set_init_flag":
            machine._w48_espnow_init = args[0] & 0xff
        elif callback == "ieee80211_espnow_get_init_flag":
            cpu.reg_write(rv.UC_RISCV_REG_A0, getattr(machine, "_w48_espnow_init", 0))


MEMBERS["espnow"] = EspNow()

# Round 3 (members3.py): the rest of Claude's lane.
from members3 import ROUND3  # noqa: E402
MEMBERS.update(ROUND3)


def names():
    return sorted(MEMBERS)


def get(name):
    return MEMBERS[name]

