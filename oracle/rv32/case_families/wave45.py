# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave45', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave45_callbacks as w45
    import arity_null_args
    coex_env = arena + 0x2000
    coex_pti = arena + 0x2120
    coex_schm = arena + 0x2200
    coex_param = arena + 0x22a0
    coa_tbl = arena + 0x2800
    coex_tbl = arena + 0x2a00
    bufs = [arena + 0x1000 + 0x180 * i for i in range(4)]
    tbl_writes = [
        (arena + 0x2100, pack("<I", coex_env)),
        (arena + 0x21a0, pack("<I", coex_pti)),
        (arena + 0x2280, pack("<I", coex_schm)),
        (arena + 0x22e0, pack("<I", coex_param)),
        (arena + 0x2300, pack("<I", coa_tbl)),
        (arena + 0x2310, pack("<I", coex_tbl)),
    ]
    for slot in range(0, 256, 4):
        tbl_writes.append((coa_tbl + slot, pack("<I", w45.ADDR_MAP[f"coa_slot_{slot}"])))
        tbl_writes.append((coex_tbl + slot, pack("<I", w45.ADDR_MAP[f"coex_slot_{slot}"])))
    nargs = 0 if params == "void" else len(params.split(","))
    ptr_map = {
        "coex_core_event_duration_get": (1,),
        "coex_core_pti_get": (1,),
        "coex_event_duration_get": (1,),
        "coex_pti_get": (1,),
        "coex_version_get_value": (0,),
        "coex_wifi_channel_get": (0, 1),
        "esp_coex_adapter_funcs_md5_check": (0,),
        "esp_coex_i154_funcs_md5_check": (0,),
        # arity-crossarchive-01 (phy lane): retail reads funcs->... (NULL-checked: arity_null_phy)
        "esp_coex_adapter_register": (0,),
    }
    ptrs = ptr_map.get(name, ())
    for idx_c, (v0, v1, v2, v3, mmio_seed, p_fill, ret_v) in enumerate((
        (0, 0, 0, 0, 0x00000000, 0x00, 0),
        (1, 1, 1, 1, 0x00000001, 0x01, 1),
        (2, 2, 0, 0, 0xffffffff, 0x02, 2),
        (3, 0, 1, 1, 0x00010001, 0x03, 0),
        (4, 1, 2, 0, 0x55555555, 0x04, 1),
        (5, 3, 4, 2, 0xaaaaaaaa, 0x10, 0xffffffff),
        (8, 2, 1, 0, 0x80000000, 0x7f, 10),
        (0xffffffff, 0, 0, 0, 0x000000ff, 0xff, 0),
        (0, 1, 0, 1, 0x12345678, 0x00, 1),
        (1, 0, 1, 0, 0x00031000, 0xff, 0),
        (6, 6, 6, 0, 0x0000000f, 0x05, 3),
        (14, 1, 0, 0, 0x0000ffff, 0x0a, 5),
        (0, 0, 0, 0, 0x00000000, 0x11, 0),
        (1, 2, 3, 4, 0xffffffff, 0x22, 1),
        (2, 3, 4, 5, 0x00010000, 0x33, 2),
        (3, 4, 5, 6, 0x80000001, 0x44, 0xfffffffe),
    )):
        raw_list = [v0, v1, v2, v3, idx_c & 3, (idx_c + 1) & 3, 0, 0]
        for bi, p_idx in enumerate(ptrs):
            if p_idx < len(raw_list):
                raw_list[p_idx] = bufs[bi % len(bufs)] + 0x20
        arity_null_args.apply(name, idx_c, raw_list)  # opt-in per body (arity_null_phy.py)
        raw_args = tuple(raw_list[:nargs])
        if idx_c < 10:
            env_b = bytes([p_fill]) * 256
            schm_b = bytes([p_fill]) * 128
            pti_b = bytes([p_fill]) * 128
            par_b = bytes([p_fill]) * 64
            buf_b = [bytes([p_fill]) * 0x180 for _ in bufs]
            ret_writes = [(w45.RET_MAP[cb], pack("<I", ret_v)) for cb in w45.CALLBACKS if cb not in ("coexist_printf", "puts", "strlen", "strncmp", "memcpy", "memset")]
        else:
            env_b = bytes(((i * 37 + idx_c * 53 + p_fill) & 0xff) for i in range(256))
            schm_b = bytes(((i * 29 + idx_c * 41 + p_fill) & 0xff) for i in range(128))
            pti_b = bytes(((i * 19 + idx_c * 31 + p_fill) & 0xff) for i in range(128))
            par_b = bytes(((i * 13 + idx_c * 23 + p_fill) & 0xff) for i in range(64))
            buf_b = [bytes(((i * 17 + idx_c * 29 + bi * 7 + p_fill) & 0xff) for i in range(0x180)) for bi in range(len(bufs))]
            ret_writes = [(w45.RET_MAP[cb], pack("<I", (ret_v + ci * 7) & 0xffffffff)) for ci, cb in enumerate(w45.CALLBACKS) if cb not in ("coexist_printf", "puts", "strlen", "strncmp", "memcpy", "memset")]
        env_ba = bytearray(env_b)
        if name == "coex_core_enable":
            env_ba[12:16] = pack("<I", w45.ADDR_MAP["coa_slot_0"] if (idx_c & 1) else 0)
        schm_ba = bytearray(schm_b)
        schm_ba[0:4] = pack("<I", bufs[0] + 0x20 if (idx_c & 1) else 0)
        for off in range(16, 64, 4):
            schm_ba[off:off + 4] = pack("<I", w45.ADDR_MAP["coa_slot_0"] if (idx_c & 1) else 0)
        if name == "coex_schm_status_change":
            schm_ba[56:58] = pack("<H", idx_c & 1)
        extra_w45 = [
            (arena + 0x2340, bytes([idx_c & 1])),
            (arena + 0x2344, pack("<I", w45.ADDR_MAP["coa_slot_0"] if (idx_c & 1) else 0)),
            (arena + 0x234c, pack("<I", w45.ADDR_MAP["coa_slot_0"] if (idx_c & 1) else 0)),
            (arena + 0x2354, pack("<I", bufs[1] + 0x20)),
            (arena + 0x2358, pack("<I", bufs[1] + 0x20)),
        ]
        if name in ("esp_coex_adapter_funcs_md5_check", "esp_coex_i154_funcs_md5_check"):
            s_a = b"deadbeef01234567\x00" if (idx_c & 1) else b"different_md5_str\x00"
            s_b = b"deadbeef01234567\x00"
            extra_w45.extend([
                (bufs[0] + 0x20, s_a),
                (bufs[1] + 0x20, s_b),
            ])
            raw_args = (bufs[0] + 0x20 if (idx_c != 4) else 0,)
        yield case(raw_args, [
            *tbl_writes,
            (arena + 0x890, pack("<I", mmio_seed)),
            (coex_env, bytes(env_ba)),
            (coex_pti, pti_b),
            (coex_schm, bytes(schm_ba)),
            (coex_param, par_b),
            *[(b, bb) for b, bb in zip(bufs, buf_b)],
            *extra_w45,
            *ret_writes,
        ])
    # Per-function extra cases, appended after the generic stream above so
    # existing case streams stay unchanged. Each function owns its own
    # _extra_NAME section below (one section per function keeps concurrent
    # edits from conflicting).
    extra = _EXTRA.get(name)
    if extra is not None:
        yield from extra(dict(locals()))
    return
    return FALLTHROUGH


