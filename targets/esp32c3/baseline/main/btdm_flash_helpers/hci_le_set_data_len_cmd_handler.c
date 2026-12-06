/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *volatile llc_env[];
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t value, uint32_t link);
extern void r_llc_cmd_cmp_send(uint32_t link, uint32_t opcode, uint32_t status);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t size);
extern void r_llc_proc_state_set(void *proc, uint32_t link, uint32_t state);
extern void r_llc_dle_proc_err_cb(void);
extern void r_ke_msg_send(void *msg);

/* The target uses aligned, little-endian halfword and word accesses. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t load_u8(const void *p)
{
    return *(const volatile unsigned char *)p;
}

static uint16_t load_u16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static void store_u8(void *p, uint8_t value)
{
    *(volatile unsigned char *)p = value;
}

static void store_u16(void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static void store_u32(void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

int hci_le_set_data_len_cmd_handler(uint32_t link, const void *params,
                                   uint32_t opcode)
{
    unsigned char *volatile *slot = &llc_env[link];
    unsigned char *env = *slot;
    const unsigned char *cmd = params;
    const uint32_t link_field = link << 8;
    const unsigned char *opts;
    unsigned char *current;
    uint32_t status;
    uint8_t flags;
    uint16_t octets;
    uint16_t time;

    opts = r_sdk_config_get_opts();
    if (link >= load_u8(opts + 13) ||
        (current = *slot) == 0 ||
        (load_u8(current + 68) & 3u) == 3u) {
        status = 12;
        r_ble_log_internal_x1(0x802f0099u, link_field | status);
        goto complete;
    }

    flags = load_u8(env + 69);
    if (flags & 0x20u) {
        status = 58;
        r_ble_log_internal_x1(0x802f009au,
                              ((uint32_t)flags << 16) | link_field | status);
        goto complete;
    }

    opts = r_sdk_config_get_opts();
    if (link >= load_u8(opts + 13) ||
        (current = *slot) == 0 ||
        (load_u8(current + 48) & 0x20u) == 0) {
        status = 26;
        r_ble_log_internal_x1(0x802f009bu, link_field | status);
        goto complete;
    }

    octets = load_u16(cmd + 2);
    time = load_u16(cmd + 4);
    if ((uint16_t)(octets - 27u) > 224u ||
        (uint16_t)(time - 328u) > 0x4148u) {
        uint32_t packed = (uint32_t)load_u16(cmd + 4) << 16;
        packed |= load_u16(cmd + 2);
        r_ble_log_internal_x2(0x802f009cu, packed, link);
        status = 18;
        goto complete;
    }

    if (load_u16(env + 20) != octets || load_u16(env + 24) != time) {
        uint32_t task = link_field | 1u;
        unsigned char *msg = r_ke_msg_alloc(266, task, task, 20);

        store_u8(msg + 4, 7);
        r_llc_proc_state_set(msg, link, 0);
        store_u32(msg, (uint32_t)(uintptr_t)&r_llc_dle_proc_err_cb);
        store_u16(msg + 8, load_u16(cmd + 2));
        store_u16(msg + 10, load_u16(cmd + 4));
        store_u32(msg + 12, 0x429000fbu);
        store_u8(msg + 16, 1);
        r_ke_msg_send(msg);
        store_u8(env + 69, (uint8_t)(load_u8(env + 69) | 0x20u));
    }

    store_u16(env + 32, load_u16(cmd + 2));
    store_u16(env + 34, load_u16(cmd + 4));
    status = 0;

complete:
    r_llc_cmd_cmp_send(link, opcode, status);
    return 0;
}
