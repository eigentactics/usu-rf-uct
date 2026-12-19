# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 47 callback stubs for libwapi.a (42 functions across 3 members)."""
import hashlib
import hmac as _hmac

from unicorn import riscv_const as rv

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = [
    "esp_wifi_internal_wapi_deinit", "esp_wifi_internal_wapi_init",
    "key_derivation_hmac_sha256", "sms4_crypt", "sms4_key_expansion",
    "wapi_check_addid", "wapi_check_mic", "wapi_check_uskid.constprop.0.isra.0",
    "wapi_derive_base_key", "wapi_get_bssid", "wapi_mk_mic.constprop.0.isra.0",
    "wapi_neg_complete", "wapi_parse_wapi_ie", "wapi_process_packet_type",
    "wapi_put_be32", "wapi_selector_to_bitfield", "wapi_set_ap_wapi_ie",
    "wapi_set_assoc_wapi_ie", "wapi_set_bssid", "wapi_set_key",
    "wapi_sm_asue_challenge", "wapi_sm_check_header", "wapi_sm_deinit",
    "wapi_sm_ether_send", "wapi_sm_get_param", "wapi_sm_init",
    "wapi_sm_notify_assoc", "wapi_sm_parse_wapi_ie", "wapi_sm_rx_pkt",
    "wapi_sm_set_ap_wapi_ie", "wapi_sm_set_assoc_wapi_ie_default",
    "wapi_sm_set_header", "wapi_sm_set_own_addr", "wapi_sm_set_param",
    "wapi_sm_wpi_calc_mic", "wapi_sm_wpi_crypt.part.0", "wapi_sm_wpi_decrypt",
    "wapi_sm_wpi_encrypt", "wapi_supplicant_key_neg_complete", "wapi_txcb",
    "wapi_unicast_1_3", "wapi_validate_pdu",
    # External calls
    "esp_wifi_auth_done_internal", "esp_wifi_deauthenticate_internal",
    "esp_wifi_sta_is_running_internal", "hexstr2bin", "ic_register_tx_cb",
    "ieee80211_output", "ieee80211_register_wapi_cb", "ieee80211_unregister_wapi_cb",
    "ppInstallKey", "wifi_get_macaddr", "wifi_log",
] + [f"osi_slot_{i*4}" for i in range(128)] + [f"wapi_fp_{i*4}" for i in range(32)]

ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
# Opt-in wapi_put_be32 model: a case that writes b"BE32" at ARENA + BE32_FLAG_OFFSET gets
# the retail sibling's effect from the stub (retail wapi_glue.o: store 00 14 72 and the
# low byte of a1 at *a0, then *a0 += 4). Cases without the word see the plain stub.
BE32_FLAG_OFFSET = 0x2a38
# wpa_crypto_funcs: verify.py's .wpa_crypto section puts it at ARENA + 0x37c0 (wave47's
# crypto_tbl, which fills it with the wapi_fp_N stubs); hmac_sha256_vector is +0x08.
CRYPTO_FUNCS_OFFSET = 0x37c0
# Opt-in HMAC model: a case that writes b"HMAC" at ARENA + HMAC_FLAG_OFFSET gets a real
# HMAC-SHA256 from the wapi_fp_8 stub (written to a5), and the stub records the key, the
# element count and every data element's bytes. Cases without the word see the plain stub.
HMAC_FLAG_OFFSET = 0x2a3c
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