# --- section: coex_core_timer_idx_get ---
def _extra_coex_core_timer_idx_get(ctx):
    # Every table entry (events 1..42, index = event - 1) and both range
    # edges: event 0 wraps to index 0xffffffff, 43 is the first index past
    # COEX_EVENT_MAX, plus far out-of-range values. The generic stream only
    # reached events 0-6, 8, 14 and 0xffffffff, so most table bytes and the
    # upper bound were unobserved.
    case = ctx["case"]
    base = [*ctx["tbl_writes"], (ctx["arena"] + 0x890, pack("<I", 0))]
    events = list(range(0, 47)) + [0x80, 0x100, 0x101, 0x7fffffff, 0x80000000, 0x80000001, 0xfffffffe]
    for ev in events:
        yield case((ev,), base)
# --- end: coex_core_timer_idx_get ---


# --- section: coex_schm_change_phase ---
def _extra_coex_schm_change_phase(ctx):
    """Hand-built scheme states for coex_schm_change_phase(restart).

    coex_schm_env (arena + 0x2200): +0 scheme pointer, +4 phase index (u8),
    +6 mode (u16; loop check only for 1, 2 and 64), +12 period word,
    +20 second callback, +32 timer, +52 first callback. Scheme bytes:
    +0 phase count, +1 multiplier, and per phase i at 4*i: +2 duration,
    +3 first-callback flag, +4/+5 second-callback flags. Every other
    byte is patterned and distinct, so a wrong offset reads a different value.
    """
    w45, case, arena = ctx["w45"], ctx["case"], ctx["arena"]
    env, scheme_addr = ctx["coex_schm"], ctx["bufs"][0] + 0x20
    first_cb, second_cb = w45.ADDR_MAP["coa_slot_0"], w45.ADDR_MAP["coa_slot_12"]

    def scheme_bytes(count, mult, phases, seed):
        b = bytearray(((i * 23 + seed * 11 + 0x81) & 0xff) | 0x01 for i in range(0x100))
        b[0], b[1] = count, mult
        for i, (dur, f3, f4, f5) in enumerate(phases):
            b[4 * i + 2] = dur
            b[4 * i + 3] = f3
            b[4 * i + 4] = f4
            b[4 * i + 5] = f5
        return bytes(b)

    def one(restart, count, index, mode, phases, loop_ret=1, lock_ret=0, mult=3,
            period=0x01020305, seed=0, scheme=True, cb1=None, cb2=None):
        e = bytearray(((i * 37 + seed * 13 + 0x5b) & 0xff) | 0x10 for i in range(128))
        e[0:4] = pack("<I", scheme_addr if scheme else 0)
        e[4] = index
        e[6:8] = pack("<H", mode)
        e[12:16] = pack("<I", period)
        e[20:24] = pack("<I", second_cb if cb2 is None else cb2)
        e[52:56] = pack("<I", first_cb if cb1 is None else cb1)
        return case((restart,), [
            *ctx["tbl_writes"],
            (env, bytes(e)),
            (scheme_addr, scheme_bytes(count, mult, phases, seed)),
            (w45.RET_MAP["coex_schm_lock"], pack("<I", lock_ret)),
            (w45.RET_MAP["coex_schm_is_loop_allowed"], pack("<I", loop_ret)),
        ])

    # Phase tables: (duration, first flag, second flags at +4/+5), chosen so
    # the phases select different callback sets (none, first, second via +4,
    # second via +5, both).
    P4 = [(7, 0, 0, 0), (0, 0, 0, 0), (0, 1, 0, 0), (9, 0, 5, 0), (0, 0, 0, 0)]
    PA = [(5, 1, 0, 3), (0, 0, 0, 0), (11, 0, 0, 0), (0, 0, 0, 4), (13, 0, 0, 0)]
    PB = [(6, 0, 0, 0), (0, 2, 0, 0), (0, 1, 6, 0), (0, 0, 0, 0), (0, 0, 0, 0)]
    # Lock held elsewhere, no scheme: -1 without touching state.
    yield one(0, 4, 0, 1, P4, lock_ret=1)
    yield one(1, 4, 0, 1, P4, lock_ret=0xffffffff)
    yield one(0, 4, 1, 1, P4, scheme=False)
    yield one(5, 4, 1, 64, P4, scheme=False)
    # Plain advance (restart 0, index < count - 1), each target phase.
    for idx, mode in ((0, 0), (1, 3), (2, 64)):
        yield one(0, 5, idx, mode, P4, seed=idx)
        yield one(0, 6, idx, 1, PA, seed=idx + 3, mult=5, period=0x30201)
        yield one(0, 6, idx, 2, PB, seed=idx + 6, mult=2, period=0x0d)
    # Advance onto the last phase: the end-of-scheme loop check decides the timer.
    for mode in (0, 1, 2, 3, 63, 64, 65, 0x100, 0x140, 0xffff):
        for loop_ret in (0, 1, 7):
            yield one(0, 4, 2, mode, P4, loop_ret=loop_ret, seed=mode & 7)
    yield one(0, 3, 1, 64, PA, loop_ret=1, mult=7, period=0x100)
    yield one(0, 2, 0, 2, PB, loop_ret=0)
    yield one(0, 1, 0xff, 1, PB, loop_ret=1)  # count 1: index wraps to 0 only via restart
    # Already on (or past) the last phase: restart only if the loop is allowed.
    for idx in (3, 4, 9, 0xff):
        for mode in (0, 1, 2, 64, 65, 0x200):
            for loop_ret in (0, 1, 3):
                yield one(0, 4, idx, mode, P4, loop_ret=loop_ret, seed=idx + mode)
    yield one(0, 0, 0, 1, PA, loop_ret=1)    # count 0: count - 1 is -1 (signed)
    yield one(0, 0, 0xff, 64, PB, loop_ret=0)
    # Explicit restart: always phase 0, whatever the index; nonzero a0 values.
    for restart in (1, 2, 0x80000000, 0xffffffff):
        for idx, count in ((0, 4), (2, 4), (3, 4), (0, 1), (5, 3)):
            yield one(restart, count, idx, 1 + (restart & 1), P4, loop_ret=restart & 1, seed=idx)
        yield one(restart, 1, 0, 64, PA, loop_ret=1, mult=9)
        yield one(restart, 1, 0, 0, PA, loop_ret=1, mult=9)
    # Callback pointers cleared while their flags are set: no call.
    yield one(0, 5, 1, 1, P4, cb1=0, cb2=0)
    yield one(0, 5, 2, 1, P4, cb1=0)
    yield one(1, 4, 0, 1, PA, cb2=0)
    yield one(0, 6, 0, 2, PB, cb1=w45.ADDR_MAP["coa_slot_52"], cb2=0)
