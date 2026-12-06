# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for the scan_parse_beacon / scan_add_ssid fixture.

Family "scan_beacon" grades three ieee80211_scan.o bodies against retail:

  scan_parse_beacon            (T, 3,748 B)
  scan_add_ssid                (scan_add_ssid.isra.0, 580 B)
  scan_add_ssid_do             (scan_add_ssid_do.constprop.0, 2,578 B)

Every stub is a bare `ret`. The behaviour of a callback (its return value and
any out-parameter it fills) is implemented by the Python code hook that runs
when the stub is entered, and is driven only by case memory, so retail and
candidate runs of the same case see the same callees. Each call is recorded
in order with its argument registers, the bytes behind pointer arguments that
the real callee would read, and a SHA-256 of the whole arena at the moment of
the call (the ordered intermediate state). Pointers into the stack are never
recorded by value: the frame layouts of retail and the C differ.

Arena map (offsets from ARENA). Everything the three bodies can write lives in
the compared arena, including the bump heap that backs the OS adapter's
_wifi_zalloc.
"""
from hashlib import sha256

from unicorn import riscv_const as rv

ARENA = 0x400000
ARENA_BYTES = 0x4000
STACK_LO, STACK_HI = 0x800000, 0x804000

CALLBACK_BASE = 0x28000
STUB_STRIDE = 16

# Fixed objects
IC = 0x20                 # g_ic (struct ieee80211com, 0x2f8 bytes)
CFG = 0x320               # 16 bytes per callback: call counter, results for calls 0, 1, 2+
HEAP_NEXT = 0x620         # next free heap byte (absolute address)
ZALLOC_FAIL = 0x624       # bit k: the k-th _wifi_zalloc of the run returns NULL
OWE_OPCLASS = 0x628       # scan_parse_owe_opclass_chan(): *opclass when it returns non-zero
OWE_CHANNEL = 0x629       # ... and *channel
TSF = 0x62c               # hal_get_tsf_time(): a0, a1
WPS_FILL = 0x640          # scan_fill_wps_scan_ie(): 24 bytes it writes to its output
PARSE_OUT = 0x660         # k-th WPA/RSN/WAPI parser call writes record k (36 bytes each, 4 records)
PARSE_SEQ = 0x6f0         # parser call counter (shared by the three parser callbacks)
PARSE_RECORD = 36
NVS_PTR = 0x810
G_SCAN_PTR = 0x824
G_CHM_PTR = 0x828
OSI_PTR = 0x840
LOCK = 0x844
MISC_NVS_PTR = 0x84c
NVS = 0x900               # s_wifi_nvs (g_wifi_nvs points here)
RX = 0xd40                # RX descriptor passed to scan_parse_beacon
EB = 0xd80                # rx->[4]: ebuf whose word 1 is the frame
META = 0xda0              # rx->[16]: rx control (byte 0 RSSI, word 7 bit 31)
CHINFO = 0xdc0            # rx->[44]: channel record (byte 8 channel, word 1 copied to the node)
PARSED = 0xe00            # parsed-IE record (ieee80211_parse_beacon output)
OWE = 0xec0               # sta_get_owe_data() buffer
VIF = 0xf40               # g_ic.sta_vif
WPA_TBL = 0x1090          # g_ic+0x1b4: WPA callback table (+60 parse, +84 rx-mgmt, +108 parse)
WAPI_TBL = 0x1100         # g_ic+0x274: WAPI callback table (+4 parse)
WPS_TBL = 0x1108          # g_ic+0x1bc: WPS callback table ([0] scan callback)
MISC_NVS = 0x1110         # g_misc_nvs
PWD = 0x1120              # wifi_sta_get_prof_password() string
CURCH = 0x1128            # chm_get_current_channel() record
CHMI = 0x1130             # chm_get_chan_info() record
OSI = 0x1140              # g_osi_funcs_p table
FRAME = 0x1300            # 802.11 management frame (512 bytes)
NODE_A = 0x1500           # BSS nodes (1008 bytes each)
NODE_B = 0x1900
NODE_C = 0x1d00
HEAP = 0x2100
HEAP_END = 0x2900
QUEUE = 0x2900            # pre-existing scan-queue entries (96 bytes each)
CHM = 0x2c00              # *g_chm (timers at +36 and +56)
SCAN = 0x2d00             # *g_scan (struct net80211_scan, 0x11c bytes)
SCRATCH = 0x2e40          # misc pointer targets

OSI_SLOTS = {84: "osi_mutex_lock", 88: "osi_mutex_unlock", 176: "osi_free",
             224: "osi_timer_arm", 228: "osi_timer_disarm", 372: "osi_zalloc"}

CALLBACKS = (
    # OS adapter (indirect through g_osi_funcs_p)
    "osi_zalloc", "osi_free", "osi_mutex_lock", "osi_mutex_unlock", "osi_timer_arm", "osi_timer_disarm",
    # function tables in g_ic (indirect)
    "wpa_parse_ie", "wpa_parse_ie_alt", "wapi_parse_ie", "rx_mgmt_cb", "wps_scan_cb",
    # same-member callees (made undefined in the retail object)
    "scan_check_hidden", "scan_send_probe", "check_bss_queue", "scan_add_ssid", "scan_add_ssid_do",
    "scan_parse_owe_opclass_chan", "scan_add_owe_channel", "scan_owe_trans_bssid_valid",
    "scan_parse_ht2040_coex", "scan_fill_wps_scan_ie", "scan_profile_check",
    "scan_update_scan_history", "owe_trans_data_del", "free_bss_info",
    # external callees
    "wifi_log", "ieee80211_regdomain_update_in_scan", "sta_get_owe_data", "chm_get_chan_info",
    "ieee80211_regdomain_chan_in_range", "sta_support_auto_mode_connect_passive_channel_hidden_ap",
    "ieee80211_regdomain_is_active_scan", "wifi_sta_get_prof_password", "cnx_rc_search",
    "chm_get_current_channel", "cnx_bss_alloc", "cnx_bss_init", "cnx_rc_update_rssi",
    "cnx_rc_update_state_metric", "cnx_rc_update_age", "cnx_update_bss", "ieee80211_amsdu_negotiate",
    "cnx_update_bss_more", "cnx_add_rc", "wifi_mesh_event_post", "hal_get_tsf_time", "wifi_event_post",
)
INDEX = {name: i for i, name in enumerate(CALLBACKS)}
INDIRECT = set(CALLBACKS[:11])
assert CFG + 16 * len(CALLBACKS) <= HEAP_NEXT

# Direct callees per graded body. Same-member callees among them are removed from
# the retail object so that the stub intercepts them.
PER_TARGET = {
    "free_bss_info": {"wifi_log"},
    "scan_add_ssid": {"free_bss_info", "scan_parse_owe_opclass_chan", "scan_add_owe_channel", "scan_add_ssid_do"},
    "scan_add_ssid_do": {"scan_check_hidden", "wifi_log", "ieee80211_regdomain_update_in_scan"},
    "scan_parse_beacon": {
        "scan_check_hidden", "scan_send_probe", "check_bss_queue", "scan_add_ssid", "scan_add_ssid_do",
        "scan_parse_owe_opclass_chan", "scan_owe_trans_bssid_valid", "scan_parse_ht2040_coex",
        "scan_fill_wps_scan_ie", "scan_profile_check", "scan_update_scan_history", "owe_trans_data_del",
        "wifi_log", "sta_get_owe_data", "chm_get_chan_info", "ieee80211_regdomain_chan_in_range",
        "sta_support_auto_mode_connect_passive_channel_hidden_ap", "ieee80211_regdomain_is_active_scan",
        "wifi_sta_get_prof_password", "cnx_rc_search", "chm_get_current_channel", "cnx_bss_alloc",
        "cnx_bss_init", "cnx_rc_update_rssi", "cnx_rc_update_state_metric", "cnx_rc_update_age",
        "cnx_update_bss", "ieee80211_amsdu_negotiate", "cnx_update_bss_more", "cnx_add_rc",
        "wifi_mesh_event_post", "hal_get_tsf_time", "wifi_event_post",
    },
}
# Retail local symbols: (retail name, graded/C name).
RENAME = {
    "scan_add_ssid.isra.0": "scan_add_ssid",
    "scan_add_ssid_do.constprop.0": "scan_add_ssid_do",
    "scan_parse_owe_opclass_chan.constprop.0.isra.0": "scan_parse_owe_opclass_chan",
}
LOCALS = {"scan_add_ssid", "scan_add_ssid_do", "scan_parse_owe_opclass_chan", "scan_add_owe_channel",
          "scan_owe_trans_bssid_valid", "scan_send_probe"}
SAME_MEMBER = {
    "scan_check_hidden", "scan_send_probe", "check_bss_queue", "scan_add_ssid", "scan_add_ssid_do",
    "scan_parse_owe_opclass_chan", "scan_add_owe_channel", "scan_owe_trans_bssid_valid",
    "scan_parse_ht2040_coex", "scan_fill_wps_scan_ie", "scan_profile_check", "scan_update_scan_history",
    "owe_trans_data_del", "free_bss_info",
}


def cb_addr(name):
    return CALLBACK_BASE + INDEX[name] * STUB_STRIDE


def cfg(name, *results):
    """Case write: the results of the first, second and later calls of a callback."""
    from struct import pack
    values = list(results)[:3]
    while len(values) < 3:
        values.append(values[-1] if values else 0)
    return (ARENA + CFG + 16 * INDEX[name], pack("<Iiii", 0, *[v if v < 0x80000000 else v - (1 << 32) for v in values]))


STRNCPY = """
.section .text.strncpy,"ax",@progbits
.weak strncpy
.type strncpy, @function
strncpy:
    mv t0, a0