ARITY = {
    "esp_wifi_auth_done_internal": 0,
    "esp_wifi_sta_is_running_internal": 0,
    "ieee80211_unregister_wapi_cb": 0,
    "wapi_sm_deinit": 0,
    "wapi_sm_init": 0,
    "wapi_neg_complete": 0,
    "esp_wifi_deauthenticate_internal": 1,
    "ieee80211_register_wapi_cb": 1,
    "osi_slot_176": 1,
    "osi_slot_360": 1,
    "osi_slot_372": 1,
    "osi_slot_316": 2,
    "wifi_get_macaddr": 2,
    "ic_register_tx_cb": 3,
    "hexstr2bin": 3,
    "ieee80211_output": 3,
    "wapi_sm_set_param": 3,
    "wapi_sm_set_ap_wapi_ie": 3,
    "wapi_sm_parse_wapi_ie": 3,
    "wapi_sm_set_header": 3,
    "wapi_sm_check_header": 3,
    "wapi_sm_set_assoc_wapi_ie_default": 3,
    "wapi_sm_wpi_encrypt": 6,
    "wapi_sm_wpi_decrypt": 6,
    "wapi_sm_wpi_crypt.part.0": 6,
    "wapi_sm_wpi_calc_mic": 6,
    # Widened to the registers the retail bodies read (lane D, 2026-11-29):
    # key_derivation_hmac_sha256 saves a5 (out_len) at 0x20 `mv s0,a5`;
    # wapi_check_mic saves a5 (log label) at 0x6 `mv s0,a5` and reads a3/a4;
    # wapi_check_addid saves a2 (log label) at 0x14 `mv s2,a2`.
    "key_derivation_hmac_sha256": 6,
    "wapi_check_mic": 6,
    "wapi_check_addid": 3,
    "ppInstallKey": 6,
}


