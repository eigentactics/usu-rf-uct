/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*duration_fn)(uint32_t, uint32_t);
typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(void *);

static inline uint16_t load16(uintptr_t base, uint32_t offset)
{
    return *(const volatile alias_u16 *)(base + offset);
}

static inline void store16(uintptr_t base, uint32_t offset, uint16_t value)
{
    *(volatile alias_u16 *)(base + offset) = value;
}

static inline uint32_t recalculate_duration(uintptr_t env, uint32_t offset,
                                            uint32_t old_phy)
{
    void *volatile *modules = *(void **volatile *)&r_modules_funcs_p;
    uint32_t octets = (uint8_t)(load16(env, offset) + 4u);
    duration_fn duration = (duration_fn)modules[1];
    uint32_t rate = (old_phy - 1u < 2u) ? 0u : 2u;

    return duration(octets, rate);
}

uint32_t r_llc_dl_chg_check(uint32_t link, uint32_t tx_phy, uint32_t rx_phy)
{
    uintptr_t slot = (uintptr_t)llc_env + (link << 2);
    uintptr_t env = *(const volatile alias_u32 *)slot;
    uint32_t old_tx_phy = *(const volatile uint8_t *)(env + 28u);
    uint32_t old_rx_phy = *(const volatile uint8_t *)(env + 29u);
    uint32_t result = link;
    int changed = 0;

    if ((old_tx_phy == 3u) != (tx_phy == 3u)) {
        result = recalculate_duration(env, 20u, old_tx_phy);
        if (load16(env, 24u) != result) {
            store16(env, 24u, (uint16_t)result);
            changed = 1;
        }
    }

    if ((old_rx_phy == 3u) != (rx_phy == 3u)) {
        result = recalculate_duration(env, 22u, old_rx_phy);
        if (load16(env, 26u) != result) {
            store16(env, 26u, (uint16_t)result);
            changed = 1;
        }
    }

    if (!changed)
        return result;

    void *volatile *modules = *(void **volatile *)&r_modules_funcs_p;
    alloc_fn alloc = (alloc_fn)modules[50];
    uint16_t handle = (uint16_t)link;
    void *event = alloc(0x1104u, handle, 62u, 12u);
    uintptr_t msg = (uintptr_t)event;

    *(volatile uint8_t *)msg = 7u;
    uint16_t rx_octets = load16(env, 22u);
    void *volatile *ip = *(void **volatile *)&r_ip_funcs_p;
    store16(msg, 8u, rx_octets);
    store16(msg, 10u, load16(env, 26u));
    store16(msg, 4u, load16(env, 20u));
    uint16_t tx_time = load16(env, 24u);
    store16(msg, 2u, handle);
    send_fn send = (send_fn)ip[35];
    store16(msg, 6u, tx_time);

    return send(event);
}