# --- end: coex_schm_change_phase ---


# --- section: coex_core_pti_set ---
def _extra_coex_core_pti_set(ctx):
    """Both range limits exactly: event COEX_EVENT_MAX (42, the last table entry)
    and 43, pti COEX_PTI_MAX (15) and 16, alone and together, plus the first
    entry.  The generic and searched cases never put an argument on either limit,
    so `>` and `>=` were not told apart."""
    case, arena, coex_pti = ctx["case"], ctx["arena"], ctx["coex_pti"]
    for event, pti in ((42, 15), (42, 16), (43, 15), (41, 15), (42, 14), (0, 15), (1, 0), (42, 0)):
        yield case((event, pti), [*ctx["tbl_writes"], (arena + 0x890, pack("<I", 0)),
                                  (coex_pti, bytes(((i * 7) & 0xff) for i in range(128)))])
# --- end: coex_core_pti_set ---


# --- section: coex_schm_status_change ---
def _extra_coex_schm_status_change(ctx):
    """Explicit coex_schm_env status words: external (0x38), wifi (0x06),
    ble (0x08), bt (0x0a) and i154 (0x3c), with every other byte zero except a
    stale scheme word, so each scheme table entry and both return values are
    reached and told apart."""
    case, tbl_writes, coex_schm = ctx["case"], ctx["tbl_writes"], ctx["coex_schm"]

    def one(ext, wifi, ble, bt, i154):
        env = bytearray(128)
        env[0:4] = pack("<I", 0xdeadbee0)
        env[6:8] = pack("<H", wifi)
        env[8:10] = pack("<H", ble)
        env[10:12] = pack("<H", bt)
        env[0x38:0x3a] = pack("<H", ext)
        env[0x3c:0x3e] = pack("<H", i154)
        return case((), [*tbl_writes, (coex_schm, bytes(env))])

    bt_single = (0, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x100, 0x8000)
    bt_combo = (0x42, 0x03, 0x05, 0x0c, 0x88, 0x30, 0x12, 0x22, 0x50, 0x60, 0x70,
                0x14, 0x24, 0x84, 0x81, 0xff, 0xffff)
    bt_all = bt_single + bt_combo
    # External coex: wifi priority and the ble return.
    for wifi in (0, 1, 2, 3, 4, 6, 7, 0xfff8):
        for ext in (1, 3, 0xffff):
            yield one(ext, wifi, 0x1234 if ext != 3 else 0, 0x0f0f, 1)
    yield one(2, 1, 0, 0, 0)      # ext bit 1 only: not external
    yield one(0xfffe, 2, 0, 5, 0)
    # No wifi bit 0..2 set: return-value expression.
    for wifi in (0, 8, 0xfff8):
        for ble in (0, 1, 2, 3, 4, 6, 7, 8, 0x0a, 0x10, 0x12, 0x20, 0x22, 0x38, 0x40, 0x42, 0x80, 0xc0, 0xffff):
            for i154 in (0, 1, 0x100):
                for bt in (0, 0x0505):
                    yield one(0, wifi, ble, bt, i154)
    # bt scheme tables: ble and i154 clear.
    for wifi in (1, 2, 4, 3, 5, 6, 7):
        for bt in bt_all:
            yield one(0, wifi, 0, bt, 0)
    # ble/i154 present: mesh and ble scheme tables.
    for wifi in (1, 2, 4, 6):
        for ble in (0, 1, 2, 3, 4, 6, 7, 8, 0x0a, 0x10, 0x12, 0x18, 0x20, 0x22, 0x28, 0x30,
                    0x38, 0x40, 0x42, 0x80, 0xc0, 0xffc0):
            for i154 in ((0, 1) if ble else (1, 0x8000)):
                for bt in (bt_all if (ble in (8, 0x10, 0x20, 2) and i154 == 0) else
                           (0, 0x10, 0x20, 0x30, 0x42, 0x02, 0x40, 0x88, 0x01, 0x04, 0x100)):
                    yield one(0, wifi, ble, bt, i154)
