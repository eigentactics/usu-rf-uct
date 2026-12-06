# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Connected and periodic-event fixtures for the C3 BLE controller.

Layout evidence is in bt-world-01.

The scenario uses controller units (1.25 ms intervals, 10 ms timeouts, 28-bit
half-slot clocks). Object addresses belong to the verifier, not to the chip.
Heap objects and EM windows live in the observed 16 KiB arena in both builds.
"""
from dataclasses import dataclass, replace
from enum import Enum, IntEnum
from struct import pack, pack_into

ARENA = 0x400000
CAPACITY = 3
CLOCK_MASK = 0x0fffffff
NO_ANCHOR = 0xffffffff
# Disjoint from wave55, wave56, wave59 linker storage and callback tables.
OPTIONS = ARENA + 0x2800
EXT_OPTIONS = ARENA + 0x2840
RADIO = ARENA + 0x2900
MANAGER = ARENA + 0x2a00
ACTIVITIES = ARENA + 0x2b00
LINKS = ARENA + 0x2c00
CONTROLLERS = ARENA + 0x2e00
CONTROL_EM = ARENA + 0x3000
TX_EM = ARENA + 0x3200
TIMER = ARENA + 0x3500
MESSAGE = ARENA + 0x3510
VERSION_HEADER = ARENA + 0x3520
VERSION_PARAM = VERSION_HEADER + 12
VERSION_TIMER = ARENA + 0x3540
TASK_DESC = ARENA + 0x3550
TASK_STATES = ARENA + 0x3560
HCI_COMMAND = ARENA + 0x3570
PER_ADV_ENV = ARENA + 0x3c00
SYNC_ENV = ARENA + 0x3a40
PER_ADV_PARAMS = ARENA + 0x3700
SYNC_INFO = ARENA + 0x3720
SYNC_PARAMS = ARENA + 0x3740
SYNC_FLAGS = ARENA + 0x3760
COEX_STATE = ARENA + 0x3780
DYNAMIC_PTI = ARENA + 0x3800
NEXT_CHANNEL_MAP = ARENA + 0x3820
PERIODIC_RADIO = ARENA + 0x3900
CHANNEL_MAP = bytes.fromhex("ffffffff1f")
PRIORITIES = bytes.fromhex("05010c0110010a010e01100105010a010c010a010a01")
FIXED_TX_TIME = (80, 44, 720, 462)


class Phase(IntEnum):
    SCHEDULED = 0
    ACTIVE = 1
    STOPPING_ACTIVE = 2


class VersionStage(Enum):
    QUEUED = "queued"
    REGISTERED = "registered"
    WAITING = "waiting"
    PAUSED = "paused"
    PAUSED_IDLE = "paused_idle"


@dataclass(frozen=True)
class Connection:
    link: int
    peripheral: bool = False
    phase: Phase = Phase.SCHEDULED
    interval: int = 24
    latency: int = 0
    timeout: int = 200
    anchor: int = 0x2000
    event: int = 12
    rate: int = 0
    csa2: bool = True
    received: bool = False

    def __post_init__(self):
        if not 0 <= self.link < CAPACITY or self.phase not in tuple(Phase):
            raise ValueError("unsupported link or event phase")
        if not 6 <= self.interval <= 3200 or not 0 <= self.latency <= 499:
            raise ValueError("invalid interval or peripheral latency")
        if not 10 <= self.timeout <= 3200 or self.timeout * 4 <= (self.latency + 1) * self.interval:
            raise ValueError("invalid supervision timeout")
        if self.rate not in range(4) or self.anchor not in range(CLOCK_MASK + 1):
            raise ValueError("invalid PHY or anchor")
        if not 0 <= self.event <= 65535:
            raise ValueError("event counter must fit in a halfword")
        if self.received and self.phase == Phase.SCHEDULED:
            raise ValueError("a scheduled event has not received a packet")

    @property
    def env(self):
        return LINKS + 156 * self.link

    @property
    def llc(self):
        return CONTROLLERS + 76 * self.link

    @property
    def period(self):
        return self.interval * 4

    @property
    def duration(self):
        # r_lld_con_evt_time_update_eco, default slice policy, 27-byte DLE.
        air = 2704 if self.rate >= 2 else 328
        return max(2500, 2 * (air + 150 + FIXED_TX_TIME[min(self.rate, 2)]))

    @property
    def last_anchor(self):
        return (self.anchor - self.period) & CLOCK_MASK

    @property
    def drift(self):
        # Local and peer accuracy are each 50 ppm. r_lld_con_sched_hack adds 64.
        return (100 * self.period // 1600 + 64) if self.peripheral else 0

    @property
    def start_ticks(self):
        return (self.anchor * 625 - self.drift) % ((CLOCK_MASK + 1) * 625)

    def lld(self, next_element, start_callback, cancel_callback):
        env = bytearray(156)
        drift = self.drift
        coarse, fine = divmod(self.start_ticks, 625)
        pack_into("<III", env, 0, next_element, coarse & CLOCK_MASK, fine)
        pack_into("<IHBBIII", env, 16, self.duration + 2 * drift, 0x2000, 14, 0,
                  start_callback, 0, cancel_callback)
        sync = self.anchor if self.received else self.last_anchor
        pack_into("<IIIII", env, 72, self.anchor, 2 * drift, sync, sync, self.last_anchor)
        pack_into("<IIII", env, 92, self.duration, 0, self.period, self.timeout * 32)
        pack_into("<HH", env, 108, fine, 0)
        pack_into("<H", env, 114, self.latency)
        pack_into("<HHH", env, 122, 50, self.event,
                  int(self.phase == Phase.SCHEDULED))
        if not self.csa2:
            pack_into("<H", env, 128, (11 * self.event) % 37)
        air = 2704 if self.rate >= 2 else 328
        flags = 0x12 | int(self.peripheral) | (0 if self.csa2 else 0x200) | (int(self.received) << 8)
        pack_into("<HHHH", env, 132, flags, 27, air, air)
        env[140:149] = bytes((27, 11, self.link, self.phase, 0, 0, 0, self.rate, self.rate))
        pack_into("<H", env, 152, 0xffff)
        return bytes(env)

    def controller(self):
        env = bytearray(76)
        env[8:13] = CHANNEL_MAP
        air = 2704 if self.rate >= 2 else 328
        phy = (1, 2, 3, 3)[self.rate]
        pack_into("<7H2BH", env, 14, self.interval, self.latency, self.timeout,
                  27, 27, air, air, phy, phy, 519)
        pack_into("<H", env, 66, int(not self.peripheral))
        return bytes(env)

    def control_record(self):
        cs = bytearray(90)
        pack_into("<HHH", cs, 0, 2 + self.peripheral, 0x800 | self.link,
                  0x1100 | self.rate << 2 | self.rate)
        pack_into("<II", cs, 12, 0xc357a629 ^ self.link, 0x512a39)
        channel = (11 * self.event) % 37 if not self.csa2 else 0
        pack_into("<H", cs, 22, 0x8000 | int(self.csa2) << 14 | 11 << 8 | channel)
        pack_into("<H", cs, 28, 0x1400 + 126 * self.link)
        cs[34:39] = CHANNEL_MAP
        pack_into("<H", cs, 40, 251)
        pack_into("<H", cs, 80, self.event)
        return bytes(cs)


@dataclass(frozen=True)
class PeriodicAdvertiser:
    """One live lld_per_adv event. Times are 28-bit half-slot clocks."""
    activity: int
    phase: Phase = Phase.SCHEDULED
    interval: int = 24
    anchor: int = 0x0fffffe0
    event: int = 0xfffe
    duration: int = 3125
    phy: int = 1
    pending_data: bool = False
    chmap_pending: bool = False
    descriptor_done: bool = False

    def __post_init__(self):
        if not 0 <= self.activity < CAPACITY or self.phase not in tuple(Phase):
            raise ValueError("unsupported periodic-advertising activity or phase")
        if not 6 <= self.interval <= 0xffff or self.anchor not in range(CLOCK_MASK + 1):
            raise ValueError("invalid periodic-advertising interval or anchor")
        if not 0 <= self.event <= 0xffff or self.phy not in range(4):
            raise ValueError("invalid periodic-advertising event or PHY")

    @property
    def env(self):
        return PER_ADV_ENV + 0x80 * self.activity

    @property
    def period(self):
        return self.interval * 4

    @property
    def start_ticks(self):
        return self.anchor * 625

    def lld(self, next_element, callbacks):
        env = bytearray(96)
        if callbacks.__name__ == "wave59_callbacks":
            start, cancel = "r_lld_per_adv_evt_start_cbk", "r_lld_per_adv_evt_canceled_cbk"
        else:
            start, cancel = "ip_slot_740", "ip_slot_736"
        pack_into("<III", env, 0, next_element, self.anchor, 0)
        pack_into("<I", env, 16, self.duration)
        pack_into("<HBB", env, 20, 0x2001, 12, 0)
        pack_into("<II", env, 24, callbacks.ADDR_MAP[start], callbacks.ADDR_MAP[cancel])
        if self.pending_data:
            pack_into("<HB", env, 36, 0x1234, 7)
        env[40:47] = bytes.fromhex("d6be898e563412")
        env[47:52] = CHANNEL_MAP
        env[52:57] = bytes.fromhex("efffffff1f")
        pack_into("<H", env, 58, 10)
        env[60], env[61] = int(self.chmap_pending), int(self.chmap_pending)
        pack_into("<II", env, 64, self.period, self.duration)
        pack_into("<HHHH", env, 72, 0x40, 0, self.event, self.event)
        env[82:89] = bytes((self.activity, self.phase, 0, self.phy, 127, 11, 2))
        return bytes(env)

    def control_record(self):
        cs = bytearray(90)
        pack_into("<HHH", cs, 0, 6, 0x0800 | self.activity,
                  self.phy | self.phy << 2 | self.phy << 4)
        pack_into("<HHHH", cs, 12, 0x89d6, 0x8ebe, 0x3456, 0x12)
        pack_into("<H", cs, 22, 0xc027)
        cs[34:39] = CHANNEL_MAP
        pack_into("<H", cs, 40, 0x3e72)
        pack_into("<H", cs, 80, self.event)
        return bytes(cs)

    def descriptors(self):
        raw = bytearray(14 * 9)
        first = 14 * 9 * self.activity
        for i in range(2):
            following = first + 14 * (1 - i)
            pack_into("<H", raw, 14 * i, 0x8000 | following)
        if self.descriptor_done:
            pack_into("<H", raw, 6, 0x1000)
        return bytes(raw)


@dataclass(frozen=True)
class SyncReceiver:
    """One lld_sync receiver locked to a periodic train."""
    activity: int
    phase: Phase = Phase.SCHEDULED
    interval: int = 24
    anchor: int = 0x20
    event: int = 0xffff
    established: bool = True
    skip: int = 2
    aux_mode: int = 0
    trunc_pending: bool = False
    received: bool = False
    chmap_pending: bool = False
    dynamic_active: bool = False
    phy: int = 1
    duration: int = 2500
    reference_intervals: int = 1
    fine: int = 125

    def __post_init__(self):
        if not 0 <= self.activity < CAPACITY or self.phase not in tuple(Phase):
            raise ValueError("unsupported sync activity or phase")
        if not 6 <= self.interval <= 0xffff or self.anchor not in range(CLOCK_MASK + 1):
            raise ValueError("invalid sync interval or anchor")
        if not 0 <= self.event <= 0xffff or self.aux_mode not in (0, 1, 2):
            raise ValueError("invalid sync event or AUX mode")
        if self.phy not in range(3):
            raise ValueError("invalid sync PHY")
        if not 1 <= self.reference_intervals <= 0xffff or not 0 <= self.fine < 625:
            raise ValueError("invalid sync reference distance or fine time")

    @property
    def env(self):
        return SYNC_ENV + 0x80 * self.activity

    @property
    def period(self):
        return self.interval * 4

    @property
    def start_ticks(self):
        return ((self.anchor - 2) & CLOCK_MASK) * 625 + self.fine

    def lld(self, next_element, callbacks):
        env = bytearray(112)
        if callbacks.__name__ == "wave59_callbacks":
            start, cancel = "r_lld_sync_evt_start_cbk", "r_lld_sync_evt_canceled_cbk"
        else:
            start, cancel = "ip_slot_324", "ip_slot_320"
        coarse = (self.anchor - 2) & CLOCK_MASK
        pack_into("<III", env, 0, next_element, coarse, self.fine)
        pack_into("<I", env, 16, self.duration)
        pack_into("<HBB", env, 20, 0x2001, 16, 0)
        pack_into("<II", env, 24, callbacks.ADDR_MAP[start], callbacks.ADDR_MAP[cancel])
        pack_into("<Ih", env, 36, coarse, self.fine)
        pack_into("<I", env, 44, 160)
        env[49] = self.phy
        pack_into("<I", env, 52, 6400)
        reference = (self.anchor - self.reference_intervals * self.period) & CLOCK_MASK
        pack_into("<III", env, 56, reference, reference, self.period)
        pack_into("<I", env, 68, self.anchor)
        pack_into("<HHHHHH", env, 72, self.fine, self.event, self.skip,
                  (self.event + self.skip + 1) & 0xffff, 3, 300)
        env[85:92] = bytes((self.activity, 0, int(self.established), self.phy,
                            0, 5, self.phase))
        env[92:97] = CHANNEL_MAP
        env[97:102] = bytes((int(self.chmap_pending), int(self.received), self.aux_mode,
                             int(self.skip != 0), int(self.dynamic_active)))
        pack_into("<II", env, 104, (self.anchor - 4) & CLOCK_MASK,
                  (self.anchor + 4) & CLOCK_MASK)
        return bytes(env)

    def control_record(self):
        cs = bytearray(90)
        pack_into("<HHH", cs, 0, 42, self.activity,
                  0x1000 | self.phy << 4 | self.phy << 2)
        pack_into("<II", cs, 12, 0x8e89bed6, 0x123456)
        pack_into("<H", cs, 22, 0xc000)
        cs[34:39] = CHANNEL_MAP
        pack_into("<HH", cs, 40, 0x3e72, 0)
        pack_into("<H", cs, 80, self.event)
        return bytes(cs)


@dataclass(frozen=True)
class World:
    links: tuple[Connection, ...] = ()
    # LLM timer 4 begins after the first central connection. Its expiry posts
    # the zero-length (4, 0, 255) message and wakes kernel event 3.
    timer_stage: str = "armed"
    version: VersionStage | None = None  # host read remote version on the first link
    trains: tuple[PeriodicAdvertiser, ...] = ()
    syncs: tuple[SyncReceiver, ...] = ()
    clock: int | None = None
    insert_results: tuple[int, ...] = (0,)
    dynamic_pti: bool = False
    periodic_config: bool = False
    static_pti: bool = False
    tx_power: int = 127
    start_phy: int = 2
    sync_unit: int = 0
    start_hook: bool = False

    def __post_init__(self):
        activities = [c.link for c in self.links]
        activities += [e.activity for e in (*self.trains, *self.syncs)]
        if len(set(activities)) != len(activities):
            raise ValueError("duplicate activity index")
        events = (*self.links, *self.trains, *self.syncs)
        if sum(c.phase != Phase.SCHEDULED for c in events) > 1:
            raise ValueError("only one arbiter element can be current")
        # The caller supplies queued links in arbiter order. Check consecutive
        # reservations in modular time, including the current element.
        order = [c for c in events if c.phase != Phase.SCHEDULED]
        order += [c for c in events if c.phase == Phase.SCHEDULED]
        clock_ticks = (CLOCK_MASK + 1) * 625
        for first, following in zip(order, order[1:]):
            delta = (following.start_ticks - first.start_ticks) % clock_ticks
            drift = getattr(first, "drift", 0)
            if not first.duration + 2 * drift <= delta < clock_ticks // 2:
                raise ValueError("connection reservations overlap or are out of order")
        if self.timer_stage not in ("armed", "posted"):
            raise ValueError("unknown LLM timer stage")
        if self.timer_stage == "posted" and not any(not c.peripheral for c in self.links):
            raise ValueError("this LLM timer requires a central connection")
        if self.version is not None and (not self.links or self.version not in tuple(VersionStage)):
            raise ValueError("version exchange requires an active link and a known phase")
        if self.clock is not None and self.clock not in range(CLOCK_MASK + 1):
            raise ValueError("controller clock is outside the 28-bit domain")
        if not self.insert_results:
            raise ValueError("the arbiter result stream cannot be empty")
        if (self.trains or self.syncs) and not self.periodic_config:
            raise ValueError("periodic activities require their controller configuration")
        if not -128 <= self.tx_power <= 127 or self.start_phy not in (1, 2, 3):
            raise ValueError("invalid periodic start power or PHY")
        if self.sync_unit not in (0, 1):
            raise ValueError("invalid SyncInfo offset unit")

    def writes(self, callbacks):
        """Yield (absolute address, bytes). Bind only globals present in this family's ELF layout."""
        layout = callbacks.LAYOUT
        def global_at(name, data):
            if name in layout:
                yield ARENA + layout[name][1], bytes(data)

        opts = bytearray(64)
        opts[13] = CAPACITY
        yield OPTIONS, bytes(opts)
        ext = bytearray(64)
        ext[24] = int(any(c.csa2 for c in self.links))
        yield EXT_OPTIONS, bytes(ext)
        radio = bytearray(288 if self.periodic_config else 224)
        pack_into("<H", radio, 212, 50)
        if self.periodic_config:
            radio[218] = 1
            radio[219:222] = bytes((0, 12, 36))
            radio[256] = 3
        radio_address = PERIODIC_RADIO if self.periodic_config else RADIO
        yield radio_address, bytes(radio)
        yield from global_at("p_lld_env", pack("<I", radio_address))
        manager = bytearray(220)
        pack_into("<I", manager, 8, ACTIVITIES)
        central = any(not c.peripheral for c in self.links)
        manager[34] = int(central)
        yield MANAGER, bytes(manager)
        yield from global_at("p_llm_env", pack("<I", MANAGER))

        slots = bytearray(4 * CAPACITY)
        llc_slots = bytearray(len(slots))
        activities = bytearray(68 * CAPACITY)
        sl = bytearray(96)
        pack_into("<I", sl, 4, NO_ANCHOR)
        pack_into("<I", sl, 8, sum(1 << c.link for c in self.links))
        pack_into("<H", sl, 92, 0x57e4)
        limit = 0x57e4
        events = (*self.links, *self.trains, *self.syncs)
        queued = [c for c in events if c.phase == Phase.SCHEDULED]
        # Activity IDs are unique, so an activity-indexed next map serves all event types.
        next_element = {c.env: n.env for c, n in zip(queued, queued[1:])}
        current = next((c.env for c in events if c.phase != Phase.SCHEDULED), 0)
        yield from global_at("sch_arb_env", pack("<5I", queued[0].env if queued else 0,
                             queued[-1].env if queued else 0, current, 0, 0))
        for c in self.links:
            pack_into("<I", slots, 4 * c.link, c.env)
            pack_into("<I", llc_slots, 4 * c.link, c.llc)
            row = 68 * c.link
            activities[row + 4:row + 10] = bytes((0xb2, 0x8c, 0x37, 0, 0, c.link + 1))
            size = 5 if c.peripheral else 2
            pack_into("<4IH", activities, row + 16, 2 * c.interval,
                      0 if c.peripheral else (c.anchor // 2) % (2 * c.interval),
                      size, size, c.link)
            activities[row + 40] = int(c.peripheral)
            activities[row + 64] = 9
            pack_into("<IH", sl, 12 + 8 * c.link, c.period, c.duration)
            remaining = c.period - c.duration // 625
            limit = min(limit, (remaining - 2 if remaining > 2 else remaining) * 625)
            if callbacks.__name__ == "wave59_callbacks":
                start, cancel = "r_lld_con_evt_start_cbk_eco", "r_lld_con_evt_canceled_cbk_eco"
            else:
                start, cancel = "ip_slot_840", "ip_slot_828"
            yield c.env, c.lld(next_element.get(c.env, 0), callbacks.ADDR_MAP[start],
                               callbacks.ADDR_MAP[cancel])
            llc = bytearray(c.controller())
            if self.version is not None and c == self.links[0]:
                llc[69] |= 2
                if self.version != VersionStage.QUEUED:
                    pack_into("<I", llc, 0, VERSION_PARAM)
                if self.version in (VersionStage.WAITING, VersionStage.PAUSED):
                    llc[66] |= 8
            yield c.llc, bytes(llc)
            yield CONTROL_EM + 90 * c.link, c.control_record()
            for i in range(2):
                desc = 126 * c.link + 14 * i
                other = 0x1400 + 126 * c.link + 14 * (1 - i)
                yield TX_EM + desc, pack("<H12x", 0x8000 | other)
        yield ACTIVITIES, bytes(activities)
        yield from global_at("lld_con_env", slots)
        yield from global_at("llc_env", llc_slots)
        per_slots = bytearray(4 * CAPACITY)
        sync_slots = bytearray(4 * CAPACITY)
        for train in self.trains:
            pack_into("<I", per_slots, 4 * train.activity, train.env)
            yield train.env, train.lld(next_element.get(train.env, 0), callbacks)
            yield CONTROL_EM + 90 * train.activity, train.control_record()
            yield TX_EM + 14 * 9 * train.activity, train.descriptors()
        for sync in self.syncs:
            pack_into("<I", sync_slots, 4 * sync.activity, sync.env)
            yield sync.env, sync.lld(next_element.get(sync.env, 0), callbacks)
            yield CONTROL_EM + 90 * sync.activity, sync.control_record()
        # Keep the original connection-only streams byte-for-byte stable.  The
        # periodic globals become observable only for the periodic fixture
        # family, where the controller actually consults these slot tables.
        if self.periodic_config:
            yield from global_at("lld_per_adv_env", per_slots)
            yield from global_at("lld_sync_env", sync_slots)
        yield from global_at("sch_slice_env", sl)
        yield from global_at("sch_slice_params", pack("<IH", NO_ANCHOR, limit))

        ke = bytearray(24)
        timers, messages = [], []
        if central and self.timer_stage == "armed":
            timers.append((TIMER, pack("<HHI", 4, 0, 2100)))
        elif central:
            messages.append((MESSAGE, pack("<4H", 4, 0, 255, 0)))
        states = bytearray([255] * CAPACITY)
        for c in self.links:
            states[c.link] = 0
        if self.links:
            link = self.links[0].link
            task = (link << 8) | 1
            yield HCI_COMMAND, pack("<H", link)
            # The next allocation is already zeroed by r_ke_msg_alloc.
            block = pack("<4H", 262, task, task, 12)
            param = bytearray(12)
            if self.version is not None:
                callback = "r_llc_ver_proc_err_cb" if callbacks.__name__ == "wave59_callbacks" else "ip_slot_1580"
                pack_into("<I", param, 0, callbacks.ADDR_MAP[callback])
                param[4], param[8] = 2, 1
                if self.version != VersionStage.QUEUED:
                    states[link] = 1
                if self.version in (VersionStage.WAITING, VersionStage.PAUSED):
                    param[5] = 1
                param[6] = {VersionStage.WAITING: 1, VersionStage.PAUSED: 2,
                            VersionStage.PAUSED_IDLE: 3}.get(self.version, 0)
                if self.version == VersionStage.WAITING:
                    timers.append((VERSION_TIMER, pack("<HHI", 256, task, 4100)))
            if self.version == VersionStage.QUEUED:
                messages.append((VERSION_HEADER, block + param))
            else:
                yield VERSION_HEADER, pack("<I", 0xffffffff) + block + param
        for offset, nodes in ((0, messages), (16, timers)):
            if nodes:
                pack_into("<II", ke, offset, nodes[0][0], nodes[-1][0])
            for i, (address, payload) in enumerate(nodes):
                following = nodes[i + 1][0] if i + 1 < len(nodes) else 0
                yield address, pack("<I", following) + payload
        yield TASK_STATES, bytes(states)
        yield TASK_DESC, pack("<IIH", 0, TASK_STATES, CAPACITY)
        if "ke_task_env" in layout:
            yield ARENA + layout["ke_task_env"][1] + 4, pack("<I", TASK_DESC)
        yield from global_at("ke_env", ke)
        yield from global_at("ke_event_env", pack("<I", 8 if messages else 0))
        yield from global_at("fixed_tx_time", pack("<4H", *FIXED_TX_TIME))
        yield from global_at("byte_tx_time", pack("<4H", 8, 4, 64, 16))
        yield from global_at("rwip_priority", PRIORITIES)
        if self.periodic_config:
            yield from global_at("rwip_prog_delay", b"\x02")
            priv = bytearray(64)
            pack_into("<H", priv, 50, 64)
            yield DYNAMIC_PTI + 0x40, bytes(priv)
            yield from global_at("sdk_cfg_priv_opts", pack("<I", DYNAMIC_PTI + 0x40))
            ppm = (500, 250, 150, 100, 75, 50, 30, 20)
            yield from global_at("co_sca2ppm", pack("<8H", *ppm))
            yield from global_at("lld_sync_max_aux_dur_tab", pack("<4H", 2120, 2120, 17040, 17040))
            coex = bytearray(80)
            pack_into("<I", coex, 64, DYNAMIC_PTI)
            yield COEX_STATE, bytes(coex)
            yield DYNAMIC_PTI, bytes((1, 0, 1, 1, 0, 0, 0, 1, 1, 0, 10, 0, 0, 0, 0, 0))
            yield from global_at("bt_rf_coex_cfg_p", pack("<I", COEX_STATE))
            per_params = bytearray(16)
            pack_into("<5H", per_params, 0, 24, 0x40, 0x1234, 0x5678, 8)
            per_params[10:13] = bytes((0, self.tx_power & 0xff, self.start_phy))
            yield PER_ADV_PARAMS, bytes(per_params)
            sync_info = bytearray(24)
            pack_into("<HBBH", sync_info, 0, 10, self.sync_unit, 0, 24)
            sync_info[6:11] = CHANNEL_MAP
            sync_info[11] = 5
            sync_info[12:19] = bytes.fromhex("d6be898e563412")
            pack_into("<H", sync_info, 20, 0xffff)
            yield SYNC_INFO, bytes(sync_info)
            sync_params = bytearray(16)
            pack_into("<IIHBBHH", sync_params, 0, SYNC_INFO, 0x0fffffd0,
                      125, 0, 0, 4, 200)
            yield SYNC_PARAMS, bytes(sync_params)
            yield SYNC_FLAGS, bytes(16)
            yield NEXT_CHANNEL_MAP, bytes.fromhex("efffffff1f")


CENTRAL = Connection(0)
PERIPHERAL = Connection(2, peripheral=True, interval=12, latency=2, rate=3, csa2=False,
                        anchor=0x2100, event=0xfffe)
ACTIVE = Connection(1, phase=Phase.ACTIVE, anchor=0x0fffffe0, event=0xffff)
ENDING = Connection(1, peripheral=True, phase=Phase.STOPPING_ACTIVE, received=True)
IDLE = World()
PAIRED = World((CENTRAL, PERIPHERAL))
RUNNING = World((ACTIVE,))
STOPPING = World((ENDING,))
POSTED = World((ACTIVE,), "posted")
VERSIONS = tuple(World((ACTIVE,), version=phase) for phase in VersionStage)
QUEUED, REGISTERED, WAITING, PAUSED, PAUSED_IDLE = VERSIONS

TRAIN_WRAP = PeriodicAdvertiser(0)
TRAIN_PENDING = replace(TRAIN_WRAP, pending_data=True, chmap_pending=True,
                        descriptor_done=True)
TRAIN_ACTIVE = replace(TRAIN_WRAP, phase=Phase.ACTIVE, event=0xffff)
TRAIN_STOPPING = replace(TRAIN_WRAP, phase=Phase.STOPPING_ACTIVE, event=0)
SYNC_WRAP = SyncReceiver(1)
SYNC_ACQUIRING = replace(SYNC_WRAP, established=False, skip=3, event=0xfffd)
SYNC_AUX = replace(SYNC_WRAP, aux_mode=1, trunc_pending=True, received=True,
                   dynamic_active=True)
SYNC_CHMAP = replace(SYNC_WRAP, chmap_pending=True, event=4)
SYNC_MISSED = replace(SYNC_WRAP, anchor=0x3000, reference_intervals=80, fine=0)
SYNC_ACTIVE = replace(SYNC_WRAP, phase=Phase.ACTIVE, received=True, dynamic_active=True)
SYNC_ENDING = replace(SYNC_WRAP, phase=Phase.STOPPING_ACTIVE, received=True,
                      trunc_pending=True)
PERIODIC_STARTING = World(clock=0x0fffffd8, periodic_config=True, dynamic_pti=True)
PERIODIC_START_VARIANT = replace(PERIODIC_STARTING, insert_results=(1, 0), static_pti=True,
                                 tx_power=0, start_phy=3, sync_unit=1)
PERIODIC_START_HOOK = replace(PERIODIC_STARTING, start_hook=True)
PERIODIC_WRAP = World(trains=(TRAIN_WRAP,), syncs=(SYNC_WRAP,), clock=0x0fffffe8,
                      periodic_config=True, dynamic_pti=True)
PERIODIC_RETRY = replace(PERIODIC_WRAP, insert_results=(1, 0))
PERIODIC_DYNAMIC_OFF = replace(PERIODIC_WRAP, dynamic_pti=False)
PERIODIC_PENDING = World(trains=(TRAIN_PENDING,), clock=0x0fffffe8,
                         periodic_config=True, dynamic_pti=True)
PERIODIC_RUNNING = World(trains=(TRAIN_ACTIVE,), clock=4,
                         periodic_config=True, dynamic_pti=True)
PERIODIC_STOPPING = World(trains=(TRAIN_STOPPING,), clock=4,
                          periodic_config=True, dynamic_pti=True)
SYNC_SEARCHING = World(syncs=(SYNC_ACQUIRING,), clock=0x0fffffe8,
                       periodic_config=True, dynamic_pti=True)
SYNC_AUXILIARY = World(syncs=(SYNC_AUX,), clock=0x24,
                       periodic_config=True, dynamic_pti=True)
SYNC_DYNAMIC_LATE = replace(SYNC_AUXILIARY, clock=0x200)
SYNC_INSERT_FAIL = replace(SYNC_AUXILIARY, insert_results=(1,))
SYNC_CHMAP_PENDING = World(syncs=(SYNC_CHMAP,), clock=8,
                           periodic_config=True, dynamic_pti=True)
SYNC_TIMED_OUT = World(syncs=(SYNC_MISSED,), clock=0x3000,
                       periodic_config=True, dynamic_pti=True)
SYNC_RUNNING = World(syncs=(SYNC_ACTIVE,), clock=0x24,
                     periodic_config=True, dynamic_pti=True)
SYNC_STOPPING = World(syncs=(SYNC_ENDING,), clock=0x24,
                      periodic_config=True, dynamic_pti=True)

# Each entry lists scenarios and the ABI at the observation point. A grader
# invokes only the entries here. No discovered or generic case is replaced.
STREAMS = {
    "r_sch_slice_compute": [(w, ()) for w in (IDLE, PAIRED, RUNNING)],
    "r_sch_slice_per_add": [(PAIRED, (4, 2, PERIPHERAL.period, PERIPHERAL.duration, 0)),
                            (PAIRED, (4, 0, CENTRAL.period, CENTRAL.duration, 0))],
    "r_sch_slice_per_remove": [(PAIRED, (4, 2)), (RUNNING, (4, 1))],
    "r_sch_arb_remove": [(PAIRED, (CENTRAL.env, 0)), (RUNNING, (ACTIVE.env, 1))],
    "r_lld_con_frm_skip_isr": [(RUNNING, (1,)), (STOPPING, (1,))],
    "r_lld_con_frm_isr": [(RUNNING, (1, 0, 0)), (RUNNING, (1, 0, 1)), (STOPPING, (1, 0, 0))],
    "r_lld_con_frm_isr_eco": [(RUNNING, (1, 0, 0)), (STOPPING, (1, 0, 1))],
    "r_lld_con_stop_hack": [(w, (c.link, immediate)) for w, c in
                            ((PAIRED, CENTRAL), (RUNNING, ACTIVE), (STOPPING, ENDING))
                            for immediate in (0, 1)],
    "r_lld_con_offset_get": [(PAIRED, (c.link,)) for c in PAIRED.links],
    "r_lld_con_max_lat_calc": [(World((Connection(1, peripheral=True),)), (1,)), (PAIRED, (2,))],
    "r_lld_con_evt_time_update_eco": [(PAIRED, (c.link,)) for c in PAIRED.links],
    "r_llc_llcp_trans_timer_set": [(REGISTERED, (1, 0, 1)), (WAITING, (1, 0, 0))],
    "r_ke_timer_active": [(w, key) for w in (PAIRED, WAITING, POSTED) for key in ((4, 0), (4, 257), (256, 257))],
    "r_ke_msg_in_queue": [(w, (VERSION_PARAM,)) for w in (QUEUED, REGISTERED)],
    "hci_rd_rem_ver_info_cmd_handler": [(w, (1, HCI_COMMAND, 0x041d)) for w in (RUNNING, QUEUED, WAITING)],
    "r_llc_proc_id_get": [(w, (1, selector)) for w in (QUEUED, REGISTERED) for selector in (0, 1)],
    "r_llc_proc_timer_set": [(w, (1, 0, enable)) for w in VERSIONS[1:] for enable in (0, 1)],
    "r_llc_proc_timer_pause_set": [(w, (1, 0, pause)) for w in VERSIONS[1:] for pause in (0, 1)],
    "r_llc_ver_exch_loc_proc_continue": [(REGISTERED, (1, 0)), (WAITING, (1, 0))],
    "r_ke_state_get": [(w, (257,)) for w in (RUNNING, QUEUED, REGISTERED)],
    "r_lld_per_adv_start": [(w, (0, PER_ADV_PARAMS)) for w in
                             (PERIODIC_STARTING, PERIODIC_START_VARIANT, PERIODIC_START_HOOK)],
    "r_lld_per_adv_sched_hack": [(w, (0,)) for w in (PERIODIC_WRAP, PERIODIC_RETRY)],
    "r_lld_per_adv_evt_start_cbk": [(w, (w.trains[0].env,)) for w in
                                      (PERIODIC_WRAP, PERIODIC_PENDING)],
    "r_lld_per_adv_evt_canceled_cbk": [(PERIODIC_WRAP, (TRAIN_WRAP.env,))],
    "r_lld_per_adv_frm_skip_isr": [(w, (0,)) for w in
                                    (PERIODIC_RUNNING, PERIODIC_STOPPING)],
    "r_lld_per_adv_frm_isr": [(w, (0, 0, aborted)) for w in
                               (PERIODIC_PENDING, PERIODIC_RUNNING, PERIODIC_STOPPING)
                               for aborted in (0, 1)],
    "r_lld_per_adv_stop": [(w, (0,)) for w in
                            (PERIODIC_WRAP, PERIODIC_RUNNING, PERIODIC_STOPPING)],
    "r_lld_per_adv_cleanup": [(w, (0,)) for w in (PERIODIC_WRAP, PERIODIC_STARTING)],
    "r_lld_per_adv_dynamic_pti_process": [(w, (w.trains[0].env,)) for w in
                                           (PERIODIC_WRAP, PERIODIC_PENDING, PERIODIC_DYNAMIC_OFF)],
    "r_lld_per_adv_ch_map_update": [(w, (0, NEXT_CHANNEL_MAP)) for w in
                                     (PERIODIC_WRAP, PERIODIC_PENDING)],
    "r_lld_sync_start": [(w, (1, SYNC_PARAMS)) for w in
                          (PERIODIC_STARTING, PERIODIC_START_VARIANT)],
    "r_lld_sync_start_eco": [(w, (1, SYNC_PARAMS)) for w in
                              (PERIODIC_STARTING, PERIODIC_START_VARIANT)],
    "r_lld_sync_sched": [(w, (1, retry)) for w in
                           (PERIODIC_WRAP, SYNC_SEARCHING, SYNC_AUXILIARY, SYNC_TIMED_OUT)
                           for retry in (0, 1)],
    "r_lld_sync_insert": [(w, (1, SYNC_FLAGS, window, w.syncs[0].phy, SYNC_FLAGS + 1))
                           for w in (PERIODIC_WRAP, SYNC_AUXILIARY, SYNC_CHMAP_PENDING,
                                     SYNC_INSERT_FAIL)
                           for window in (160, 0x4200)],
    "r_lld_sync_insert_eco": [(w, (1, SYNC_FLAGS, 160, w.syncs[0].phy, SYNC_FLAGS + 1))
                               for w in (PERIODIC_WRAP, SYNC_AUXILIARY)],
    "r_lld_sync_evt_start_cbk": [(w, (w.syncs[0].env,)) for w in
                                   (PERIODIC_WRAP, SYNC_AUXILIARY)],
    "r_lld_sync_evt_canceled_cbk": [(w, (w.syncs[0].env,)) for w in
                                      (PERIODIC_WRAP, SYNC_AUXILIARY)],
    "r_lld_sync_frm_skip_isr": [(w, (1,)) for w in
                                 (PERIODIC_WRAP, SYNC_AUXILIARY, SYNC_STOPPING)],
    "r_lld_sync_frm_eof_isr": [(w, (1, 0, status)) for w in
                                (SYNC_AUXILIARY, SYNC_RUNNING, SYNC_STOPPING)
                                for status in (0, 1)],
    "r_lld_sync_stop": [(w, (1,)) for w in
                         (PERIODIC_WRAP, SYNC_RUNNING, SYNC_STOPPING)],
    "r_lld_sync_cleanup": [(w, (1, reason)) for w in
                            (PERIODIC_WRAP, PERIODIC_STARTING) for reason in (0, 8)],
    "r_lld_sync_scan_dynamic_pti_process": [(w, (w.syncs[0].env, event)) for w in
                                             (PERIODIC_WRAP, PERIODIC_DYNAMIC_OFF, SYNC_AUXILIARY,
                                              SYNC_DYNAMIC_LATE)
                                             for event in range(4)],
    "r_lld_sync_ch_map_update": [(w, (1, NEXT_CHANNEL_MAP, 3)) for w in
                                  (PERIODIC_WRAP, PERIODIC_STARTING)],
}


def case_image(world, callbacks):
    """Return a zero-based arena and late overlays for globals outside it."""
    memory = bytearray(0x4000)
    writes = []
    for name, table in (("r_ip_funcs_p", callbacks.IP_TBL), ("r_plf_funcs_p", callbacks.PLF_TBL),
                        ("r_modules_funcs_p", callbacks.MOD_TBL), ("r_osi_funcs_p", callbacks.OSI_TBL)):
        if name in callbacks.LAYOUT:
            address = ARENA + callbacks.LAYOUT[name][1]
            writes.append((address, pack("<I", table)))
    outside = []
    for address, data in (*writes, *world.writes(callbacks)):
        if ARENA <= address < ARENA + len(memory):
            off = address - ARENA
            if off + len(data) > len(memory):
                raise ValueError("world block crosses arena boundary")
            memory[off:off + len(data)] = data
        else:
            outside.append((address, data))
    return bytes(memory), tuple(outside)


def returns(world, callbacks, name=None):
    events = (*world.links, *world.trains, *world.syncs)
    clock = world.clock if world.clock is not None else (events[0].anchor if events else 0)
    procedure = VERSION_PARAM if world.version not in (None, VersionStage.QUEUED) else 0
    version_state = int(world.version in (VersionStage.WAITING, VersionStage.PAUSED))
    if callbacks.__name__ == "wave59_callbacks":
        result = {"r_sdk_config_get_opts": OPTIONS, "r_sdk_config_get_opts_ext": EXT_OPTIONS,
                "r_emi_get_mem_addr_by_offset": CONTROL_EM, "r_lld_read_clock": clock,
                "r_co_nb_good_le_channels": 37, "r_ke_msg_alloc": VERSION_PARAM,
                "r_llc_proc_get": procedure, "r_llc_proc_state_get": version_state}
    else:
        result = {"plf_slot_56": OPTIONS, "plf_slot_240": EXT_OPTIONS, "plf_slot_188": CONTROL_EM,
                  "ip_slot_612": clock, "mod_slot_200": VERSION_PARAM,
                  "ip_slot_1652": procedure, "ip_slot_1664": version_state}
    if world.periodic_config:
        allocated = SYNC_ENV if name and "lld_sync_start" in name else PER_ADV_ENV
        result.update({
            "r_ke_malloc": allocated, "mod_slot_288": allocated,
            "r_sch_arb_insert": list(world.insert_results),
            "ip_slot_1712": list(world.insert_results),
            "r_lld_sync_insert_eco": 0, "ip_slot_1956": 0, "__sync_insert_done": 1,
            "__antenna_outputs": (0, 0),
            "r_bt_rf_coex_per_adv_dynamic_pti_en_get": int(world.dynamic_pti),
            "r_bt_rf_coex_sync_scan_dynamic_pti_en_get": int(world.dynamic_pti),
            "mod_slot_408": int(world.dynamic_pti), "mod_slot_424": int(world.dynamic_pti),
            "r_bt_rf_coex_st_param_get": DYNAMIC_PTI if world.static_pti else 0,
            "mod_slot_416": DYNAMIC_PTI if world.static_pti else 0,
            "r_lld_per_adv_start_hook": int(world.start_hook),
            "ip_slot_2124": int(world.start_hook),
            "mod_slot_708": clock, "r_lld_ch_idx_get_hack": 17,
            "r_rwip_active_check": 0,
            "__pti_output": bytes((1, 0, 1, 1, 0, 0, 0, 1, 1, 0, 10, 0, 0, 0, 0, 0)),
        })
    return result


def flash_cases(name):
    import wave59_callbacks as callbacks
    for world, args in STREAMS.get(name, ()):
        mem, overlay = case_image(world, callbacks)
        yield args, mem, 0, True, False, False, overlay, None, None, returns(world, callbacks, name)


def iram_cases(name, family):
    from importlib import import_module
    from targets import CaseMemory
    if name in STREAMS:
        callbacks = import_module(f"{family}_callbacks")
        for world, args in STREAMS[name]:
            raw, overlay = case_image(world, callbacks)
            mem = CaseMemory(raw)
            mem.overlay = overlay
            mem.ret_by_cb = returns(world, callbacks, name)
            # The arena always includes all allocated objects. Observe the
            # mutable linker globals as well on these cases.
            mem.world_ranges = tuple((a, len(data)) for a, data in overlay)
            yield args, mem


def asserted(calls):
    return any(c[0] in ("r_assert_err", "r_assert_param", "plf_slot_8", "plf_slot_12")
               for c in calls)
