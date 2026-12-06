# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared helpers for the verifier-audit-02 section-btlld P3 fixtures of single-word
bitfields (not a body module: leading underscore).

Each case is generic case 0 of the body with one out-of-arena byte or word seeded with the
bits the firmware really keeps there, the body's arguments chosen in its domain."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000


def seeded(base, args, address, data, arena_writes=(), ret_by_cb=None):
    _, mem = base[0]
    arena = bytearray(bytes(mem))
    for offset, chunk in arena_writes:
        arena[offset:offset + len(chunk)] = chunk
    return tuple(args), case_memory(arena, [(address, bytes(data))], ret_by_cb)


def word(value):
    return pack("<I", value)


# The LLCP error callbacks that clear one local-feature bit in env[48] (section-btlld).
# r_llc_start copies the local LE features into env[48..55] (memcpy(env + 48,
# r_ip_funcs_p[313]() = r_llm_le_features_get(), 8)); byte 0 of llm_local_le_feats_42
# (llm.o .rodata) is 0xff, and r_llc_start then clears bit 2 (`current[48] &= 0xfb`).
# The error callbacks clear the bit of the feature the peer rejected: bit 1 connection
# parameters request, bit 3 slave-initiated features exchange, bit 5 data length
# extension. So env[48] holds 0xfb, less any bits an earlier rejection cleared.
LLC_FEATURE_BYTES = (0xfb, 0xd9, 0xf3)
LINKS_MAX = 6     # r_plf_funcs_p[14]()[13]: CONFIG_BT_CTRL_BLE_MAX_ACT default


def llc_feature_cases(base, llc_env_offset, opcode, unknown_status):
    """Cases (link, event, data) for an LLCP error callback whose rejected opcode is `opcode`:
    LL_UNKNOWN_RSP (event 1, status `unknown_status`) and LL_REJECT_EXT_IND with
    UNSUPPORTED_REMOTE_FEATURE 0x1a (event 3), on links 0..2, env[48] as above."""
    env_off, data_off, cfg_off = 0x3200, 0x3300, 0x3340
    for i, (link, event) in enumerate(((0, 1), (1, 3), (2, 1))):
        env = bytearray(((j * 29 + 0x11) & 0xff) for j in range(76))
        env[48:56] = bytes([LLC_FEATURE_BYTES[i], 0, 0, 0, 0, 0, 0, 0])
        env[66] = i & 1
        cfg = bytearray(16)
        cfg[13] = LINKS_MAX
        data = bytes([0x07, opcode, 0x1a])
        yield seeded(base, (link, event, ARENA + data_off), ARENA + llc_env_offset + 4 * link,
                     word(ARENA + env_off),
                     arena_writes=((env_off, bytes(env)), (data_off, data), (cfg_off, bytes(cfg))),
                     ret_by_cb={"plf_slot_56": ARENA + cfg_off})