# --- end: coex_schm_status_change ---


# --- section: coex_schm_status_bit_set ---
def _extra_coex_schm_status_bit_set(ctx):
    """Directed cases: schm lock taken, each status word, new vs already-set
    bits (including bits above the halfword), every loop_allowed before/after
    pair via a per-call return sequence, and the Wi-Fi states that restart
    the phase sequence (64, 1, 2) against neighbours that do not."""
    w45, case, arena, coex_schm = ctx["w45"], ctx["case"], ctx["arena"], ctx["coex_schm"]
    offs = {0: 0x06, 1: 0x08, 2: 0x0a, 3: 0x38, 4: 0x3c}

    def one(typ, status, words, loop=(0, 1), lock=0):
        env = bytearray(64)
        for t, v in words.items():
            env[offs[t]:offs[t] + 2] = pack("<H", v)
        rets = [(w45.RET_MAP[cb], pack("<I", 0)) for cb in w45.CALLBACKS
                if cb not in ("coexist_printf", "puts", "strlen", "strncmp", "memcpy", "memset")]
        rets.append((w45.RET_MAP["coex_schm_lock"], pack("<I", lock)))
        return case((typ, status), [
            *ctx["tbl_writes"],
            (coex_schm, bytes(env)),
            *rets,
            *w45.seq_writes(arena, {"coex_schm_is_loop_allowed": list(loop)}),
        ])

    # Lock refused: nothing may change or be called past the lock.
    for lock in (1, 0xffffffff, 0x103):
        yield one(0, 0x40, {0: 0}, lock=lock)
    # Each status word: new bit, already set, partly new, high-only bits.
    pattern = {0: 0x0005, 1: 0x0a00, 2: 0x8001, 3: 0x0030, 4: 0x4400}
    for typ in range(5):
        old = pattern[typ]
        for status in (0x0002, old, old | 0x0100, 0x00010000, 0xffff0000, 0, 0xffffffff):
            yield one(typ, status, dict(pattern), loop=(1, 1))
        yield one(typ, 0x0001, {t: 0 for t in range(5)}, loop=(1, 1))
        yield one(typ, 0x10000, {t: 0xffff for t in range(5)}, loop=(1, 1))
    # Out-of-range types: no word touched (unsigned bound at 4).
    for typ in (5, 6, 8, 0x80000000, 0xffffffff):
        yield one(typ, 0x0040, dict(pattern), loop=(0, 1))
    # Loop-allowed before/after pairs, changed and unchanged, wifi in a
    # restarting state (1) so only the pair and `changed` decide.
    for loop in ((0, 0), (0, 1), (1, 0), (1, 1), (0, 2), (0, 0x100), (0x80000000, 1)):
        yield one(1, 0x0002, {0: 1, 1: 0}, loop=loop)
        yield one(1, 0x0002, {0: 1, 1: 0x0002}, loop=loop)
    # Wi-Fi state at the restart decision, set through another word ...
    for wifi in (0, 1, 2, 3, 63, 64, 65, 0x41, 0x8001, 0xffff, 0x0101, 0x0040 | 0x10000 & 0xffff):
        yield one(2, 0x0004, {0: wifi, 2: 0}, loop=(0, 1))
    # ... and through the Wi-Fi word itself.
    for old, status in ((0, 0x40), (0, 1), (0, 2), (0, 3), (0x40, 1), (1, 2), (0, 0x10040), (0, 0x41)):
        yield one(0, status, {0: old}, loop=(0, 1))
