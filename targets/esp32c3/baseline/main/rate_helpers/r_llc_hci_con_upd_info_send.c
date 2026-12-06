/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t load8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static uint16_t load16(const uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t load32(const uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

static void store8(uint8_t *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static void store16(uint8_t *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static void **load_table(void **volatile *p)
{
    return *p;
}

static void *load_slot(void **table, unsigned index)
{
    return ((void *volatile *)table)[index];
}

uint32_t r_llc_hci_con_upd_info_send(uint32_t link_id, uint32_t status,
                                     void *update)
{
    typedef uint32_t (*apply_fn)(uint32_t, void *);
    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*send_fn)(void *);
    typedef const uint8_t *(*lookup_fn)(uint32_t);
    typedef uint32_t (*hook_fn)(uint32_t, uint32_t, void *);

    uint8_t *env = (uint8_t *)(uintptr_t)load32(llc_env + (link_id << 2));
    uint8_t *upd = update;
    unsigned notify = load8(upd + 45);
    notify |= load8(upd + 46);
    uint32_t result = link_id;

    if (status == 0) {
        uint16_t interval = load16(upd + 40);
        int changed = load16(env + 14) != interval;
        if (!changed) {
            uint32_t params = load32(upd + 12);
            changed = params != load32(env + 16);
        }
        if (changed) {
            store16(env + 14, interval);
            store16(env + 16, load16(upd + 12));
            store16(env + 18, load16(upd + 14));
            notify = 1;
        }

        apply_fn apply = (apply_fn)load_slot(load_table(&r_ip_funcs_p), 377);
        result = apply(link_id, update);
    }

    if (notify) {
        uint16_t handle = (uint16_t)link_id;
        alloc_fn alloc = (alloc_fn)load_slot(load_table(&r_modules_funcs_p), 50);
        uint8_t *event = alloc(0x1104, handle, 0, 10);

        store8(event, 3);
        store8(event + 1, (uint8_t)status);
        uint16_t interval = load16(env + 14);
        void **ip = load_table(&r_ip_funcs_p);
        store16(event + 4, interval);
        uint16_t latency = load16(env + 16);
        send_fn send = (send_fn)load_slot(ip, 35);
        store16(event + 2, handle);
        store16(event + 6, latency);
        store16(event + 8, load16(env + 18));
        result = send(event);
    }

    if (load8(upd + 45) != 0)
        store8(env + 69, (uint8_t)(load8(env + 69) & 0xefu));

    if (notify) {
        void **hooks = load_table(&bt_rf_coex_hooks_p);
        if (hooks != 0 && load_slot(hooks, 1) != 0) {
            lookup_fn lookup =
                (lookup_fn)load_slot(load_table(&r_ip_funcs_p), 316);
            const uint8_t *info = lookup(link_id);
            _Alignas(4) uint8_t payload[12];

            uint32_t first = load32(info + 4);
            store8(payload + 7, 0);
            store8(payload + 8, 0);
            store16(payload, (uint16_t)first);
            uint16_t latency = load16(env + 16);
            store8(payload + 9, 0);
            store8(payload + 10, 0);
            store16(payload + 2, latency);
            uint32_t third = load32(info + 16);
            store8(payload + 11, 0);
            store16(payload + 4, (uint16_t)third);
            store8(payload + 6, (uint8_t)(load16(env + 66) & 1u));

            hook_fn hook = (hook_fn)load_slot(load_table(&bt_rf_coex_hooks_p), 1);
            result = hook(link_id, 7, payload);
        }
    }

    return result;
}