def stub_asm(selected):
    lines = ['.section .wave47_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w47_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


# Opt-in allocator model: b"ALOC" at ARENA + ALLOC_FLAG_OFFSET makes osi slots 360/372
# count calls in the word at ALLOC_COUNT_OFFSET, return NULL for the call whose 1-based
# number is byte 1 of ALLOC_CONFIG_OFFSET, and fill blocks with byte 0 plus byte 2 times
# the offset (byte 2 = 0: a uniform fill).
ALLOC_FLAG_OFFSET = 0x2a30
ALLOC_CONFIG_OFFSET = 0x2a2c
ALLOC_COUNT_OFFSET = 0x2a28


def snapshot(memory):
    """The opt-in triggers of one case, read from its initial arena image (verify.py calls
    this before each run, identically for retail and candidate). The stubs consult only this
    snapshot, never the live words: the trigger and config words lie inside the compared
    arena (ARENA..ARENA+0x4000), so a body writing them fails the memory comparison, and it
    cannot change its own stubs' behaviour. The ALOC call counter is per-run state."""
    word = lambda off, n=4: bytes(memory[off:off + n])
    return {
        "detail": word(DETAIL_OFFSET, len(DETAIL_MAGIC)) == DETAIL_MAGIC,
        "be32": word(BE32_FLAG_OFFSET) == b"BE32",
        "hmac": word(HMAC_FLAG_OFFSET) == b"HMAC",
        "txcb": word(TXCB_FLAG_OFFSET) == b"TXCB",
        "args": word(ARGS_FLAG_OFFSET) == b"ARGS",
        "aloc": word(ALLOC_CONFIG_OFFSET, 3) if word(ALLOC_FLAG_OFFSET) == b"ALOC" else None,
    }


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


#: Opt-in detail mode (lane D wapi-round): a case that writes DETAIL_MAGIC at
#: arena + DETAIL_OFFSET gets byte-level observations of the stack buffers the
#: WAPI key-negotiation bodies hand to their callees, and callees that fill
#: their output buffers. Cases without the word observe exactly as before.
DETAIL_OFFSET = 0x3fc0
DETAIL_MAGIC = b"W47DETL\x00"
DETAIL_ADDRESS = bytes.fromhex("02a1b2c3d4e5")


def detail_bytes(seed, data, n):
    """Deterministic n-byte stand-in output for a callee, from its input bytes."""
    h = 0x811C9DC5 ^ seed
    for b in data:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    out = bytearray()
    while len(out) < n:
        h = (((h ^ (h >> 13)) * 0x5BD1E995) + len(out)) & 0xFFFFFFFF
        out += h.to_bytes(4, "little")
    return bytes(out[:n])


def _sp(value):
    return "SP" if 0x700000 <= value <= 0x900000 else value


def kd_hmac_sha256(key, data, n):
    """KD-HMAC-SHA256 as retail key_derivation_hmac_sha256 computes it with hmac_sha256_vector set:
    each full 32-byte block is HMAC-SHA256(key, previous block), the first keyed on data; a shorter
    tail is the next block's prefix. Checked against retail in the emulator (libwapi stub audit,
    evidence/c3-snowball-08/libwapi-stubs/kd-check.json)."""
    out, block_input = b"", data
    while n > 31:
        block = _hmac.new(key, block_input, hashlib.sha256).digest()
        out += block
        block_input = block
        n -= 32
    if n > 0:
        out += _hmac.new(key, block_input, hashlib.sha256).digest()[:n]
    return out


def mk_mic(key, data):
    """wapi_mk_mic with hmac_sha256_vector set: the first 20 bytes of HMAC-SHA256(key[0..15], data)."""
    return _hmac.new(key, data, hashlib.sha256).digest()[:20]


def _detail(machine, callback, arena, cpu):
    """Record and answer callback in detail mode; False when the case did not opt in."""
    if not machine.w47_flags["detail"]:
        return False
    a = [cpu.reg_read(r) for r in (rv.UC_RISCV_REG_A0, rv.UC_RISCV_REG_A1, rv.UC_RISCV_REG_A2,
                                    rv.UC_RISCV_REG_A3, rv.UC_RISCV_REG_A4, rv.UC_RISCV_REG_A5)]
    if callback == "key_derivation_hmac_sha256" and a[1] <= 0x40 and a[3] <= 0x200 and a[5] <= 0x200:
        key = bytes(cpu.mem_read(a[0], a[1]))
        data = bytes(cpu.mem_read(a[2], a[3]))
        machine.band_calls.append((callback, "detail", _sp(a[0]), key, data, _sp(a[4]), a[5]))
        # The real function of its inputs (libwapi stub audit: a stand-in output is not consistent).
        cpu.mem_write(a[4], kd_hmac_sha256(key, data, a[5]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return True
    if callback == "wapi_fp_8":  # sm->ops->get_address(sm, out[6])
        machine.band_calls.append((callback, "detail", a[0]))
        cpu.mem_write(a[1], DETAIL_ADDRESS)
        return True
    if callback == "wapi_sm_asue_challenge" and a[1] <= 0x40:
        machine.band_calls.append((callback, "detail", _sp(a[0]), a[1]))
        cpu.mem_write(a[0], detail_bytes(0x5a, b"", a[1]))
        return True
    if callback == "wapi_mk_mic.constprop.0.isra.0" and a[2] <= 0x200:
        key = bytes(cpu.mem_read(a[0], 16))
        data = bytes(cpu.mem_read(a[1], a[2]))
        machine.band_calls.append((callback, "detail", _sp(a[0]), key, data, a[3] - a[1]))
        cpu.mem_write(a[3], mk_mic(key, data))
        return True
    if callback == "wapi_fp_12" and a[4] <= 0x200:  # sm->ops->send(sm, dst, type, frame, len)
        machine.band_calls.append((callback, "detail", a[0], bytes(cpu.mem_read(a[1], 6)), a[2],
                                   bytes(cpu.mem_read(a[3], a[4])), a[4]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return True
    return False


# Opt-in key-install model: a case that writes b"TXCB" at ARENA + TXCB_FLAG_OFFSET gets a
# get_bssid callback (sm callback table +8, the wapi_fp_8 stub) that writes TXCB_BSSID to
# a1, and full records of set_key (+4, wapi_fp_4: nine arguments with the key, sequence and
# address bytes) and wapi_supplicant_key_neg_complete (a0, the six address bytes, a2).
TXCB_FLAG_OFFSET = 0x2a34
TXCB_BSSID = bytes.fromhex("02a1b2c3d4e5")


def _txcb_model(machine, callback, cpu):
    reg = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
    sp = lambda v: "SP" if 0x700000 <= v <= 0x900000 else v
    if callback == "wapi_fp_8":
        cpu.mem_write(reg[1], TXCB_BSSID)
        machine.band_calls.append(("get_bssid", sp(reg[0]), sp(reg[1])))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return True
    if callback == "wapi_fp_4":
        stack0 = _u32(cpu, cpu.reg_read(rv.UC_RISCV_REG_SP))
        machine.band_calls.append(("set_key", sp(reg[0]), reg[1], bytes(cpu.mem_read(reg[2], 6)), reg[3],
                                   reg[4], bytes(cpu.mem_read(reg[5], min(reg[6], 64))), reg[6],
                                   bytes(cpu.mem_read(reg[7], min(stack0, 64))), stack0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return True
    if callback == "wapi_supplicant_key_neg_complete":
        machine.band_calls.append((callback, sp(reg[0]), bytes(cpu.mem_read(reg[1], 6)), reg[2]))
        return True
    return False


# Opt-in argument snapshots: a case that writes b"ARGS" at ARENA + ARGS_FLAG_OFFSET gets
# these callbacks recorded with the bytes their pointer arguments reach (stack pointers
# shown as "SP"). Items: ("v", i) register value; ("b", i, n) n bytes at register i;
# ("r", i, j) as many bytes at register i as register j says (up to 256); ("s", i) C string.
# wapi_mk_mic also writes its MIC, as the retail sibling does (see _args_snapshot).
# Cases without the word keep the plain records.
ARGS_FLAG_OFFSET = 0x2a24
ARGS_SNAPSHOT = {
    "wapi_sm_check_header": (("v", 0), ("v", 1), ("v", 2), ("v", 3)),
    "wapi_validate_pdu": (("v", 0), ("v", 1), ("v", 2)),
    "wapi_unicast_1_3": (("v", 0), ("v", 1), ("v", 2)),
    "wapi_check_addid": (("v", 0), ("b", 1, 12), ("s", 2)),
    "wapi_check_mic": (("v", 0), ("v", 1), ("v", 2), ("v", 3), ("b", 4, 20), ("s", 5)),
    "wapi_sm_wpi_encrypt": (("b", 0, 16), ("b", 1, 16), ("v", 2), ("b", 3, 16), ("v", 4)),
    "key_derivation_hmac_sha256": (("r", 0, 1), ("v", 1), ("r", 2, 3), ("v", 3), ("v", 4), ("v", 5)),
    "wapi_mk_mic.constprop.0.isra.0": (("b", 0, 16), ("r", 1, 2), ("v", 2), ("v", 3)),
    "wapi_sm_set_header": (("v", 0), ("v", 1), ("v", 2)),
    "wapi_fp_12": (("v", 0), ("b", 1, 6), ("v", 2), ("r", 3, 4), ("v", 4)),
    "wapi_check_uskid.constprop.0.isra.0": (("v", 0), ("s", 1)),
}
# Snapshot callbacks that also return what the retail sibling would: wapi_check_uskid
# accepts key ids 0 and 1 (retail: andi a0,a0,-2; beqz -> 0, else wifi_log and -1).
ARGS_RESULT = {
    "wapi_check_uskid.constprop.0.isra.0": lambda reg: 0 if (reg[0] & 0xfffffffe) == 0 else 0xffffffff,
}


def _args_snapshot(machine, callback, cpu):
    reg = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
    sp = lambda v: "SP" if 0x700000 <= v <= 0x900000 else v
    record = [callback]
    for item in ARGS_SNAPSHOT[callback]:
        kind, i = item[0], item[1]
        try:
            if kind == "v":
                record.append(sp(reg[i]))
            elif kind == "b":
                record.append(bytes(cpu.mem_read(reg[i], item[2])))
            elif kind == "r":
                record.append(bytes(cpu.mem_read(reg[i], min(reg[item[2]], 256))))
            else:
                record.append(machine.c_string(reg[i]))
        except Exception as exc:
            record.append(("fault", type(exc).__name__, reg[i]))
    machine.band_calls.append(tuple(record))
    if callback == "wapi_mk_mic.constprop.0.isra.0":
        # Retail wapi_mk_mic with hmac_sha256_vector set: the first 20 bytes of
        # HMAC-SHA256(key[0..15], data[0..a2-1]) go to a3.
        key, data = bytes(cpu.mem_read(reg[0], 16)), bytes(cpu.mem_read(reg[1], min(reg[2], 256)))
        cpu.mem_write(reg[3], _hmac.new(key, data, hashlib.sha256).digest()[:20])
    if callback in ARGS_RESULT:
        cpu.reg_write(rv.UC_RISCV_REG_A0, ARGS_RESULT[callback](reg))
    elif callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))


_NO_FLAGS = {"detail": False, "be32": False, "hmac": False, "txcb": False, "args": False, "aloc": None}


def observe(machine, callback, arena, cpu, rv_mod):
    if not hasattr(machine, "w47_flags"):
        # A caller that drives the CPU itself (seqdiff) never ran verify.py's Machine.run:
        # no case opted in, so every model stays off.
        machine.w47_flags = dict(_NO_FLAGS)
    if callback != "wifi_log" and _detail(machine, callback, arena, cpu):
        return
    if callback == "wifi_log":
        machine.band_calls.append(("wifi_log",))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback == "wapi_put_be32" and machine.w47_flags["be32"]:
        a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
        a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
        pos = _u32(cpu, a0)
        cpu.mem_write(pos, bytes([0x00, 0x14, 0x72, a1 & 0xff]))
        cpu.mem_write(a0, ((pos + 4) & 0xffffffff).to_bytes(4, "little"))
        machine.band_calls.append((callback, "SP" if 0x700000 <= a0 <= 0x900000 else a0, a1))
        return
    if callback == "wapi_fp_8" and machine.w47_flags["hmac"]:
        _hmac_model(machine, cpu, arena)
        return
    if (callback in ("wapi_fp_4", "wapi_fp_8", "wapi_supplicant_key_neg_complete")
            and machine.w47_flags["txcb"]
            and _txcb_model(machine, callback, cpu)):
        return
    if callback in ARGS_SNAPSHOT and machine.w47_flags["args"]:
        _args_snapshot(machine, callback, cpu)
        return
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    n = ARITY.get(callback, 2)
    regs = [a0, a1, a2, a3, a4, a5][:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    if callback == "key_derivation_hmac_sha256" and a2 >= 0x10000 and 0 < a3 <= 128:
        regs[2] = bytes(cpu.mem_read(a2, a3))
    if callback == "key_derivation_hmac_sha256" and a0 >= 0x10000 and 0 < a1 <= 128:
        regs[0] = bytes(cpu.mem_read(a0, a1))  # the key (a stack buffer for hex PSKs)
    if callback in ("wapi_check_uskid.constprop.0.isra.0", "wapi_check_addid", "wapi_check_mic") and len(regs) >= 2:
        # The log label is a rodata string: compare its text, not its address.
        si = {"wapi_check_uskid.constprop.0.isra.0": 1, "wapi_check_addid": 2, "wapi_check_mic": 5}[callback]
        if si < len(regs) and isinstance(regs[si], int) and 0x10000 <= regs[si] < 0x20000:
            regs[si] = machine.c_string(regs[si])
    machine.band_calls.append((callback, *regs))
    if callback in ("osi_slot_360", "osi_slot_372"):
        # Bump allocator in arena 0x3800..0x3f80 (or 0 if RET_MAP says 0)
        base = _u32(cpu, RET_MAP[callback])
        fill = ramp = 0
        if machine.w47_flags["aloc"] is not None:
            # Opt-in: count allocations in the arena, fail the configured one, and
            # fill blocks with the configured byte (heap memory is not zeroed).
            count = machine.w47_flags.get("count", 0) + 1  # per run, not the live arena word
            machine.w47_flags["count"] = count
            cpu.mem_write(arena + ALLOC_COUNT_OFFSET, count.to_bytes(4, "little"))  # still compared
            config = machine.w47_flags["aloc"]
            fill = config[0]
            ramp = config[2]
            if config[1] == count:
                base = 0
        if base == 0:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        else:
            bump = getattr(machine, "_w47_bump", 0)
            addr = arena + 0x3800 + bump
            step = max(32, min(0x200, ((a0 + 15) & ~15)))
            if addr + step > arena + 0x3f80:
                addr = arena + 0x3800
                bump = 0
            machine._w47_bump = bump + step
            cpu.mem_write(addr, bytes((fill + ramp * i) & 0xff for i in range(step)))
            cpu.reg_write(rv.UC_RISCV_REG_A0, addr)
        return
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))


def _hmac_model(machine, cpu, arena):
    """hmac_sha256_vector(key, key_len, num_elem, addr[], len[], mac) for opted-in cases."""
    key, key_len, num, addr, lens, mac = (cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(6))
    try:
        if key_len > 256 or num > 8:
            raise ValueError("out of model range")
        key_bytes = bytes(cpu.mem_read(key, key_len))
        elems = []
        for i in range(num):
            ptr = _u32(cpu, addr + 4 * i)
            n = _u32(cpu, lens + 4 * i)
            if n > 0x1000:
                raise ValueError("element too long")
            elems.append(bytes(cpu.mem_read(ptr, n)))
        digest = _hmac.new(key_bytes, b"".join(elems), hashlib.sha256).digest()
        cpu.mem_write(mac, digest)
        out = "SP" if 0x700000 <= mac <= 0x900000 else mac
        machine.band_calls.append(("hmac_sha256_vector", key_bytes, num, tuple(elems), out))
    except Exception as exc:  # unmapped or oversized: record the raw registers
        machine.band_calls.append(("hmac_sha256_vector", "fault", type(exc).__name__,
                                   key, key_len, num, addr, lens, mac))
    cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP["wapi_fp_8"]))

# Results the real callees return (tools/stub_retsets.py over the pinned retail archives,
# libwapi stub audit, evidence/c3-snowball-08/libwapi-stubs): only exact sets (no load, entry or
# indirect marker) of callees whose result the caller reads. targets._w47_stub_domain labels a case
# beyond domain when a body calls one of these with a result outside its set.
STUB_RETURNS = {
    "esp_wifi_auth_done_internal": frozenset({0x1}),
    "esp_wifi_sta_is_running_internal": frozenset({0x0, 0x1}),
    "ieee80211_register_wapi_cb": frozenset({0x1}),
    "ieee80211_unregister_wapi_cb": frozenset({0x0}),
    "wapi_sm_check_header": frozenset({0x0, 0xffffffff}),
    "wapi_sm_deinit": frozenset({0x0, 0xffffffff}),
    "wapi_sm_init": frozenset({0x0, 0xfffffffd, 0xfffffffe, 0xffffffff}),
    "wapi_sm_parse_wapi_ie": frozenset({0x0, 0xffffffff}),
    "wapi_sm_set_ap_wapi_ie": frozenset({0x0, 0xffffffff}),
    "wapi_sm_set_assoc_wapi_ie_default": frozenset({0x0, 0xffffffff}),
    "wapi_sm_set_param": frozenset({0x0, 0xffffffff}),
    "wapi_sm_wpi_crypt.part.0": frozenset({0x0}),
    "wapi_sm_wpi_encrypt": frozenset({0x0, 0x1}),
    "wapi_validate_pdu": frozenset({0x0, 0xffffffff}),
    "wifi_get_macaddr": frozenset({0x0, 0x1}),
}