# --- end: coex_schm_status_bit_set ---


# --- section: coex_core_event_duration_get ---
def _extra_coex_core_event_duration_get(ctx):
    # Every event the switch decodes (4, 7, 9, 39, 40), each neighbour, and
    # out-of-range values, with five distinct g_coex_param words so a wrong
    # slot index is visible, a nonzero *duration prefill so the default
    # branch's zero store is visible, and a NULL duration pointer.
    case, w45, bufs = ctx["case"], ctx["w45"], ctx["bufs"]
    out = bufs[0] + 0x20
    params = pack("<5I", 0x11111104, 0x22222207, 0x33333309, 0x44444427, 0x55555528)
    base = [
        *ctx["tbl_writes"],
        (ctx["coex_param"], params + bytes(range(0xa0, 0xa0 + 44))),
        (bufs[0], bytes([0xc5]) * 0x180),
    ]
    events = (0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 38, 39, 40, 41, 42, 0x100 + 9, 0x80000004, 0xffffffff)
    for ev in events:
        yield case((ev, out), base)
    for ev in (4, 9, 40, 5):
        yield case((ev, 0), base)
# --- end: coex_core_event_duration_get ---


# --- section: coex_schm_is_loop_allowed ---
def _extra_coex_schm_is_loop_allowed(ctx):
    # The generic stream fills every status field with the same byte, so all
    # sources are on or all off. These cases set each status field of
    # coex_schm_env independently (wifi 0x06, ble 0x08, bt 0x0a, external
    # 0x38, i154 0x3c) with the rest of the struct holding 0xa5 junk:
    # every on/off combination of the four sources around the ">= 2"
    # threshold, active values of exactly 1 (catches "!= 1"), high-byte-only
    # values 0x100/0x8000 (catches byte-wide reads), and ble/bt with disjoint
    # bits (catches "|" -> "&" in the combined BLE/BT test).
    case, schm, tbl = ctx["case"], ctx["coex_schm"], ctx["tbl_writes"]
    vals = (1, 0x100, 0x8000, 0xffff, 2)
    for combo in range(32):
        wifi, ble, bt, ext, i154 = ((combo >> b) & 1 for b in range(5))
        for vsel in range(2):
            v = [vals[(combo + vsel * 3 + k) % len(vals)] for k in range(5)]
            sb = bytearray(b"\xa5" * 128)
            sb[6:8] = pack("<H", v[0] if wifi else 0)
            sb[8:10] = pack("<H", v[1] if ble else 0)
            sb[10:12] = pack("<H", v[2] if bt else 0)
            sb[0x38:0x3a] = pack("<H", v[3] if ext else 0)
            sb[0x3c:0x3e] = pack("<H", v[4] if i154 else 0)
            yield case((), [*tbl, (schm, bytes(sb))])
    # BLE and BT both nonzero with no common bits, plus exactly one other source.
    for ble, bt in ((1, 2), (0x100, 0x1), (0x5555, 0xaaaa)):
        for other in (0x06, 0x38, 0x3c, None):
            sb = bytearray(128)
            sb[8:10] = pack("<H", ble)
            sb[10:12] = pack("<H", bt)
            if other is not None:
                sb[other:other + 2] = pack("<H", 1)
            yield case((), [*tbl, (schm, bytes(sb))])
