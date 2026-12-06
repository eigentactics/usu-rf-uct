/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern uint32_t ble_acl_data_rx_cb;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef const uint8_t *(*get_config_fn)(void);
typedef void (*release_rx_fn)(uint32_t, uint32_t);
typedef void (*disconnect_fn)(uint32_t, uint32_t, uint32_t);
typedef uint8_t *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*resolve_rx_fn)(uint32_t);
typedef void (*send_msg_fn)(void *);
typedef void (*notify_link_fn)(uint32_t);
typedef void (*rx_callback_fn)(uint32_t, uint32_t, uint32_t);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

static inline uint8_t load_u8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t load_u16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t load_u32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void store_u16(void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static inline void store_u32(void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

uint32_t lld_acl_rx_ind_handler_hack(void *unused, uint32_t param,
                                   uint32_t task_id)
{
    (void)unused;
    const uint8_t *const rx = (const uint8_t *)(uintptr_t)param;
    const uint32_t link = task_id >> 8;
    const uint8_t *const env_slot = llc_env + 4u * link;

    get_config_fn get_mask = SLOT(r_ip_funcs_p, 2320, get_config_fn);
    const uint8_t *const saved_env =
        (const uint8_t *)(uintptr_t)load_u32(env_slot);
    const uint8_t *const mask = get_mask();
    const uint8_t *const config = SLOT(r_plf_funcs_p, 56, get_config_fn)();

    if (link >= load_u8(config + 13))
        goto release;

    const uint8_t *const current_env =
        (const uint8_t *)(uintptr_t)load_u32(env_slot);
    if (current_env == 0 || (load_u8(current_env + 68) & 3u) == 3u)
        goto release;

    if ((load_u8(saved_env + 68) & 3u) != 0u &&
        (((uint32_t)load_u16(mask) >> (link & 31u)) & 1u) == 0u) {
        SLOT(r_ip_funcs_p, 1372, disconnect_fn)(link, 61u, 1u);
        goto release;
    }

    uint8_t *const msg =
        SLOT(r_modules_funcs_p, 200, alloc_msg_fn)(0x1106u, link, 0u, 12u);
    const uint16_t old_header = load_u16(msg);
    const uint8_t rx_type = load_u8(rx + 10);
    const uint32_t handle = (link | (old_header & 0xf000u)) & 0x0fffu;
    store_u16(msg, (uint16_t)(handle | (rx_type == 2u ? 0x2000u : 0x1000u)));

    const uint16_t length = load_u16(rx + 8);
    const uint16_t buffer = load_u16(rx);
    store_u16(msg + 2, length);
    store_u16(msg + 4, buffer);

    const uint32_t data = SLOT(r_plf_funcs_p, 188, resolve_rx_fn)(buffer);
    send_msg_fn send_msg = SLOT(r_ip_funcs_p, 140, send_msg_fn);
    store_u32(msg + 8, data);
    send_msg(msg);

    const uint8_t *const notify_config =
        SLOT(r_plf_funcs_p, 240, get_config_fn)();
    if (load_u8(notify_config + 32) != 0u)
        SLOT(r_ip_funcs_p, 1552, notify_link_fn)(link);

    const uint32_t callback = load_u32(&ble_acl_data_rx_cb);
    if (callback != 0u) {
        const uint32_t type = load_u8(rx + 10) == 2u ? 2u : 1u;
        const uint32_t callback_length = load_u16(rx + 8);
        const uint32_t callback_data = load_u32(msg + 8);
        ((rx_callback_fn)(uintptr_t)callback)(type, callback_data,
                                             callback_length);
    }
    return 0;

release:
    {
        release_rx_fn release_rx = SLOT(r_ip_funcs_p, 260, release_rx_fn);
        const uint32_t cookie = load_u32(rx + 4);
        const uint32_t buffer_id = load_u16(rx);
        release_rx(buffer_id, cookie);
        return 0;
    }
}