1:
    beqz a2, 3f
    lbu t1, 0(a1)
    sb t1, 0(t0)
    addi t0, t0, 1
    addi a2, a2, -1
    beqz t1, 2f
    addi a1, a1, 1
    j 1b
2:
    beqz a2, 3f
    sb zero, 0(t0)
    addi t0, t0, 1
    addi a2, a2, -1
    j 2b
3:
    ret
.size strncpy, .-strncpy
"""


def stub_asm(selected):
    lines = ['.section .scan_beacon_callbacks, "ax"', ".option norelax", ".option norvc"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines += [f".globl {name}", f".type {name}, @function", f"{name}:"]
        else:
            lines.append(f".Lcb_{name}:")
        lines.append("  ret")
    return "\n".join(lines) + "\n" + STRNCPY


def _word(cpu, address):
    return int.from_bytes(cpu.mem_read(address, 4), "little")


def _bytes(cpu, address, size):
    """Bytes behind a pointer argument, or a marker for NULL, stack and unmapped pointers."""
    if address == 0:
        return "null"
    if STACK_LO <= address < STACK_HI:
        return "stack:" + bytes(cpu.mem_read(address, size)).hex()
    if ARENA <= address and address + size <= ARENA + ARENA_BYTES:
        return bytes(cpu.mem_read(address, size)).hex()
    return f"outside:{address:#x}"


def _ptr(value):
    """A pointer argument as compared: arena and absolute values exactly, stack pointers by kind only."""
    return "stack" if STACK_LO <= value < STACK_HI else value


def _result(cpu, name):
    slot = ARENA + CFG + 16 * INDEX[name]
    count = _word(cpu, slot)
    cpu.mem_write(slot, (count + 1).to_bytes(4, "little"))
    return _word(cpu, slot + 4 + 4 * min(count, 2))


def observe(machine, name, cpu):
    a = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
    state = sha256(bytes(cpu.mem_read(ARENA, ARENA_BYTES))).hexdigest()
    record = [name]
    ret = None
    if name == "osi_zalloc":
        record.append(a[0])
        slot = ARENA + CFG + 16 * INDEX[name]
        count = _word(cpu, slot)
        cpu.mem_write(slot, (count + 1).to_bytes(4, "little"))
        fail = (_word(cpu, ARENA + ZALLOC_FAIL) >> count) & 1 if count < 32 else 0
        ptr = _word(cpu, ARENA + HEAP_NEXT)
        size = (a[0] + 3) & ~3
        if fail or not (ARENA + HEAP <= ptr and ptr + size <= ARENA + HEAP_END):
            ret = 0
        else:
            cpu.mem_write(ptr, bytes(a[0]))
            cpu.mem_write(ARENA + HEAP_NEXT, (ptr + size).to_bytes(4, "little"))
            ret = ptr
    elif name in ("osi_free", "free_bss_info"):
        record += [a[0], _bytes(cpu, a[0], 96)]
    elif name in ("osi_mutex_lock", "osi_mutex_unlock"):
        record.append(a[0])
    elif name == "osi_timer_arm":
        record += [a[0], a[1], a[2]]
    elif name == "osi_timer_disarm":
        record.append(a[0])
    elif name in ("wpa_parse_ie", "wpa_parse_ie_alt", "wapi_parse_ie"):
        record += [a[0], a[1], _ptr(a[2])]
        seq = _word(cpu, ARENA + PARSE_SEQ)
        cpu.mem_write(ARENA + PARSE_SEQ, (seq + 1).to_bytes(4, "little"))
        if seq < 4 and a[2]:
            out = bytes(cpu.mem_read(ARENA + PARSE_OUT + PARSE_RECORD * seq, PARSE_RECORD))
            cpu.mem_write(a[2], out)
        ret = _result(cpu, name)
    elif name == "rx_mgmt_cb":
        record += a[:8]
        ret = _result(cpu, name)
    elif name == "wps_scan_cb":
        record.append(_bytes(cpu, a[0], 24))
    elif name == "scan_check_hidden":
        record += [a[0], _bytes(cpu, a[0], 2)]
        ret = _result(cpu, name)
    elif name == "check_bss_queue":
        record += [a[0], _bytes(cpu, a[0], 6)]
        ret = _result(cpu, name)
    elif name == "scan_add_ssid":
        record += a[:6]
    elif name == "scan_add_ssid_do":
        record += a[:6]
        # The real callee stores the RSSI that scan_add_ssid then sorts the queue by.
        if ARENA <= a[0] < ARENA + ARENA_BYTES - 96:
            cpu.mem_write(a[0] + 45, bytes([a[3] & 0xff]))
    elif name == "scan_parse_owe_opclass_chan":
        record += [a[0], _ptr(a[1]), _ptr(a[2])]
        ret = _result(cpu, name)
        if ret:
            cpu.mem_write(a[1], bytes(cpu.mem_read(ARENA + OWE_OPCLASS, 1)))
            cpu.mem_write(a[2], bytes(cpu.mem_read(ARENA + OWE_CHANNEL, 1)))
    elif name == "scan_add_owe_channel":
        record.append(a[0])
    elif name == "scan_owe_trans_bssid_valid":
        record += [a[0], _bytes(cpu, a[0], 6), a[1], _bytes(cpu, a[1], 6)]
        ret = _result(cpu, name)
    elif name == "scan_parse_ht2040_coex":
        record.append(a[0])
        ret = _result(cpu, name)
    elif name == "scan_fill_wps_scan_ie":
        record += [a[0], _ptr(a[1])]
        if a[1]:
            cpu.mem_write(a[1], bytes(cpu.mem_read(ARENA + WPS_FILL, 24)))
        ret = _result(cpu, name)
    elif name == "scan_profile_check":
        record += a[:4]
        ret = _result(cpu, name)
    elif name == "scan_update_scan_history":
        record += [a[0], _bytes(cpu, a[0], 32), a[1], a[2], a[3]]
        ret = _result(cpu, name)
    elif name == "wifi_log":
        record += a[:3]
    elif name == "ieee80211_regdomain_update_in_scan":
        record += a[:2]
    elif name in ("chm_get_chan_info", "ieee80211_regdomain_chan_in_range", "ieee80211_regdomain_is_active_scan"):
        record.append(a[0])
        ret = _result(cpu, name)
    elif name == "cnx_rc_search":
        record += [a[0], _bytes(cpu, a[0], 6)]
        ret = _result(cpu, name)
    elif name == "cnx_bss_alloc":
        record += [a[0], _bytes(cpu, a[0], 6), a[1], a[2]]
        ret = _result(cpu, name)
    elif name in ("cnx_bss_init", "cnx_rc_update_rssi", "cnx_rc_update_state_metric", "cnx_rc_update_age",
                  "cnx_update_bss", "ieee80211_amsdu_negotiate", "cnx_update_bss_more", "wifi_mesh_event_post"):
        record += a[:3]
    elif name == "cnx_add_rc":
        record.append(a[0])
    elif name == "hal_get_tsf_time":
        record.append(a[0])
        ret = _word(cpu, ARENA + TSF)
        cpu.reg_write(rv.UC_RISCV_REG_A1, _word(cpu, ARENA + TSF + 4))
    elif name == "wifi_event_post":
        record += [a[0], _bytes(cpu, a[1], a[2]) if a[2] <= 64 else "long", a[2]]
        ret = _result(cpu, name)
    else:  # owe_trans_data_del, sta_get_owe_data, scan_send_probe, sta_support_auto..., password, current channel
        ret = _result(cpu, name)
    record.append(state)
    machine.band_calls.append(tuple(record))
    if ret is not None:
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret & 0xffffffff)