# --- end: coex_schm_is_loop_allowed ---


# --- section: coex_core_lock / coex_core_unlock.isra.0 ---
def _core_lock_cases(ctx, from_isr):
    """coex_core_lock / coex_core_unlock.isra.0 around the from-ISR semaphore call.

    In an ISR (_is_in_isr, coa_slot_32, nonzero) the body calls
    _semphr_take_from_isr (coa_slot_16) / _semphr_give_from_isr (coa_slot_20)
    with &woken on its own stack, then yields (_task_yield_from_isr, coa_slot_4)
    only if *woken != 0. out_writes makes the stub store pdFALSE or pdTRUE
    through that pointer, as FreeRTOS does; without it nothing is stored
    (no task woken). Out of an ISR: _semphr_take (coa_slot_24) / _semphr_give
    (coa_slot_28). Each is crossed with the semaphore result (pdTRUE, pdFALSE,
    other) and the NULL-semaphore early return (coex_env pointer at arena+0x2100).
    """
    w45, case, arena = ctx["w45"], ctx["case"], ctx["arena"]

    def rets(isr, sem_ret):
        out = [(w45.RET_MAP[cb], pack("<I", 0)) for cb in w45.CALLBACKS
               if cb not in ("coexist_printf", "puts", "strlen", "strncmp", "memcpy", "memset")]
        out.append((w45.RET_MAP["coa_slot_32"], pack("<I", isr)))
        for slot in ("coa_slot_16", "coa_slot_20", "coa_slot_24", "coa_slot_28"):
            out.append((w45.RET_MAP[slot], pack("<I", sem_ret)))
        return out

    env = bytes(((i * 37 + 0x5b) & 0xff) | 0x10 for i in range(256))
    base = [*ctx["tbl_writes"], (ctx["coex_env"], env)]
    for isr in (1, 0x100, 0):
        for sem_ret in (1, 0, 0xffffffff):
            for woken in ((None, 0, 1) if isr else (None, 1)):
                outw = [] if woken is None else w45.out_writes(arena, {from_isr: woken})
                yield case((), [*base, *rets(isr, sem_ret), *outw])
    # NULL semaphore: the out-parameter is never reached.
    yield case((), [*base, (arena + 0x2100, pack("<I", 0)), *rets(1, 1),
                    *w45.out_writes(arena, {from_isr: 1})])


def _extra_coex_core_lock(ctx):
    yield from _core_lock_cases(ctx, "coa_slot_16")


def _extra_coex_core_unlock_isra_0(ctx):
    yield from _core_lock_cases(ctx, "coa_slot_20")
# --- end: coex_core_lock / coex_core_unlock.isra.0 ---


_EXTRA = {k[len("_extra_"):]: v for k, v in dict(globals()).items() if k.startswith("_extra_")}
_EXTRA["coex_core_unlock.isra.0"] = _EXTRA.pop("coex_core_unlock_isra_0")
